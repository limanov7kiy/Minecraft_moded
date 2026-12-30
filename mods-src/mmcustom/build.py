# -*- coding: utf-8 -*-
"""Сборка mm-origins-custom — собственных подклассов (data-only jar + @Mod-контейнер MmCustomMod).

Формат повторяет эталон arknights_skills 1.1.1 (arkbranches/arkskills) файл в файл:
  data/<ns>/origins/<подкласс>.json           — выбор в слое веток (origins:branch_layers, merge);
  data/<ns>/powers/<подкласс>/skill.json       — puffish_skills_origins:unlock_category: открывает дерево подкласса;
  data/<ns>/puffish_skills/config.json         — список категорий (без неймспейса, как в эталоне);
  data/<ns>/puffish_skills/categories/<ветка>/{category,skills,connections,definitions,experience}.json.
Геометрия ветки (28 узлов: 10 на главной, 9+9 на боковых) и определения умений взяты из templates/ — дословно из эталона,
поэтому бюджет каждой новой ветки равен бюджету существующих (главная ×10 по +3–5%, боковые ×9 и ×9).

Запуск:  python -I mods-src/mmcustom/build.py            → pack/mods/mm-origins-custom-<VERSION>.jar
         python -I mods-src/mmcustom/build.py --check     → только самопроверки, jar не писать
Затем:   PACKWIZ=... bash scripts/refresh.sh, поднять версию сборки (pack.toml, config/mm_pack_version.txt).
Самопроверка: переводы и состав файлов + каждый JSON сил сверяется с индексом реальных кодеков Origins/Apoli
(tools/codec_index.py → codec_index.json; проверяет tools/validate_origins.py): опечатка в имени поля не видна
в журнале игры — DFU молча игнорирует незнакомые ключи, — а здесь это ошибка сборки (так ловилась ошибка batch 1:
action_on_hit ждёт bientity_action, а не entity_action)."""
import importlib.util
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
VERSION = '1.2.0'  # 1.0.3 — Vanguard и Guard (2026.12.29-1); 1.1.0 — остальные шесть классов и расы (2026.12.30-2); 1.2.0 — союзники, дрессировка
OUT = os.path.join(REPO, 'pack', 'mods', 'mm-origins-custom-%s.jar' % VERSION)
NS = 'mmcustom'
CHECK_ONLY = '--check' in sys.argv[1:]

files = {}


def put(path, obj):
    files[path] = json.dumps(obj, ensure_ascii=False, indent=1)


def put_text(path, text):
    """Сырой текст (mcfunction): без JSON-сериализации — на стенде 29.12 функции в кавычках не загрузились."""
    files[path] = text


def load(name):
    with open(os.path.join(HERE, 'templates', name), encoding='utf-8') as f:
        return json.load(f)


# ---------- mods.toml + pack.mcmeta ----------
# mods.toml — сырой текст (JSON-экранирование значений ломает парсер), зависимости — с явным versionRange
files['META-INF/mods.toml'] = '''modLoader="javafml"
loaderVersion="[46,)"
license="MIT"
[[mods]]
modId="mmcustom"
version="%s"
displayName="MM Origins Custom"
description="MM Origins Custom: собственные подклассы Arknights (все восемь классов). Только данные."
authors="Minecraft_moded"
[[dependencies.mmcustom]]
    modId="forge"
    mandatory=true
    versionRange="[47,)"
    ordering="NONE"
    side="BOTH"
[[dependencies.mmcustom]]
    modId="minecraft"
    mandatory=true
    versionRange="[1.20.1]"
    ordering="NONE"
    side="BOTH"
[[dependencies.mmcustom]]
    modId="origins"
    mandatory=true
    versionRange="[1.10.0,)"
    ordering="AFTER"
    side="BOTH"
[[dependencies.mmcustom]]
    modId="puffish_skills"
    mandatory=true
    versionRange="[0.19,)"
    ordering="AFTER"
    side="BOTH"
[[dependencies.mmcustom]]
    modId="puffish_skills_origins"
    mandatory=true
    versionRange="[0.2,)"
    ordering="AFTER"
    side="BOTH"
''' % VERSION
put('pack.mcmeta', {"pack": {"description": "MM Origins Custom data", "pack_format": 15}})
A = 'apoli:'  # типы Apoli; типы Origins записываем как origins:… — игра читает оба написания


def act(t, **kw):
    return {"type": A + t, **kw}


def cmd(command):
    return act('execute_command', command=command)


# ---------- список союзников (решение владельца 31.12: ауры лечения и баффы подклассов действуют только на сокомандников;
# отмечают союзника кликом — крадучись, пустой рукой, как в Wizardry Redux, где это жезл + крадучись) ----------
# В 1.20.1 нет макросов функций, поэтому список — на счётчиках. Каждый игрок при первом входе получает номер mm_pid (счётчик #next);
# тот, кто отмечает, держит до ALLY_SLOTS слотов mm_a1…mm_a6 с номерами союзников (0 — пусто). «B — союзник A» проверяет
# ally_check: он исполняется как B, точка исполнения — A, и A держит тег mm_src (по нему B находит слоты A). Список в одну сторону:
# ауры A действуют на A и тех, кого отметил A. Служебные теги mm_src / mm_ok / mm_picked живут один tick — tick их снимает.
ALLY_SLOTS = 6
ALLY_MARK = f'{NS}:ally/mark'   # сила «отметить союзника» — есть у каждого подкласса (put_branch)
# дрессировка волка Summon в дереве Призывателя (решение владельца 31.12): база SM_BASE, два узла на каждую характеристику —
# до SM_TIERS[-1]; (здоровье, урон, срок жизни в секундах). Числа одни и те же в функциях, силах и описаниях
SM_BASE, SM_TIERS = (50, 8, 45), ((60, 10, 60), (70, 12, 75))
SHAPER_MAX = 3                  # волков Summon Формовщика одновременно (иначе в ферме мобов их десятки)


def ally_action(effects, radius, include_self=True, limit=None, filter=''):
    """Действие (apoli:and) для силы, воздействующей на игроков в радиусе — так все ауры и баффы подклассов идут только
    по союзникам. Было: одна команда «execute as @a[distance=..R] run …». Теперь: метка mm_src на исполнителе → ally_check ставит
    mm_ok союзникам в радиусе (при include_self — и самому исполнителю) → effects (строка или список команд «… @s …») исполняются
    как каждый отмеченный → метки сняты. filter — добавка внутрь скобок селектора отмеченных (scores={…}, predicate=…)."""
    sel = '@a[tag=mm_ok' + filter + (f',sort=nearest,limit={limit}' if limit else '') + ']'
    near = f'@a[distance=..{radius}]' if include_self else f'@a[distance=0.01..{radius}]'   # 0.01 — исключить самого исполнителя
    cmds = ['tag @s add mm_src', f'execute as {near} run function mmcustom:ally_check{"_self" if include_self else ""}']
    cmds += [f'execute as {sel} run {e}' for e in ([effects] if isinstance(effects, str) else effects)]
    cmds += [f'execute as @a[tag=mm_ok{filter}] run tag @s remove mm_ok', 'tag @s remove mm_src']
    return act('and', actions=[cmd(c) for c in cmds])


def ally_aura(effects, interval, radius, include_self=True, limit=None, filter='', **extra):
    """Аура по союзникам: action_over_time + ally_action (limit / filter — см. ally_action; extra — например condition)."""
    return act('action_over_time', interval=interval,
               entity_action=ally_action(effects, radius, include_self, limit, filter), **extra)


# сила «отметить союзника»: крадучись кликнуть пустой главной рукой по игроку — переключить (добавить/убрать). Условия — только
# по игрокам и только крадучись; item_condition — пустая рука (apoli:empty). Цель на время переключения помечается тегом
# mm_picked: ally_toggle исполняется как кликнувший и находит её точно, а не «ближайшего»
put(f'data/{NS}/powers/ally/mark.json', {
    "type": A + "action_on_entity_use",
    "hands": ["main_hand"],
    "item_condition": {"type": A + "empty"},
    "bientity_condition": {"type": A + "and", "conditions": [
        {"type": A + "actor_condition", "condition": {"type": A + "sneaking"}},
        {"type": A + "target_condition", "condition": {"type": A + "entity_type", "entity_type": "minecraft:player"}},
    ]},
    "bientity_action": {"type": A + "and", "actions": [
        {"type": A + "target_action", "action": cmd("tag @s add mm_picked")},
        {"type": A + "actor_action", "action": cmd("function mmcustom:ally_toggle")},
        {"type": A + "target_action", "action": cmd("tag @s remove mm_picked")},
    ]},
})

# цели: «резерв» (тики без нанесённого урона), союзники, служебные для списков и связи с волками, дрессировка — и константы узлов
_OBJ = (['mm_dmg', 'mm_last', 'mm_res', 'mm_sum', 'mm_pid', 'mm_tmp', 'mm_flg', 'mm_cnt']
        + [f'mm_a{i}' for i in range(1, ALLY_SLOTS + 1)]          # слоты союзников у отметившего: номера mm_pid
        + [f'mm_u{i}' for i in range(1, 5)] + [f'mm_ow{i}' for i in range(1, 5)]   # UUID игрока и Owner волка — по 4 int
        + ['mm_sd', 'mm_sh', 'mm_st'])                             # дрессировка Summon: урон, здоровье, срок (секунды)
put_text(f'data/{NS}/functions/load.mcfunction', '\n'.join(
    [f'execute unless data storage mmcustom:state {o} run scoreboard objectives add {o} '
     + ('custom:damage_dealt' if o == 'mm_dmg' else 'dummy') for o in _OBJ]
    + [f'execute unless data storage mmcustom:state {o} run data modify storage mmcustom:state {o} set value 1b' for o in _OBJ]
    # узел дрессировки поднимает счётчик игрока до константы (операция «<» — то есть до максимума по взятым узлам)
    + [f'scoreboard players set #c{v} {o} {v}' for hp, dm, sec in SM_TIERS for o, v in (('mm_sh', hp), ('mm_sd', dm), ('mm_st', sec))]
) + '\n')
put_text(f'data/{NS}/functions/tick.mcfunction', '\n'.join([
    'execute as @a[tag=!mm_pid] run function mmcustom:player_init',
    'execute as @a run function mmcustom:reserve_tick',
    'execute as @e[tag=mm_summon] run function mmcustom:summon_tick',
    # служебные теги живут один tick: снимаем, даже если какая-то сила оборвалась посреди последовательности
    'execute as @a[tag=mm_ok] run tag @s remove mm_ok',
    'execute as @a[tag=mm_src] run tag @s remove mm_src',
    'execute as @a[tag=mm_picked] run tag @s remove mm_picked',
    'execute as @e[tag=mm_owned] run tag @s remove mm_owned',
]) + '\n')
put_text(f'data/{NS}/functions/player_init.mcfunction', '\n'.join([
    '# новый игрок: свой номер (с него начинаются слоты союзников — 0 значит «пусто») и UUID четырьмя числами',
    'scoreboard players add #next mm_pid 1',
    'scoreboard players operation @s mm_pid = #next mm_pid',
    *[f'execute store result score @s mm_u{i} run data get entity @s UUID[{i - 1}]' for i in range(1, 5)],
    'tag @s add mm_pid',
]) + '\n')
_CHECK = [f'execute if score @s mm_pid = @a[tag=mm_src,limit=1] mm_a{i} run tag @s add mm_ok' for i in range(1, ALLY_SLOTS + 1)]
put_text(f'data/{NS}/functions/ally_check.mcfunction', '\n'.join(
    ['# союзник того, кто держит mm_src: мой номер стоит в одном из его слотов', *_CHECK]) + '\n')
put_text(f'data/{NS}/functions/ally_check_self.mcfunction', '\n'.join(
    ['# то же, но и сам держатель mm_src проходит проверку (ауры «по себе и союзникам»)',
     'execute if entity @s[tag=mm_src] run tag @s add mm_ok', *_CHECK]) + '\n')
_SLOT = lambda i: f'mm_a{i}'   # noqa: E731
put_text(f'data/{NS}/functions/ally_toggle.mcfunction', '\n'.join(
    ['# кликнувший (исполнитель) переключает союзника — игрока с тегом mm_picked',
     'scoreboard players operation @s mm_tmp = @a[tag=mm_picked,limit=1] mm_pid',
     'scoreboard players set @s mm_flg 0']
    + [f'execute if score @s {_SLOT(i)} = @s mm_tmp run scoreboard players set @s mm_flg 1' for i in range(1, ALLY_SLOTS + 1)]
    + ['execute if score @s mm_flg matches 1 run function mmcustom:ally_remove',
       'execute if score @s mm_flg matches 0 run function mmcustom:ally_add']) + '\n')
put_text(f'data/{NS}/functions/ally_remove.mcfunction', '\n'.join(
    [f'execute if score @s {_SLOT(i)} = @s mm_tmp run scoreboard players set @s {_SLOT(i)} 0' for i in range(1, ALLY_SLOTS + 1)]
    + ['tellraw @s {"translate":"mmcustom.ally.removed","with":[{"selector":"@a[tag=mm_picked,limit=1]"}]}',
       'tellraw @a[tag=mm_picked,limit=1] {"translate":"mmcustom.ally.removed_by","with":[{"selector":"@s"}]}']) + '\n')
put_text(f'data/{NS}/functions/ally_add.mcfunction', '\n'.join(
    ['# в первый свободный слот (0); mm_flg = 1 — записали', 'scoreboard players set @s mm_flg 0']
    + [l for i in range(1, ALLY_SLOTS + 1) for l in (
        f'execute if score @s mm_flg matches 0 unless score @s {_SLOT(i)} matches 1.. run scoreboard players operation @s {_SLOT(i)} = @s mm_tmp',
        f'execute if score @s mm_flg matches 0 if score @s {_SLOT(i)} = @s mm_tmp run scoreboard players set @s mm_flg 1')]
    + ['execute if score @s mm_flg matches 1 run tellraw @s {"translate":"mmcustom.ally.added","with":[{"selector":"@a[tag=mm_picked,limit=1]"}]}',
       'execute if score @s mm_flg matches 1 run tellraw @a[tag=mm_picked,limit=1] {"translate":"mmcustom.ally.added_by","with":[{"selector":"@s"}]}',
       'execute if score @s mm_flg matches 0 run tellraw @s {"translate":"mmcustom.ally.full"}']) + '\n')
# волк «принадлежит» тому, кто держит mm_src: Owner волка (4 числа) совпадает с UUID (mm_u1…4) этого игрока
_WOLF_OWNER = ([f'scoreboard players set @s mm_ow{i} 0' for i in range(1, 5)]
               + [f'execute store result score @s mm_ow{i} run data get entity @s Owner[{i - 1}]' for i in range(1, 5)])
_WOLF_TEST = ' if score @s mm_ow{i} = @a[tag=mm_src,limit=1] mm_u{i}'
_WOLF_IS_OWN = 'execute' + ''.join(_WOLF_TEST.format(i=i) for i in range(1, 5))

# ---------- 1. ЗНАМЕНОСЕЦ (по матрице: режим-переключатель «знамя вверх») ----------
oid = 'vanguard_standard_bearer'
UP = f'{NS}:{oid}/banner_up'
put(f'data/{NS}/origins/{oid}.json', {
    "icon": {"item": f'{NS}:{oid}'},  # предмет-иконка с оригинальной иконкой ветки (icons/vanguard_standard_bearer.png)
    "impact": 1,
    "order": 10,
    "powers": [f'{NS}:{oid}/skill', ALLY_MARK, f'{NS}:{oid}/banner_up', f'{NS}:{oid}/banner_aura', f'{NS}:{oid}/banner_guard',
               f'{NS}:{oid}/banner_peace', f'{NS}:{oid}/banner_mark']
})
# сила, открывающая дерево подкласса (как arkbranches:<ветка>/skill в эталоне)
put(f'data/{NS}/powers/{oid}/skill.json', {
    "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True
})
# знамя поднято/опущено клавишей активной силы; остальные силы знамени работают только пока оно поднято
put(f'data/{NS}/powers/{oid}/banner_up.json', {
    "type": "apoli:toggle", "key": {"key": "key.origins.primary_active"}, "active_by_default": False, "retain_state": False
})
# уровень прав для команд — из конфига Apoli на сервере (executeCommand.permissionLevel), в JSON его нет
put(f'data/{NS}/powers/{oid}/banner_aura.json', {
    **ally_aura('effect give @s minecraft:regeneration 6 0 true', 60, 8),     # по союзникам в 8 блоках
    "condition": {"type": A + "power_active", "power": UP}
})
put(f'data/{NS}/powers/{oid}/banner_guard.json', {
    "type": A + "modify_damage_taken",
    "modifier": {"operation": A + "multiply_total_multiplicative", "value": -0.5, "name": "Banner guard"},
    "condition": {"type": A + "power_active", "power": UP}
})
# с поднятым знаменем не атакует (оригинал: «не атакует при навыке»)
put(f'data/{NS}/powers/{oid}/banner_peace.json', {
    "type": A + "modify_damage_dealt",
    "modifier": {"operation": A + "multiply_total_multiplicative", "value": -1.0, "name": "Banner peace"},
    "condition": {"type": A + "power_active", "power": UP}
})
put(f'data/{NS}/powers/{oid}/banner_mark.json', {
    "type": "origins:attribute",
    "modifiers": [{"attribute": "generic.max_health", "operation": "addition", "value": -2}]
})

