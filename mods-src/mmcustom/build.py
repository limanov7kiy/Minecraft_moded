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
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
VERSION = '1.0.3'  # 1.0.2 в сборке с 2026.12.15-1; следующая порция (Guard) выйдет с этой версией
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
description="Стартовые выборы Minecraft_moded: собственные подклассы Arknights (batch 1: Vanguard). Только данные."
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

# ---------- 1. ЗНАМЕНОСЕЦ (по матрице: режим-переключатель «знамя вверх») ----------
oid = 'vanguard_standard_bearer'
UP = f'{NS}:{oid}/banner_up'
put(f'data/{NS}/origins/{oid}.json', {
    "icon": {"item": "minecraft:white_banner"},
    "impact": 1,
    "order": 10,
    "powers": [f'{NS}:{oid}/skill', f'{NS}:{oid}/banner_up', f'{NS}:{oid}/banner_aura', f'{NS}:{oid}/banner_guard',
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
    "type": "origins:action_over_time", "interval": 60,
    "entity_action": {"type": "origins:execute_command", "command":
        "execute as @a[distance=..8] run effect give @s minecraft:regeneration 6 0 true"},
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
    "icon": {"item": "minecraft:rabbit_foot"},
    "impact": 1,
    "order": 11,
    "powers": [f'{NS}:{oid}/skill', f'{NS}:{oid}/agent_charge', f'{NS}:{oid}/agent_hit_charge',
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
    "icon": {"item": "minecraft:map"},
    "impact": 1,
    "order": 12,
    "powers": [f'{NS}:{oid}/skill', f'{NS}:{oid}/strategist_aura', f'{NS}:{oid}/strategist_tradeoff']
})
put(f'data/{NS}/powers/{oid}/skill.json', {
    "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True
})
# «в резерве» = не наносил урона 30 с и дольше (счётчик mm_res ведут функции датапака, см. ниже)
put(f'data/{NS}/powers/{oid}/strategist_aura.json', {
    "type": "origins:action_over_time", "interval": 80,
    "entity_action": {"type": "origins:execute_command", "command":
        "execute as @a[distance=..12,scores={mm_res=600..}] run effect give @s minecraft:strength 8 0 true"}
})
put(f'data/{NS}/powers/{oid}/strategist_tradeoff.json', {
    "type": "origins:attribute",
    "modifiers": [{"attribute": "generic.attack_damage", "operation": "multiply_base", "value": -0.1}]
})

# ---------- «резерв»: счётчик тиков с последнего нанесённого урона у каждого игрока ----------
# mm_dmg — ванильная статистика урона (обновляется сама), mm_last — её прошлое значение, mm_res — тики без урона.
put_text(f'data/{NS}/functions/load.mcfunction', '\n'.join([
    'execute unless data storage mmcustom:state init run scoreboard objectives add mm_dmg custom:damage_dealt',
    'execute unless data storage mmcustom:state init run scoreboard objectives add mm_last dummy',
    'execute unless data storage mmcustom:state init run scoreboard objectives add mm_res dummy',
    'data merge storage mmcustom:state {init:1b}',
]) + '\n')
put_text(f'data/{NS}/functions/tick.mcfunction', 'execute as @a run function mmcustom:reserve_tick\n')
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


def act(t, **kw):
    return {"type": A + t, **kw}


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
        "icon": {"item": icon}, "impact": 1, "order": order,
        "powers": [f'{NS}:{oid}/skill'] + [f'{NS}:{oid}/{name}' for name in powers if name not in granted]})
    put(f'data/{NS}/powers/{oid}/skill.json', {
        "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True})
    for name, data in powers.items():
        put(f'data/{NS}/powers/{oid}/{name}.json', data)
    GUARD_TREES[oid] = tree
    GUARD_LANGS[oid] = {'icon': icon, 'title': title, 'ru': ru, 'en': en, 'powers': langs, 'class': klass}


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
               'instructor_aura': act('action_over_time', interval=80, entity_action=act('execute_command', command=(
                   'execute as @a[distance=..8,predicate=mmcustom:weapon_mainhand] '
                   'run effect give @s minecraft:strength 8 0 true'))),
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

# 4.9 Наёмник — «Контракт»: +30 % урона, пока тратится выносливость (−1 в секунду), цена — сама выносливость
oid = 'guard_mercenary'
BUFF = f'{NS}:{oid}/contract_buff'
put_branch(oid, 'minecraft:emerald', 28, 'Mercenary',
           'Наёмник стражи: клавиша активной силы заключает «Контракт» — +30 % урона, пока идёт выносливость (−1 в секунду, запас 20). '
           'Выносливость восстанавливается по 1 за 2 с, когда Контракта нет.',
           'Guard Mercenary: the active power key signs a "Contract" — +30% attack damage while stamina lasts (−1 per second, 20 total). '
           'Stamina recovers 1 per 2 s while no Contract is active.',
           {
               'mercenary_stamina': act('resource', min=0, max=20, start_value=20,
                                        hud_render={"should_render": True, "bar_index": 7, "sprite_location": BAR},
                                        min_action=act('revoke_power', power=BUFF, source=f'{NS}:contract')),
               'mercenary_recover': {
                   "type": A + "action_over_time", "interval": 40,
                   "entity_action": resource_change(oid, 'mercenary_stamina', 1),
                   "condition": {"type": A + "power_active", "power": BUFF, "inverted": True}},
               'mercenary_contract': act('active_self', cooldown=40, hud_render={"should_render": False},
                                        key={"key": "key.origins.primary_active"},
                                        entity_action=act('and', actions=[
                                            act('revoke_power', power=BUFF, source=f'{NS}:contract'),
                                            act('grant_power', power=BUFF, source=f'{NS}:contract'),
                                            act('play_sound', sound='minecraft:item.trident.thunder', volume=0.6, pitch=1.4)]),
                                        **{"condition": {"type": A + "resource",
                                                         "resource": f'{NS}:{oid}/mercenary_stamina',
                                                         "comparison": ">=", "compare_to": 10}}),
               'contract_buff': {
                   "type": A + "multiple", "hidden": True,
                   "damage": attribute_mod('generic.attack_damage', 'multiply_total', 0.3, 'Contract'),
                   "tick": act('action_over_time', interval=20,
                               entity_action=resource_change(oid, 'mercenary_stamina', -1))},
           },
           {'mercenary_stamina': ('Mercenary Stamina', 'Запас выносливости Наёмника: 0–20. Показан полоской на экране.',
                                  "The Mercenary's stamina: 0–20. Shown as a bar on screen."),
            'mercenary_recover': ('Rested', 'Без Контракта выносливость растёт на 1 каждые 2 секунды.',
                                  'Without a Contract, stamina recovers 1 every 2 seconds.'),
            'mercenary_contract': ('Contract',
                                   'Клавиша активной силы при выносливости 10+: +30 % урона, пока хватит выносливости (−1 в секунду). '
                                   'На нуле Контракт разрывается.',
                                   'Active power key at 10+ stamina: +30% attack damage while stamina lasts (−1 per second). '
                                   'At zero the Contract breaks.')},
           ('melee_damage', 'sprinting_speed_low', 'health_low'), granted=('contract_buff',))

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
ICONS = {'vanguard_standard_bearer': 'minecraft:white_banner',
         'vanguard_agent': 'minecraft:rabbit_foot', 'vanguard_strategist': 'minecraft:map'}
for _oid, _info in GUARD_LANGS.items():
    TREES[_oid] = GUARD_TREES[_oid]
    ICONS[_oid] = _info['icon']
cats = []
for cat, (main, side_a, side_b) in TREES.items():
    base = f'data/{NS}/puffish_skills/categories/{cat}/'
    # в эталоне главная линия — melee_damage, боковые — sprinting_speed и health_low
    remap = {'melee_damage': main, 'sprinting_speed': side_a, 'health_low': side_b}
    put(base + 'category.json', {
        "title": {"translate": f"profession.{NS}.{cat}"},
        "icon": {"type": "item", "data": {"item": ICONS[cat]}},
        "background": "textures/gui/advancements/backgrounds/stone.png",
        "unlocked_by_default": False
    })
    put(base + 'skills.json', {k: {**v, "definition": remap[v["definition"]]} for k, v in tpl['skills'].items()})
    put(base + 'connections.json', tpl['connections'])
    used = {}
    for name in (main, side_a, side_b):
        used[name] = json.loads(json.dumps(defs_ref[name]))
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
    for _pname, (_title, _ru, _en) in _info['powers'].items():
        RU[f'power.{NS}.{_oid}/{_pname}.name'] = EN[f'power.{NS}.{_oid}/{_pname}.name'] = _title
        RU[f'power.{NS}.{_oid}/{_pname}.description'] = _ru
        EN[f'power.{NS}.{_oid}/{_pname}.description'] = _en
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
