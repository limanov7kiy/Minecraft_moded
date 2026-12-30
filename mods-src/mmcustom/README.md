# mmcustom — свои подклассы Arknights (jar `mm-origins-custom`)

Data-only мод для Origins + Pufferfish's Skills: подклассы, которые выбираются в слое веток после класса, и их деревья прокачки.
Своего кода нет — только `data/` и `assets/`; класс `MmCustomMod` нужен Forge как точка входа (исходник — `src/`, собранный — `resources/`).

## Что внутри (1.0.3 — Vanguard и Guard)

Названия — английские (канон Arknights wiki), описания — русские (правило владельца от 12.12). Клавиша активной силы — Origins (по умолчанию G).

| Подкласс | Механика | Цена | Дерево (28 узлов: 10 + 9 + 9) |
|---|---|---|---|
| **Vanguard** | | | |
| Standard Bearer | клавиша поднимает/опускает знамя: союзники в 8 блоках получают Регенерацию, вы берёте вдвое меньше урона и не наносите урон | −2 к макс. здоровью | ближнее сопротивление, дальнее, здоровье |
| Agent | удары заряжают рывок (заряд 0–40, рывок при 20+) | — | ближний урон +30 %, бег +27 %, здоровье +9 |
| Strategist | Сила союзникам в 12 блоках «в резерве» (30 с без нанесённого урона; счётчик — функции датапака `mmcustom:reserve_tick`) | −10 % урона | естественная регенерация +50 %, сопротивление +27 %, здоровье +9 |
| **Guard** | | | |
| Centurion | каждый удар ранит врагов вокруг (3 урона, отброс) | −10 % скорости атаки | ближний урон, ближнее сопротивление, здоровье |
| Arts Fighter | +2 магического урона сквозь броню, попадание лечит на 1 (не чаще чем раз в 2 с) | −10 % скорости атаки | ближний урон, лечение, здоровье |
| Instructor | клавиша: удар по взгляду до 5 блоков (6 урона); союзники с мечом/топором в 8 блоках получают Силу | −10 % урона | ближний урон, лечение, здоровье |
| Swordmaster | удары копят заряд (+4); при 20+ клавиша даёт Силу II и Скорость I на 5 с | −10 % урона | ближний урон, бег, здоровье |
| Liberator | +1 решимости за 2 с без атаки (до 30), +2 % урона за единицу, удар сбрасывает | — | ближний урон, ближнее сопротивление, здоровье |
| Reaper | удар ранит врагов вокруг цели (2) и лечит на 1 | нет естественной регенерации | ближний урон, лечение, здоровье |
| Earthshaker | волна вокруг цели: Замедление II 3 с и подброс | −15 % скорости атаки | ближний урон, ближнее сопротивление, здоровье |
| Primal Guard | 10 % поджог, 10 % заморозка цели | −10 % скорости атаки | ближний урон, сопротивление, здоровье |
| Mercenary | «Контракт»: +30 % урона на 15 с; цена — усталость: полоска выносливости (Nostalgic Tweaks, `staminaHungerEffect`) при беге тратится вдвое быстрее | выносливость, перезарядка 30 с | ближний урон, бег, здоровье |

Полная матрица «оригинал → реализация» и решения владельца — `docs/subclasses.md`.

**1.1.0 — остальные шесть классов (35 веток; силы подробно — в `docs/subclasses.md`)**

| Класс | Ветки |
|---|---|
| Defender | Guardian (аура Регенерации, −10 % HP), Juggernaut (+30 % HP, +20 % урона, лечение не действует), Duelist (рипост: Сила + Сопротивление после ближнего удара), Primal Protector (стихии на ударе, −10 % урона) |
| Sniper | Heavyshooter (ближе — сильнее), Spreadshooter (AoE вокруг цели), Flinger (+3 урона при попадании), Hunter (магазин 8: +15 % за патрон), Loopshooter (чем ближе, тем сильнее), Skybreaker (+60 % по летающим, «пикирование» с волной при посадке) |
| Caster | Splash, Blast (волна с отбросом), Chain (замедление вокруг цели), Mech-Accord (серия до 5), Phalanx (режим щита), Mystic (заряды 0–3), Shaper (убитый враг перерождается волком «Summon» на 30 с) |
| Medic | Multi-target, Therapist (снятие негативных эффектов), Wandering, Incantation (удар лечит союзника), Chain (3 ближайших), Watchman («взлёт») |
| Supporter | Summoner (вызов волка + аура призывам), Hexer (Слабость + Замедление вокруг цели), Abjurer (лечебный режим), Artificer (золотые сердца союзнику), Ritualist (яд + иссушение), Support Ranger |
| Specialist | Ambusher (невидимость в неподвижности, теневой шаг), Geek (−15 % HP, удары усиливают союзников), Merchant (кошелёк: пока есть монеты — +30 % урона), Trapmaster (ловушка в точке взгляда), Alchemist (взрыв в точке взгляда), Skyranger (планирование, +40 % по летающим) |

Общие механики: силы стрелков и магов срабатывают на урон от снаряда (`damage_condition: apoli:projectile`); «летающие» — тег типов
`mmcustom:flying`; призыви (тег `mm_summon`) живут 30/60 с по счётчику `mm_sum` (`summon_tick`).

**Расы (1.1.0):** 7 рас, которых нет в `arknights_races`, — Cerato, Itra, Pilosa, Reproba, Cerberus, Nine-Tailed Vulpo, Unicorn
(`data/mmcustom/origins/<раса>.json`, силы `mmcustom:<раса>/{status,…}`). Попадают в тот же выбор расы: `data/origins/origin_layers/origin.json`
с `replace: false` — Origins объединяет списки слоёв из разных пакетов (сверено по `PartialLayer.merge`).

