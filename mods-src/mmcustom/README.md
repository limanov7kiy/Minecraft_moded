# mmcustom — свои подклассы Arknights (jar `mm-origins-custom`)

Data-only мод для Origins + Pufferfish's Skills: подклассы, которые выбираются в слое веток после класса, и их деревья прокачки.
Своего кода нет — только `data/` и `assets/`; класс `MmCustomMod` нужен Forge как точка входа (исходник — `src/`, собранный — `resources/`).

## Что внутри (batch 1 — Vanguard)

| Подкласс | Механика | Цена | Дерево (28 узлов: 10 + 9 + 9) |
|---|---|---|---|
| Standard Bearer | аура регенерации союзникам с пустой главной рукой в 8 блоках | −2 к макс. здоровью | ближнее сопротивление +30 %, дальнее +27 %, здоровье +9 |
| Agent | удары заряжают рывок (заряд 0–40, рывок при 20+, клавиша активной силы Origins) | — | ближний урон +30 %, бег +27 %, здоровье +9 |
| Strategist | аура Силы союзникам с пустой главной рукой в 12 блоках | −10 % урона | естественная регенерация +50 %, сопротивление +27 %, здоровье +9 |

Названия — английские (канон Arknights wiki), описания — русские (правило владельца от 12.12).

## Сборка

```
python -I mods-src/mmcustom/build.py      → pack/mods/mm-origins-custom-<VERSION>.jar
PACKWIZ=/path/to/packwiz bash scripts/refresh.sh
```

Версия сборки — в `pack/pack.toml` и `pack/config/mm_pack_version.txt` (версия jar — `VERSION` в `build.py`).

## Формат данных

Повторяет эталон — arknights_skills 1.1.1 (`arkbranches`, `arkskills`) файл в файл:

- `data/mmcustom/origins/<подкласс>.json` — выбор в слое веток; слой `origins:branch_layers` дополняется (`replace: false`) записью с условием `arkskills:vanguard`;
- `data/mmcustom/powers/<подкласс>/skill.json` — `puffish_skills_origins:unlock_category`: открывает дерево подкласса;
- `data/mmcustom/puffish_skills/config.json` — список категорий (без неймспейса, как в эталоне);
- `data/mmcustom/puffish_skills/categories/<ветка>/` — `category.json`, `skills.json`, `connections.json`, `definitions.json`, `experience.json`.

`templates/branch_template.json` (геометрия: 28 узлов, 36 связей, опыт — 12000 тиков игры на уровень) и `templates/definitions.json`
(определения умений) вырезаны дословно из arknights_skills 1.1.1, поэтому бюджет новых веток равен бюджету существующих.
Названия умений (`skill.*`) приходят из готовых переводов arknights_skills, новые ключи — только названия веток (`profession.mmcustom.*`).

Названия и описания веток и сил — с суффиксами, как их ищет Origins 1.10 / Apoli 2.9 (`PartialOrigin`, `PowerData`):
`origin.mmcustom.<ветка>.name`, `origin.mmcustom.<ветка>.description`, `power.mmcustom.<ветка>/<сила>.name`, `power.mmcustom.<ветка>/<сила>.description`
(в пути силы косая черта сохраняется). Ключ без суффикса Origins не читает — в окне выбора будут сырые ключи (так было в batch 1, R-027).

## Проверки после изменения данных

- `build.py` заканчивается самопроверкой: у каждой ветки и каждой видимой силы есть `.name` и `.description` в ru_ru и en_us, все силы из
  `origins/*.json` существуют, у каждой категории все пять файлов. Сборка падает, если что-то отсутствует.
- Журнал сервера после обновления: `Data pack `mmcustom` loaded successfully!`, нет `Error loading power` / `Removed … missing powers`.
- Форма сил Origins сверять по кодекам Apoli (вложен в Origins как Jar-in-Jar) и по рабочим примерам из пака — так были найдены ошибки batch 1
  (`action_on_hit` ждёт `bientity_action`; у категории Pufferfish's Skills обязателен `skills.json`; ключи переводов — с `.name`).
