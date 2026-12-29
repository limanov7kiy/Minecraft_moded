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

# ---------- 1. ЗНАМЕНОСЕЦ ----------
oid = 'vanguard_standard_bearer'
put(f'data/{NS}/origins/{oid}.json', {
    "icon": {"item": "minecraft:white_banner"},
    "impact": 1,
    "order": 10,
    "powers": [f'{NS}:{oid}/skill', f'{NS}:{oid}/banner_aura', f'{NS}:{oid}/banner_mark']
})
# сила, открывающая дерево подкласса (как arkbranches:<ветка>/skill в эталоне)
put(f'data/{NS}/powers/{oid}/skill.json', {
    "type": "puffish_skills_origins:unlock_category", "category": f'{NS}:{oid}', "hidden": True
})
# уровень прав для команд — из конфига Apoli на сервере (executeCommand.permissionLevel), в JSON его нет
put(f'data/{NS}/powers/{oid}/banner_aura.json', {
    "type": "origins:action_over_time",
    "interval": 60,
    "entity_action": {"type": "origins:execute_command", "command":
        "execute as @a[distance=..8,predicate=mmcustom:empty_mainhand] run effect give @s minecraft:regeneration 6 0 true"}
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

# ---------- 3. СТРАТЕГ ----------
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
put(f'data/{NS}/powers/{oid}/strategist_aura.json', {
    "type": "origins:action_over_time", "interval": 80,
    "entity_action": {"type": "origins:execute_command", "command":
        "execute as @a[distance=..12,predicate=mmcustom:empty_mainhand] run effect give @s minecraft:strength 8 0 true"}
})
put(f'data/{NS}/powers/{oid}/strategist_tradeoff.json', {
    "type": "origins:attribute",
    "modifiers": [{"attribute": "generic.attack_damage", "operation": "multiply_base", "value": -0.1}]
})

# ---------- предикат: пустая главная рука (для аур Стратега/Знаменосца) ----------
put(f'data/{NS}/predicate/empty_mainhand.json', {
    "condition": "minecraft:entity_properties",
    "entity": "this",
    "predicate": {"equipment": {"mainhand": {"items": "minecraft:air"}}}
})

# ---------- слой веток (MERGE: replace=false → дополнит список веток Авангарда) ----------
put('data/origins/origin_layers/branch_layers.json', {
    "replace": False,
    "order": 5,
    "origins": [
        {"condition": {"type": "origins:origin", "origin": "arkskills:vanguard"},
         "origins": [f"{NS}:vanguard_standard_bearer", f"{NS}:vanguard_agent", f"{NS}:vanguard_strategist"]}
    ]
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
        "Знаменосец авангарда: союзники рядом с пустой главной рукой восстанавливают силы под вашим знаменем. Цена: −2 к максимуму здоровья.",
    P + "vanguard_standard_bearer/banner_aura.name": "Banner Aura",
    P + "vanguard_standard_bearer/banner_aura.description":
        "Союзники в 8 блоках с пустой главной рукой каждые 3 секунды получают Регенерацию I на 6 секунд.",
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
        "Стратег авангарда: союзники с пустой главной рукой рядом получают Силу. Цена: ваш урон −10%.",
    P + "vanguard_strategist/strategist_aura.name": "Strategist's Aura",
    P + "vanguard_strategist/strategist_aura.description":
        "Союзники в 12 блоках с пустой главной рукой каждые 4 секунды получают Силу I на 8 секунд.",
    P + "vanguard_strategist/strategist_tradeoff.name": "Strategist's Price",
    P + "vanguard_strategist/strategist_tradeoff.description": "Цена стратегии: −10% вашего урона.",

    f"profession.{NS}.vanguard_standard_bearer": "Standard Bearer",
    f"profession.{NS}.vanguard_agent": "Agent",
    f"profession.{NS}.vanguard_strategist": "Strategist",
}
EN = dict(RU)
EN.update({
    f"origin.{NS}.vanguard_standard_bearer.description":
        "Vanguard Standard Bearer: allies nearby with an empty main hand regenerate under your banner. Cost: −2 max health.",
    f"origin.{NS}.vanguard_agent.description":
        "Vanguard Agent: hits charge your dash (Origins active power key, G by default, at 20+ charge). "
        "Charge is spent and recovers over time and from attacks.",
    f"origin.{NS}.vanguard_strategist.description":
        "Vanguard Strategist: allies with an empty main hand nearby gain Strength. Cost: your damage −10%.",
    P + "vanguard_standard_bearer/banner_aura.description":
        "Allies within 8 blocks with an empty main hand gain Regeneration I for 6 seconds every 3 seconds.",
    P + "vanguard_standard_bearer/banner_mark.description": "The banner's price: −2 max health.",
    P + "vanguard_agent/agent_charge.description": "Dash charge: 0 to 40, starts at 20. Shown as a bar on screen.",
    P + "vanguard_agent/agent_hit_charge.description": "Each of your hits on a target grants +5 charge.",
    P + "vanguard_agent/agent_dash.description":
        "Dash 6 blocks forward and gain Speed II for 5 seconds. Needs 20+ charge and spends 20. "
        "Key: Origins active power (G by default).",
    P + "vanguard_agent/agent_trickle.description": "Charge recovers on its own: +2 every 5 seconds.",
    P + "vanguard_strategist/strategist_aura.description":
        "Allies within 12 blocks with an empty main hand gain Strength I for 8 seconds every 4 seconds.",
    P + "vanguard_strategist/strategist_tradeoff.description": "The strategist's price: −10% of your damage.",
})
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