## Иконки веток (оригинальные иконки Arknights)

Каждая ветка — раса в Origins, а Origins 1.10 показывает иконку расы только **предметом** (как и `arknights_skills`). Поэтому:
- `icons/<id ветки>.png` — оригинальные иконки веток с arknights.wiki.gg (`File:<Ветка>_<Класс>.png`), центрированы на квадрате 64×64
  (до 69 px по ширине — уменьшены; Support Ranger — иконка класса Supporter, отдельной у него нет);
- `src/mmcustom/MmCustomMod.java` регистрирует предметы `mmcustom:<id ветки>` (это единственный код мода); `build.py` кладёт текстуры
  (`assets/mmcustom/textures/item/`), модели (`item/generated`), переводы `item.mmcustom.<id>.name` и ставит `{"item": "mmcustom:<id>"}`
  в иконку расы и в иконку категории дерева умений; самопроверка сверяет: у каждой ветки есть текстура, у каждой текстуры — ветка.
- Пересборка класса (после правки `MmCustomMod.java`): `python -I scripts/build-modclass.py` — javac JDK 17, classpath — все jar
  библиотек стенда (`D:/mm-scratch/test-fn/libraries`), результат — `resources/mmcustom/MmCustomMod.class` (class 61).

## Сборка

```
python -I mods-src/mmcustom/build.py --check   → только самопроверки, jar не писать
python -I mods-src/mmcustom/build.py            → pack/mods/mm-origins-custom-<VERSION>.jar
PACKWIZ=/path/to/packwiz bash scripts/refresh.sh
```

Версия сборки — в `pack/pack.toml` и `pack/config/mm_pack_version.txt` (версия jar — `VERSION` в `build.py`).
Выпуск: старый jar из `pack/mods` убрать (`git rm`), после refresh — обновить страницу «Что нового» (`docs/whats-new-check.md`, W<n>).

## Формат данных

Повторяет эталон — arknights_skills 1.1.1 (`arkbranches`, `arkskills`) файл в файл:

- `data/mmcustom/origins/<подкласс>.json` — выбор в слое веток; слой `origins:branch_layers` дополняется (`replace: false`) — по записи на класс
  (`arkskills:vanguard`, `arkskills:guard`) с условием «выбран этот класс»;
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
  `origins/*.json` существуют, у каждой категории все пять файлов; и каждый JSON сил сверяется с индексом реальных кодеков
  Origins/Apoli (`tools/codec_index.py` → `codec_index.json`, проверяет `tools/validate_origins.py`): неизвестный тип, отсутствующее
  обязательное поле, незнакомое поле, неверный вид значения — ошибка сборки. Сборка падает, если что-то не так.
- Формы брать только из проверенных источников: `area_of_effect` ждёт `bientity_action` + `bientity_condition`; модификатор — объект
  `{operation, value[, resource]}`; `operation` у `change_resource` — только `add`/`set`; функции датапака — через `put_text` (сырой текст,
  не JSON); уровень прав для `execute_command` — из конфига Apoli на сервере (в JSON поля нет).
- Имена звуков ванили пишутся через точку: `minecraft:entity.wolf.howl` (а не `wolf_howl` и не `wolf_growl` — с такими сила
  грузится наполовину: «will only be partially loaded», поймано на стенде 30.12). Валидатор сверяет ванильные звуки по списку
  из `SoundEvents` (`python -I tools/codec_index.py --sounds <jar ванильного сервера>` — ключ `sounds` в индексе, у нас 1465);
  звуки модов не проверяются.
- Призыв волка `Summon`: ванилла при назначении владельца делает волка приручённым и перечитывает NBT (`TamableAnimal.readAdditionalSaveData`
  → `Wolf.setTame(true)`: максимум здоровья 20, текущее 20, урон 4), поэтому `Health` и `Attributes` в `summon` не работают.
  Владелец и характеристики задаёт `<функция>_wolf.mcfunction` от имени самого волка: `attribute … base set` после владельца
  (команда не перечитывает NBT), здоровье — мгновенным лечением (`4 << усилитель`), жизнь — отрицательным стартом `mm_sum`.
  Берётся ближайший волк без владельца (`nbt=!{Owner:[I;0,0,0,0]}`), чтобы не перекладывать чужой призыв.
- Самопроверка сверяет числа призывов в описаниях (ru/en) с функциями: здоровье, урон, срок жизни (стенд 30.12: в описании было
  40 здоровья и 60 с, по факту 20 и 30 с).
- Проверять призывы на пустом стенде можно только в тикающей чанке: в сборке включён `mixin.perf.remove_spawn_chunks` (ModernFix),
  без игроков точка спавна не тикает (эффекты и `HurtTime` стоят). Рабочая чанка — `forceload add 96 -32 111 -17` (аргументы — блоки,
  не чанки), существо ставить внутрь неё (`positioned 104 150 -24`): призванное по `~ ~ ~` с консоли оказывается на границе чанков.
  Серии команд — `rconseq.py` (одно подключение, `;;`, `sleep N`): отдельный запуск Python идёт 5–10 с, а волк живёт 30 с.
- Журнал сервера после обновления: `Data pack `mmcustom` loaded successfully!`, нет `Error loading power` / `Removed … missing powers` /
  `Failed to load function mmcustom:*`. Так были найдены ошибки batch 1 (`action_on_hit` ждал `entity_action`, ключи переводов без `.name`)
  и 1.0.3 (`set_total`, функции в JSON-кавычках). Датапак-заплатка поверх jar ошибку не скрывает: Apoli читает стек копий файла.