# ---------- 2. АГЕНТ ----------
oid = 'vanguard_agent'
put(f'data/{NS}/origins/{oid}.json', {
    "icon": {"item": f'{NS}:{oid}'},
    "impact": 1,
    "order": 11,
    "powers": [f'{NS}:{oid}/skill', ALLY_MARK, f'{NS}:{oid}/agent_charge', f'{NS}:{oid}/agent_hit_charge',
               f'{NS}:{oid}/agent_dash', f'{NS}:{oid}/agent_trickle']
})
put(f'data/{NS}/powers/{oid}/skill.json', {
    "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True
})
put(f'data/{NS}/powers/{oid}/agent_charge.json', {
    "type": "origins:resource", "min": 0, "max": 40, "start_value": 20,
    "hud_render": {"should_render": True, "bar_index": 5,
                   "sprite_location": "origins:textures/gui/community/spiderkolo/resource_bar_02.png"}
})
# action_on_hit ждёт bientity_action (обязательное), не entity_action; держатель силы — actor
# (форма как в arknights_races: powers/sarkaz_vampire/modify.json)
put(f'data/{NS}/powers/{oid}/agent_hit_charge.json', {
    "type": "origins:action_on_hit",
    "bientity_action": {"type": "origins:actor_action", "action": {
        "type": "origins:change_resource",
        "resource": f'{NS}:{oid}/agent_charge', "change": 5, "operation": "add"}}
})
put(f'data/{NS}/powers/{oid}/agent_dash.json', {
    "type": "origins:active_self",
    "entity_action": {"type": "origins:and", "actions": [
        {"type": "origins:execute_command", "command": "tp ^ ^ ^6"},
        {"type": "origins:execute_command", "command": "effect give @s minecraft:speed 5 1 true"},
        {"type": "origins:change_resource", "resource": f'{NS}:{oid}/agent_charge', "change": -20, "operation": "add"}]},
    "hud_render": {"should_render": False},
    "key": {"key": "key.origins.primary_active"},
    "condition": {"type": "origins:resource", "resource": f'{NS}:{oid}/agent_charge',
                  "comparison": ">=", "compare_to": 20}
})
put(f'data/{NS}/powers/{oid}/agent_trickle.json', {
    "type": "origins:action_over_time", "interval": 100,
    "entity_action": {"type": "origins:change_resource",
                      "resource": f'{NS}:{oid}/agent_charge', "change": 2, "operation": "add"}
})

# ---------- 3. СТРАТЕГ (по матрице: аура игрокам «в резерве» — определение владельца от 23.12) ----------
oid = 'vanguard_strategist'
put(f'data/{NS}/origins/{oid}.json', {
    "icon": {"item": f'{NS}:{oid}'},
    "impact": 1,
    "order": 12,
    "powers": [f'{NS}:{oid}/skill', ALLY_MARK, f'{NS}:{oid}/strategist_aura', f'{NS}:{oid}/strategist_tradeoff']
})
put(f'data/{NS}/powers/{oid}/skill.json', {
    "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True
})
# «в резерве» = не наносил урона 30 с и дольше (счётчик mm_res ведёт reserve_tick); усиливают только союзники
put(f'data/{NS}/powers/{oid}/strategist_aura.json',
    ally_aura('effect give @s minecraft:strength 8 0 true', 80, 12, filter=',scores={mm_res=600..}'))
put(f'data/{NS}/powers/{oid}/strategist_tradeoff.json', {
    "type": "origins:attribute",
    "modifiers": [{"attribute": "generic.attack_damage", "operation": "multiply_base", "value": -0.1}]
})

# ---------- «резерв»: счётчик тиков с последнего нанесённого урона у каждого игрока ----------
# mm_dmg — ванильная статистика урона (обновляется сама), mm_last — её прошлое значение, mm_res — тики без урона.
# Сами цели и тик — в начале файла (там же список союзников); у каждой цели свой флаг в storage: так новая цель создаётся и в существующем мире.
put_text(f'data/{NS}/functions/reserve_tick.mcfunction', '\n'.join([
    'scoreboard players add @s mm_res 1',
    'execute unless score @s mm_dmg = @s mm_dmg run return 0',
    'execute if score @s mm_dmg = @s mm_last run return 0',
    'scoreboard players operation @s mm_last = @s mm_dmg',
    'scoreboard players set @s mm_res 0',
]) + '\n')
put('data/minecraft/tags/functions/load.json', {"values": [f'{NS}:load']})
put('data/minecraft/tags/functions/tick.json', {"values": [f'{NS}:tick']})
# предикат: оружие (меч/топор) в главной руке — для ауры Инструктора
put(f'data/{NS}/predicate/weapon_mainhand.json', {
    "condition": "minecraft:entity_properties",
    "entity": "this",
    "predicate": {"equipment": {"mainhand": {"items": ["#minecraft:swords", "#minecraft:axes"]}}}
})

# ---------- 4. GUARD: 9 подклассов (матрица «оригинал → реализация» — docs/subclasses.md) ----------
# Только проверенные словарём Apoli конструкции (tools/codec_index.json): action_on_hit ждёт bientity_action,
# area_of_effect — bientity_action + bientity_condition, модификатор — {operation, value[, resource]}.
GUARD_TREES, GUARD_LANGS, GUARD_POWERS = {}, {}, {}
BAR = 'origins:textures/gui/community/spiderkolo/resource_bar_02.png'


def effect(eff, duration, amp=0):
    return {"effect": eff, "duration": duration, "amplifier": amp, "show_particles": False}


def damage(amount, dtype='minecraft:player_attack'):
    return act('damage', amount=amount, damage_type=dtype)


def resource_change(oid, name, change, op='add'):
    return act('change_resource', resource=f'{NS}:{oid}/{name}', change=change, operation=op)


def targeted(action):
    return act('target_action', action=action)


def on_hit(bientity_action, **kw):
    return act('action_on_hit', bientity_action=bientity_action, **kw)


# «не игрок»: цели для урона по площади — только мобы (игроки в радиусе не задеваются)
NOT_PLAYER = {"type": A + "target_condition",
              "condition": {"type": A + "entity_type", "entity_type": "minecraft:player", "inverted": True}}


def aoe(radius, action, include_target=False):
    return act('area_of_effect', radius=radius, bientity_action=targeted(action),
               bientity_condition=NOT_PLAYER, include_target=include_target)


def attribute_mod(attribute, operation, value, name):
    return act('attribute', modifiers=[{"attribute": attribute, "operation": operation, "value": value, "name": name}])


