# -*- coding: utf-8 -*-
"""Сборка mm-origins-custom — собственных подклассов (data-only jar + @Mod-контейнер MmCustomMod).

Формат повторяет эталон arknights_skills 1.1.1 (arkbranches/arkskills) файл в файл:
  data/<ns>/origins/<подкласс>.json           — выбор в слое веток (origins:branch_layers, merge);
  data/<ns>/powers/<подкласс>/skill.json       — puffish_skills_origins:unlock_category: открывает дерево подкласса;
  data/<ns>/puffish_skills/config.json         — список категорий (без неймспейса, как в эталоне);
  data/<ns>/puffish_skills/categories/<ветка>/{category,skills,connections,definitions,experience}.json.
Геометрия ветки (28 узлов: 10 на главной, 9+9 на боковых) и определения умений взяты из templates/ — дословно из эталона,
поэтому бюджет каждой новой ветки равен бюджету существующих (главная ×10 по +3–5%, боковые ×9 и ×9).

Запуск:  python -I mods-src/mmcustom/build.py        → pack/mods/mm-origins-custom-<VERSION>.jar
Затем:   PACKWIZ=... bash scripts/refresh.sh, поднять версию сборки (pack.toml, config/mm_pack_version.txt)."""
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
VERSION = '1.0.1'
OUT = os.path.join(REPO, 'pack', 'mods', 'mm-origins-custom-%s.jar' % VERSION)
NS = 'mmcustom'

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
put(f'data/{NS}/powers/{oid}/banner_aura.json', {
    "type": "origins:action_over_time",
    "interval": 60,
    "entity_action": {"type": "origins:execute_command", "command":
        "execute as @a[distance=..8,predicate=mmcustom:empty_mainhand] run effect give @s minecraft:regeneration 6 0 true",
        "permission_level": 2}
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
        "execute as @a[distance=..12,predicate=mmcustom:empty_mainhand] run effect give @s minecraft:strength 8 0 true",
        "permission_level": 2}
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
RU = {
    f"origin.{NS}.vanguard_standard_bearer": "Standard Bearer",
    f"origin.{NS}.vanguard_standard_bearer.description":
        "Знаменосец авангарда: союзники рядом с пустой главной рукой восстанавливают силы под вашим знаменем. Цена: −2 к максимуму здоровья.",
    f"origin.{NS}.vanguard_agent": "Agent",
    f"origin.{NS}.vanguard_agent.description":
        "Агент авангарда: удары заряжают рывок (клавиша активной силы Origins, по умолчанию G, при заряде 20+). "
        "Заряд тратится, восстанавливается со временем и от атак.",
    f"origin.{NS}.vanguard_strategist": "Strategist",
    f"origin.{NS}.vanguard_strategist.description":
        "Стратег авангарда: союзники с пустой главной рукой рядом получают Силу. Цена: ваш урон −10%.",
    f"power.{NS}.vanguard_agent.agent_charge": "Agent Charge",
    f"power.{NS}.vanguard_agent.agent_dash": "Agent Dash",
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
})
put(f'assets/{NS}/lang/ru_ru.json', RU)
put(f'assets/{NS}/lang/en_us.json', EN)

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