def put_branch(oid, icon, order, title, ru, en, powers, langs, tree, klass='arkskills:guard', granted=()):
    """Подкласс: выбор в слое, сила-дерево, силы и переводы. powers — {имя: JSON}; langs — {имя: (название, RU, EN)}
    видимых сил; granted — силы, выдаваемые по ходу игры (grant_power), в списке сил расы их нет."""
    put(f'data/{NS}/origins/{oid}.json', {
        # иконка ветки — предмет mmcustom:<id> с текстурой оригинальной иконки ветки Arknights (icons/<id>.png);
        # Origins 1.10 умеет показывать иконку расы только предметом (так же сделано в arknights_skills)
        "icon": {"item": f'{NS}:{oid}'}, "impact": 1, "order": order,
        # у каждого подкласса — сила «отметить союзника» (ally/mark): ауры и баффы подклассов действуют только по союзникам
        "powers": [f'{NS}:{oid}/skill', ALLY_MARK] + [f'{NS}:{oid}/{name}' for name in powers if name not in granted]})
    put(f'data/{NS}/powers/{oid}/skill.json', {
        "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True})
    for name, data in powers.items():
        put(f'data/{NS}/powers/{oid}/{name}.json', data)
    GUARD_TREES[oid] = tree
    GUARD_LANGS[oid] = {'icon': icon, 'title': title, 'ru': ru, 'en': en, 'powers': langs, 'class': klass}


# ---------- иконки веток: оригинальные иконки Arknights (arknights.wiki.gg, File:<Ветка>_<Класс>.png),
# приведены к 64×64; предметы регистрирует класс MmCustomMod (src/mmcustom/MmCustomMod.java) ----------
ICON_DIR = os.path.join(HERE, 'icons')
BRANCH_ICON_IDS = sorted(n[:-4] for n in os.listdir(ICON_DIR) if n.endswith('.png'))
for _bid in BRANCH_ICON_IDS:
    with open(os.path.join(ICON_DIR, _bid + '.png'), 'rb') as _f:
        files[f'assets/{NS}/textures/item/{_bid}.png'] = _f.read()
    put(f'assets/{NS}/models/item/{_bid}.json', {"parent": "item/generated", "textures": {"layer0": f'{NS}:item/{_bid}'}})


# ---------- общие конструкторы для остальных классов (Defender…Specialist) ----------
KEY = {"key": "key.origins.primary_active"}                      # клавиша активной силы Origins (по умолчанию G)
PROJ = {"type": A + "projectile"}                                 # урон от снаряда: стрела, болт, пуля
FLYING = {"type": "apoli:or", "conditions": [                    # летающие: тег типов + полёт на элитрах
    {"type": A + "in_tag", "tag": f'{NS}:flying'}, {"type": A + "fall_flying"}]}
NOT_PLAYER_E = {"type": A + "entity_type", "entity_type": "minecraft:player", "inverted": True}   # условие сущности
MUL = A + 'multiply_total_multiplicative'


def mod(value, operation=MUL, resource=None, name=None):
    """Модификатор {operation, value[, resource]}: с resource значение умножается на запас ресурса (Liberator, Hunter, Mystic)."""
    m = {"operation": operation, "value": value}
    m.update({"resource": resource} if resource else {})
    m.update({"name": name} if name else {})
    return m


def attrs(*modifiers):
    """Сила apoli:attribute. Операция — ванильная (addition / multiply_base / multiply_total): стенд 30.12 показал, что
    apoli:*_multiplicative здесь не читается (в отличие от модификаторов урона/лечения)."""
    vanilla = {MUL: 'multiply_total', A + 'multiply_base_multiplicative': 'multiply_base'}
    return act('attribute', modifiers=[{"attribute": a, "operation": vanilla.get(o, o), "value": v, "name": n}
                                       for a, o, v, n in modifiers])


def aura(command, interval, **extra):
    """Аура на себя (одна команда). Для действий по союзникам — ally_aura: только они, а не любые игроки рядом."""
    return act('action_over_time', interval=interval, entity_action=cmd(command), **extra)


def proj_hit(bientity_action, **extra):
    return act('action_on_hit', damage_condition=PROJ, bientity_action=bientity_action, **extra)


def dealt(modifier, **extra):
    return act('modify_damage_dealt', modifier=modifier, **extra)


def taken(modifier, **extra):
    return act('modify_damage_taken', modifier=modifier, **extra)


def dist(cmp, value):
    return {"type": A + "distance", "comparison": cmp, "compare_to": value}


def active(pid, inverted=False):
    c = {"type": A + "power_active", "power": pid}
    c.update({"inverted": True} if inverted else {})
    return c


def toggle(oid, name, key=None):
    return act('toggle', **({"key": key} if key else {}))


def resource(oid, name, mx, start, bar=None, **extra):
    kw = {"min": 0, "max": mx, "start_value": start, **extra}
    if bar is not None:
        kw["hud_render"] = {"should_render": True, "bar_index": bar, "sprite_location": BAR}
    return act('resource', **kw)


def mend(radius, limit=None):
    """Мгновенное лечение союзников рядом (без себя): ближайшие limit союзников в радиусе. Это действие, а не строка команды —
    с 1.2.0 лечат только союзников (ally_action)."""
    return ally_action('effect give @s minecraft:instant_health 1 0 true', radius, include_self=False, limit=limit)


# 4.1 Центурион — каждый удар ранит соседей вокруг (урон по площади), цена: −10 % скорости атаки
oid = 'guard_centurion'
put_branch(oid, 'minecraft:iron_axe', 20, 'Centurion',
           'Центурион стражи: каждый удар ранит всех врагов вокруг вас (3 урона и отброс). Цена: −10 % скорости атаки.',
           'Guard Centurion: every hit wounds all enemies around you (3 damage and knockback). Cost: −10% attack speed.',
           {
               'centurion_sweep': on_hit(act('actor_action', action=aoe(3.0, act('and', actions=[
                   damage(3), act('add_velocity', x=0.3, y=0.3, z=0.3)])))),
               'centurion_price': attribute_mod('generic.attack_speed', 'multiply_total', -0.1, 'Centurion price'),
           },
           {'centurion_sweep': ('Centurion Sweep',
                                'Каждый ваш удар по цели ранит всех врагов в 3 блоках вокруг вас: 3 урона и отброс.',
                                'Every hit on a target wounds all enemies within 3 blocks of you: 3 damage and knockback.'),
            'centurion_price': ("Centurion's Price", 'Тяжёлые замахи: −10 % скорости атаки.',
                                'Heavy swings: −10% attack speed.')},
           ('melee_damage', 'melee_resistance', 'health_low'))

# 4.2 Артс-боец — Arts-урон сквозь броню + лечение от удара, цена: −10 % скорости атаки
oid = 'guard_arts_fighter'
put_branch(oid, 'minecraft:blaze_powder', 21, 'Arts Fighter',
           'Артс-боец стражи: удары несут магический урон сквозь броню (2), а попадания лечат вас (1, не чаще чем раз в 2 с). '
           'Цена: −10 % скорости атаки.',
           'Guard Arts Fighter: hits carry Arts damage through armor (2) and hits heal you (1, at most every 2 s). '
           'Cost: −10% attack speed.',
           {
               'arts_fighter_arts': on_hit(targeted(damage(2, 'minecraft:magic'))),
               'arts_fighter_mend': act('self_action_on_hit', cooldown=40, entity_action=act('heal', amount=1.0)),
               'arts_fighter_price': attribute_mod('generic.attack_speed', 'multiply_total', -0.1, 'Arts Fighter price'),
           },
           {'arts_fighter_arts': ('Arts Strike', 'Каждый удар дополнительно наносит 2 магического урона — броня не защищает.',
                                  'Each hit deals 2 extra Arts damage that armor does not block.'),
            'arts_fighter_mend': ('Arts Mend', 'Попадание восстанавливает 1 здоровья — не чаще чем раз в 2 секунды.',
                                  'A hit restores 1 health, at most every 2 seconds.'),
            'arts_fighter_price': ("Arts Fighter's Price", 'Медленные формулы: −10 % скорости атаки.',
                                   'Slow forms: −10% attack speed.')},
           ('melee_damage', 'healing', 'health_low'))

# 4.3 Инструктор — удар по взгляду на 5 блоков + аура силы союзникам с оружием, цена: −10 % урона
oid = 'guard_instructor'
put_branch(oid, 'minecraft:writable_book', 22, 'Instructor',
           'Инструктор стражи: клавиша активной силы бьёт первую цель по взгляду до 5 блоков (6 урона, перезарядка 1 с), '
           'союзники с оружием в руке рядом получают Силу. Цена: −10 % урона.',
           'Guard Instructor: the active power key strikes the first target in sight up to 5 blocks away (6 damage, 1 s cooldown); '
           'allies nearby holding a weapon gain Strength. Cost: −10% attack damage.',
           {
               'instructor_reach': act('active_self', cooldown=15, hud_render={"should_render": False},
                                       key={"key": "key.origins.primary_active"},
                                       entity_action=act('raycast', distance=5.0, block=True, entity=True,
                                                         hit_action=damage(6))),
               'instructor_aura': ally_aura('effect give @s minecraft:strength 8 0 true', 80, 8,
                                           filter=',predicate=mmcustom:weapon_mainhand'),
               'instructor_price': attribute_mod('generic.attack_damage', 'multiply_total', -0.1, 'Instructor price'),
           },
           {'instructor_reach': ("Instructor's Reach",
                                 'Клавиша активной силы: удар по первой цели по взгляду до 5 блоков — 6 урона, перезарядка 1 с.',
                                 'Active power key: strike the first target in sight up to 5 blocks away for 6 damage, 1 s cooldown.'),
            'instructor_aura': ("Instructor's Aura",
                                'Союзники в 8 блоках с мечом или топором в руке каждые 4 секунды получают Силу I на 4 секунды.',
                                'Allies within 8 blocks holding a sword or axe gain Strength I for 4 seconds every 4 seconds.'),
            'instructor_price': ("Instructor's Price", 'Наставник, не боец: −10 % урона.', 'A teacher, not a duelist: −10% attack damage.')},
           ('melee_damage', 'healing', 'health_low'))

# 4.4 Фехтовальщик — заряд от ударов, клавиша — всплеск силы, цена: −10 % урона
oid = 'guard_swordmaster'
put_branch(oid, 'minecraft:iron_sword', 23, 'Swordmaster',
           'Фехтовальщик стражи: удары копят заряд (+4), при заряде 20+ клавиша активной силы даёт всплеск: Сила II и Скорость I на 5 с. '
           'Цена: −10 % урона.',
           'Guard Swordmaster: hits build charge (+4); at 20+ charge the active power key triggers a burst: Strength II and Speed I for 5 s. '
           'Cost: −10% attack damage.',
           {
               'swordmaster_charge': act('resource', min=0, max=40, start_value=0,
                                         hud_render={"should_render": True, "bar_index": 5, "sprite_location": BAR}),
               'swordmaster_gain': on_hit(act('actor_action', action=resource_change(oid, 'swordmaster_charge', 4))),
               'swordmaster_burst': act('active_self', cooldown=100, hud_render={"should_render": False},
                                        key={"key": "key.origins.primary_active"},
                                        entity_action=act('and', actions=[
                                            act('apply_effect', effect=effect('minecraft:strength', 100, 1)),
                                            act('apply_effect', effect=effect('minecraft:speed', 100)),
                                            resource_change(oid, 'swordmaster_charge', -20)]),
                                        **{"condition": {"type": A + "resource",
                                                         "resource": f'{NS}:{oid}/swordmaster_charge',
                                                         "comparison": ">=", "compare_to": 20}}),
               'swordmaster_price': attribute_mod('generic.attack_damage', 'multiply_total', -0.1, 'Swordmaster price'),
           },
           {'swordmaster_charge': ('Swordmaster Charge', 'Заряд от ударов: от 0 до 40. Показан полоской на экране.',
                                   'Charge from hits: 0 to 40. Shown as a bar on screen.'),
            'swordmaster_gain': ('Charge on Hit', 'Каждый ваш удар по цели даёт +4 заряда.', 'Each of your hits on a target grants +4 charge.'),
            'swordmaster_burst': ('Swordmaster Burst',
                                  'Клавиша активной силы при заряде 20+: Сила II и Скорость I на 5 секунд, тратит 20 заряда, перезарядка 5 с.',
                                  'Active power key at 20+ charge: Strength II and Speed I for 5 s, spends 20 charge, 5 s cooldown.'),
            'swordmaster_price': ("Swordmaster's Price", 'Слабые одиночные удары: −10 % урона.', 'Weak single strikes: −10% attack damage.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'))

# 4.5 Освободитель — копит +2 % урона за каждые 2 с без атаки (до +60 %), сброс при ударе
oid = 'guard_liberator'
put_branch(oid, 'minecraft:chain', 24, 'Liberator',
           'Освободитель стражи: пока вы не атакуете, копится решимость — +2 % урона за каждые 2 с (до +60 %). Удар сбрасывает её.',
           'Guard Liberator: while you do not attack, resolve builds — +2% damage every 2 s (up to +60%). A hit resets it.',
           {
               'liberator_resolve': act('resource', min=0, max=30, start_value=30,
                                        hud_render={"should_render": True, "bar_index": 6, "sprite_location": BAR}),
               'liberator_build': act('action_over_time', interval=40,
                                      entity_action=resource_change(oid, 'liberator_resolve', 1)),
               # ResourceOperation в Apoli — только add и set (стенд 29.12: «set_total» не читается)
               'liberator_release': on_hit(act('actor_action', action=resource_change(oid, 'liberator_resolve', 0, 'set'))),
               'liberator_power': act('modify_damage_dealt', modifier={
                   "operation": A + "multiply_total_multiplicative", "value": 0.02,
                   "resource": f'{NS}:{oid}/liberator_resolve'}),
           },
           {'liberator_resolve': ('Liberator Resolve', 'Решимость: 0–30, растёт на 1 каждые 2 с без атаки, сбрасывается ударом. Показана полоской.',
                                  'Resolve: 0–30, +1 every 2 s without attacking, reset by a hit. Shown as a bar.'),
            'liberator_build': ('Quiet Build-up', 'Каждые 2 секунды без атаки: +1 решимости.', '+1 resolve every 2 seconds without attacking.'),
            'liberator_release': ('Release on Strike', 'Ваш удар по цели сбрасывает решимость в ноль (сам удар уже с бонусом).',
                                  'Your hit on a target resets resolve to zero (the hit itself already has the bonus).'),
            'liberator_power': ("Liberator's Edge", 'Каждая единица решимости: +2 % урона (до +60 %).',
                                'Each point of resolve: +2% damage (up to +60%).')},
           ('melee_damage', 'melee_resistance', 'health_low'))

# 4.6 Жнец — урон по площади + вампиризм, без естественной регенерации
oid = 'guard_reaper'
put_branch(oid, 'minecraft:iron_hoe', 25, 'Reaper',
           'Жнец стражи: удары ранят всех врагов вокруг цели (2 урона в 3 блоках), каждое попадание лечит вас на 1. '
           'Естественной регенерации нет.',
           'Guard Reaper: hits wound every enemy around the target (2 damage in 3 blocks), each hit heals you for 1. '
           'No natural regeneration.',
           {
               'reaper_sweep': on_hit(targeted(aoe(3.0, damage(2)))),
               'reaper_harvest': act('self_action_on_hit', entity_action=act('heal', amount=1.0)),
               'reaper_no_regen': act('disable_regen'),
           },
           {'reaper_sweep': ('Reaper Sweep', 'Удар по цели ранит всех врагов в 3 блоках вокруг неё: 2 урона.',
                             'A hit on the target wounds every enemy within 3 blocks of it for 2 damage.'),
            'reaper_harvest': ('Harvest', 'Каждое попадание восстанавливает 1 здоровья.', 'Each hit restores 1 health.'),
            'reaper_no_regen': ("Reaper's Toll", 'Естественная регенерация не работает — лечитесь ударами и зельями.',
                                'No natural regeneration — heal with your hits and potions.')},
           ('melee_damage', 'healing', 'health_low'))

# 4.7 Землетряс — ударная волна вокруг цели: замедление + отброс, цена: −15 % скорости атаки
oid = 'guard_earthshaker'
put_branch(oid, 'minecraft:anvil', 26, 'Earthshaker',
           'Землетряс стражи: каждый удар посылает волну вокруг цели — враги в 4 блоках получают Замедление II на 3 с и подброс. '
           'Цена: −15 % скорости атаки.',
           'Guard Earthshaker: every hit sends a shockwave around the target — enemies within 4 blocks get Slowness II for 3 s and are tossed up. '
           'Cost: −15% attack speed.',
           {
               'earthshaker_wave': on_hit(targeted(aoe(4.0, act('and', actions=[
                   act('apply_effect', effect=effect('minecraft:slowness', 60, 1)),
                   act('add_velocity', x=0.0, y=0.25, z=0.0)])))),
               'earthshaker_smoke': on_hit(targeted(act('spawn_particles', particle='minecraft:large_smoke', count=20, speed=0.05))),
               'earthshaker_price': attribute_mod('generic.attack_speed', 'multiply_total', -0.15, 'Earthshaker price'),
           },
           {'earthshaker_wave': ('Earthshaker Wave', 'Удар по цели: волна в 4 блоках — Замедление II на 3 секунды и подброс врагов.',
                                 'A hit on the target: a wave in 4 blocks — Slowness II for 3 s and enemies tossed up.'),
            'earthshaker_smoke': ('Shockwave', 'Пыль ударной волны.', 'The dust of the shockwave.'),
            'earthshaker_price': ("Earthshaker's Price", 'Тяжёлый молот: −15 % скорости атаки.', 'A heavy hammer: −15% attack speed.')},
           ('melee_damage', 'melee_resistance', 'health_low'))

# 4.8 Первозданный страж — стихии на ударе: 10 % поджог, 10 % заморозка; цена: −10 % скорости атаки
oid = 'guard_primal_guard'
put_branch(oid, 'minecraft:fire_charge', 27, 'Primal Guard',
           'Первозданный страж: каждый удар с шансом 10 % поджигает цель (4 с) и с шансом 10 % замораживает (Замедление II на 5 с). '
           'Цена: −10 % скорости атаки.',
           'Primal Guard: each hit has a 10% chance to ignite the target (4 s) and a 10% chance to freeze it (Slowness II for 5 s). '
           'Cost: −10% attack speed.',
           {
               'primal_guard_elements': on_hit(targeted(act('and', actions=[
                   act('chance', chance=0.1, action=act('set_on_fire', duration=80)),
                   act('chance', chance=0.1, action=act('apply_effect', effect=effect('minecraft:slowness', 100, 1)))]))),
               'primal_guard_price': attribute_mod('generic.attack_speed', 'multiply_total', -0.1, 'Primal Guard price'),
           },
           {'primal_guard_elements': ('Primal Elements', 'Удар: 10 % шанс поджечь цель на 4 с, 10 % шанс заморозить (Замедление II на 5 с).',
                                      'Hit: 10% chance to ignite the target for 4 s, 10% chance to freeze (Slowness II for 5 s).'),
            'primal_guard_price': ("Primal Guard's Price", 'Стихии размеренны: −10 % скорости атаки.', 'The elements are measured: −10% attack speed.')},
           ('melee_damage', 'resistance', 'health_low'))

# 4.9 Наёмник — «Контракт»: +30 % урона на 15 с; цена — усталость (Голод), которая через флаг Nostalgic Tweaks
# `staminaHungerEffect` бьёт по общей полоске выносливости (молния): при беге тратится вдвое быстрее, восстанавливается вдвое медленнее.
# Сверено по байткоду Nostalgic Tweaks 2.0.0-beta.922 (StaminaData.tick/isNotHalfRate: hasNegativeEffect → дополнительный тик расхода).
oid = 'guard_mercenary'
BUFF = f'{NS}:{oid}/contract_buff'
FATIGUE = {**effect('minecraft:hunger', 40), "show_icon": True}
put_branch(oid, 'minecraft:emerald', 28, 'Mercenary',
           'Наёмник стражи: клавиша активной силы заключает «Контракт» на 15 секунд — +30 % урона. Цена — усталость: пока действует '
           'Контракт, выносливость (полоска с молнией) при беге тратится вдвое быстрее и восстанавливается вдвое медленнее. Перезарядка 30 с.',
           'Guard Mercenary: the active power key signs a "Contract" for 15 seconds — +30% attack damage. The price is fatigue: while the '
           'Contract lasts, stamina (the lightning bar) drains twice as fast when sprinting and recovers twice as slowly. Cooldown 30 s.',
           {
               'mercenary_contract': act('active_self', cooldown=600, hud_render={"should_render": False},
                                        key={"key": "key.origins.primary_active"},
                                        entity_action=act('and', actions=[
                                            act('revoke_power', power=BUFF, source=f'{NS}:contract'),
                                            act('grant_power', power=BUFF, source=f'{NS}:contract'),
                                            act('play_sound', sound='minecraft:item.trident.thunder', volume=0.6, pitch=1.4)])),
               'contract_buff': {
                   "type": A + "multiple", "hidden": True,
                   "damage": attribute_mod('generic.attack_damage', 'multiply_total', 0.3, 'Contract'),
                   "fatigue": act('action_over_time', interval=20,
                                  rising_action=act('apply_effect', effect=FATIGUE),
                                  entity_action=act('apply_effect', effect=FATIGUE)),
                   "expiry": act('action_over_time', interval=300,
                                 entity_action=act('revoke_power', power=BUFF, source=f'{NS}:contract'))},
           },
           {'mercenary_contract': ('Contract',
                                   'Клавиша активной силы: +30 % урона на 15 секунд. Цена — усталость: выносливость (полоска с молнией) при беге '
                                   'тратится вдвое быстрее и восстанавливается вдвое медленнее, пока действует Контракт. Перезарядка 30 секунд.',
                                   'Active power key: +30% attack damage for 15 seconds. The price is fatigue: while the Contract lasts, stamina '
                                   '(the lightning bar) drains twice as fast when sprinting and recovers twice as slowly. Cooldown 30 seconds.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), granted=('contract_buff',))

# ================= 5. DEFENDER (4) — klass arkskills:defender =================
D = 'arkskills:defender'
# 5.1 Guardian — аура лечения союзникам рядом; тоньше Protector (−10 % здоровья)
oid = 'defender_guardian'
put_branch(oid, 'minecraft:shield', 30, 'Guardian',
           'Хранитель защиты: союзники в 6 блоках каждые 4 секунды получают Регенерацию I на 4 секунды. Цена: −10 % к максимуму здоровья.',
           'Defender Guardian: allies within 6 blocks gain Regeneration I for 4 seconds every 4 seconds. Cost: −10% max health.',
           {'guardian_aura': ally_aura('effect give @s minecraft:regeneration 8 0 true', 80, 6),
            'guardian_build': attrs(('generic.max_health', MUL, -0.10, 'Guardian build'))},
           {'guardian_aura': ("Guardian's Aura", 'Союзники в 6 блоках каждые 4 секунды получают Регенерацию I на 4 секунды.',
                              'Allies within 6 blocks gain Regeneration I for 4 seconds every 4 seconds.'),
            'guardian_build': ("Guardian's Build", 'Лёгкое сложение: −10 % к максимуму здоровья.', 'A lighter frame: −10% max health.')},
           ('melee_resistance', 'healing', 'health_low'), D)

# 5.2 Juggernaut — танк с высоким уроном, который нельзя лечить (никакое лечение не работает)
oid = 'defender_juggernaut'
put_branch(oid, 'minecraft:netherite_chestplate', 31, 'Juggernaut',
           'Джаггернаут: +30 % к максимуму здоровья и +20 % урона, но вас нельзя лечить — никакое лечение не действует.',
           'Defender Juggernaut: +30% max health and +20% attack damage, but you cannot be healed — no healing works on you.',
           {'juggernaut_body': attrs(('generic.max_health', MUL, 0.30, 'Juggernaut body'),
                                     ('generic.attack_damage', MUL, 0.20, 'Juggernaut body')),
            'juggernaut_unhealable': act('modify_healing', modifier=mod(-1.0, name='Juggernaut'))},
           {'juggernaut_body': ("Juggernaut's Body", '+30 % к максимуму здоровья и +20 % урона.', '+30% max health and +20% attack damage.'),
            'juggernaut_unhealable': ("Juggernaut's Curse", 'Лечение на вас не действует: ни зелья, ни ауры, ни регенерация.',
                                      'Healing does not work on you: not potions, auras or regeneration.')},
           ('health_low', 'melee_damage', 'melee_resistance'), D)

# 5.3 Duelist — усиление только в ближнем бою: получив удар врукопашную, получает бафф на 10 с;
# цена −10 % к максимуму здоровья — решение владельца 31.12 (до этого сила была без цены)
oid = 'defender_duelist'
put_branch(oid, 'minecraft:diamond_sword', 32, 'Duelist',
           'Дуэлист: получив удар в ближнем бою, вы отвечаете — Сила I и Сопротивление I на 10 секунд (не чаще чем раз в 10 с). '
           '+10 % скорости атаки. Цена: −10 % к максимуму здоровья.',
           'Defender Duelist: taking a melee hit triggers a riposte — Strength I and Resistance I for 10 seconds (at most every 10 s). '
           '+10% attack speed. Cost: −10% max health.',
           {'duelist_riposte': act('self_action_when_hit', cooldown=200,
                                  damage_condition={"type": A + "projectile", "inverted": True},
                                  entity_action=act('and', actions=[act('apply_effect', effect=effect('minecraft:strength', 200)),
                                                                    act('apply_effect', effect=effect('minecraft:resistance', 200))])),
            'duelist_finesse': attrs(('generic.attack_speed', MUL, 0.10, 'Duelist finesse')),
            'duelist_build': attrs(('generic.max_health', MUL, -0.10, 'Duelist build'))},
           {'duelist_riposte': ('Riposte', 'Удар в ближнем бою по вам даёт Силу I и Сопротивление I на 10 секунд — не чаще чем раз в 10 секунд.',
                                'A melee hit on you grants Strength I and Resistance I for 10 seconds, at most every 10 seconds.'),
            'duelist_finesse': ("Duelist's Finesse", '+10 % скорости атаки.', '+10% attack speed.'),
            'duelist_build': ("Duelist's Frame", 'Лёгкое сложение: −10 % к максимуму здоровья.', 'A lighter frame: −10% max health.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), D)

# 5.4 Primal Protector — стихии на ударе (как Primal Guard) + уклон в защиту: −10 % получаемого урона
oid = 'defender_primal_protector'
put_branch(oid, 'minecraft:magma_cream', 33, 'Primal Protector',
           'Первозданный защитник: каждый удар с шансом 10 % поджигает цель (4 с) и с шансом 10 % замораживает (Замедление II на 5 с). Вы получаете на 10 % меньше урона.',
           'Primal Protector: each hit has a 10% chance to ignite the target (4 s) and a 10% chance to freeze it (Slowness II for 5 s). You take 10% less damage.',
           {'primal_protector_elements': on_hit(targeted(act('and', actions=[
               act('chance', chance=0.1, action=act('set_on_fire', duration=80)),
               act('chance', chance=0.1, action=act('apply_effect', effect=effect('minecraft:slowness', 100, 1)))]))),
            'primal_protector_hide': taken(mod(-0.10, name='Primal Protector hide'))},
           {'primal_protector_elements': ('Primal Elements', 'Удар: 10 % шанс поджечь цель на 4 с, 10 % шанс заморозить (Замедление II на 5 с).',
                                          'Hit: 10% chance to ignite the target for 4 s, 10% chance to freeze (Slowness II for 5 s).'),
            'primal_protector_hide': ("Primal Protector's Hide", 'Вы получаете на 10 % меньше урона.', 'You take 10% less damage.')},
           ('melee_resistance', 'resistance', 'health_low'), D)

# ================= 6. SNIPER (6) — klass arkskills:sniper; все силы завязаны на попадание снарядом =================
S = 'arkskills:sniper'
# 6.1 Heavyshooter — бонус урона вплотную, штраф издалека
oid = 'sniper_heavyshooter'
put_branch(oid, 'minecraft:crossbow', 34, 'Heavyshooter',
           'Тяжёлый стрелок: снаряды наносят +40 % урона целям ближе 6 блоков и −20 % целям дальше 16 блоков.',
           'Sniper Heavyshooter: projectiles deal +40% damage to targets within 6 blocks and −20% to targets beyond 16 blocks.',
           {'heavyshooter_pointblank': dealt(mod(0.40, name='Heavyshooter'), damage_condition=PROJ, bientity_condition=dist('<=', 6)),
            'heavyshooter_penalty': dealt(mod(-0.20, name='Heavyshooter'), damage_condition=PROJ, bientity_condition=dist('>', 16))},
           {'heavyshooter_pointblank': ('Point Blank', 'Снаряды наносят +40 % урона целям ближе 6 блоков.', 'Projectiles deal +40% damage to targets within 6 blocks.'),
            'heavyshooter_penalty': ("Heavyshooter's Penalty", 'Снаряды наносят −20 % урона целям дальше 16 блоков.', 'Projectiles deal −20% damage to targets beyond 16 blocks.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), S)

# 6.2 Spreadshooter — урон по площади вокруг цели при попадании
oid = 'sniper_spreadshooter'
put_branch(oid, 'minecraft:gunpowder', 35, 'Spreadshooter',
           'Дробовик: каждое попадание снарядом ранит всех врагов в 3 блоках вокруг цели на 2 урона.',
           'Sniper Spreadshooter: every projectile hit wounds all enemies within 3 blocks of the target for 2 damage.',
           {'spreadshooter_burst': proj_hit(targeted(aoe(3.0, damage(2))))},
           {'spreadshooter_burst': ('Spread Burst', 'Попадание снарядом ранит всех врагов в 3 блоках вокруг цели на 2 урона.',
                                    'A projectile hit wounds every enemy within 3 blocks of the target for 2 damage.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), S)

# 6.3 Flinger — второй экземпляр урона при попадании
oid = 'sniper_flinger'
put_branch(oid, 'minecraft:snowball', 36, 'Flinger',
           'Метатель: каждый снаряд бьёт дважды — при попадании наносит ещё 3 урона.',
           'Sniper Flinger: every projectile strikes twice — a hit deals 3 extra damage.',
           {'flinger_double': proj_hit(targeted(damage(3)))},
           {'flinger_double': ('Double Hit', 'При попадании снаряд наносит ещё 3 урона.', 'A projectile hit deals 3 extra damage.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), S)

# 6.4 Hunter — ресурс-патроны: +15 % урона за патрон, попадание тратит патрон, медленная перезарядка
oid = 'sniper_hunter'
AMMO = f'{NS}:{oid}/hunter_ammo'
put_branch(oid, 'minecraft:arrow', 37, 'Hunter',
           'Охотник: магазин на 8 патронов, каждый даёт +15 % урона снарядов (до +120 %). Попадание тратит патрон, перезарядка — 1 патрон в 6 секунд.',
           'Sniper Hunter: a magazine of 8 rounds, each giving +15% projectile damage (up to +120%). A hit spends a round; reload is 1 round per 6 seconds.',
           {'hunter_ammo': resource(oid, 'hunter_ammo', 8, 8, bar=5),
            'hunter_trickle': act('action_over_time', interval=120, entity_action=resource_change(oid, 'hunter_ammo', 1)),
            'hunter_spend': proj_hit(act('actor_action', action=resource_change(oid, 'hunter_ammo', -1))),
            'hunter_power': dealt(mod(0.15, resource=AMMO, name='Hunter'), damage_condition=PROJ)},
           {'hunter_ammo': ('Hunter Rounds', 'Магазин: 0–8 патронов. Показан полоской на экране.', 'Magazine: 0–8 rounds. Shown as a bar on screen.'),
            'hunter_trickle': ('Reload', 'Перезарядка: +1 патрон каждые 6 секунд.', 'Reload: +1 round every 6 seconds.'),
            'hunter_spend': ('Round Spent', 'Попадание снарядом тратит 1 патрон.', 'A projectile hit spends 1 round.'),
            'hunter_power': ("Hunter's Aim", 'Каждый патрон в магазине даёт +15 % урона снарядов.', 'Each round in the magazine gives +15% projectile damage.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), S)

# 6.5 Loopshooter — чем ближе цель, тем сильнее весь дальний урон (ответ владельца от 23.12)
oid = 'sniper_loopshooter'
put_branch(oid, 'minecraft:echo_shard', 38, 'Loopshooter',
           'Бумеранг: чем ближе цель, тем сильнее ваш дальний урон — +50 % ближе 8 блоков, +20 % до 16 блоков, −20 % дальше.',
           'Sniper Loopshooter: the closer the target, the harder your ranged hits — +50% within 8 blocks, +20% up to 16 blocks, −20% beyond.',
           {'loopshooter_near': dealt(mod(0.50, name='Loopshooter'), damage_condition=PROJ, bientity_condition=dist('<=', 8)),
            'loopshooter_mid': dealt(mod(0.20, name='Loopshooter'), damage_condition=PROJ,
                                     bientity_condition={"type": A + "and", "conditions": [dist('>', 8), dist('<=', 16)]}),
            'loopshooter_far': dealt(mod(-0.20, name='Loopshooter'), damage_condition=PROJ, bientity_condition=dist('>', 16))},
           {'loopshooter_near': ('Close Return', 'Снаряды наносят +50 % урона целям ближе 8 блоков.', 'Projectiles deal +50% damage to targets within 8 blocks.'),
            'loopshooter_mid': ('Mid Return', 'Снаряды наносят +20 % урона целям от 8 до 16 блоков.', 'Projectiles deal +20% damage to targets 8–16 blocks away.'),
            'loopshooter_far': ("Loopshooter's Drop", 'Снаряды наносят −20 % урона целям дальше 16 блоков.', 'Projectiles deal −20% damage to targets beyond 16 blocks.')},
           ('sprinting_speed_low', 'ranged_resistance', 'health_low'), S)

# 6.6 Skybreaker — бонус по летающим, штраф по наземным; «пикирование» (клавиша): медленное падение и ударная волна на посадке
oid = 'sniper_skybreaker'
put_branch(oid, 'minecraft:elytra', 39, 'Skybreaker',
           'Неборез: снаряды наносят +60 % урона летающим и −40 % наземным целям. Клавиша — «пикирование» (перезарядка 10 с): медленное падение на 5 с, '
           'при посадке — волна: 6 урона в 4 блоках.',
           'Sniper Skybreaker: projectiles deal +60% damage to flying targets and −40% to grounded ones. The key starts a dive (10 s cooldown): slow falling for 5 s, '
           'and landing sends a shockwave — 6 damage in 4 blocks.',
           {'skybreaker_vs_air': dealt(mod(0.60, name='Skybreaker'), damage_condition=PROJ, target_condition=FLYING),
            'skybreaker_vs_ground': dealt(mod(-0.40, name='Skybreaker'), damage_condition=PROJ, target_condition=dict(FLYING, inverted=True)),
            'skybreaker_dive': act('active_self', cooldown=200, hud_render={"should_render": False}, key=KEY,
                                   entity_action=act('apply_effect', effect=effect('minecraft:slow_falling', 100))),
            'skybreaker_impact': act('action_on_land', entity_action=aoe(4.0, act('and', actions=[
                damage(6), act('add_velocity', x=0.0, y=0.4, z=0.0)])),
                                     **{"condition": {"type": A + "status_effect", "effect": "minecraft:slow_falling"}})},
           {'skybreaker_vs_air': ('Skyhunter', 'Снаряды наносят +60 % урона летающим целям.', 'Projectiles deal +60% damage to flying targets.'),
            'skybreaker_vs_ground': ("Skybreaker's Limit", 'Снаряды наносят −40 % урона наземным целям.', 'Projectiles deal −40% damage to grounded targets.'),
            'skybreaker_dive': ('Dive', 'Клавиша: медленное падение на 5 секунд. Перезарядка 10 секунд.', 'Key: slow falling for 5 seconds. Cooldown 10 seconds.'),
            'skybreaker_impact': ('Impact', 'Посадка во время пикирования: волна — 6 урона в 4 блоках и подброс врагов.',
                                  'Landing during a dive: a shockwave — 6 damage in 4 blocks and enemies tossed up.')},
           ('ranged_resistance', 'resistance', 'health_low'), S)

# ================= 7. CASTER (7) — klass arkskills:caster; «магический» урон — minecraft:magic =================
C = 'arkskills:caster'
MAGIC = 'minecraft:magic'
# 7.1 Splash Caster — урон по площади вокруг цели
oid = 'caster_splash'
put_branch(oid, 'minecraft:splash_potion', 40, 'Splash Caster',
           'Маг всплеска: попадание снарядом наносит 3 магического урона всем врагам в 3 блоках вокруг цели.',
           'Caster Splash: a projectile hit deals 3 magic damage to all enemies within 3 blocks of the target.',
           {'splash_burst': proj_hit(targeted(aoe(3.0, damage(3, MAGIC))))},
           {'splash_burst': ('Splash Burst', 'Попадание снарядом: 3 магического урона всем врагам в 3 блоках вокруг цели.',
                             'A projectile hit: 3 magic damage to all enemies within 3 blocks of the target.')},
           ('melee_damage', 'ranged_resistance', 'health_low'), C)

# 7.2 Blast Caster — широкая волна с отбросом
oid = 'caster_blast'
put_branch(oid, 'minecraft:tnt', 41, 'Blast Caster',
           'Взрывной маг: попадание снарядом посылает волну — 2 магического урона и отброс всем врагам в 4,5 блоках вокруг цели.',
           'Caster Blast: a projectile hit sends a blast wave — 2 magic damage and knockback to all enemies within 4.5 blocks of the target.',
           {'blast_wave': proj_hit(targeted(aoe(4.5, act('and', actions=[damage(2, MAGIC), act('add_velocity', x=0.3, y=0.3, z=0.3)]))))},
           {'blast_wave': ('Blast Wave', 'Попадание снарядом: волна — 2 магического урона и отброс врагам в 4,5 блоках вокруг цели.',
                           'A projectile hit: a wave — 2 magic damage and knockback to enemies within 4.5 blocks of the target.')},
           ('melee_damage', 'ranged_resistance', 'health_low'), C)

# 7.3 Chain Caster — «цепь»: вокруг цели враги получают урон и замедление
oid = 'caster_chain'
put_branch(oid, 'minecraft:lightning_rod', 42, 'Chain Caster',
           'Цепной маг: попадание перепрыгивает дальше — враги в 4 блоках вокруг цели получают 1 магический урон и Замедление I на 3 с.',
           'Caster Chain: the hit jumps on — enemies within 4 blocks of the target take 1 magic damage and Slowness I for 3 s.',
           {'chain_jump': proj_hit(targeted(aoe(4.0, act('and', actions=[
               act('apply_effect', effect=effect('minecraft:slowness', 60)), damage(1, MAGIC)]))))},
           {'chain_jump': ('Chain Jump', 'Попадание снарядом: враги в 4 блоках вокруг цели получают 1 магический урон и Замедление I на 3 с.',
                           'A projectile hit: enemies within 4 blocks of the target take 1 magic damage and Slowness I for 3 s.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), C)

# 7.4 Mech-Accord Caster — ресурс «серия»: каждый удар по цели +1 (до 5), урон растёт по серии, распад без попаданий
oid = 'caster_mech_accord'
STREAK = f'{NS}:{oid}/accord_streak'
put_branch(oid, 'minecraft:spyglass', 43, 'Mech-Accord Caster',
           'Маг мех-аккорда: дрон копит серию — каждое попадание +1 (до 5), серия даёт +8 % урона за единицу (до +40 %) и распадается по 1 раз в 3 с без попаданий.',
           'Caster Mech-Accord: the drone builds a streak — each hit +1 (up to 5); the streak gives +8% damage per point (up to +40%) and decays by 1 every 3 s without hits.',
           {'accord_streak': resource(oid, 'accord_streak', 5, 0, bar=5),
            'accord_build': proj_hit(act('actor_action', action=resource_change(oid, 'accord_streak', 1))),
            'accord_decay': act('action_over_time', interval=60, entity_action=resource_change(oid, 'accord_streak', -1)),
            'accord_power': dealt(mod(0.08, resource=STREAK, name='Mech-Accord'), damage_condition=PROJ)},
           {'accord_streak': ('Accord Streak', 'Серия: 0–5. Показана полоской на экране.', 'Streak: 0–5. Shown as a bar on screen.'),
            'accord_build': ('Drone Focus', 'Каждое попадание снарядом: +1 к серии.', 'Each projectile hit: +1 to the streak.'),
            'accord_decay': ('Streak Decay', 'Без попаданий серия теряет 1 раз в 3 секунды.', 'Without hits the streak loses 1 every 3 seconds.'),
            'accord_power': ("Drone's Cadence", 'Каждая единица серии даёт +8 % урона снарядов (до +40 %).',
                             'Each point of the streak gives +8% projectile damage (up to +40%).')},
           ('melee_damage', 'ranged_resistance', 'health_low'), C)

# 7.5 Phalanx Caster — режим щита (клавиша): высокий резерв урона, свой урон выключен
oid = 'caster_phalanx'
MODE = f'{NS}:{oid}/phalanx_mode'
put_branch(oid, 'minecraft:shield', 44, 'Phalanx Caster',
           'Маг фаланги: клавиша включает режим щита — вы получаете на 30 % меньше урона, но не наносите урона. Повторное нажатие выключает режим.',
           'Caster Phalanx: the key toggles shield mode — you take 30% less damage but deal none. Press again to switch it off.',
           {'phalanx_mode': toggle(oid, 'phalanx_mode', key=KEY["key"]),
            'phalanx_guard': taken(mod(-0.30, name='Phalanx'), **{"condition": active(MODE)}),
            'phalanx_peace': dealt(mod(-1.0, name='Phalanx'), **{"condition": active(MODE)})},
           {'phalanx_mode': ('Phalanx Mode', 'Клавиша: режим щита включён или выключен.', 'Key: shield mode on or off.'),
            'phalanx_guard': ('Phalanx Guard', 'В режиме щита вы получаете на 30 % меньше урона.', 'In shield mode you take 30% less damage.'),
            'phalanx_peace': ('Phalanx Peace', 'В режиме щита вы не наносите урона.', 'In shield mode you deal no damage.')},
           ('ranged_resistance', 'resistance', 'health_low'), C)

# 7.6 Mystic Caster — копит до 3 зарядов, атака тратит все: урон × заряды
oid = 'caster_mystic'
CHARGES = f'{NS}:{oid}/mystic_charges'
put_branch(oid, 'minecraft:amethyst_shard', 45, 'Mystic Caster',
           'Мистик: копится до 3 зарядов (1 раз в 5 с); каждый заряд даёт +50 % урона снарядов (до +150 %). Попадание тратит все заряды разом.',
           'Caster Mystic: builds up to 3 charges (1 every 5 s); each gives +50% projectile damage (up to +150%). A hit spends all charges at once.',
           {'mystic_charges': resource(oid, 'mystic_charges', 3, 3, bar=6),
            'mystic_build': act('action_over_time', interval=100, entity_action=resource_change(oid, 'mystic_charges', 1)),
            'mystic_release': proj_hit(act('actor_action', action=resource_change(oid, 'mystic_charges', 0, 'set'))),
            'mystic_power': dealt(mod(0.5, resource=CHARGES, name='Mystic'), damage_condition=PROJ)},
           {'mystic_charges': ('Mystic Charges', 'Заряды: 0–3. Показаны полоской на экране.', 'Charges: 0–3. Shown as a bar on screen.'),
            'mystic_build': ('Charge Build-up', '+1 заряд каждые 5 секунд.', '+1 charge every 5 seconds.'),
            'mystic_release': ('Volley', 'Попадание снарядом тратит все заряды разом (сам выстрел уже с бонусом).',
                               'A projectile hit spends all charges at once (the shot itself already has the bonus).'),
            'mystic_power': ("Mystic's Volley", 'Каждый заряд даёт +50 % урона снарядов (до +150 %).', 'Each charge gives +50% projectile damage (up to +150%).')},
           ('melee_damage', 'healing', 'health_low'), C)

# 7.7 Shaper Caster — «призыв на месте гибели врага» (ответ владельца 23.12): союзный волк «Summon»,
# живёт 30 с / пока не убьют, логика собаки; вызывается функцией датапака (см. ниже). Одновременно — не больше
# SHAPER_MAX волков (31.12: без предела в ферме мобов их десятки)
oid = 'caster_shaper'
put_branch(oid, 'minecraft:zombie_head', 46, 'Shaper Caster',
           'Формовщик: враг, убитый вашим ударом или снарядом, «перерождается» союзным волком Summon (40 здоровья, урон 8), '
           f'который 30 секунд сражается на вашей стороне. Одновременно — не больше {SHAPER_MAX} волков.',
           'Caster Shaper: an enemy slain by your hit or projectile is "reshaped" into an allied wolf named Summon (40 health, 8 damage) '
           f'that fights on your side for 30 seconds. At most {SHAPER_MAX} wolves at a time.',
           {'shaper_summon': {
               "type": A + "self_action_on_kill", "target_condition": NOT_PLAYER_E,
               "entity_action": cmd('function mmcustom:shaper_summon')}},
           {'shaper_summon': ('Reshape', f'Враг, убитый вами, перерождается союзным волком Summon на 30 секунд: 40 здоровья, урон 8, ходит за вами. '
                                         f'Одновременно — не больше {SHAPER_MAX} волков.',
                              f'An enemy you slay is reshaped into an allied wolf named Summon for 30 seconds: 40 health, 8 damage, follows you. '
                              f'At most {SHAPER_MAX} wolves at a time.')},
           ('melee_damage', 'healing', 'health_low'), C)
put_text(f'data/{NS}/functions/summon_tick.mcfunction', '\n'.join([
    'scoreboard players add @s mm_sum 1',
    'execute if score @s mm_sum matches 600.. run kill @s',
]) + '\n')

# ---------- призыви-волки «Summon» (Формовщик, Призыватель) ----------
# Ванилла при назначении владельца делает волка приручённым и перечитывает его NBT: TamableAnimal.readAdditionalSaveData →
# Wolf.setTame(true) → максимум здоровья 20 (и текущее = 20), урон 4 — всё заданное в summon (Health, Attributes)
# перетирается (поймано на стенде 30.12: у призыва было 20/4 вместо 40/8). Поэтому владелец и характеристики задаёт
# отдельная функция от имени самого волка: attribute после владельца (команда не перечитывает NBT), здоровье — мгновенным
# лечением (4 << усилитель: 3 → +32, хватает для 40; 4 → +64 для 50–70). Берётся ближайший волк БЕЗ владельца — чужой призыв
# не перекладывается. Отрицательный старт счётчика mm_sum удлиняет жизнь (смерть на 600-м тике: 0 → 30 с, -600 → 60 с).
SELECT_UNOWNED_SUMMON = ('execute as @e[tag=mm_summon,distance=..3,nbt=!{{Owner:[I;0,0,0,0]}},sort=nearest,limit=1] '
                         'run function mmcustom:{fn}')
SUMMON_STATS = '\n'.join([
    '# выполняется от имени только что вызванного волка Summon (точка исполнения — его хозяин)',
    'data modify entity @s Owner set from entity @e[type=minecraft:player,distance=..3,sort=nearest,limit=1] UUID',
    'attribute @s minecraft:generic.max_health base set {maxhp}',
    'attribute @s minecraft:generic.attack_damage base set {dmg}',
    'effect give @s minecraft:instant_health 1 {amp} true',
    'scoreboard players set @s mm_sum {start_tick}',
]) + '\n'
put_text(f'data/{NS}/functions/shaper_summon.mcfunction', '\n'.join([
    '# выполняется от имени Формовщика в точке гибели врага; сначала считает своих волков Summon рядом',
    'tag @s add mm_src',
    'scoreboard players set @s mm_cnt 0',
    'execute as @e[type=minecraft:wolf,tag=mm_summon,distance=..128] run function mmcustom:wolf_count_owner',
    'tag @s remove mm_src',
    f'execute if score @s mm_cnt matches {SHAPER_MAX}.. run return 0',
    'summon minecraft:wolf ~ ~ ~ {CustomName:\'"Summon"\',CustomNameVisible:1b,Sitting:0b,PersistenceRequired:1b,Tags:["mm_summon"]}',
    SELECT_UNOWNED_SUMMON.format(fn='shaper_wolf'),
]) + '\n')
put_text(f'data/{NS}/functions/shaper_wolf.mcfunction', SUMMON_STATS.format(maxhp=40, dmg=8, amp=3, start_tick=0))
# «этот волк — того, кто держит mm_src»: Owner волка (4 числа) против UUID игрока; wolf_count_owner считает их в mm_cnt игрока
put_text(f'data/{NS}/functions/wolf_owned.mcfunction', '\n'.join(_WOLF_OWNER + [_WOLF_IS_OWN + ' run tag @s add mm_owned']) + '\n')
put_text(f'data/{NS}/functions/wolf_count_owner.mcfunction', '\n'.join(
    _WOLF_OWNER + [_WOLF_IS_OWN + ' run scoreboard players add @a[tag=mm_src,limit=1] mm_cnt 1']) + '\n')
put(f'data/{NS}/tags/entity_types/flying.json', {"replace": False, "values": [
    'minecraft:bee', 'minecraft:parrot', 'minecraft:bat', 'minecraft:blaze', 'minecraft:ghast', 'minecraft:phantom',
    'minecraft:vex', 'minecraft:allay', 'minecraft:ender_dragon', 'minecraft:wither']})

# ================= 8. MEDIC (6) — klass arkskills:medic; лечение — команды effect у союзников рядом =================
M = 'arkskills:medic'
NEGATIVE = ['poison', 'wither', 'slowness', 'weakness', 'blindness', 'nausea', 'hunger', 'darkness', 'levitation', 'bad_omen']
# 8.1 Multi-target Medic — лечит нескольких сразу в малом радиусе
oid = 'medic_multi_target'
put_branch(oid, 'minecraft:honey_bottle', 47, 'Multi-target Medic',
           'Групповой медик: все союзники в 5 блоках каждые 3 секунды получают Регенерацию I на 3 секунды. Цена: −10 % урона.',
           'Medic Multi-target: all allies within 5 blocks gain Regeneration I for 3 seconds every 3 seconds. Cost: −10% attack damage.',
           {'multi_target_aura': ally_aura('effect give @s minecraft:regeneration 6 0 true', 60, 5),
            'multi_target_mark': attrs(('generic.attack_damage', MUL, -0.10, 'Medic'))},
           {'multi_target_aura': ('Group Therapy', 'Все союзники в 5 блоках каждые 3 секунды получают Регенерацию I на 3 секунды.',
                                  'All allies within 5 blocks gain Regeneration I for 3 seconds every 3 seconds.'),
            'multi_target_mark': ("Medic's Hands", 'Вы лекарь, не боец: −10 % урона.', 'A healer, not a fighter: −10% attack damage.')},
           ('healing', 'health_low', 'resistance'), M)

# 8.2 Therapist — снимает негативные эффекты с себя и союзников рядом
oid = 'medic_therapist'
put_branch(oid, 'minecraft:milk_bucket', 48, 'Therapist',
           'Терапевт: каждые 4 секунды снимает с себя и союзников в 6 блоках негативные эффекты (яд, иссушение, замедление, слабость, слепоту, тошноту, голод, тьму, левитацию). Цена: −10 % урона.',
           'Medic Therapist: every 4 seconds removes negative effects (poison, wither, slowness, weakness, blindness, nausea, hunger, darkness, levitation) from you and allies within 6 blocks. Cost: −10% attack damage.',
           {'therapist_cleanse': ally_aura([f'effect clear @s minecraft:{e}' for e in NEGATIVE], 80, 6),
            'therapist_mark': attrs(('generic.attack_damage', MUL, -0.10, 'Medic'))},
           {'therapist_cleanse': ('Cleansing', 'Каждые 4 секунды снимает негативные эффекты с вас и союзников в 6 блоках.',
                                  'Every 4 seconds removes negative effects from you and allies within 6 blocks.'),
            'therapist_mark': ("Medic's Hands", 'Вы лекарь, не боец: −10 % урона.', 'A healer, not a fighter: −10% attack damage.')},
           ('healing', 'health_low', 'resistance'), M)

# 8.3 Wandering Medic — снимает яд и истощение, регенерация союзникам рядом
oid = 'medic_wandering'
put_branch(oid, 'minecraft:experience_bottle', 49, 'Wandering Medic',
           'Странствующий медик: каждые 4 секунды снимает яд, голод и слабость с союзников в 6 блоках, каждые 5 секунд даёт им Регенерацию I на 3 секунды. Цена: −10 % урона.',
           'Medic Wandering: every 4 seconds removes poison, hunger and weakness from allies within 6 blocks; every 5 seconds grants them Regeneration I for 3 seconds. Cost: −10% attack damage.',
           {'wandering_cleanse': ally_aura([f'effect clear @s minecraft:{e}' for e in ('poison', 'hunger', 'weakness')], 80, 6),
            'wandering_mend': ally_aura('effect give @s minecraft:regeneration 6 0 true', 100, 6),
            'wandering_mark': attrs(('generic.attack_damage', MUL, -0.10, 'Medic'))},
           {'wandering_cleanse': ('Field Dressing', 'Каждые 4 секунды снимает яд, голод и слабость с союзников в 6 блоках.',
                                  'Every 4 seconds removes poison, hunger and weakness from allies within 6 blocks.'),
            'wandering_mend': ('Wandering Mend', 'Каждые 5 секунд союзники в 6 блоках получают Регенерацию I на 3 секунды.',
                               'Every 5 seconds allies within 6 blocks gain Regeneration I for 3 seconds.'),
            'wandering_mark': ("Medic's Hands", 'Вы лекарь, не боец: −10 % урона.', 'A healer, not a fighter: −10% attack damage.')},
           ('healing', 'sprinting_speed_low', 'health_low'), M)

# 8.4 Incantation Medic — атакует и лечит ближайшего союзника на часть урона
oid = 'medic_incantation'
put_branch(oid, 'minecraft:glistering_melon_slice', 50, 'Incantation Medic',
           'Инкантационный медик: снаряд несёт 2 магического урона, а каждое попадание лечит ближайшего союзника в 8 блоках на половину сердца.',
           'Medic Incantation: projectiles carry 2 extra magic damage, and every hit heals the nearest ally within 8 blocks for half a heart.',
           {'incantation_arts': proj_hit(targeted(damage(2, MAGIC))),
            'incantation_mend': proj_hit(act('actor_action', action=mend(8, 1)))},
           {'incantation_arts': ('Incantation', 'Попадание снарядом наносит +2 магического урона.', 'A projectile hit deals 2 extra magic damage.'),
            'incantation_mend': ('Mending Word', 'Попадание лечит ближайшего союзника в 8 блоках (не вас) на половину сердца.',
                                 'A hit heals the nearest ally within 8 blocks (not you) for half a heart.')},
           ('healing', 'melee_damage', 'health_low'), M)

# 8.5 Chain Medic — лечение прыгает на трёх ближайших союзников
oid = 'medic_chain'
put_branch(oid, 'minecraft:ghast_tear', 51, 'Chain Medic',
           'Цепной медик: каждые 4 секунды лечит до трёх ближайших союзников в 8 блоках на половину сердца каждого. Цена: −10 % урона.',
           'Medic Chain: every 4 seconds heals up to the three nearest allies within 8 blocks for half a heart each. Cost: −10% attack damage.',
           {'chain_mend': ally_aura('effect give @s minecraft:instant_health 1 0 true', 80, 8, include_self=False, limit=3),
            'chain_mark': attrs(('generic.attack_damage', MUL, -0.10, 'Medic'))},
           {'chain_mend': ('Chain Mend', 'Каждые 4 секунды лечит до трёх ближайших союзников в 8 блоках на половину сердца.',
                           'Every 4 seconds heals up to the three nearest allies within 8 blocks for half a heart.'),
            'chain_mark': ("Medic's Hands", 'Вы лекарь, не боец: −10 % урона.', 'A healer, not a fighter: −10% attack damage.')},
           ('healing', 'sprinting_speed_low', 'health_low'), M)

# 8.6 Watchman — «взлёт» (ответ владельца 23.12): временная левитация/полёт + «уклонение» (Сопротивление) в это время
oid = 'medic_watchman'
put_branch(oid, 'minecraft:feather', 52, 'Watchman',
           'Часовой: клавиша — «взлёт» (перезарядка 15 с): левитация на 3 секунды, затем медленное падение и Сопротивление II на 10 секунд — '
           'в это время вас трудно задеть.',
           'Medic Watchman: the key is "take-off" (15 s cooldown): levitation for 3 seconds, then slow falling and Resistance II for 10 seconds — '
           'you are hard to hit during this time.',
           {'watchman_takeoff': act('active_self', cooldown=300, hud_render={"should_render": False}, key=KEY,
                                    entity_action=act('and', actions=[
                                        act('apply_effect', effect=effect('minecraft:levitation', 60, 1)),
                                        act('apply_effect', effect=effect('minecraft:slow_falling', 200)),
                                        act('apply_effect', effect=effect('minecraft:resistance', 200, 1))])),
            'watchman_evade': taken(mod(-0.40, name='Watchman'),
                                    **{"condition": {"type": A + "status_effect", "effect": "minecraft:slow_falling"}})},
           {'watchman_takeoff': ('Take-off', 'Клавиша: левитация на 3 секунды, затем медленное падение и Сопротивление II на 10 секунд. Перезарядка 15 секунд.',
                                 'Key: levitation for 3 seconds, then slow falling and Resistance II for 10 seconds. Cooldown 15 seconds.'),
            'watchman_evade': ("Watchman's Evasion", 'Пока идёт «взлёт», вы получаете на 40 % меньше урона.', 'While airborne you take 40% less damage.')},
           ('healing', 'resistance', 'health_low'), M)

# ================= 9. SUPPORTER (5 +_support-ranger) — klass arkskills:supporter =================
P = 'arkskills:supporter'
# 9.1 Summoner (ответ владельца 23.12) — верный призыв по клавише + аура усиления союзных призывов рядом.
# 31.12 (решение владельца) — развитие волка в дереве прокачки: верхняя линия из 9 узлов стала «дрессировкой» (SM_TRAINING):
# урон, здоровье и срок жизни волка растут в два шага (SM_BASE → SM_TIERS), ещё три узла — «связь»: собственные приручённые
# волки в 16 блоках получают Силу I, Сопротивление I, Скорость I. Узел дерева выдаёт скрытую силу Origins наградой
# puffish_skills_origins:power (PowerReward: addPower при открытии узла, removePower при закрытии)
oid = 'supporter_summoner'
SM_HP, SM_DMG, SM_SEC = SM_BASE
SM_MAX = SM_TIERS[-1]
SM_TRAINING = ('sm_dmg1', 'sm_hp1', 'sm_time1', 'sm_dmg2', 'sm_hp2', 'sm_time2', 'bond_str', 'bond_res', 'bond_spe')
put_branch(oid, 'minecraft:bone', 53, 'Summoner',
           f'Призыватель: клавиша вызывает верного волка Summon ({SM_HP} здоровья, урон {SM_DMG}, {SM_SEC} секунд; перезарядка 1 мин). '
           'Пока он рядом, он получает Силу I и Сопротивление I. В дереве прокачки — дрессировка '
           f'(до {SM_MAX[0]} здоровья, урона {SM_MAX[1]} и {SM_MAX[2]} секунд) и связь с собственными приручёнными волками.',
           f'Supporter Summoner: the key calls a loyal wolf named Summon ({SM_HP} health, {SM_DMG} damage, {SM_SEC} seconds; 1 min cooldown). '
           'While it is near, it gains Strength I and Resistance I. The skill tree trains it '
           f'(up to {SM_MAX[0]} health, {SM_MAX[1]} damage and {SM_MAX[2]} seconds) and bonds with your own tamed wolves.',
           {'summoner_call': act('active_self', cooldown=1200, hud_render={"should_render": False}, key=KEY,
                                 entity_action=act('and', actions=[
                                     cmd('function mmcustom:summoner_call'),
                                     act('play_sound', sound='minecraft:entity.wolf.howl', volume=0.8, pitch=1.2)])),  # имена звуков — через точку: entity.wolf.howl ( wolf_howl и wolf_growl сила не грузится — стенд 30.12)
            'summoner_aura': act('action_over_time', interval=80, entity_action=act('and', actions=[
                cmd('execute as @e[tag=mm_summon,distance=..10] run effect give @s minecraft:strength 8 0 true'),
                cmd('execute as @e[tag=mm_summon,distance=..10] run effect give @s minecraft:resistance 8 0 true')]))},
           {'summoner_call': ('Call Summon', f'Клавиша: верный волк Summon — {SM_HP} здоровья, урон {SM_DMG}, {SM_SEC} секунд. '
                                           'Перезарядка 1 минута. Узлы дрессировки в дереве усиливают волка.',
                              f'Key: a loyal wolf named Summon — {SM_HP} health, {SM_DMG} damage, {SM_SEC} seconds. Cooldown 1 minute. '
                              'Training nodes in the skill tree strengthen the wolf.'),
            'summoner_aura': ("Summoner's Bond", 'Ваши призывы в 10 блоках получают Силу I и Сопротивление I.', 'Your summons within 10 blocks gain Strength I and Resistance I.')},
           ('healing', SM_TRAINING, 'resistance'), P)
put_text(f'data/{NS}/functions/summoner_call.mcfunction', '\n'.join([
    '# выполняется от имени Призывателя; mm_src — чтобы summoner_wolf взял хозяином именно его',
    'tag @s add mm_src',
    'summon minecraft:wolf ^ ^ ^1 {CustomName:\'"Summon"\',CustomNameVisible:1b,Sitting:0b,PersistenceRequired:1b,Tags:["mm_summon"]}',
    SELECT_UNOWNED_SUMMON.format(fn='summoner_wolf'),
    'tag @s remove mm_src',
]) + '\n')
# волк Summon: база SM_BASE, затем дрессировка — по счётчикам хозяина mm_sd / mm_sh / mm_st (их ведут скрытые силы узлов дерева).
# Summon умирает на 600-м тике счётчика mm_sum: срок жизни = (600 − старт) / 20 секунд
put_text(f'data/{NS}/functions/summoner_wolf.mcfunction', '\n'.join([
    '# выполняется от имени только что вызванного волка Summon (точка исполнения — его хозяин, тот держит mm_src)',
    'data modify entity @s Owner set from entity @a[tag=mm_src,limit=1] UUID',
    f'attribute @s minecraft:generic.max_health base set {SM_HP}',
    f'attribute @s minecraft:generic.attack_damage base set {SM_DMG}',
    f'scoreboard players set @s mm_sum {600 - 20 * SM_SEC}',
    *[f'execute if score @a[tag=mm_src,limit=1] mm_sh matches {hp} run attribute @s minecraft:generic.max_health base set {hp}'
      for hp, _, _ in SM_TIERS],
    *[f'execute if score @a[tag=mm_src,limit=1] mm_sd matches {dm} run attribute @s minecraft:generic.attack_damage base set {dm}'
      for _, dm, _ in SM_TIERS],
    *[f'execute if score @a[tag=mm_src,limit=1] mm_st matches {sec} run scoreboard players set @s mm_sum {600 - 20 * sec}'
      for _, _, sec in SM_TIERS],
    'effect give @s minecraft:instant_health 1 4 true',
]) + '\n')
# узлы дерева: скрытые силы. Дрессировка — каждые 20 тиков поднимает счётчик игрока до константы узла (операция «<», то есть
# до максимума по взятым узлам: порядок сил в тике произвольный, поэтому не «=»); «связь» — аура по своим волкам
_TR = f'data/{NS}/powers/summoner_tr/'
for _i, (_dm, _hp, _sec) in enumerate(SM_TIERS, 1):
    for _name, _obj, _val in ((f'sm_dmg{_i}', 'mm_sd', _dm), (f'sm_hp{_i}', 'mm_sh', _hp), (f'sm_time{_i}', 'mm_st', _sec)):
        put(_TR + _name + '.json', {**act('action_over_time', interval=20, entity_action=cmd(
            f'execute if score @s {_obj} < #c{_val} {_obj} run scoreboard players operation @s {_obj} = #c{_val} {_obj}')), 'hidden': True})
SM_BOND = {'bond_str': 'strength', 'bond_res': 'resistance', 'bond_spe': 'speed'}
for _name, _eff in SM_BOND.items():
    put(_TR + _name + '.json', {**act('action_over_time', interval=80, entity_action=cmd(f'function mmcustom:{_name}')), 'hidden': True})
put_text(f'data/{NS}/functions/summoner_bond.mcfunction', '\n'.join([
    '# помечает mm_owned волков, приручённых исполнителем (он держит mm_src), в 16 блоках; призывы Summon не в счёт — их усиливает своя аура',
    'tag @s add mm_src',
    'execute as @e[type=minecraft:wolf,tag=!mm_summon,distance=..16] run function mmcustom:wolf_owned',
    'tag @s remove mm_src',
]) + '\n')
for _name, _eff in SM_BOND.items():
    put_text(f'data/{NS}/functions/{_name}.mcfunction', '\n'.join([
        f'# узел «связь»: {_eff} своим волкам рядом (7 с — с запасом на интервал ауры 4 с; эффект уходит вскоре после того, как волк отошёл)',
        'function mmcustom:summoner_bond',
        f'execute as @e[type=minecraft:wolf,tag=mm_owned,distance=..16] run effect give @s minecraft:{_eff} 7 0 true',
        'execute as @e[tag=mm_owned] run tag @s remove mm_owned',
    ]) + '\n')
# узлы дерева: награда — скрытая сила; названия английские, пояснения русские (переводы — в общем блоке ниже)
SM_NODES = {k: {"title": {"translate": f'skill.{NS}.{k}'}, "icon": {"type": "effect", "data": {"effect": eff}},
                "rewards": [{"type": "puffish_skills_origins:power", "data": {"power": f'{NS}:summoner_tr/{k}'}}]}
            for k, eff in (('sm_dmg1', 'strength'), ('sm_hp1', 'health_boost'), ('sm_time1', 'regeneration'),
                           ('sm_dmg2', 'strength'), ('sm_hp2', 'health_boost'), ('sm_time2', 'regeneration'),
                           ('bond_str', 'strength'), ('bond_res', 'resistance'), ('bond_spe', 'speed'))}
SM_NODE_LANG = {
    'sm_dmg1': ("Fang Training I", f"Волк Summon: урон {SM_DMG} → {SM_TIERS[0][1]}", f"Summon wolf: damage {SM_DMG} → {SM_TIERS[0][1]}"),
    'sm_hp1': ("Guard Training I", f"Волк Summon: здоровье {SM_HP} → {SM_TIERS[0][0]}", f"Summon wolf: health {SM_HP} → {SM_TIERS[0][0]}"),
    'sm_time1': ("Staying Power I", f"Волк Summon: срок жизни {SM_SEC} → {SM_TIERS[0][2]} с", f"Summon wolf: lifetime {SM_SEC} → {SM_TIERS[0][2]} s"),
    'sm_dmg2': ("Fang Training II", f"Волк Summon: урон {SM_TIERS[0][1]} → {SM_TIERS[1][1]}", f"Summon wolf: damage {SM_TIERS[0][1]} → {SM_TIERS[1][1]}"),
    'sm_hp2': ("Guard Training II", f"Волк Summon: здоровье {SM_TIERS[0][0]} → {SM_TIERS[1][0]}", f"Summon wolf: health {SM_TIERS[0][0]} → {SM_TIERS[1][0]}"),
    'sm_time2': ("Staying Power II", f"Волк Summon: срок жизни {SM_TIERS[0][2]} → {SM_TIERS[1][2]} с", f"Summon wolf: lifetime {SM_TIERS[0][2]} → {SM_TIERS[1][2]} s"),
    'bond_str': ("Wolf Bond: Strength", "Ваши приручённые волки в 16 блоках получают Силу I", "Your tamed wolves within 16 blocks gain Strength I"),
    'bond_res': ("Wolf Bond: Resistance", "Ваши приручённые волки в 16 блоках получают Сопротивление I", "Your tamed wolves within 16 blocks gain Resistance I"),
    'bond_spe': ("Wolf Bond: Speed", "Ваши приручённые волки в 16 блоках получают Скорость I", "Your tamed wolves within 16 blocks gain Speed I"),
}

# 9.2 Hexer — ослабление врагов вокруг цели
oid = 'supporter_hexer'
put_branch(oid, 'minecraft:fermented_spider_eye', 54, 'Hexer',
           'Проклинатель: попадание снарядом ослабляет всех врагов в 3 блоках вокруг цели — Слабость I и Замедление I на 4 секунды.',
           'Supporter Hexer: a projectile hit hexes all enemies within 3 blocks of the target — Weakness I and Slowness I for 4 seconds.',
           {'hexer_curse': proj_hit(targeted(aoe(3.0, act('and', actions=[
               act('apply_effect', effect=effect('minecraft:weakness', 80)),
               act('apply_effect', effect=effect('minecraft:slowness', 80))]))))},
           {'hexer_curse': ('Hex', 'Попадание снарядом: все враги в 3 блоках вокруг цели получают Слабость I и Замедление I на 4 секунды.',
                            'A projectile hit: all enemies within 3 blocks of the target get Weakness I and Slowness I for 4 seconds.')},
           ('resistance', 'healing', 'health_low'), P)

# 9.3 Abjurer — режим «лечебный» (клавиша): аура лечения, свой урон выключен
oid = 'supporter_abjurer'
MODE = f'{NS}:{oid}/abjurer_mode'
put_branch(oid, 'minecraft:golden_apple', 55, 'Abjurer',
           'Абджурер: клавиша включает лечебный режим — союзники в 6 блоках каждые 3 секунды получают Регенерацию I на 3 секунды, но вы не наносите урона. Повторное нажатие выключает режим.',
           'Supporter Abjurer: the key toggles healing mode — allies within 6 blocks gain Regeneration I for 3 seconds every 3 seconds, but you deal no damage. Press again to switch it off.',
           {'abjurer_mode': toggle(oid, 'abjurer_mode', key=KEY["key"]),
            'abjurer_mend': ally_aura('effect give @s minecraft:regeneration 6 0 true', 60, 6, **{"condition": active(MODE)}),
            'abjurer_peace': dealt(mod(-1.0, name='Abjurer'), **{"condition": active(MODE)})},
           {'abjurer_mode': ('Healing Mode', 'Клавиша: лечебный режим включён или выключен.', 'Key: healing mode on or off.'),
            'abjurer_mend': ("Abjurer's Ward", 'В лечебном режиме союзники в 6 блоках получают Регенерацию I на 3 секунды каждые 3 секунды.',
                             'In healing mode allies within 6 blocks gain Regeneration I for 3 seconds every 3 seconds.'),
            'abjurer_peace': ('Abjurer\'s Peace', 'В лечебном режиме вы не наносите урона.', 'In healing mode you deal no damage.')},
           ('healing', 'health_low', 'resistance'), P)

# 9.4 Artificer (ответ владельца 23.12) — метка на ближайшего союзника: запас золотых сердец
oid = 'supporter_artificer'
put_branch(oid, 'minecraft:gold_ingot', 56, 'Artificer',
           'Артифер: клавиша помечает ближайшего союзника в 8 блоках — 15 секунд у него запас золотых сердец (поглощение урона). Перезарядка 20 с.',
           'Supporter Artificer: the key marks the nearest ally within 8 blocks — for 15 seconds they carry a reserve of golden hearts (absorption). Cooldown 20 s.',
           {'artificer_mark': act('active_self', cooldown=400, hud_render={"should_render": False}, key=KEY,
                                  entity_action=act('and', actions=[
                                      ally_action('effect give @s minecraft:absorption 300 2 true', 8, include_self=False, limit=1),
                                      act('play_sound', sound='minecraft:block.amethyst_block.chime', volume=0.8, pitch=1.6)]))},
           {'artificer_mark': ("Artificer's Mark", 'Клавиша: ближайший союзник в 8 блоках 15 секунд имеет запас золотых сердец. Перезарядка 20 секунд.',
                               'Key: the nearest ally within 8 blocks carries golden hearts for 15 seconds. Cooldown 20 seconds.')},
           ('healing', 'ranged_resistance', 'health_low'), P)

# 9.5 Ritualist — удары накладывают стихийный периодический урон
oid = 'supporter_ritualist'
put_branch(oid, 'minecraft:blaze_rod', 57, 'Ritualist',
           'Ритуалист: попадание снарядом накладывает на цель яд на 5 секунд и иссушение на 3 секунды.',
           'Supporter Ritualist: a projectile hit afflicts the target with poison for 5 seconds and wither for 3 seconds.',
           {'ritualist_hex': proj_hit(targeted(act('and', actions=[
               act('apply_effect', effect=effect('minecraft:poison', 100)),
               act('apply_effect', effect=effect('minecraft:wither', 60))])))},
           {'ritualist_hex': ('Elemental Rite', 'Попадание снарядом: яд на 5 секунд и иссушение на 3 секунды.', 'A projectile hit: poison for 5 seconds and wither for 3 seconds.')},
           ('melee_damage', 'healing', 'health_low'), P)

# 9.6 «Поддерж. рейнджер» — не ветка вики; вариант владельца (23.12): бонус лука/арбалета + аура лёгкого лечения
oid = 'supporter_ranger'
put_branch(oid, 'minecraft:bow', 58, 'Support Ranger',
           'Поддерживающий рейнджер: снаряды наносят +20 % урона; союзники в 6 блоках каждые 5 секунд получают Регенерацию I на 3 секунды.',
           'Support Ranger: projectiles deal +20% damage; allies within 6 blocks gain Regeneration I for 3 seconds every 5 seconds.',
           {'ranger_shot': dealt(mod(0.20, name='Support Ranger'), damage_condition=PROJ),
            'ranger_aura': ally_aura('effect give @s minecraft:regeneration 6 0 true', 100, 6)},
           {'ranger_shot': ("Ranger's Shot", 'Снаряды наносят +20 % урона.', 'Projectiles deal +20% damage.'),
            'ranger_aura': ("Ranger's Comfort", 'Союзники в 6 блоках каждые 5 секунд получают Регенерацию I на 3 секунды.',
                            'Allies within 6 blocks gain Regeneration I for 3 seconds every 5 seconds.')},
           ('healing', 'sprinting_speed_low', 'health_low'), P)

# ================= 10. SPECIALIST (6) — klass arkskills:specialist =================
X = 'arkskills:specialist'
# 10.1 Ambusher — невидимость при неподвижности + «теневой шаг» при получении урона + удар по площади
oid = 'specialist_ambusher'
put_branch(oid, 'minecraft:gray_dye', 59, 'Ambusher',
           'Засадник: пока вы не двигаетесь — вы невидимы. Получив удар, вы делаете шаг назад (не чаще чем раз в 5 с), а ваши удары ранят врагов вокруг вас.',
           'Specialist Ambusher: while you stand still you are invisible. Taking a hit makes you shadow-step backwards (at most every 5 s), and your hits wound enemies around you.',
           {'ambusher_veil': act('invisibility', render_armor=False, **{"condition": {"type": A + "moving", "inverted": True}}),
            'ambusher_step': act('self_action_when_hit', cooldown=100,
                                 entity_action=act('and', actions=[
                                     cmd('tp @s ^ ^ ^-3'),
                                     cmd('particle minecraft:smoke ~ ~1 ~ 0.3 0.5 0.3 0.02 30')])),
            'ambusher_sweep': on_hit(act('actor_action', action=aoe(3.0, damage(3))))},
           {'ambusher_veil': ("Ambusher's Veil", 'Пока вы не двигаетесь, вы невидимы.', 'While you stand still you are invisible.'),
            'ambusher_step': ('Shadow Step', 'Получив удар, вы отпрыгиваете назад на 3 блока — не чаще чем раз в 5 секунд.',
                              'Taking a hit makes you leap 3 blocks backwards, at most every 5 seconds.'),
            'ambusher_sweep': ("Ambusher's Sweep", 'Каждый ваш удар ранит врагов в 3 блоках вокруг вас на 3 урона.',
                               'Each of your hits wounds enemies within 3 blocks of you for 3 damage.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), X)

# 10.2 Geek — малый запас здоровья, атаки усиливают союзников
oid = 'specialist_geek'
put_branch(oid, 'minecraft:book', 60, 'Geek',
           'Ботаник: −15 % к максимуму здоровья, но каждый ваш удар даёт союзникам в 6 блоках Силу I на 3 секунды.',
           'Specialist Geek: −15% max health, but each of your hits grants allies within 6 blocks Strength I for 3 seconds.',
           {'geek_frail': attrs(('generic.max_health', MUL, -0.15, 'Geek')),
            'geek_inspire': on_hit(act('actor_action', action=ally_action(
                'effect give @s minecraft:strength 6 0 true', 6, include_self=False)))},
           {'geek_frail': ("Geek's Frame", 'Сидячая учёба: −15 % к максимуму здоровья.', 'All that studying: −15% max health.'),
            'geek_inspire': ("Geek's Insight", 'Каждый ваш удар даёт союзникам в 6 блоках Силу I на 3 секунды.',
                             'Each of your hits grants allies within 6 blocks Strength I for 3 seconds.')},
           ('healing', 'melee_damage', 'health_low'), X)

# 10.3 Merchant (ответ владельца 23.12) — «налог» ресурсом, силён, пока платит
oid = 'specialist_merchant'
COIN = f'{NS}:{oid}/merchant_coin'
put_branch(oid, 'minecraft:gold_nugget', 61, 'Merchant',
           'Купец: кошелёк на 30 монет (в начале 10). Пока в нём есть хоть одна монета — +30 % урона; монеты тратятся по 1 раз в 4 секунды, '
           'а каждый удар приносит 2.',
           'Specialist Merchant: a purse of up to 30 coins (10 to start). While it holds at least one coin you get +30% attack damage; coins drain at 1 per 4 seconds, '
           'and each hit earns 2.',
           {'merchant_coin': resource(oid, 'merchant_coin', 30, 10, bar=7),
            'merchant_tax': act('action_over_time', interval=80, entity_action=resource_change(oid, 'merchant_coin', -1)),
            'merchant_earn': on_hit(act('actor_action', action=resource_change(oid, 'merchant_coin', 2))),
            'merchant_greed': act('conditioned_attribute',
                                  # conditioned_attribute ждёт модификатор АТРИБУТА (с полем attribute и ванильной операцией)
                                  modifier={"attribute": "generic.attack_damage", "operation": "multiply_total", "value": 0.30, "name": "Merchant"},
                                  **{"condition": {"type": A + "resource", "resource": COIN, "comparison": ">=", "compare_to": 1}})},
           {'merchant_coin': ('Merchant Purse', 'Кошелёк: 0–30 монет. Показан полоской на экране.', 'Purse: 0–30 coins. Shown as a bar on screen.'),
            'merchant_tax': ("Merchant's Tax", 'Кошелёк пустеет на 1 монету каждые 4 секунды.', 'The purse loses 1 coin every 4 seconds.'),
            'merchant_earn': ('Profit', 'Каждый удар по цели приносит 2 монеты.', 'Each hit on a target earns 2 coins.'),
            'merchant_greed': ("Merchant's Greed", 'Пока в кошельке есть монеты: +30 % урона.', 'While the purse holds a coin: +30% attack damage.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), X)

# 10.4 Trapmaster (ответ владельца 23.12) — невидимые ловушки: замедление и слабость в точке взгляда
oid = 'specialist_trapmaster'
put_branch(oid, 'minecraft:tripwire_hook', 62, 'Trapmaster',
           'Ловец: клавиша ставит в точке взгляда (до 8 блоков) едва заметную ловушку на 30 секунд — враги в 2,5 блоках от неё получают Замедление II и Слабость I. Перезарядка 5 с.',
           'Specialist Trapmaster: the key places a barely visible trap where you look (up to 8 blocks) for 30 seconds — enemies within 2.5 blocks get Slowness II and Weakness I. Cooldown 5 s.',
           {'trapmaster_trap': act('active_self', cooldown=100, hud_render={"should_render": False}, key=KEY,
                                   entity_action=act('raycast', distance=8.0, block=True, entity=False, block_action=cmd(
                                       'summon minecraft:area_effect_cloud ~ ~ ~ {Radius:2.5f,Duration:600,ReapplicationDelay:40,'
                                       'Particle:"smoke",Effects:[{id:"minecraft:slowness",amplifier:1,duration:60},'
                                       '{id:"minecraft:weakness",amplifier:0,duration:60}]}')))},
           {'trapmaster_trap': ('Trap', 'Клавиша: ловушка в точке взгляда на 30 секунд — Замедление II и Слабость I в 2,5 блоках. Перезарядка 5 секунд.',
                                'Key: a trap where you look for 30 seconds — Slowness II and Weakness I within 2.5 blocks. Cooldown 5 seconds.')},
           ('melee_damage', 'ranged_resistance', 'health_low'), X)

# 10.5 Alchemist — клавиша: эффекты по площади в точке взгляда
oid = 'specialist_alchemist'
put_branch(oid, 'minecraft:brewing_stand', 63, 'Alchemist',
           'Алхимик: клавиша бросает в точку взгляда (до 12 блоков) алхимическую смесь — 6 урона всем врагам в 4 блоках. Перезарядка 6 с.',
           'Specialist Alchemist: the key throws an alchemical mix where you look (up to 12 blocks) — 6 damage to all enemies within 4 blocks. Cooldown 6 s.',
           {'alchemist_bomb': act('active_self', cooldown=120, hud_render={"should_render": False}, key=KEY,
                                  entity_action=act('raycast', distance=12.0, block=True, entity=True, block_action=act('and', actions=[
                                      cmd('execute as @e[distance=..4,type=!minecraft:player] run damage @s 6 minecraft:indirect_magic'),
                                      cmd('particle minecraft:dragon_breath ~ ~0.5 ~ 1.5 0.5 1.5 0.05 120')])))},
           {'alchemist_bomb': ('Alchemical Bomb', 'Клавиша: смесь в точке взгляда — 6 урона врагам в 4 блоках. Перезарядка 6 секунд.',
                               'Key: a mix where you look — 6 damage to enemies within 4 blocks. Cooldown 6 seconds.')},
           ('healing', 'ranged_resistance', 'health_low'), X)

# 10.6 Skyranger — режим медленного падения (клавиша) + бонус по летающим, штраф по наземным
oid = 'specialist_skyranger'
MODE = f'{NS}:{oid}/skyranger_glide'
put_branch(oid, 'minecraft:phantom_membrane', 64, 'Skyranger',
           'Небесный рейнджер: клавиша включает планирование — медленное падение без урона от падения. Снаряды наносят +40 % урона летающим и −20 % наземным целям.',
           'Specialist Skyranger: the key toggles gliding — slow falling with no fall damage. Projectiles deal +40% damage to flying targets and −20% to grounded ones.',
           {'skyranger_glide': toggle(oid, 'skyranger_glide', key=KEY["key"]),
            'skyranger_fall': act('modify_falling', velocity=0.3, take_fall_damage=False, **{"condition": active(MODE)}),
            'skyranger_vs_air': dealt(mod(0.40, name='Skyranger'), damage_condition=PROJ, target_condition=FLYING),
            'skyranger_vs_ground': dealt(mod(-0.20, name='Skyranger'), damage_condition=PROJ, target_condition=dict(FLYING, inverted=True))},
           {'skyranger_glide': ('Sky Glide', 'Клавиша: планирование включено или выключено.', 'Key: gliding on or off.'),
            'skyranger_fall': ('Sky Glide', 'В режиме планирования вы медленно падаете и не получаете урона от падения.',
                               'While gliding you fall slowly and take no fall damage.'),
            'skyranger_vs_air': ('Skyhunter', 'Снаряды наносят +40 % урона летающим целям.', 'Projectiles deal +40% damage to flying targets.'),
            'skyranger_vs_ground': ("Skyranger's Limit", 'Снаряды наносят −20 % урона наземным целям.', 'Projectiles deal −20% damage to grounded targets.')},
           ('ranged_resistance', 'resistance', 'health_low'), X)

# ================= 11. РАСЫ: 7 недостающих по вики (решение владельца 30.12: «расы, которых нет, желательно добавить») =================
# В arknights_races 51 раса (arks:<раса>) в слое origins:origin. Origins сливает файлы одного слоя (replace: false — списки
# объединяются, сверено по PartialLayer.merge), поэтому наши расы идут в тот же выбор расы из этого мода — с идентификаторами mmcustom:<раса>.
# Приёмы — как у остальных рас: сила status (атрибуты) + одна особая сила. Лор — arknights.wiki.gg «Races».
RACE_LANGS = {}


def put_race(rid, icon, order, impact, title, ru, en, powers, langs):
    """Раса для слоя origins:origin (без дерева умений и слоя веток)."""
    put(f'data/{NS}/origins/{rid}.json', {"powers": [f'{NS}:{rid}/{name}' for name in powers],
                                         "icon": {"item": icon}, "order": order, "impact": impact})
    for name, data in powers.items():
        put(f'data/{NS}/powers/{rid}/{name}.json', data)
    RACE_LANGS[rid] = {'title': title, 'ru': ru, 'en': en, 'powers': langs}


# Cerato — рогатые древние (динозавровые черты): сильный удар, тяжёлый шаг; удар отбрасывает цель
put_race('cerato', 'minecraft:bone', 61, 2, 'Cerato',
         'Церато: рогатая раса — +15 % урона в ближнем бою и −10 % скорости; каждый ваш удар отбрасывает цель.',
         'Cerato: a horned race — +15% melee damage and −10% speed; each of your hits knocks the target back.',
         {'status': act('attribute', modifiers=[
             {"attribute": "generic.attack_damage", "operation": "multiply_total", "value": 0.15, "name": "Cerato"},
             {"attribute": "generic.movement_speed", "operation": "multiply_total", "value": -0.10, "name": "Cerato"}]),
          'gore': on_hit(targeted(act('add_velocity', x=0.4, y=0.3, z=0.4)))},
         {'status': ('Horned Strength', '+15 % урона в ближнем бою и −10 % скорости передвижения.', '+15% melee damage and −10% speed.'),
          'gore': ('Gore', 'Каждый ваш удар по цели отбрасывает её.', 'Each of your hits on a target knocks it back.')})

# Itra — мелкие птичьи древние: лёгкие и быстрые, но хрупкие; не получают урона от падения
put_race('itra', 'minecraft:feather', 62, 1, 'Itra',
         'Итра: мелкая птичья раса — +10 % скорости, урона от падения нет; максимум здоровья −15 %.',
         'Itra: a small bird race — +10% speed and no fall damage; −15% max health.',
         {'status': act('attribute', modifiers=[
             {"attribute": "generic.movement_speed", "operation": "multiply_base", "value": 0.10, "name": "Itra"},
             {"attribute": "generic.max_health", "operation": "multiply_total", "value": -0.15, "name": "Itra"}]),
          'light': act('modify_falling', velocity=0.0, take_fall_damage=False)},
         {'status': ('Light Bones', '+10 % скорости и −15 % к максимуму здоровья.', '+10% speed and −15% max health.'),
          'light': ('Feather Fall', 'Вы не получаете урона от падения.', 'You take no fall damage.')})

# Pilosa — ленивцы/муравьеды: медлительные, выносливые, крепкие когти
put_race('pilosa', 'minecraft:brown_wool', 63, 1, 'Pilosa',
         'Пилоза: раса ленивцев — +15 % к максимуму здоровья и +25 % скорости добычи блоков, но −15 % скорости передвижения.',
         'Pilosa: a sloth-like race — +15% max health and +25% block breaking speed, but −15% speed.',
         {'status': act('attribute', modifiers=[
             {"attribute": "generic.max_health", "operation": "multiply_total", "value": 0.15, "name": "Pilosa"},
             {"attribute": "generic.movement_speed", "operation": "multiply_total", "value": -0.15, "name": "Pilosa"}]),
          'claws': act('modify_break_speed', modifier={"operation": "multiply_base", "value": 0.25, "name": "Pilosa claws"})},
         {'status': ('Slow and Steady', '+15 % к максимуму здоровья и −15 % скорости передвижения.', '+15% max health and −15% speed.'),
          'claws': ('Strong Claws', '+25 % к скорости добычи блоков.', '+25% block breaking speed.')})

# Reproba — «отвергнутые»: выносливые к лишениям — меньше урона, лечение действует чуть лучше
put_race('reproba', 'minecraft:coal', 64, 1, 'Reproba',
         'Репроба: раса отвергнутых — вы получаете на 10 % меньше урона, а лечение на вас действует на 10 % сильнее.',
         'Reproba: a race of outcasts — you take 10% less damage and healing on you is 10% stronger.',
         {'status': taken(mod(-0.10, name='Reproba')),
          'endure': act('modify_healing', modifier=mod(0.10, name='Reproba'))},
         {'status': ('Hardened', 'Вы получаете на 10 % меньше урона.', 'You take 10% less damage.'),
          'endure': ('Endurance', 'Лечение на вас действует на 10 % сильнее.', 'Healing on you is 10% stronger.')})

# Cerberus — трёхглавый пёс, Elder: быстрые атаки, сопротивление дальнему урону, иммунитет к огню;
# цена −10 % к максимуму здоровья — решение владельца 31.12 (до этого у расы были только плюсы)
put_race('cerberus', 'minecraft:nether_brick', 65, 2, 'Cerberus',
         'Церберы: раса трёхглавых псов — +15 % скорости атаки, +15 % сопротивления дальнему урону, иммунитет к огню. Цена: −10 % к максимуму здоровья.',
         'Cerberus: a race of three-headed hounds — +15% attack speed, +15% resistance to ranged damage, fire immunity. Cost: −10% max health.',
         {'status': act('attribute', modifiers=[
             {"attribute": "generic.attack_speed", "operation": "multiply_total", "value": 0.15, "name": "Cerberus"},
             {"attribute": "puffish_attributes:ranged_resistance", "operation": "multiply_base", "value": 0.15, "name": "Cerberus"},
             {"attribute": "generic.max_health", "operation": "multiply_total", "value": -0.10, "name": "Cerberus"}]),
          'hellhound': act('fire_immunity')},
         {'status': ('Three Heads', '+15 % скорости атаки и +15 % сопротивления дальнему урону; цена — −10 % к максимуму здоровья.',
                     '+15% attack speed and +15% resistance to ranged damage; the price is −10% max health.'),
          'hellhound': ('Hellhound', 'Вы не получаете урона от огня и лавы.', 'You take no fire or lava damage.')})

# Nine-Tailed Vulpo — девятихвостая лисица, Elder: Arts-урон усиливает её дальние атаки, но ближний бой слабее
put_race('nine_tailed_vulpo', 'minecraft:orange_wool', 66, 2, 'Nine-Tailed Vulpo',
         'Девятихвостая вульпо: дальние атаки усилены Arts — +30 % урона снарядов; ближний бой — −20 %.',
         'Nine-Tailed Vulpo: Arts empower your ranged attacks — +30% projectile damage; melee is −20%.',
         {'status': dealt(mod(0.30, name='Nine-Tailed Vulpo'), damage_condition=PROJ),
          'foxtail': dealt(mod(-0.20, name='Nine-Tailed Vulpo'), damage_condition={"type": A + "projectile", "inverted": True})},
         {'status': ('Fox Arts', '+30 % урона снарядов.', '+30% projectile damage.'),
          'foxtail': ("Fox's Limits", 'Урон в ближнем бою — −20 %.', 'Melee damage is −20%.')})

# Unicorn — единорог, Elder: чистота — лечение сильнее, иммунитет к яду и иссушению; слабее в бою
put_race('unicorn', 'minecraft:golden_carrot', 67, 2, 'Unicorn',
         'Единорог: исцеление — лечение на вас действует на 50 % сильнее, яд и иссушение на вас не действуют; урон — −15 %.',
         'Unicorn: a healer\'s purity — healing on you is 50% stronger and poison and wither do not affect you; damage is −15%.',
         {'status': act('attribute', modifiers=[{"attribute": "generic.attack_damage", "operation": "multiply_total", "value": -0.15,
                                                 "name": "Unicorn"}]),
          'purity': act('effect_immunity', effects=['minecraft:poison', 'minecraft:wither']),  # «effect» — один, «effects» — список
          'mend': act('modify_healing', modifier=mod(0.50, name='Unicorn'))},
         {'status': ('Gentle', 'Урон в ближнем бою — −15 %.', 'Your damage is −15%.'),
          'purity': ('Purity', 'Яд и иссушение на вас не действуют.', 'Poison and wither do not affect you.'),
          'mend': ('Blessing', 'Лечение на вас действует на 50 % сильнее.', 'Healing on you is 50% stronger.')})

# в тот же выбор расы: Origins объединит этот список с расами arknights_races (replace: false)
put('data/origins/origin_layers/origin.json', {"replace": False, "origins": [f'{NS}:{rid}' for rid in RACE_LANGS]})

# ---------- слой веток (MERGE: replace=false → дополнит списки веток классов) ----------
# по одному блоку на класс: условие «выбран класс arknights_skills» + наши подклассы этого класса
_classes = {}
for _oid, _info in GUARD_LANGS.items():
    _classes.setdefault(_info['class'], []).append(_oid)
_classes.setdefault('arkskills:vanguard', []).extend([f'{NS}:vanguard_standard_bearer', f'{NS}:vanguard_agent',
                                                       f'{NS}:vanguard_strategist'])
put('data/origins/origin_layers/branch_layers.json', {
    "replace": False,
    "order": 5,
    "origins": [{"condition": {"type": "origins:origin", "origin": klass}, "origins": oids}
                for klass, oids in _classes.items()]
})

# ---------- puffish деревья: эталонная геометрия + бюджет ----------
# (main ×10, side_a ×9, side_b ×9) — имена определений из templates/definitions.json
tpl = load('branch_template.json')
defs_ref = load('definitions.json')
TREES = {
    'vanguard_standard_bearer': ('melee_resistance', 'ranged_resistance', 'health_low'),
    'vanguard_agent': ('melee_damage', 'sprinting_speed_low', 'health_low'),
    'vanguard_strategist': ('healing', 'resistance', 'health_low'),
}
ICONS = {oid: f'{NS}:{oid}' for oid in ('vanguard_standard_bearer', 'vanguard_agent', 'vanguard_strategist')}
for _oid, _info in GUARD_LANGS.items():
    TREES[_oid] = GUARD_TREES[_oid]
    ICONS[_oid] = f'{NS}:{_oid}'  # иконка категории дерева — тот же предмет-иконка ветки
cats = []
for cat, (main, side_a, side_b) in TREES.items():
    base = f'data/{NS}/puffish_skills/categories/{cat}/'
    # в эталоне главная линия — melee_damage, боковые — sprinting_speed и health_low. Колонка может быть списком
    # определений (SM_TRAINING у Призывателя): тогда узлы этой линии получают их слева направо — своя линия прокачки
    remap = {'melee_damage': main, 'sprinting_speed': side_a, 'health_low': side_b}
    own = {}
    for ref, col in remap.items():
        if isinstance(col, (list, tuple)):
            line = sorted((k for k, v in tpl['skills'].items() if v['definition'] == ref), key=lambda k: tpl['skills'][k]['x'])
            assert len(line) == len(col), f'{cat}: линия {ref} — {len(line)} узлов, определений {len(col)}'
            own.update(zip(line, col))
    put(base + 'category.json', {
        "title": {"translate": f"profession.{NS}.{cat}"},
        "icon": {"type": "item", "data": {"item": ICONS[cat]}},
        "background": "textures/gui/advancements/backgrounds/stone.png",
        "unlocked_by_default": False
    })
    put(base + 'skills.json', {k: {**v, "definition": own[k] if k in own else remap[v["definition"]]}
                               for k, v in tpl['skills'].items()})
    put(base + 'connections.json', tpl['connections'])
    used = {}
    for col in (main, side_a, side_b):
        for name in (col if isinstance(col, (list, tuple)) else (col,)):
            src = SM_NODES if name in SM_NODES else defs_ref
            used[name] = json.loads(json.dumps(src[name]))
    # в эталоне у sprinting_speed_low подпись «+5%», а награда +3% — подписываем по награде
    if 'sprinting_speed_low' in used:
        used['sprinting_speed_low']['title'] = {"translate": "skill.sprinting_speed_low"}
    put(base + 'definitions.json', used)
    put(base + 'experience.json', tpl['experience'])
    cats.append(cat)
put(f'data/{NS}/puffish_skills/config.json', {"version": 3, "categories": cats})

# ---------- переводы: названия — английские (канон Arknights wiki), описания — русские ----------
# Ключи — ровно как их ищет Origins 1.10 / Apoli 2.9 (PartialOrigin, PowerData): origin.<ns>.<ветка>.name,
# power.<ns>.<путь с косой чертой>.name и такие же .description. Без суффикса — в окне выбора сырые ключи (R-027).
P = f'power.{NS}.'
RU = {
    f"origin.{NS}.vanguard_standard_bearer.name": "Standard Bearer",
    f"origin.{NS}.vanguard_standard_bearer.description":
        "Знаменосец авангарда: клавиша активной силы поднимает и опускает знамя. Поднятое знамя: союзники в 8 блоках восстанавливают "
        "здоровье, вы получаете вдвое меньше урона, но сами не атакуете. Цена: −2 к максимуму здоровья.",
    P + "vanguard_standard_bearer/banner_up.name": "Banner Up",
    P + "vanguard_standard_bearer/banner_up.description":
        "Клавиша активной силы (по умолчанию G) поднимает и опускает знамя. Опущенное знамя ничего не делает.",
    P + "vanguard_standard_bearer/banner_aura.name": "Banner Aura",
    P + "vanguard_standard_bearer/banner_aura.description":
        "Пока знамя поднято: союзники в 8 блоках каждые 3 секунды получают Регенерацию I на 6 секунд.",
    P + "vanguard_standard_bearer/banner_guard.name": "Banner Guard",
    P + "vanguard_standard_bearer/banner_guard.description": "Пока знамя поднято: вы получаете вдвое меньше урона.",
    P + "vanguard_standard_bearer/banner_peace.name": "Banner Peace",
    P + "vanguard_standard_bearer/banner_peace.description": "Пока знамя поднято: ваши атаки не наносят урона.",
    P + "vanguard_standard_bearer/banner_mark.name": "Banner's Price",
    P + "vanguard_standard_bearer/banner_mark.description": "Цена знамени: −2 к максимуму здоровья.",

    f"origin.{NS}.vanguard_agent.name": "Agent",
    f"origin.{NS}.vanguard_agent.description":
        "Агент авангарда: удары заряжают рывок (клавиша активной силы Origins, по умолчанию G, при заряде 20+). "
        "Заряд тратится, восстанавливается со временем и от атак.",
    P + "vanguard_agent/agent_charge.name": "Agent Charge",
    P + "vanguard_agent/agent_charge.description": "Запас заряда рывка: от 0 до 40, в начале 20. Показан полоской на экране.",
    P + "vanguard_agent/agent_hit_charge.name": "Charge on Hit",
    P + "vanguard_agent/agent_hit_charge.description": "Каждый ваш удар по цели даёт +5 заряда.",
    P + "vanguard_agent/agent_dash.name": "Agent Dash",
    P + "vanguard_agent/agent_dash.description":
        "Рывок на 6 блоков вперёд и Скорость II на 5 секунд. Нужен заряд 20+, рывок тратит 20. "
        "Клавиша — активная сила Origins (по умолчанию G).",
    P + "vanguard_agent/agent_trickle.name": "Charge Recovery",
    P + "vanguard_agent/agent_trickle.description": "Заряд восстанавливается сам: +2 каждые 5 секунд.",

    f"origin.{NS}.vanguard_strategist.name": "Strategist",
    f"origin.{NS}.vanguard_strategist.description":
        "Стратег авангарда: союзники в 12 блоках, находящиеся в резерве (не наносили урона 30 секунд и дольше), получают Силу. "
        "Цена: ваш урон −10%.",
    P + "vanguard_strategist/strategist_aura.name": "Strategist's Aura",
    P + "vanguard_strategist/strategist_aura.description":
        "Союзники в 12 блоках в резерве (30 секунд без нанесённого урона) каждые 4 секунды получают Силу I на 8 секунд.",
    P + "vanguard_strategist/strategist_tradeoff.name": "Strategist's Price",
    P + "vanguard_strategist/strategist_tradeoff.description": "Цена стратегии: −10% вашего урона.",

    f"profession.{NS}.vanguard_standard_bearer": "Standard Bearer",
    f"profession.{NS}.vanguard_agent": "Agent",
    f"profession.{NS}.vanguard_strategist": "Strategist",
}
EN = dict(RU)
EN.update({
    f"origin.{NS}.vanguard_standard_bearer.description":
        "Vanguard Standard Bearer: the active power key raises and lowers the banner. Raised: allies within 8 blocks regenerate, "
        "you take half damage, but you deal none. Cost: −2 max health.",
    f"origin.{NS}.vanguard_agent.description":
        "Vanguard Agent: hits charge your dash (Origins active power key, G by default, at 20+ charge). "
        "Charge is spent and recovers over time and from attacks.",
    f"origin.{NS}.vanguard_strategist.description":
        "Vanguard Strategist: allies within 12 blocks who are in reserve (no damage dealt for 30+ seconds) gain Strength. "
        "Cost: your damage −10%.",
    P + "vanguard_standard_bearer/banner_up.description":
        "The active power key (G by default) raises and lowers the banner. A lowered banner does nothing.",
    P + "vanguard_standard_bearer/banner_aura.description":
        "While the banner is raised: allies within 8 blocks gain Regeneration I for 6 seconds every 3 seconds.",
    P + "vanguard_standard_bearer/banner_guard.description": "While the banner is raised: you take half damage.",
    P + "vanguard_standard_bearer/banner_peace.description": "While the banner is raised: your attacks deal no damage.",
    P + "vanguard_standard_bearer/banner_mark.description": "The banner's price: −2 max health.",
    P + "vanguard_agent/agent_charge.description": "Dash charge: 0 to 40, starts at 20. Shown as a bar on screen.",
    P + "vanguard_agent/agent_hit_charge.description": "Each of your hits on a target grants +5 charge.",
    P + "vanguard_agent/agent_dash.description":
        "Dash 6 blocks forward and gain Speed II for 5 seconds. Needs 20+ charge and spends 20. "
        "Key: Origins active power (G by default).",
    P + "vanguard_agent/agent_trickle.description": "Charge recovers on its own: +2 every 5 seconds.",
    P + "vanguard_strategist/strategist_aura.description":
        "Allies within 12 blocks who are in reserve (30 seconds without dealing damage) gain Strength I for 8 seconds every 4 seconds.",
    P + "vanguard_strategist/strategist_tradeoff.description": "The strategist's price: −10% of your damage.",
})
# подклассы, добавленные через put_branch (Guard): те же ключи, названия английские, описания русские
for _oid, _info in GUARD_LANGS.items():
    RU[f'origin.{NS}.{_oid}.name'] = EN[f'origin.{NS}.{_oid}.name'] = _info['title']
    RU[f'origin.{NS}.{_oid}.description'] = _info['ru']
    EN[f'origin.{NS}.{_oid}.description'] = _info['en']
    RU[f'profession.{NS}.{_oid}'] = EN[f'profession.{NS}.{_oid}'] = _info['title']
    if f'assets/{NS}/textures/item/{_oid}.png' in files:  # предмет-иконка ветки: имя в JEI/инвентаре
        RU[f'item.{NS}.{_oid}.name'] = EN[f'item.{NS}.{_oid}.name'] = _info['title']
    for _pname, (_title, _ru, _en) in _info['powers'].items():
        RU[f'power.{NS}.{_oid}/{_pname}.name'] = EN[f'power.{NS}.{_oid}/{_pname}.name'] = _title
        RU[f'power.{NS}.{_oid}/{_pname}.description'] = _ru
        EN[f'power.{NS}.{_oid}/{_pname}.description'] = _en
# расы, добавленные через put_race: те же ключи origin.<ns>.<раса>.name / .description
for _rid, _info in RACE_LANGS.items():
    RU[f'origin.{NS}.{_rid}.name'] = EN[f'origin.{NS}.{_rid}.name'] = _info['title']
    RU[f'origin.{NS}.{_rid}.description'] = _info['ru']
    EN[f'origin.{NS}.{_rid}.description'] = _info['en']
    for _pname, (_title, _ru, _en) in _info['powers'].items():
        RU[f'power.{NS}.{_rid}/{_pname}.name'] = EN[f'power.{NS}.{_rid}/{_pname}.name'] = _title
        RU[f'power.{NS}.{_rid}/{_pname}.description'] = _ru
        EN[f'power.{NS}.{_rid}/{_pname}.description'] = _en
# общее: сила «отметить союзника» (есть у каждого подкласса), сообщения списка (tellraw с translate), узлы дрессировки
# Призывателя и его скрытые силы
_ALLY = f'power.{NS}.ally/mark'   # ключ перевода силы с путём из двух частей: power.<ns>.ally/mark.name
RU.update({
    _ALLY + '.name': 'Mark Ally',
    _ALLY + '.description': f'Крадучись, кликните пустой рукой по игроку — он попадёт в список союзников (до {ALLY_SLOTS}). '
                            'Повторный клик убирает из списка. Лечение и баффы ваших сил действуют только на вас и ваших союзников.',
    'mmcustom.ally.added': '%s добавлен в список союзников',
    'mmcustom.ally.removed': '%s убран из списка союзников',
    'mmcustom.ally.added_by': '%s внёс вас в список своих союзников',
    'mmcustom.ally.removed_by': '%s убрал вас из списка своих союзников',
    'mmcustom.ally.full': f'Список союзников полон ({ALLY_SLOTS}) — сначала уберите кого-нибудь',
})
EN.update({
    _ALLY + '.name': 'Mark Ally',
    _ALLY + '.description': f'Sneak and right-click a player with an empty hand to add them to your ally list (up to {ALLY_SLOTS}). '
                             'Click again to remove. Healing and buffs from your powers affect only you and your allies.',
    'mmcustom.ally.added': '%s added to your ally list',
    'mmcustom.ally.removed': '%s removed from your ally list',
    'mmcustom.ally.added_by': '%s added you to their ally list',
    'mmcustom.ally.removed_by': '%s removed you from their ally list',
    'mmcustom.ally.full': f'Your ally list is full ({ALLY_SLOTS}) — remove someone first',
})
for _k, (_title, _ru, _en) in SM_NODE_LANG.items():
    RU[f'skill.{NS}.{_k}'] = f'{_title}: {_ru}'
    EN[f'skill.{NS}.{_k}'] = f'{_title}: {_en}'
    _pk = f'power.{NS}.summoner_tr/{_k}'
    RU[_pk + '.name'] = EN[_pk + '.name'] = _title
    RU[_pk + '.description'] = f'Узел дрессировки: {_ru}.'
    EN[_pk + '.description'] = f'Training node: {_en}.'
put(f'assets/{NS}/lang/ru_ru.json', RU)
put(f'assets/{NS}/lang/en_us.json', EN)

# ---------- самопроверка (ошибки batch 1 были ровно здесь: переводы и состав файлов категорий) ----------
def self_check():
    problems = []
    langs = {lang: json.loads(files[f'assets/{NS}/lang/{lang}.json']) for lang in ('ru_ru', 'en_us')}
    for name in list(files):
        if not (name.startswith(f'data/{NS}/origins/') and name.endswith('.json')):
            continue
        oid = name[len(f'data/{NS}/origins/'):-len('.json')]
        for key in (f'origin.{NS}.{oid}.name', f'origin.{NS}.{oid}.description'):
            for lang, d in langs.items():
                if not d.get(key):
                    problems.append(f'{lang}: нет перевода {key}')
        for pid in json.loads(files[name])['powers']:
            ns, path = pid.split(':', 1)
            pf = f'data/{ns}/powers/{path}.json'
            if pf not in files:
                problems.append(f'{oid}: сила {pid} не найдена ({pf})')
                continue
            if json.loads(files[pf]).get('hidden'):
                continue
            for suffix in ('name', 'description'):
                for lang, d in langs.items():
                    if not d.get(f'power.{ns}.{path}.{suffix}'):
                        problems.append(f'{lang}: нет перевода power.{ns}.{path}.{suffix}')
    for cat in cats:
        for part in ('category', 'skills', 'connections', 'definitions', 'experience'):
            if f'data/{NS}/puffish_skills/categories/{cat}/{part}.json' not in files:
                problems.append(f'{cat}: нет {part}.json')
        if not langs['ru_ru'].get(f'profession.{NS}.{cat}'):
            problems.append(f'ru_ru: нет перевода profession.{NS}.{cat}')
        # у каждого узла есть определение (своя линия прокачки — как SM_TRAINING у Призывателя — должна быть целиком в definitions.json)
        _skills = json.loads(files[f'data/{NS}/puffish_skills/categories/{cat}/skills.json'])
        _defs = json.loads(files[f'data/{NS}/puffish_skills/categories/{cat}/definitions.json'])
        for _nid, _v in _skills.items():
            if _v['definition'] not in _defs:
                problems.append(f'{cat}: узел {_nid} — определение {_v["definition"]} нет в definitions.json')
            for lang, _d in langs.items():
                if not _d.get(f'skill.{NS}.{_v["definition"]}', _defs.get(_v["definition"], {}).get("title")):
                    problems.append(f'{lang}: нет перевода skill.{NS}.{_v["definition"]}')
    # иконки веток: у каждой ветки своя текстура и модель, и наоборот — каждая текстура относится к существующей ветке
    branches = set(GUARD_LANGS) | {name[len(f'data/{NS}/origins/'):-len('.json')] for name in files
                                   if name.startswith(f'data/{NS}/origins/') and name.endswith('.json')}
    branches -= set(RACE_LANGS)  # расы — с иконками-предметами, как в arknights_races
    for bid in sorted(branches.symmetric_difference(BRANCH_ICON_IDS)):
        problems.append(f'иконка ветки: {bid} ' + ('без ветки' if bid in BRANCH_ICON_IDS else 'без текстуры icons/…png'))
    # функции датапака — не JSON, поэтому ловим только известные ловушки (стенд 30.12: путь к storage пишется после id,
    # а не через точку в самом id); McNBT-аргументы и имена звуков проверяет валидатор по спискам
    for name, text in files.items():
        if not name.endswith('.mcfunction'):
            continue
        for n, line in enumerate(text.split('\n'), 1):
            if re.search(r'storage\s+[\w.-]+:[\w./-]*\.', line):
                problems.append(f'{name}:{n}: путь к storage — после id (data modify storage mmcustom:state key …)')
    # призыви: числа в описаниях = числа в функциях (стенд 30.12: в описании было 40 здоровья / 60 с, по факту 20 / 30 с)
    for fn, oid, pid in (('shaper', 'caster_shaper', 'shaper_summon'), ('summoner', 'supporter_summoner', 'summoner_call')):
        text = files[f'data/{NS}/functions/{fn}_wolf.mcfunction']
        maxhp = int(re.search(r'max_health base set (\d+)', text)[1])
        dmg = int(re.search(r'attack_damage base set (\d+)', text)[1])
        life = (600 - int(re.search(r'mm_sum (-?\d+)', text)[1])) // 20
        for lang_code, hp_word, dmg_word, life_word in (('ru_ru', 'здоровья', f'урон {dmg}', 'секунд'), ('en_us', 'health', f'{dmg} damage', 'seconds')):
            lang = json.loads(files[f'assets/{NS}/lang/{lang_code}.json'])
            for key in (f'origin.mmcustom.{oid}.description', f'power.mmcustom.{oid}/{pid}.description'):
                desc = lang.get(key, '')
                for wanted in (f'{maxhp} {hp_word}', dmg_word, f'{life} {life_word}'):
                    if wanted not in desc:
                        problems.append(f'{fn}: в описании {lang_code} {key} нет «{wanted}» — расходится с функцией {fn}_wolf')
    # союзники (31.12): ни одна сила не действует на «всех игроков рядом» — селектор @a[distance…] в силах допустим только
    # перед ally_check (тогда действие идёт лишь по отмеченным союзникам)
    for name, text in files.items():
        if not (name.startswith(f'data/{NS}/powers/') and name.endswith('.json')):
            continue
        for m in re.finditer(r'@a\[distance=[^\]]*\](.{0,60})', text):
            if 'run function mmcustom:ally_check' not in m.group(1):
                problems.append(f'{name}: {m.group(0)[:48]}… — прямое обращение к игрокам рядом; нужно ally_action / ally_aura')
    # предел Формовщика и максимум дрессировки — в описаниях
    _ru, _en = langs['ru_ru'], langs['en_us']
    for _wanted in (f'не больше {SHAPER_MAX} волков',):
        for _key in (f'origin.{NS}.caster_shaper.description', f'power.{NS}.caster_shaper/shaper_summon.description'):
            if _wanted not in _ru.get(_key, ''):
                problems.append(f'в описании {_key} нет «{_wanted}»')
    if f'At most {SHAPER_MAX} wolves' not in _en.get(f'origin.{NS}.caster_shaper.description', ''):
        problems.append('в en_us описании Формовщика нет предела волков')
    for _wanted in (f'{SM_MAX[0]} здоровья', f'урона {SM_MAX[1]}', f'{SM_MAX[2]} секунд'):
        if _wanted not in _ru.get(f'origin.{NS}.supporter_summoner.description', ''):
            problems.append(f'в описании Призывателя нет «{_wanted}» — максимума дрессировки')
    if problems:
        raise SystemExit('самопроверка не прошла:\n  ' + '\n  '.join(problems))
    # JSON сил — по индексу реальных кодеков (tools/codec_index.json): неизвестный тип, незнакомое или отсутствующее
    # поле, неверный вид значения — ошибка сборки; предупреждения (тип другого мода, неразобранная форма) — в вывод
    spec = importlib.util.spec_from_file_location('validate_origins', os.path.join(HERE, 'tools', 'validate_origins.py'))
    vo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vo)
    errors, warnings, (checked, soft) = vo.validate_files(
        {name: text for name, text in files.items() if name.startswith(f'data/{NS}/powers/') and name.endswith('.json')})
    for w in warnings:
        problems.append('предупреждение: ' + w)
    if errors or warnings:
        raise SystemExit('проверка сил по кодекам Origins/Apoli (%d типов, мягких мест %d):\n  %s'
                         % (checked, soft, '\n  '.join(errors + warnings)))
    sys.stdout.buffer.write(('силы по кодекам Origins/Apoli: проверено типов %d, мягких мест %d — ошибок нет\n'
                             % (checked, soft)).encode('utf-8'))


self_check()
if CHECK_ONLY:
    sys.stdout.buffer.write(('самопроверки пройдены, файлов: %d (jar не собирался: --check)\n' % len(files)).encode('utf-8'))
    sys.exit(0)

# ---------- класс-контейнер (Forge требует @Mod-точку входа; исходник — src/mmcustom/MmCustomMod.java) ----------
with open(os.path.join(HERE, 'resources', NS, 'MmCustomMod.class'), 'rb') as f:
    files[f'{NS}/MmCustomMod.class'] = f.read()

# ---------- сборка jar ----------
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if os.path.exists(OUT):
    os.remove(OUT)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for path, content in sorted(files.items()):
        z.writestr(path, content.encode('utf-8') if isinstance(content, str) else content)
sys.stdout.buffer.write(('собран: %s, %d байт, файлов: %d\n' % (OUT, os.path.getsize(OUT), len(files))).encode('utf-8'))
