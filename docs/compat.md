# Совместимость: журнал

Связка: **Minecraft 1.20.1 + Forge 47.4.26** (Java 17 или 21).
Проверка — `scripts/test-server.sh <папка>`: настоящий запуск выделенного сервера со всеми серверными модами.

## Решения по запрошенным модам

| Мод | Состояние на 1.20.1 Forge | Что сделали |
|---|---|---|
| Electroblob's Wizardry | Оригинал есть только для 1.12.2. На 1.20.1 есть **Electroblob's Wizardry Redux** — пересоздание с нуля (GPL-3.0), статус alpha, заклинания ещё добавляются | Взяли Redux |
| Lycanites Mobs | Официальная версия для 1.20.1 вышла 2026-08-01 (LGPL-3.0) | Взяли официальную |
| Galacticraft | Galacticraft Legacy — только 1.12.2. Galacticraft 5 — пре-альфа, только Fabric 1.21.1, без релиза. Официального порта на 1.20.1 Forge нет | Пока в сборке Ad Astra + Northstar Redux + Creating Space (ракеты, кислород, планеты). Порт Galacticraft — отдельный большой проект, см. ниже |
| Create: Northstar | Оригинал заброшен в 2024 г., собран под Create 0.5.1 и **роняет сервер** с Create 6 (`NoClassDefFoundError: MovementBehaviour`) | Заменили на **Northstar Redux** (MIT, поддерживается) + его дополнения |

## Найдено тестовыми запусками

1. Iron's Spells требует `playeranimator` и `irons_lib` (>=1.20.1-2, <1.20.1-3), Origins (apoli) — `caelus`,
   Originium Arts — `ldlib`. На Modrinth эти зависимости не объявлены — добавлены вручную.
2. Create: Northstar (оригинал) несовместим с Create 6 — заменён (см. выше).
3. Origin Furs (unofficial port) на выделенном сервере падает: в общей инициализации обращается к
   клиентскому классу `GeoObjectRenderer` из AzureLib. Это чисто визуальный мод (шерсть/уши origins),
   поэтому `origin-furs-unofficial-forge-port` и `arknights-furs` вручную помечены
   `side = "client"` (AzureLib остаётся на обеих сторонах — он нужен Cataclysm Spellbooks на сервере). **После `packwiz update` проверить, что пометка не слетела.**
   **Поток 5:** оба мода **убраны** — Origin Furs собран под AzureLib 2.x, а в сборке AzureLib 3.1 (см. «Проверка клиента», п. К3).
   **Поток 4b:** возвращены — Origin Furs портом `pack/mods/origin_visuals-1.0.5-mmport-client.jar` (К3); суффикс
   `-client.jar` — `fetch-mods.py` не кладёт такой jar на сервер (замена пометки `side = "client"`).
4. Lycanites Mobs 0.1.0-alpha: в jar нет `lycanitesmobs.refmap.json`, хотя конфиг миксинов на него ссылается —
   миксины к ванильным классам (`StructureAccessor`, `ReloadCommandMixin`, клиентский `LightTextureMixin`) в
   настоящей игре не применялись (`/reload` не перечитывал данные Lycanites, на клиенте ломался эффект освещения).
   **Патч:** `patches/lycanites-refmap` — маленькая библиотека (GAMELIBRARY) с этим refmap (имена → SRG из
   маппингов 1.20.1), сам мод (120 МБ) не трогаем. Проверено: предупреждение `Mixin apply failed` исчезло,
   миксины применяются. Когда автор выпустит исправленный jar — убрать `pack/mods/lycanites-refmap-fix-*.jar`.
5. Create: Northstar - Structures 1.0.0 (MIT) — совместимой версии под Forge 1.20.1 нет (на 2026-10-10 последний
   Forge-релиз 1.0.0). Аддон переопределяет 7 лунных биомов Northstar копиями под старый Northstar:
   фичи `northstar:moon_<камень>_blob` в Redux 0.6 переименованы в `moon_blob_<камень>` — мир не создавался
   (`Unbound values in registry ... placed_feature`). **Патч:** `patches/northstar_structures_fix.py <папка с jar>`
   собирает биомы заново (основа — биом Redux: спавны, эффекты; фичи — аддона, имена переведены; добавлены
   фичи Redux, которых у аддона нет, кроме старых `moon_crater*`) и разрешает кратеры на Луне Ad Astra
   (`ad_astra:lunar_wastelands`, дно/вал — песок и камень Луны Ad Astra) — туда летают ракеты сборки.
   → `pack/kubejs/data/northstar/worldgen/biome`, `pack/kubejs/data/northstar_structures`. Мод возвращён.
   Проверено (`scripts/tests/northstar_structures_commands.txt`): мир создаётся, `locate structure` находит
   малый и старый большой кратер на `ad_astra:moon` и кратер на `northstar:moon`, ошибок генерации нет.
   После обновления аддона или Northstar перезапустить скрипт (или удалить патч, если автор исправил).
6. Canary × Valkyrien Skies: миксин Canary `ai.poi.PoiManagerMixin` перезаписывает
   `PoiManager.getInRange`, после чего миксин VS `feature.poi.MixinPOIManager` не может встроиться —
   сервер падает при создании мира. Фикс: `pack/config/canary.properties` → `mixin.ai.poi=false`
   (отключена одна оптимизация, остальные работают).
7. Iron's Spells 1.20.1-3.16.3 поставляет таблицы добычи `chests/catacombs/crypt_loot` и
   `chests/citadel/citadel_tomes` в формате 1.21 (`"value"` вместо `"name"`, функция
   `set_written_book_pages`) — на 1.20.1 они не загружаются, сундуки пустые. **Патч:**
   `patches/irons_loot_1_20_1.py` переписывает их в формат 1.20.1 → `pack/kubejs/data/...`
   (KubeJS перекрывает данные модов). Проверено командой `/loot spawn`: книги и добыча выпадают.
   После обновления Iron's Spells перезапустить скрипт или удалить патч, если автор исправил.
8. Serene Seasons Plus требует библиотеку GabouLibs, которую автор удалил отовсюду (ни Modrinth, ни
   CurseForge). **Патч:** своя замена `patches/gaboulibs-shim` — 7 классов с тем же API (снежные бури,
   защита от двойной инициализации, совместимость с Project Atmosphere), восстановлены по декомпиляции
   SS+. Собирается `patches/gaboulibs-shim/build.sh <тестовый сервер>` → `pack/mods/gaboulibs-shim-1.0.0.jar`
   (FMLModType: GAMELIBRARY). Включено накопление снега (`pack/config/sereneseasonsplus-common.toml`).
   Проверено: зима + дождь → буря записана в `ssp_snow_history.dat`.
   Замечание: первая смена сезона командой `/season set` после запуска сервера не шлёт событие
   (особенность Serene Seasons) — при естественной смене сезонов не мешает.
9. Шум в логе сервера — разобран (поток 4), проверено `scripts/tests/noisecheck.js`:
   - **Теги со ссылками на отсутствующие предметы выбрасывались целиком** (это не шум, а потеря данных):
     `farmersdelight:snacks/sweets`, `diet:sugars` (мороженое и торты Twilight Delight, которые мод не
     регистрирует), `aether_redux:swet_jelly` (Aether Genesis), `forge:nuggets/reinforced_copper`,
     `aether_villages:collections/ancient_aether_biomes`. `pack/kubejs/server_scripts/missing_mod_refs.js`
     убирает только недостающие ссылки; список генерирует `scripts/missing_tag_refs.py <latest.log>` —
     после обновления модов прогнать сервер и запустить его снова. Теперь в тегах 20/18/25/3 предмета.
   - Рецепты для отсутствующих модов (результат пустой): `ancient_aether:ancient_rune`,
     `aether_redux:genesis_dark_gummy_swet`, три шаблона `aether_treasure_reforging`, плюс опечатка Cataclysm
     `azure_seastone_brick_stair_from_stonecutting` (дубль правильного `..._stairs_...`) — отключены
     условием `forge:false` в `pack/kubejs/data/*/recipes`.
   - `cataclysm_spellbooks:extended_(death_)laser_beam has no attributes` (368 строк): мод регистрирует лучи
     с категорией `MONSTER` — они ещё и занимали лимит враждебных мобов. `mods-src/mm-compat` 0.2.0 ставит
     им `MISC` → 0 строк.
   - Силы `arks:*/thought` рас Arknights (в оригинале — атрибут `the_massestravels:thought_load_limit` из закрытого мода
     The Masses Travels; его преемник — Sarkaz's Furnace Side Fables, пакет `com.zhixu.themassestravels`):
     переопределены в `pack/kubejs/data/arks/powers/{human,sarkaz,sarkaz_nephesh}/thought.json` (`loading_priority` 10) —
     дают `sarkazs_furnace_side_fables:thought_load_limit` (+7 / +7 / +17), то есть поднимают предел «нагрузки мысли»
     Sarkaz (`ThoughtLoadService.getFinalLoadLimit` = 18 + атрибут + …; см. `docs/encyclopedia/arknights/mind-storm.md`).
     Модификатор ставит и снимает Origins вместе с силой, двойного учёта нет. Пустой атрибут `the_massestravels:*` из
     `mm-compat` остаётся (безвредно, на него больше ничто не ссылается). Поток 48, 2026-10-19, `scripts/tests/racethought.js`:
     без расы предел 18; `arks:human` 25; `arks:sarkaz_lich` (сила `arks:sarkaz/thought`) 25; `arks:sarkaz_nephesh` 35;
     после смены расы на `origins:empty` — 18; `arks:feline` (без силы) 18. Ошибок загрузки сил в логе нет.
   - Остаётся (безвредно): KubeJS не разбирает `deeperdarker:resonarium_*_smithing` (шаблон намеренно пустой)
     и `northstar:electrolysis/*` — рецепты загружает ванилла, они работают; попытки модов загрузить
     клиентские классы на сервере (`RuntimeDistCleaner`); внутренний миксин Valkyrien Skies
     `MixinVibrationSystemTicker`; Lycanites пишет «getEntityType() registry lookup failed» для 9 существ
     (alpha-версия мода).
10. После падения загрузки сторонние потоки держат JVM живой, сервер «висит» без вывода.
   `test-server.sh` теперь это распознаёт.
11. Legendary Survival Overhaul × Serene Seasons (+ Serene Seasons Plus): связка встроена в сам LSO
   (`[temperature.integration.serene-seasons]`, включена по умолчанию), патч не нужен. Проверено
   `scripts/tests/seasontemp.js` + `season_commands.txt`: у точки появления (тёмный лес, полдень) вклад
   сезона в температуру мира — середина лета +8, осени +1.5, зимы −9.5, весны −1.5 (итог 22 / 15.5 / 4.5 / 12.5).
   Serene Seasons Plus температуру не трогает (только снег/бури и длина дня).
12. `.gitignore` с правилом `world*/` скрывал все папки `worldgen/`: размещения руд из `patches/ore_crossgen.py`
   (`pack/kubejs/data/mm_space/worldgen`) не попали в git, и на чистой копии мир не создавался
   (`Unbound values ... mm_space:*`). Правило сделано корневым (`/world*/`), данные добавлены.
13. **Битый мод-файл выключает все моды.** Zombie Have Ears 1.1.2 (дополнение к голосовому чату) объявляет
   зависимость без поля `mandatory` (формат NeoForge) — Forge 47 пишет «not a valid mod file», «Mods loaded
   with 1 warnings» и запускает сервер **без единого мода** (а `Done` в логе есть). Исправлено перепаковкой (п. 14);
   `test-server.sh` теперь считает предупреждения загрузки модов провалом.

14. **Порты чужих jar под наши версии зависимостей** (поток 4, по задачам потока 3; правка ARR-модов разрешена —
   см. CLAUDE.md, «Назначение и лицензии»; авторство указано в `source.txt` и переходниках).
   Инструменты: `scripts/linkcheck/linkcheck.sh <jar> <тестовый сервер>` — без запуска показывает, какие классы,
   методы и поля других модов jar использует, а их нет (в т.ч. в лямбдах и унаследованных методах; классы
   клиента и методы, которые Forge добавляет в классы Minecraft, на сервере не проверить). `scripts/jarport/JarPort.java`
   — переписывает ссылки в байткоде по правилам (`class`, `field`, `factory`, `call`/`scall`, `bridge`, `ownerinit`)
   и добавляет классы-переходники из `mods-src/jar-ports`. Сборка порта: `patches/jar-ports/build.sh <мод> <сервер>`
   → `pack/mods/*-mmport.jar` (оригинал качается по ссылке с проверкой хеша).
   - **CBC: Nuclear 2.1.1** (MIT): `CBCBuilderTransformers.safeNbt()` в CBC 5.11 есть, а его Forge-реализацию удалили —
     возвращён тег `create:safe_nbt` (как в CBC 1.20); `explosivePower()` разделён на урон блокам/существам —
     размер ядерного взрыва считается от урона блокам.
   - **Alshanex's Familiars 1.20.1_v1.1.2** (ARR, под Iron's Spells ~3.4): переходники `SimpleAttributeCurio`,
     `KeyState`, `OwnerGetter` (теперь `Supplier<Entity>` с мостом), владелец призыва `getSummoner()` — мост к
     `Entity`, таймеры призыва убраны, `SyncedSpellData` с `HolderLookup`, Oakskin — прежняя формула. Рецепт котла
     алхимика (Iron's 3.16 варит только жидкости) заменён крафтом: 2 зелья яда + клык паука → флакон яда.
   - **T.O Magic 'n Extras 6.3.0** (ARR, под Cataclysm 3.16): частицы `*Data` → record'ы `Options` (у `CircleLightning`
     размер 0.1 как у Cataclysm, у `Ring` цвет 0..1 → 0..255), `Boltstrike_Entity` → `Bolt_strike_Entity`,
     `Dungeon_Eye.DungeonEyeItem` → `items.DungeonEyeItem`, лазер — направление `Vec3`, ракета Харбингера — тип +
     владелец, `CMConfig.HarbingerHealingMultiplier` → `Harbinger.LifeSteal`, поджог лазерами — как было (true),
     частица `SANDSTORM` (в 3.31 не регистрируется) → `minecraft:white_ash`. Требует Apothic Attributes + Placebo
     (добавлены). Три тега T.O ссылаются на убранных существ Cataclysm — чистятся `missing_mod_refs.js`.
   - **Zombie Have Ears 1.1.2** (поток 2, ARR): `mods.toml` в формате NeoForge → перепакован `patches/zombie-have-ears/build.sh`
     (код не тронут, добавлен `pack.mcmeta`) → `pack/mods/zombiehaveears-1.1.2-forgefix.jar` (см. п. 13).
     Проверено вместе с Simple Voice Chat 2.6.24: плагин регистрируется, моды грузятся.
   Проверено (`scripts/tests/ports_commands.txt` + `portcheck.js`): сервер стартует, «разъярённый» Dead King и
   питомцы Familiars (друид, некромант, бард) появляются и живут, ядерный снаряд ставится, предметы и рецепт-замена
   на месте, ни одного NoSuchMethod/NoClassDef/AbstractMethod в логе. Клиентскую часть (частицы, клавиша KeyState,
   рендер) — проверить в потоке 5.
   - **Cataclysm: Spellbooks 1.2.9** (Ace The Eldritch King & StarOcean, MIT; под Cataclysm 3.1x; задача 9 из потока 5,
     К4): частицы `RingData` → `RingParticleOptions` (цвет 0..1 → 0..255), `LightTrail`/`Storm`/`TrackLightning`
     `OrbData` → `Options/*` (те же конструкторы), `Ancient_Remnant_Rework_Renderer` → `Ancient_Remnant_Renderer`
     (слой и модель те же), ракета Иссушителя — направление `Vec3`, `causeLaserDamage(Entity, Entity)`,
     `setSleep` Древнего Остатка (в 3.31 его нет: Остаток «спит», пока на нём нет ожерелья) → фантому из Thoth's
     Witness ставится ожерелье. `azurelib` теперь отдельной строкой в modlist (раньше подтягивался packwiz'ом).
     linkcheck чистый, кроме `Ancient_Remnant_Rework_Model.renderToBuffer` — унаследован от `HierarchicalModel`
     (клиентского jar на сервере нет). Проверено `scripts/tests/sbcastcheck.js` (10/10): Gravitational Pull,
     Thoth's Witness, Aerial Assault, Parting Shot, Cryopiercer, Scorched Earth, Laserbolt кастуются фейковым игроком
     без исключений, залп Aerial Assault создаёт `cataclysm:wither_missile`, фантом Остатка призывается и не спит,
     эффекты Cursed Frenzy и King's Wrath тикают; клиент со всей сборкой (вместе с магией из PR #15, 235 модов на
     сервере) — до главного меню. Вход клиента на тестовый сервер с портом **не проверен**: сервер (6 ГБ) и клиент
     (5 ГБ) вместе выбили лимит памяти контейнера — OOM убил обоих, swap от этого не спасает.
   - **Arknights_Weapon 1.5.6** (MCreator, AFL 3.0; задача из ревью PR #2): `RiseProcedure` на каждом
     `EntityJoinLevelEvent` ставила не-игрокам базу `max_health` = текущий максимум × 2; событие приходит и при загрузке
     чанка — здоровье росло вдвое при каждой подгрузке. Других вызовов у процедуры нет — отключена (`AkWeaponPort.noRise`).
     Проверено `scripts/tests/mobhealth_commands.txt` (моб в чанке x=2000, выгрузка и загрузка чанка): оригинал — зомби
     20→40→80, разбойник 24→48→96; порт — 20/24 и после перезагрузки.
   - **Apothic Attributes** (зависимость T.O) меняет формулы брони и защиты во всей игре (`config/attributeslib.cfg`,
     `combat_rules`): малая броня поглощает больше (зомби с бронёй 2 получает ×0.83 вместо ×0.98). Из-за этого в
     `castcheck.js` поправлен порог метки жертвы (сама метка работает: урон ×1.6). **Решено (2026-10-11):**
     смешанный вариант в `pack/config/attributeslib.cfg` — броня по Apothic (`a/(a+броня)`, броня выше 20 не упирается
     в потолок 80%), защита-зачарование по ванилле (`1 - min(0.04·очки, 0.8)` вместо `0.025`/`0.85`). Расчёт урона
     (ваниль / Apothic / смешанный): босс 30 по незериту + Защита IV — 4.75 / 7.71 / 4.63; босс 50 — 10.8 / 16.7 / 10.0;
     моб 10 по алмазу + Защита IV — 1.08 / 2.00 / 1.20; зомби 3 по коже — 2.34 / 1.76 / 1.76. С Apothic по умолчанию
     конец игры почти вдвое тяжелее, чем рассчитывали авторы боссов (Защита IV ×4 срезала бы 40% вместо 64%).
     Проверено `scripts/tests/armor_commands.txt`: зомби в алмазе с Защитой IV после удара 10 — 18.875 HP (как в расчёте).
15. **Superb Warfare × Valkyrien Skies.** Superb VS не нужен: Superb Warfare 0.8.9+ сам трассирует снаряды по
   кораблям VS (`compat/valkyrienskies`), и с VS 2.4.11 это работает. Но в попадании по кораблю он ставит не блок
   корабля (тот живёт на «верфи» VS), а точку вылета — снаряд останавливается правильно, а эффекты по блоку
   (стекло, урон блоку, частицы) уходят в воздух. `mods-src/mm-compat` 0.3.0 (миксин `SbwShipHitMixin`) подставляет
   блок корабля из ванильной трассировки VS. Проверено `scripts/tests/vshitcheck.js`: корабль 3×3 из железа на
   высоте 200, луч через него — попадание в `iron_block` на верфи VS.
16. **Create: Eureka!** (CurseForge) — не датапак, а сборка из 134 модов (Forge 47.2.0, 2024) с одними конфигами;
   переносить нечего. Список модов — материал для потока 3.

### Дополнения, волна 2 (поток 3)
Пачка 1 — измерения: Ancient Aether, Aether's Delight, Protect Your Moa, Treasure Reforging, Enhanced Extinguishing,
Aether Emissivity (клиент), Umbral Skies (TF × Aether), TF Dungeons & Villages, TF Lost Blocks, TF Bosses Resurrection,
Twilight Cave Fix (сервер), Create Blue Skies Compat, Blue Skies Tweaks, Farmer's Cutting: Blue Skies,
Blue Skies Gravestones Compat (сервер), Undergarden Delight, Deeper and Darker: Spellbooks, Deeper and Darker → Cataclysm,
Dungeons and Villages: Deeper and Darker, Create: Alex's Caves Compat. Сервер — `Done`.
- CBC: Nuclear 2.1.1 (и все прежние версии) — `NoSuchMethodError CBCBuilderTransformersImpl.safeNbt()` с
  Create Big Cannons 5.11.4, мод не грузится. Отключён (задача в потоке 4).
- Create: Alex's Caves Compat: часть рецептов и тегов для Create: New Age (его нет в сборке) не загружается — некритично.
- При добавлении с CurseForge packwiz перезаписывает уже стоящие зависимости (Aether, Structure Gel) CF-метаданными —
  такие изменения откатывать (`git checkout pack/mods/<мод>.pw.toml`).
- Almost Unified: новые моды не дают предметов в объединяемые теги; изменений не нужно.

Пачка 2 — мобы и боссы: Lycanite Delight, Lycanites Kin, Mowzie's Cataclysm, GTBC's Geomancy Plus (Iron's Spells ×
Mowzie's, + GTBC's SpellLib), Alex's Delight, Alex's Mobs Interaction, Capsid Fix, Cinematic Cataclysm (+ FDLib),
Loot Integrations: Cataclysm (+ Loot Integrations). Сервер — `Done`.
- Loot Integrations требует **Cupboard** (`>=1.20.1-1.5`, только CurseForge), не объявленную в зависимостях — добавлена.
  На Modrinth slug `cupboard` занят другим модом (Aesthetic Storage) — брать только `cf cupboard`.
- Integrated Mowzie's Mobs не добавлен: обязательные зависимости Quark, Supplementaries, Amendments.
- В логе только `gtbcs_geomancy_plus:chests/test` (тестовая таблица добычи автора) — некритично. Almost Unified — без изменений.

Пачка 3 — магия: Ars Elemental, Too Many Glyphs, Ars Technica (Ars × Create), Ars Instrumentum, Ars Controle,
Ars Artifice, Iron's Recipe Additions, Botanical Machinery, ExtraBotany (+ Event Wrapper), Create: Mechanical Botania,
Create: Occult Engineering, Occultism Ritual Satchel, Animus (Blood Magic). Сервер — `Done`.
- T.O Magic 'n Extras 6.3.0 — `NoClassDefFoundError: cataclysm/items/Dungeon_Eye/DungeonEyeItem` (класс убран в
  Cataclysm 3.31). Отключён; откатывать Cataclysm нельзя — на неё завязаны другие связки.
- Alshanex's Familiars 1.1.2 — `NoClassDefFoundError: ironsspellbooks/item/curios/SimpleAttributeCurio` (старый API
  Iron's Spells). Отключён.
- Botanical Machinery Extra не добавлен: обязательная зависимость Applied Energistics 2.
- В логе: книга Patchouli `ars_controle` не загружается (у Ars Nouveau 4.12 своя документация) и тег
  `hexcasting:dusts/amethyst` от Ars Technica (Hexcasting нет) — некритично.
- Almost Unified: Occult Engineering даёт `forge:dusts/zinc` и `forge:dusts/brass` — единственный поставщик, объединять
  не с чем. Изменений не нужно.

Пачка 4 — оружие, VS, Arknights: TaCZ addon, Enchanted Arsenal, Create: Precise Manufacturing, ArsArms, IronsArms,
Curios For Ammo Box, CBC: Advanced Technologies, Valkyrien Sails, VS Tournament Reforged, Gathering Torches Become Sunlight,
Arknights Weapon, Sarkaz's Furnace Side Fables. Сервер — `Done`.
- Arknights Weapon в оригинале удваивал здоровье всех мобов при каждой загрузке чанка — в сборке вместо него порт
  потока 4 без `RiseProcedure` (п. 14); CBC: Nuclear, T.O Magic 'n Extras, Alshanex's Familiars — тоже порты (п. 14),
  Superb VS не нужен (п. 15).
- Superb VS 1.0.0-beta (связка Superb Warfare × VS) собрана под VS 2.3: с VS 2.4.11 падает загрузка Superb Warfare
  (`MixinApplyError superbvs.mixins.json:ProjectileEntityMixin`, нет `ShipWorldCore`). Отключена, задача — поток 4.
- VS Tournament 1.1.0-beta (2024) — `NoClassDefFoundError VSConfigClass` с VS 2.4. Заменён на **VS Tournament Reforged**.
- SBW Vintage Vehicle Pack 0.2.1 требует ровно `superbwarfare 0.8.9` (у нас 0.8.9.2) и `snassets_particles`. Отключён.
- Create: Eureka! — датапак, не мод; отложен (задача — поток 4).
- CBC: Advanced Technologies: 4 таблицы добычи на несуществующие блоки литейных форм — некритично.
- Almost Unified: новые моды не дают предметов в объединяемые теги.

Пачка 5 — техника и удобство: Mekanism: More Machine, Mekanism Covers, Mekanism Curios, Just Enough Mekanism
Multiblocks (клиент), Sophisticated Backpacks Create Integration, Gravestone x Curios API Compat (+ BaguetteLib; сервер),
Xaero's Minimap & World Map — Waystones Compatibility, Jade Addons, Legendary Survival Addon (Create × LSO). Сервер — `Done`.
- More Backpack Upgrades 1.0.2 требует Refined Storage (`Mod mobackup requires refinedstorage`) — не добавлен.
- Mekanism: More Machine: 75 таблиц добычи на фабрики, которые регистрируются только с другими аддонами Mekanism
  (предметов `mekmm:*_factory` нет) — некритично.
- Almost Unified: новые моды не дают предметов в объединяемые теги.

Пачка 6 — моды с крупными зависимостями (одобрено пользователем): Integrated Mowzie's Mobs (+ Quark, Supplementaries,
Amendments, Integrated API, Integrated Patches), Botanical Machinery Extra (+ Applied Energistics 2),
More Backpack Upgrades (+ Refined Storage). Сервер — `Done`, новый мир создаётся, ошибок от новых модов в логе нет.
- Не объявлены как зависимости на Modrinth (найдены запуском), добавлены вручную: **Refined Storage** (More Backpack
  Upgrades), **GuideME** `[20.1.7, 20.2)` (AE2), **Moonlight Lib** (Supplementaries, Amendments), **Zeta** `[1.0-28, 2.0)` (Quark).
- Almost Unified: Quark кладёт `quark:charcoal_block` в `forge:storage_blocks/charcoal` вместе с `mekanism:block_charcoal` —
  по приоритету остаётся блок Mekanism. `hardrefs.py`: по имени на блок Quark ссылается только его собственный рецепт
  распаковки (у Mekanism есть свой) — конфиг менять не нужно. AE2 (истинный кварц, флюикс) и Supplementaries (пепел)
  дают только новые материалы.

## Голосовой чат (Simple Voice Chat 2.6.24)
Состав (раздел «Удобство и мультиплеер» в `pack/modlist.txt`):
| Мод | Сторона | Что даёт |
|---|---|---|
| Simple Voice Chat | both | голос по близости, группы; сервер слушает **UDP 24454** |
| Simple Radio (+ Lexiconfig) | both | рации, радио, микрофоны/динамики; связки с Create, Valkyrien Skies, Curios, Vibrative Voice включились сами |
| Sound Physics Remastered | client | реверберация и заглушение звуков и голосов стенами |
| Talking Heads, Let Them Talk | client | анимация говорящего, приглушение музыки при речи (VoiceChatProfiles убран — К2 «Проверки клиента») |
| Vibrative Voice | both | голос — вибрация для скалк-сенсоров/Хранителя (в одиночке — через встроенный сервер, см. «Моды side=server и одиночная игра») |
| VC Admin, SimpleVoiceChat Broadcast | server | модерация групп и вещание на всех для OP |

| Voice Chat Interaction, AudioPlayer, Enhanced Groups (+ Admiral) | both | **свой порт на Forge** (`mods-src/voicechat-addons`): голос будит скалк, свои звуки на пластинках/рогах/нотных блоках/головах, постоянные и авто-группы |

Voice Chat Interaction, AudioPlayer и Enhanced Groups Max Henkel выпускает только под Fabric — перенесены на
Forge в одном jar `pack/mods/voicechat-addons-forge-*.jar` (подробности и авторство — `mods-src/voicechat-addons/README.md`).
Проверено на сервере: SVC регистрирует плагины `vcinteraction`, `audioplayer`, `enhancedgroups`; все 6 миксинов
AudioPlayer применились; `/audioplayer serverfile` принимает mp3 и wav, `/audioplayer play` проигрывает через SVC
(Opus/LAME инициализированы); веб-загрузка (`run_web_server=true`) отдаёт страницу на :8080; `/persistentgroup add`
создаёт группу; `scripts/tests/voicecheck.js` — событие `vcinteraction:voice` есть, частота 7, в тегах
`vibrations` и `warden_can_listen`. Simple Radio сам включил связку с AudioPlayer.
Голос как вибрацию умеют два мода — Voice Chat Interaction и Vibrative Voice. Оставлен **Vibrative Voice**: родная
Forge-сборка от автора (порт VCI в игре с голосом не проверен), связка с рациями Simple Radio, пороги слабой/сильной
вибрации, учёт шёпота и приседания. Voice Chat Interaction выключен опцией порта `enabled=false`
(`pack/config/vcinteraction/vcinteraction.properties`; мод загружен, событие зарегистрировано, микрофон не слушает). Не проверено без клиента: настоящий голос → сенсор, загрузка через браузер (нужен токен игрока).
Ошибка «Failed to load persistent groups» при первом запуске — так у оригинала, файла ещё нет.
Не взяты: связки с модами, которых нет в сборке (CPM, Figura, Plasmo Voice).
Серверные моды проверены на отсутствие своих сетевых каналов — клиенту без них подключаться можно.
Sound Physics на Modrinth помечен `client_only_server_optional` — packwiz ставит `both`, исправлено на `client`.
Тест: SVC загрузил 3 плагина (vibrativevoice, simplevoicechat_broadcast, simpleradio), `Voice chat server
started at port 24454`. Конфиг сервера — `pack/config/voicechat/voicechat-server.properties` (по умолчанию;
`voice_host` — для туннеля playit.gg, см. `docs/hosting.md`).

## Экспорт сборки
`scripts/export-pack.sh` → `dist/`: `.mrpack` (packwiz modrinth export; моды `side=server` в индексе с
`env.client=unsupported`, Twilight Forest с CurseForge и свои jar — в `overrides/`) и `*-server.zip`
(моды both+server, config, kubejs, установщик Forge, `start.sh`/`start.bat`). Серверный пакет проверен:
распаковка → `start.sh` ставит Forge, просит EULA → `Done (114 s)`, голосовой сервер поднят.
Клиентский `.mrpack` в лаунчере пока не проверен (поток 5). `pack/modlist.txt` исключён из раздачи
(`pack/.packwizignore`).

## Объединение дублей (Almost Unified)
Один ресурс — один предмет: `pack/config/almostunified/unify.json`. Приоритет модов:
minecraft → kubejs → create → mekanism → createaddition → ad_astra → northstar. Например, вся сталь
(Ad Astra, Create Big Cannons, Mekanism, Superb Warfare) выдаётся как `mekanism:ingot_steel`, свинец —
Mekanism, листы — Create. Не объединяются (`ignoredItems`): уран Alex's Caves (своя механика радиации),
изумруд Caerula Arbor и никелевая руда Creating Space (у них ошибочные теги).
Генерация серебра и свинца Superb Warfare в Верхнем мире отключена (дубль Occultism/Mekanism):
`pack/kubejs/data/superbwarfare/forge/biome_modifier/`. Проверка рецептов, завязанных на конкретный
предмет: `scripts/hardrefs.py`.

## Одна Солнечная система (Ad Astra + Northstar + Creating Space)
Планеты и орбиты — **только Ad Astra**; ракеты — **только Northstar и Creating Space** (строятся из блоков,
требуют расчёта тяги/топлива/Δv, планеты Northstar открываются телескопом). Простые крафтовые ракеты Ad Astra
убраны: `pack/kubejs/server_scripts/space_rockets.js` (рецепты ракет T1–T4, верстак NASA и его автоматическая
версия из Giselle Addon, конус, стабилизаторы, стартовая площадка) и `client_scripts/space_rockets.js` (скрыты в
JEI). Двигатели и баки Ad Astra оставлены — из них делаются реактивный костюм и ровер.

Генераторы данных (берут исходные файлы из jar):
- `patches/space_unify.py` → маршруты: `planet_dimension` Northstar и `rocket_accessible_dimension`
  Creating Space ведут в `ad_astra:*`; старые узлы Creating Space пустые. Добавлены: орбита Луны для Northstar;
  Меркурий и Глацио (межзвёздный перелёт, самый дорогой по Δv) для Creating Space; исправлена гравитация Венеры
  у Creating Space (было 1.6 → 8.87).
  **Гравитация** — реальная, от Northstar (по ней он считает тягу ракет); у Ad Astra на тех же планетах и
  орбитах — нейтральная, иначе миксины двух модов перемножили бы её. Глацио — гравитация Ad Astra.
  **Кислород** — система Ad Astra. Скафандры Northstar и Creating Space в ней работают через мод
  `mods-src/mm-compat`: Ad Astra считает, что существо дышит, пока в баллоне скафандра есть воздух, и воздух
  тратится 1 ед./с (как в самих модах). Пустой баллон — удушье.
  **Температура** — Northstar сохраняет свою (на ней работают его машины); скафандры связаны тегами.
- `patches/ore_crossgen.py` → ресурсы Northstar и Creating Space на планетах Ad Astra (см. ниже в журнале).

Проверено на сервере (`scripts/tests/`): `gravitycheck.js` (Луна 1.6, Марс 3.71, Венера 8.87, Меркурий 3.7,
орбиты 0 — Northstar; у Ad Astra множитель 1; Глацио 0.38 — Ad Astra), `routecheck.js`, `rocketcheck.js`
(рецептов ракет Ad Astra нет, детали ракет Northstar/CS есть), `oxygen_commands.txt` (моб в полном скафандре
Northstar/CS выживает на Луне, воздух тратится ~1/с; при 5 ед. воздуха — через 5 с удушье и гибель),
`spacecheck.js` (руды на планетах).

## Galacticraft Revival (свой мод, порт GC)
`pack/mods/galacticraft-revival-0.1.0.jar` из `mods-src/galacticraft-revival`, сторона both, зависит только от Ad Astra.
Лунный данж GC с боссом в `ad_astra:moon`; мобы данжа в тегах кислорода/температуры Ad Astra и Northstar.
Проверено на полной сборке в новом мире (2026-10-10): `Done`, `scripts/tests/gcdungeon.js` 12/12, castcheck 69/69.
Ванильный `/locate` в сборке асинхронный (Async Locator) — результат команды всегда 0, ответ приходит позже.
План и ход работ — `docs/galacticraft.md`.

## Falling Tree (поток 18)
Falling Tree 1.20.1-4.3.4 (RakSrinaNa, LGPL-3.0; Modrinth `fallingtree`, сторона `both`): срубленное дерево падает целиком.
- Конфиг `pack/config/fallingtree.json` (файл мода; в нём всё, что не перечислено ниже, — значения по умолчанию):
  `trees.breakMode = FALL_BLOCK`, `sneakMode = SNEAK_DISABLE` (присед = рубить по одному блоку),
  `tools.damageMultiplicand = 1` (1 прочности за бревно), `tools.preserve = true`, `tools.forceToolUsage = true`,
  `trees.maxSize = 300`, `trees.maxSizeAction = ABORT` (дерево больше 300 брёвен — рубится один блок).
- Миксин `FallingTreeDamageMixin` (`mods-src/mm-compat`, необязательный, `@Pseudo`): при `preserve = true` Falling Tree сам рубит
  столько брёвен, на сколько хватает прочности. Миксин в конце конструктора `ToolDamageHandler` бросает то же
  `BreakTreeTooBigException`, что мод бросает при превышении maxSize, если прочности не хватает на все брёвна дерева
  (с `preserve` — так, чтобы топор не сломался на последнем бревне). `TreeHandler` ловит его и отвечает `TREE_TOO_BIG_BREAK`
  (`cancel = false`) — событие не отменяется, игра ломает один блок. Исключение летит одинаково из всех трёх обработчиков
  (Instantaneous, FallingAnimation, ShiftDown): все создают `ToolDamageHandler` и пропускают исключение наверх.
  Параметры конструктора (javap): `int` №1 — число брёвен дерева (`Tree.getBreakableCount`), `int` №2 — `maxSize`.
- Широкие стволы 2×2 не трогали (решение владельца).
- Тест `scripts/tests/fallingtree.js` (фейковый игрок Forge, `ServerPlayerGameMode.destroyBlock`, железный топор 250 прочности;
  запускать в чистом мире — брёвна прошлых прогонов остаются в мире и попадают в дерево). Результат на чистом мире, `Done`:
  полная прочность (6 брёвен) — дерево целиком, −6 прочности; осталось 3 прочности — один блок (−1: 247 → 248);
  присед — один блок; куб 384 бревна — один блок; осталось 7 на 6 брёвен — целиком, топор остаётся с 1; осталось 6 на 6 — один блок.
  Не проверено: игра живым игроком и реальные деревья (листва `persistent=false` проверена справочно — тоже −6),
  мод Falling Tree без миксина-цели (запуск без мода), клиент.
## Проверка клиента (поток 5, 2026-10-11)
Клиент запускался в облаке: `scripts/test-client.sh` — Forge через portablemc, моды из `.mrpack` так же, как
ставит Prism (только `env.client != unsupported` + `overrides/`), Xvfb + Mesa llvmpipe (OpenGL 4.5), без звука.
Тестовый сервер — `scripts/test-server.sh`, затем вход с клиента. Скриншоты — `docs/client-check/`.
Стороны: в `.mrpack` 7 серверных модов помечены `env.client = unsupported`, 11 клиентских — `env.server =
unsupported`; в серверном zip клиентских нет. Совпадает с `side` в `pack/mods/*.pw.toml`.

Найдено (до исправлений клиент **не доходил до меню** ни разу):
- К1. **ImmediatelyFast 1.2.7+1.20.2 × Oculus 1.8.0** — Oculus 1.8 переименовал пакеты Iris
  (`net.coderbot.iris` → `net.irisshaders.iris`), IF не находит `ImmediateState` и вызывает `System.exit(-1)`:
  игра закрывается сразу после создания окна **без краш-репорта** (найдено агентом `scripts/clienttest/ExitTrace.java`).
  **Исправлено:** IF обновлён до 1.5.5+1.20.4-forge (знает оба пакета; mods.toml: minecraft [1.20,1.20.4], forge [46,)).
  `packwiz update` сам его не обновляет («inconsistent between latest version number and newest release date») —
  при обновлениях не откатывать на 1.2.7.
- К2. **VoiceChatProfiles 1.0.1 (1.20.1 Forge)** — диапазон `voicechat [2.6.0,)` против версии
  `1.20.1-2.6.24` (по Maven 1 < 2: «Missing mandatory dependencies»), а после правки диапазона — вылет на первом
  тике меню: `NoSuchMethodError KeyMapping.consumeClick()` — jar не перемаплен в SRG (имена Mojang).
  Исправленной версии нет. **Убран** из сборки (клиентская мелочь, в `modlist.txt` закомментирован).
- К3. **Origin Furs (`origin_visuals` 1.0.5) × AzureLib 3.1** — миксины Origin Furs используют старый API
  (`mod.azure.azurelib.model.GeoModel`, `cache.object.GeoBone`, `core.animation.*`, `renderer.GeoObjectRenderer`),
  которого нет в AzureLib 3.1.x; а Cataclysm Spellbooks 1.2.9 требует новый API (`AzAnimator`, `AzArmorRenderer`…),
  которого нет в 3.0.27. Ни одна версия AzureLib (проверены 3.0.27, 3.1.0/3/4/6/10/20) не подходит обоим.
  Миксин падает → «broken mod state» → вылет. **Убраны** Origin Furs и Arknights Furs (обе только клиентские,
  на сервер и реестры не влияют). Вернуть можно портом (задача потоку 4): переходник старого API AzureLib
  внутри jar Origin Furs (`scripts/jarport`) или собрать Origin Furs под AzureLib 3.
  **Решено портом (поток 4b):** готовой версии под AzureLib 3.x нет (Modrinth: Origin Furs 1.0.5 от 2024-10,
  Arknights Furs 1.0.2). В AzureLib 3.1 старого API нет целиком (GeoModel/GeoBone/GeoObjectRenderer/анимации заменены
  Az*-рендером), поэтому не переходники, а **встроенная копия**: 195 классов AzureLib 2.0.39 (MIT, AzureDoom; транзитивное
  замыкание от ссылок мода) переносятся в jar Origin Furs в пакет `dev/mcmoded/port/originfurs/azl` — новое правило
  `prefix` в `scripts/jarport/JarPort.java` и строка `embed` в `patches/jar-ports/build.sh` (`patches/jar-ports/origin-furs`).
  Поведение — как у AzureLib 2, с AzureLib 3.1 копия не пересекается. Платформенные сервисы AzureLib 2 (ServiceLoader →
  NeoForge-классы; их сетевой канал `azurelib:main` занят AzureLib 3.1) заменены прокси `OriginFursPort`
  (`mods-src/jar-ports`): события рендера не шлются, `AzureLib.initialize()` → только загрузчик `geo/`/`animations/`
  встроенного кэша (на клиенте). Arknights Furs кода под AzureLib не содержит (только ресурсы `origin_visuals`) —
  возвращён как есть. Проверено: linkcheck — 31 «несвязанная» ссылка, все на клиентские классы Minecraft (на сервере
  их нет, мод клиентский), ссылок на `mod/azure` не осталось; сервер до `Done`; `CLIENT OK`, в логе ни ошибок
  встроенной AzureLib, ни провалов миксинов Origin Furs. Предупреждение Forge `Unable to find registry with key
  origin_visuals:furs` (ObjectHolder, не фатально) — особенность самого мода. Рендер шерсти в облаке не проверен:
  клиент (без YSM) зашёл на сервер, раса Vulpo выдана `/origin set`, но мир не догрузился — JEI на старте строит
  поисковый индекс по подсказкам всех предметов (больше часа на 4 CPU; с `tooltipSearchMode = DISABLED` — 3 мин), а
  сервер рядом с клиентом упал по ServerHangWatchdog (тик 60 с, нехватка CPU, не порт). Рендер проверяет игрок —
  пункт в `docs/client-checklist.md`.
- К4. ~~**Cataclysm Spellbooks 1.2.9 × L_Ender's Cataclysm 3.31 — БЛОКЕР**~~ — **решено портом** (поток 4, п. 14):
  вылет клиента при регистрации рендереров (`NoClassDefFoundError .../Ancient_Remnant_Rework_Renderer`) и 9 несвязанных
  ссылок (частицы `*Data`, ракета Иссушителя, урон лазером, рендер и сон Древнего Остатка). В сборке
  `cataclysm_spellbooks-1.2.9-1.20.1-mmport.jar`, клиент со всей сборкой доходит до главного меню.
- К5. **Serene Seasons Plus сбрасывал конфиг сборки.** Новая версия при первом запуске переносит
  `sereneseasonsplus-common.toml` в `.bak` и пишет умолчания, если в `config/` нет маркера
  `.sereneseasonsplus-descriptive-config-reset.done` — на сервере и на клиенте выключалось накопление снега
  (`enableSeasonalSnowAccumulation`, п. 8), игроку показывалось окно «config was reset». **Исправлено:** маркер
  лежит в `pack/config/` (попадает и в `.mrpack`, и в серверный zip).
- К6. ~~**Lycanites `LightTextureMixin` на клиенте не применяется**~~ — **решено** (поток 4): «@Shadow field lightTexture
  was not located… Using refmap lycanitesmobs.refmap.json». Запись в refmap не помогает: Mixin ищет `@Shadow`-поля
  только по имени в классе миксина и через переименователи окружения (в собранной игре их нет), refmap к ним не
  применяется — поле в jar должно уже называться `f_109870_`. Чтобы не перепаковывать 120-МБ jar, логика затемнения
  перенесена в `mods-src/mm-compat` (`LycanitesFearLightMixin`, SRG-имена заданы явно, вызывает их
  `FearVisualHandler`; `require = 1` — неудача была бы видна в логе: на клиенте применяется без ошибок); миксин
  Lycanites по-прежнему пишет это предупреждение — безвредно. Если Lycanites
  исправят у себя — убрать наш миксин, иначе свет затемнится дважды.
- К7. **Yes Steve Model под ВМ:** «YSM client cannot run under a virtual machine» (экран предупреждений Forge),
  затем выгружает свою `libysm-core.so`, и её поток роняет JVM нативным SIGSEGV (`__call_tls_dtors`) при входе
  в мир. Особенность облака — на настоящем ПК так быть не должно; для теста YSM убирали с обеих сторон.
  Игрокам — пункт в `docs/client-checklist.md`.
- К8. Остальное при входе в мир (не вылеты): Distant Horizons пишет «Unable to get a complete buffer for a
  received payload» (LOD с сервера при сильной задержке тиков); Arknights Weapon — «Missing textures in model
  arknights_weapon:<оружие>#inventory» (11 шт., в `models/item/*.json` текстура без пространства имён →
  `minecraft:item/…`; предметы рисует GeckoLib, в руке/инвентаре проверить глазами); 3 пластинки — «Palette mask …
  amendments:block/music_discs» (Amendments не нашёл маску под чужие пластинки, только вид на проигрывателе).
- К9. **Нагрузка:** с 5 ГБ кучи клиент в мире занят на 94 % (F3) — игрокам ставить 6–8 ГБ (`docs/friends.md`).
  Вход идёт долго: рецепты и синхронизация данных на медленном ПК занимают десятки секунд, а сервер ждёт ответ
  на keep-alive не дольше 15 с — на облачном CPU первый вход кончился «Timed out», второй прошёл.
  Если у игрока со слабым ПК повторяется — сообщить (можно поставить мод, увеличивающий таймаут).

Проверено в мире (llvmpipe, 2 FPS): вход без «mismatched mod channel» и рассинхрона реестров, выбор Origin и
Originium Arts, HUD (LSO, миникарта Xaero, Jade), рендер Evolved Skeleton Boss (Galacticraft Revival) с полосой
здоровья босса, феникс Wizardry Restored. Миксины портов `*-mmport.jar` (T.O Magic, Familiars, CBC: Nuclear,
Arknights Weapon) применяются без ошибок. Микрофон, звук, шейдеры на GPU, детали рендера — `docs/client-checklist.md`.

## Mana and Artifice и Ars Magica: Legacy (поток 3, 2026-10-11)
Решение владельца: добавить оба мода и дополнения. Оба есть под 1.20.1 Forge, side=both (обязательны и на клиенте, и на сервере).

| Мод | Версия | Источник | Зависимости | Итог |
|---|---|---|---|---|
| Mana and Artifice (Mithion/Rhodes) | 3.1.11 | Modrinth `mana-and-artifice` | GeckoLib, Curios — уже в сборке; Lootr, Lucent — необязательные, не ставили | добавлен |
| Ars Magica: Legacy | 1.20.1-1.5.0 | Modrinth `ars-magica-legacy` | GeckoLib, Patchouli — в сборке; JEI, Curios, Jade — необязательные, есть | добавлен |
| ArcaneAdditions | forge-1.10.0 | Modrinth | M&A, GeckoLib, Curios | добавлен |
| Factions And Curiosities | 1.3.1 | Modrinth | M&A, Curios | добавлен |
| MNAOverpowered | 1.20.1-0.11.1 | Modrinth | M&A | добавлен (QoL-твики) |
| Dragon Magic And Relics | 3.2.14 | Modrinth (All Rights Reserved, см. CLAUDE.md) | M&A | добавлен |
| MNAWitchcraft | 0.2.1-alpha | Modrinth | M&A | **порт** (В4, поток 4b): собран под M&A 3.0.x (`NoClassDefFoundError com.mna.items.ritual.ItemPlayerCharm`). `patches/jar-ports/mnawitchcraft` → `pack/mods/mnaw-…-mmport.jar`: в M&A 3.1.11 классы `ItemPlayerCharm`/`ItemPractitionersPatch`/`ItemStaff` → `PlayerCharm`/`PractitionersPatch`/`MagicStaff`, `ItemStaff.getSpell` → `SpellRecipe.fromNBT(getSpellCompound)` (`MnawPort`). linkcheck: к M&A всё связывается; остались 12 ссылок на Mystical Alchemy — необязательная зависимость (под 1.20.1 Forge её нет), код сработает только с ней. Сервер до `Done`; в игре не проверялся |

- Дополнений к Ars Magica: Legacy под 1.20.1 не найдено (Modrinth, поиск по CurseForge) — у мода только API для аддонов.
- Не взяты: `ctov-mana-and-artifice-compatibility` (в сборке нет CTOV), `mana-and-artifice-villages` (только 1.18.2).
- Сервер: новый мир, `Done (90.7s)`, без «Mods loaded with N warnings», castcheck 69/69. Из новых модов в логе только
  `TOPCompat` AML (нет The One Probe — необязателен) и «M&A -> Failed to query auras from the server» (при старте, не мешает).
- Almost Unified не менялся: у Ars Magica свои камни (chimerite, moonstone, sunstone, topaz, vinteum), металлов нет, у M&A тегов `forge:ores/*` нет.
  Возможный пересечение `forge:gems/topaz` с другими модами — не проверялось.
- **Не проверено (задача потоку 4):** конфликты клавиш и интерфейса маны на клиенте (у M&A, Ars Magica, Iron's Spells,
  Ars Nouveau, Wizardry — у каждого своя система маны; общей нет), рецепты и дубли предметов, генерация мира/структур M&A рядом с остальными.

### Фриз сервера от Mana and Artifice — блокирующая загрузка чанков (mm-compat 0.5.2, поток 24, 2026-10-17)
- **Находка (логи игрока, Координатор):** ModernFix IntegratedWatchdog — «A single server tick has taken 2269630 ms», сервер
  висел ~45 мин; во всех дампах Server thread стоит в `ServerChunkCache.getChunkBlocking` ← `Level.getChunk(int,int)` ←
  `com.mna.events.CommonEventHandler.onWorldTick` (строка 1256). В других сессиях — частые «Can't keep up» по 2–9 с с тем же стеком.
- **Причина (байткод M&A 3.1.11, строки 1241–1259):** на каждый `LevelTickEvent` (END) для каждого игрока мира — цикл по чанкам
  в радиусе 5 (11×11 = 121 чанк), затухание остаточной магии чанка (`ChunkMagicProvider.MAGIC` → `removeResidualMagic(0.01)`).
  Отбор — `Level.hasChunk(x,z)`: на сервере это «у чанка есть тикет уровня FULL», а не «чанк готов». У края загруженной
  области (вход, телепорт, полёт, быстрый бег) чанки с тикетом ещё генерируются, и `Level.getChunk(x,z)` синхронно ждёт
  их генерацию на серверном потоке — тик длится секунды, при тяжёлой генерации (много модов мира) — минуты.
- **Исправление:** миксин `MnaChunkTickMixin` (`mods-src/mm-compat`, необязательный: `@Pseudo`, без M&A не применяется,
  `require = 1` — неудача видна в логе) — `@Redirect` вызова `hasChunk` (SRG `m_7232_`) в `onWorldTick`: на `ServerLevel`
  чанк берётся, только если он уже FULL (`ServerChunkCache.getChunkNow != null`), иначе пропускается в этом тике;
  следующий `getChunk` вызывается только для готовых чанков и не блокирует. Клиент (`ClientLevel`) — без изменений.
  Поведение M&A то же: магия в недогруженном чанке затухает со следующих тиков, когда он догрузится.
  Маркер в логе: `[com.mna.events.CommonEventHandler/]: mm_compat: MnA onWorldTick — только готовые чанки…` (один раз, при первом вызове).
- **Проверка** (`scripts/tests/mnachunk.js`, свежий мир): через 90 с после старта фейковый игрок Forge входит в мир
  (`addNewPlayer`) у чанка 20000,20000, плюс region-тикет радиуса 6 — чанки с тикетом, но не сгенерированные; меряется
  длительность 100 следующих тиков. С исправлением (2 прогона): `MNACHUNK OK maxTick=182 фон=885` и `maxTick=1056 фон=1203`
  (тик не дольше фоновых всплесков первых минут; `full=1` — за 5 с готов 1 чанк
  из 121 — сервер не ждёт генерацию). Без исправления (mm-compat 0.5.1): после входа ни одного тика за 21 с до остановки —
  spark «Timed out waiting for world statistics», переполнена очередь физики Valkyrien Skies; фриз воспроизведён.
  Сервер с исправлением прожил 5,7 мин, «Mixin apply failed» нет, `Mixing MnaChunkTickMixin … into com.mna.events.CommonEventHandler` в debug.log.
  `forceload add` для такого теста не годится: сама команда ждёт загрузку чанков (~30 с на 121 чанк).
- **Радиус цикла (не меняли):** 121 чанк на игрока за тик в каждом мире, где есть игроки, с `HashSet<Long>` против повторов;
  на готовый чанк — поиск в кэше чанков + `getCapability` (LazyOptional) + чтение float. Это ~120 дешёвых обращений на игрока
  за тик (у 5 игроков ≈ 600) — заметно в профиле, но не фриз. Тот же цикл идёт и на клиенте (`LevelTickEvent` для `ClientLevel`),
  там `getChunk` не блокирует. Если профиль spark покажет `onWorldTick` в верхних строках — можно прореживать (раз в N тиков).

## Офлайн-режим и авторизация (поток 2, 2026-10-12)
- `online-mode=false`: тест-сервер (`test-server.sh`, новый мир) — `Done`, предупреждение «OFFLINE/INSECURE MODE» ожидаемо.
  Simple Voice Chat стартует, пишет «Running in offline mode — encryption is not secure» (шифрование голоса слабее, настройки не нужны).
- Мод авторизации: **Sol's AuthLogin 1.20.1-1.3.1** (Modrinth `sols-authlogin`, side=server; лицензия ARR — см. «Назначение и лицензии»).
  Отвергнуты: `auth` (это датапак с «кик крашем клиента»), `nedologin`/`authlogic` (нужны и на клиенте), `offlineauth` (требует TrueUUID).
  Загрузился без ошибок, команды зарегистрированы. **Подвох**: по умолчанию `requireClientMod = true` — игроков без клиентского мода
  кикает; в `pack/config/solsauthlogin-common.toml` выставлено `false` (мод только на сервере; без клиентской части не работает лишь токен-автовход).
  `loginTimeoutSeconds = 600` (максимум мода; было 180 — друзей кикало, пока они регистрировались; просьба владельца 2026-10-31, сборка 2026.10.31-1).
  Вход реальным клиентом (`/register`, `/login`, заморозка до входа) не проверялся.

## Заброшенные города — The Lost Cities (поток 6, 2026-10-12)
- Мод `the-lost-cities` 1.20-7.5.7 (both), профиль в `pack/defaultconfigs/lostcities-server.toml` → `rarecities` (≈ 6 % городских чанков вместо 37 % у `default`) — **частота выбрана владельцем (В10, вариант «а»), действует для нового мира**.
  Ключи конфига — в таблице `[profiles]`, иначе Forge «исправляет» их на пустые и города не включаются. `defaultconfigs/` теперь копируют
  `test-server.sh` и `export-pack.sh`. Тест `scripts/tests/lostcities.js` (`LCCHECK OK`), подробности и выбор — `docs/lost-cities.md`.
- Не связано с мод-конфликтами: в логе `NoClassDefFoundError mcjty/theoneprobe` — от Ars Magica Legacy (необязательная связка с TOP), не от Lost Cities.

## Находки клиентского лога при проверке книг (поток 11, 2026-10-12)

Клиент (`test-client.sh`, Forge 47.4.26) доходит до главного меню; в логе модельные ошибки, **не наши и не чинились**:
- `Model loader 'neoforge:composite' not found` — 4 модели **Mekanism More Machines** (`mekmm-1.20.1-1.2.1`): `mekmm:models/block/factory/painting/active/{basic,advanced,elite,ultimate}.json`
  (активное состояние фабрик покраски). Мод собран под NeoForge-загрузчик моделей (`neoforge:composite`), у Forge он называется `forge:composite`. Ожидаемо: пока фабрика
  покраски работает (активное состояние), блок рисуется как «потерянная» модель — **фиолетово-чёрная текстура**; в простое — нормально.
  **Исправлено (поток 14):** в jar это единственные 4 модели с `neoforge:composite`; их копии с `"loader": "forge:composite"` (части те же) лежат в
  `pack/kubejs/assets/mekmm/models/block/factory/painting/active/*.json` и перекрывают модели мода. Автор мода — Mekanism More Machines (jar не менялся).
- `Failed to load model mna:models/block/eldrin/pylon_ring.json` (Mana and Artifice 3.1.11) — `pylon_ring.json` ссылается на `mna:models/block/obj/pylon/pylon_ring.obj`, а в jar лежит только
  `pylon_ring_old.obj` (ошибка автора мода). Деталь «кольцо» пилона Элдрина не рисуется / рисуется как отсутствующая модель (фиолетово-чёрная). Обход — копия `pylon_ring_old.obj` под именем
  `pylon_ring.obj` в нашем паке.
  **Исправлено (поток 14):** `pack/kubejs/assets/mna/models/block/obj/pylon/pylon_ring.obj` — копия `pylon_ring_old.obj` (его `mtllib pylon_ring.mtl` в jar есть;
  иных «ring»-моделей нет). Автор — Mana and Artifice (авторство модели сохранено, файл не менялся).
  Проверка: `test-client.sh` — `CLIENT OK`, в `logs/latest.log` нет `neoforge:composite`, `pylon_ring` и «Failed to load model».
- Patchouli-книга `ars_controle`: «use_resource_pack set to false» — у мода в jar только заглушка `book.json` (`extend: ars_nouveau:worn_notebook`) без содержимого; исправлено
  kubejs-override `pack/kubejs/data/ars_controle/patchouli_books/ars_controle/book.json` (`use_resource_pack: true`, описание по-русски). Записей в книге у мода нет, переводить нечего.

## Китайские литералы мод→Component.literal (поток 6, 2026-10-12)
- Баг владельца «Талон Боба»: подсказки BOB's Originium Dream — китайские литералы в коде. Причина — не lang (аудит `cjk_nonlang_audit.py`: ≈ 880 строк в 13 jar).
  Решение: миксин `LiteralContentsMixin` + словарь 953 строки в `ru-lang` (jar модов не патчим). Проверено: `test-client.sh` — `CLIENT OK`, в логе самопроверка `[OK]`;
  миксин применился (ошибок `Mixin apply failed` от ru_lang нет; единственная — известная Lycanites К6).

## Открытые вопросы
- Клиент в облаке проверяется `scripts/test-client.sh` (без GPU и звука); шейдеры, микрофон и macOS — только у игрока (`docs/client-checklist.md`).

## Порт Galacticraft (если решим делать)
Galacticraft Legacy (1.12.2) → 1.20.1 — это фактически переписывание: между версиями сменились
система блоков (flattening), рендер, сеть, генерация мира и capabilities. Объём — десятки тысяч строк.
Лицензия не препятствует: сборка частная и некоммерческая (CLAUDE.md «Назначение и лицензии») —
код и ассеты Galacticraft Legacy можно переносить с указанием авторства, не публикуя результат.

## Моды CurseForge с запретом сторонней загрузки → jar в репозитории (2026-10-12)
packwiz-installer не может скачать мод без `url` в `.pw.toml` (CurseForge запрещает стороннее скачивание), поэтому
у друзей установка по ссылке падала. Jar этих модов теперь лежат в `pack/mods/` и раздаются по raw-ссылке GitHub;
`.pw.toml` удалены, строки в `modlist.txt` помечены `#jar`. Если правообладатель попросит — jar убираем.
- На Modrinth переведён только **GTBC's SpellLib/API** (GameTechBC).
- Остальные 23 мода на Modrinth под 1.20.1 Forge не найдены. Авторы по `mods.toml`: Alex's Delight (NCP Bails),
  Capsid Fix (k1sak1), Ars Elemental (Alexthw), Ars Instrumentum, Ars Technica и Iron's Recipe Additions (MCreator),
  Blue Skies Tweaks (Leclowndu93150), Create Blue Skies Compat (celsiusqc), Cupboard и Loot Integrations
  (+ Cataclysm) (Someaddon), Deeper and Darker to Cataclysm (armya), Gathering Torches Become Sunlight (free fish и др.),
  GTBC's Geomancy Plus (GameTechBC), Lycanite Delight (MythicModder), Lycanites Kin, Create: Mechanical Botania
  (Micaxs), Sarkaz's Furnace Side Fables (Zhi_Xu), Spell Forge for Wizardry Redux (ZettaSword), The Twilight Forest
  (Benimatic, Tamaized и др.), Too Many Glyphs (DerringersMods), Twilight Forest Bosses Resurrection (DimasStudio),
  Umbral Skies (Drullkus).
- Размеры: все меньше 100 МБ; самые большие — Gathering Torches Become Sunlight (76 МБ) и The Twilight Forest (23 МБ).

### JEI: Imbuement Altar Redux (mm-compat 0.5.0, поток 7)
Клиентский `@JeiPlugin` в mm-compat добавляет категорию Imbuement Altar (центр + 4 приёмника → результат, 120 рецептов) и каталист-алтарь.
JEI и Redux — только `modCompileOnly`; сервер без JEI загружается (проверено `Done`). Клиент с входом на сервер: категория есть, ошибок нет.
Первая сборка падала на рецепте `fix_ruined_spell_book` (`getReceptacleIngredients()` = null) — исправлено.

## JEI: аддоны и проверка клиента в мире (поток 7, 2026-10-12)
Подробности и таблица покрытия — `docs/jei.md`, скрипт — `scripts/jei_audit.py`.
- Добавлены (серверный тест `Done` за 101 с; клиент `CLIENT OK`, вход на сервер): Just Enough Breeding 3.1.2 (client),
  Just Enough Professions 3.0.1 (client; Modrinth даёт `client_only_server_optional`, packwiz ставил both — поправлено),
  Just Enough Beacons 1.2.0 (client; файл «Forge-1.20.4», но на 1.20.1 регистрируется и работает) + Cerbon's API 1.1.0 (client,
  зависимость), Just Enough Advancements 5.0.1 (both). Все четыре зарегистрировали JEI-плагины без ошибок.
- **Убраны Just Enough Beacons и Cerbon's API** (поток 10, 2026-10-12): JEBeacons для 1.20.1 есть только в сборке «1.20.4»
  и требует Cerbon's API; у того общие (не клиентские) миксины коллизий — AABB.intersects, Shapes.create, VoxelShape.collide,
  Entity.getBoundingBox/setPosRaw. Сторона client в сборке не спасает: в одиночном мире они работают на встроенном сервере.
  Причастность к жалобе «перестали спавниться мобы» не доказана (у владельца починилось само), но риск > пользы.
  Сервер после удаления: `Done` за 93 с.
- `test-client.sh` без входа в мир плагины JEI не проверяет (они стартуют после синхронизации рецептов). Для проверки
  клиент подключали к тестовому серверу: вместе нужно ~10 ГБ — в облаке пришлось включить своп 8 ГБ, сервер `-Xmx4G`,
  клиент `-Xmx5G` (с 5+6 ГБ без свопа клиент убивал OOM, код 137); YSM убрать на обеих сторонах.
- Ошибки JEI в логе клиента (все — собственные баги модов, сборку не ломают):
  - **Blue Skies**: `SkiesJEIPlugin.registerRecipes` → «There is no recipe category registered for blue_skies:horizonite_forge_fuel»;
    дальше по методу рецепты плагина не регистрируются.
  - **mekmm**: `MoreMachineJEI` → NPE `TileEntityReplicator.customRecipeMap` = null (рецепты Replicator не в JEI).
  - **JER**: «Exception caught when registering villager» (`turnToQuill`, trader = null) — безвредно.
- `Unknown recipe category: …` (≈94 строк) — ванильная книга рецептов, к JEI не относится.
- Пробел покрытия: Imbuement Altar Electroblob's Wizardry Redux (120 рецептов) — плагина нет; план — `docs/jei.md`.

## Ice and Fire CE — огромные драконы (поток 9, 2026-10-12)
Мод с огромными сильными существами: `ice-and-fire-dragons` 2.1.13-1.20.1-beta-5 (Modrinth, both, LGPL-3.0, зависимость
Citadel 2.6.3 — уже была от Alex's Mobs). Выбран по умолчанию (рекомендация владельцу через «Связь»); альтернатива — Bosses of
Mass Destruction Forge 1.1.2. Cataclysm/Mowzie's/Lycanites не дублируются.
- **Сервер**: `test-server.sh` — `SERVER OK` (Done за ~29 с на прогретом мире), ошибок Ice and Fire/Citadel в логе нет;
  «Object did not get ID» — только в первом мире после добавления мода (ID блоков сдвинулись), дальше нет.
- **Клиент**: `test-client.sh` — `CLIENT OK` (451 с на облачном CPU). В логе клиента один пункт мода:
  `IllegalStateException: Duplicate registration for type iceandfire:hippogryph` в `IafEntityRegistry.commonSetup`
  (`SpawnPlacements.register`; на сервере его нет). Метод только регистрирует правила естественного спавна 5 существ — это
  серверная логика, на выделенном сервере всё работает; затрагивает лишь одиночный мир на клиенте (правила спавна
  не регистрируются — мобы IaF могут спавниться без проверок места). Для сервера друзей не критично.
- **Цифры** (`scripts/tests/iafcheck.js`): взрослый (стадия 5, `AgeTicks: 3000000`) огненный/ледяной/молниевый дракон —
  500 HP, урон 18, броня 21; только что созданный — 20 HP (стадия 1). Гидра 250 HP, циклоп 150, королева мирмексов 120.
  Дыхание: огонь 2.0 / лёд 2.5 / молния 3.5 за тик ×стадия (конфиг мода).
- **Баланс**: дракон 500 HP с бронёй 21 по формуле Apothic (`a/(a+броня)`) срезает меньше урона, чем в оригинале. Конец игры
  и без того тяжелее расчётного (см. выше «Apothic Attributes»); дракон — вровень с Cataclysm-боссами поздней игры (400–600 HP).
  Конфиг `config/iceandfire-common.toml`: **«Dragon Griefing» = 1** (по умолчанию 0 — драконы ломают любые блоки; 1 — только слабые)
  — чтобы сервер друзей не лишился баз; вернуть 0, если нужно «как в оригинале».
- **Русификация**: у мода уже есть `ru_ru` (98.6 % ключей) и русский бестиарий; недостающие 6 строк (серебряная руда в
  глубинном сланце, необработанное серебро, заряд драконьей молнии, стрела амфитеры, «Бестиарий») — в нашем паке
  `pack/resourcepacks-src/russian-moded/assets/iceandfire/lang/ru_ru.json`, `lang_validate.py lang` — 0 ошибок.
- **JEI**: в jar есть собственный плагин (`IceAndFireJEIPlugin`: кузницы драконов); регистрация плагина происходит после входа
  в мир и в `test-client.sh` не проверяется (как у остальных модов, см. выше) — проверить глазами по `docs/client-checklist.md`.
- **Нагрузка**: драконы — самые тяжёлые мобы по ИИ/полёту; в логе сервера до ~100 тиков нагрузки нет, но замеров с живым
  драконом на ноутбуке (i5-9/RTX 2060) пока нет — проверить в игре. «Dragons Despawn» оставлен `true` (иначе «SERIOUS lag»
  по описанию конфига).
- **Боссы**: таблица обновлена (`docs/bosses.md`/`csv`).
- **Атлас текстур**: переполнение атласа блоков на видеокартах с пределом 16384 исправлено (поток 13) — см. раздел
  «Атлас блоков не помещался в 16384×16384» ниже.

## Wizardry Golems — порт 1.12.2 (поток 12, 2026-10-12)
Мод `mods-src/wizardry-golems` 0.1.0 (оригинал WinDanesz, GPL-3.0) + Extra Golems 20.1.0.2 (skyjay1, zlib; CF без
стороннего скачивания → jar в `pack/mods/`). Заклинания Golemancy призывают `golems:golem` нужного типа и делают его
миньоном Redux (`MinionData`: владелец, время жизни, следование) — своих классов-сущностей нет.
- Сервер: стартует (Done 104 с), `scripts/tests/golemcheck.js` — 6/6 OK: earth 3× clay, fire 2× nether_brick, ice 2× ice,
  lightning 5× маленьких `wizardrygolems:thunderstone`, healing 1× gold; через 200 тиков миньоны живы.
- Маленький голем Extra Golems получает половину здоровья типа (thunderstone: 25 → ~10; в оригинале у «ребёнка» 12).
- При первом запуске Extra Golems дописывает недостающие ключи `golems-common.toml` (WARN, безвредно).
- Клиент: CLIENT OK (меню за 450 с), ошибок по `wizardrygolems` в логе нет.
- Свои голем-типы — `data/wizardrygolems/golems/golem/*.json` с `"hidden": true` и без `blocks`: руками не строятся.

### Wizardry Golems 0.2.0 — этапы 2–3 (поток 12, 2026-10-12)
- 10 своих голем-типов оригинала (flame, winter, spark, lodestone, maelstrom, packed_ice, permafrost, snow, concrete,
  strawthorns) + thunderstone; особые способности — по типу голема (`golem/SpecialGolems`): каст заклинаний Redux/Restored
  своей целью `GolemSpellGoal` (у `GolemBase` нет `ISpellCaster`, `AttackSpellGoal` Redux не подходит), аура тока,
  магический удар Spark, лечение Gold (в оригинале условие события было перевёрнуто и лечение не срабатывало), след Permafrost.
- 36 артефактов — `ArtifactChannel.createArtifact` Redux (Curios: ring/necklace/charm/head/body/belt; слоты head/body/belt
  включаются нашим `data/curios/entities`). Состав призыва и время жизни по артефактам, эффекты на смерти/ударе/аурах
  (`golem/GolemArtifacts`). Нет в Redux → аналоги: Empowerment → атрибут `CAST_POTENCY` (+15%), Ice Shroud → состояние
  Wizardry Restored, снейры/землетрясение — сущность и заклинание Restored (без Restored эти два эффекта молчат).
- Добыча: пул в `ebwizardry:subsets/{uncommon,rare,epic}_artifacts` (таблицу Redux не заменяем; шанс n/(N+n)).
- Living Snow: блок + BlockEntity, бутылка (без маны оригинала — только перезарядка 30 с), генерация `#forge:is_snowy`.
- Исправлено относительно 0.1.0: «Големантия грозы» без артефактов — 2 обычных Thunderstone (как в оригинале), 5 малых — с
  Electric Scatter; аура Thunderstone не бьёт других големов Extra Golems.
- Сервер: `golemcheck.js` 13/13 OK (5 заклинаний, время жизни, аура, каст огня, след, 11 типов, Living Snow, добыча
  163/463 из эпической выборки, кольцо в слоте Curios фейкового игрока → 2 бетонных голема).
- Клиент: CLIENT OK (418 с), ошибок по `wizardrygolems` нет.
- KubeJS/Rhino: `const` внутри блока `if`/`try` обработчика тика даёт «redeclaration» — в тестах только `let`.

### Necromancer's Delight — ND-1 (потоки 12 и 27, 2026-10-17)
Моды `mods-src/necromancers-delight` 0.1.0 (оригинал WinDanesz, аддон Electroblob's Wizardry 1.12.2) и
`mods-src/fishs-undead-rising` (`mod_lavacow` 0.1.0, порт нужных частей Fish's Undead Rising, автор Fish, ARR — NOTICE.md),
решение владельца В13 «полный перенос». В ND-1 — то, что не требует мобов FUR: Stink/Frost Bomb, Corrode, Glowshroom,
эффекты Soiled/Corroded/Infested/Poisonous Spore/Locusts, 17 артефактов (действуют 5), добыча.
- Сервер: `scripts/tests/ndcheck.js` 11/11 OK, SERVER OK. Клиент: CLIENT OK (858 с), ошибок по `necromancersdelight`/`mod_lavacow` нет.
- Снаряды Redux (`MagicProjectileEntity.aim`) вылетают из позиции стрелка прошлого тика (`xo/yo/zo`): в тестах фейкового
  игрока ставить `setPos` + `setOldPosAndRot()`, иначе бомба появляется там, где он стоял раньше.
- Тестовый сервер: «Done» в логе выводится за ~3 мин до первого тика (ModernFix догружает мир после строки) — паузу
  в `TEST_COMMANDS` для тиковых тестов брать от 420 с; мир между прогонами сохраняется — арены чистить за 40 тиков до каста.
- Рецепты бомб требуют предметов FUR (`foul_bristle`, `shattered_ice`) — появятся с мобами в ND-2.

### Fish's Undead Rising — мобы для Necromancer's Delight, ND-2 (поток 27, 2026-10-17)
`mods-src/fishs-undead-rising` 0.2.0 (`mod_lavacow`, порт по декомпиляции FUR 1.16.5 2.4.1, автор Fish, ARR — NOTICE.md):
13 сущностей — Unburied, Mummy, Mycosis, Frigid, Forsaken, Vespa (+ кокон), Banshee, Parasite, Bone Worm, Salamander, Weta,
Mimic; снаряды Death Coil, Acid/Flame Jet, War Small Fireball; эффекты Fear, Fragile, Immolation.
- Сервер: `scripts/tests/furcheck.js` 13/13 OK (призыв, жив через 100 тиков, яйцо, таблица добычи), ndcheck не сломан; SERVER OK.
  Клиент: CLIENT OK (568 с), ошибок по `mod_lavacow` нет (модели и рендеры пекутся при загрузке ресурсов).
- Biome modifier `forge:add_spawns`: несколько тегов в `biomes` — только через `{"type": "forge:or", "values": [...]}`;
  JSON-массив тегов не парсится, и мир не загружается вовсе («Failed to parse … biome_modifier», сервер висит до таймаута).
- Спавн мобов в строениях — свой structure modifier `mod_lavacow:add_spawns` (в Forge 1.20.1 своего типа нет).
- test-client: если Xvfb прошлого запуска умер, а `/tmp/.X11-unix/X99` остался — «glfwInit failed»; удалить
  `/tmp/.X99-lock` и `/tmp/.X11-unix/X99`.
- Предметы приручения Salamander/Weta/Mimic падают с мобов FUR, которых нет в порте, — пока только в творческом разделе.

### Necromancer's Delight — ND-3 (поток 29, 2026-10-17)
`mods-src/necromancers-delight` 0.2.0 (15 заклинаний и 12 артефактов на мобах/предметах FUR, пиявки-миньоны) и
`mods-src/fishs-undead-rising` 0.3.0 (оружие, бомбы, кактусовый шип, грибы-блоки с генерацией). Подробности — docs/wizardry-port.md «ND-3».
- Сервер: `scripts/tests/nd3check.js` 55/55 OK (касты 15 заклинаний и эффекты в мире: призванное оружие, морозный кинжал,
  три бомбы FUR, 6 миньонов с хозяином, грибы, мимикраб из сундука, подмены зомби/скелетов, Bone Bag, грибной талисман,
  мана-пиявка ворует ману и делится с хозяином, цена ×2 и Venom ×0,6, амулет кристалла, корона, пояс шипов, генерация гриба)
  + ndcheck 11/11 + furcheck 13/13, SERVER OK. Прогон: `TEST_COMMANDS=<«#sleep 480»> EXTRA_SERVER_SCRIPTS=<копии трёх скриптов>`.
- Один раз JVM тестового сервера не завершилась после «All dimensions are saved» (висела 10+ мин) — результаты в логе уже есть, убит вручную.
- Миньоны Redux (`MinionData`) телепортируются к хозяину; не приручённые мобы FUR (`removeWhenFarAway`) **деспавнились**, когда хозяин
  уходил дальше 128 блоков (оригинальный `ISummonedCreature` не исчезал) — ND помечает призванных мобов FUR и пиявок
  `setPersistenceRequired()`, убирает их время жизни. Пиявкам следование выключено (как в оригинале), иначе телепорт к хозяину
  снимает их с носителя.
- Тесты с фейковым игроком: хозяин миньонов ищется по UUID в мире (`ServerLevel.getEntity`) — фейкового игрока надо добавить
  в мир (`level.addFreshEntity(fake)`), в конце убрать (`remove(CHANGED_DIMENSION)`). Он не тикает (нет `PlayerTickEvent`) и не
  выбирается командой `/damage`; прямой `spell.cast(...)` не шлёт `SpellCastEvent` Redux — для проверки слать вручную.
- KubeJS/Rhino: у `ItemStack` не видны `getTag()`/`hasTag()` — свойство `stack.nbt`; у сущностей не виден `getUUID()`;
  `new SimpleContainer(2)` Rhino вызывает как varargs `ItemStack...` (контейнер на 1 ячейку).
- «Грибной мертвец» (Mycosis, ND-2) с фиолетово-чёрными кубами над головой и на спине (жалоба владельца): слой `LayerMycosis`
  брал модели грибов как «дополнительные» (`ModelEvent.RegisterAdditional` + `getModel(ResourceLocation)`) — с ModernFix
  `mixin.perf.dynamic_resources=true` (наш конфиг) такая модель приходила missing model. В 0.3.0 грибы — настоящие блоки,
  слой рисует блок-состояние `age=1` (`renderSingleBlock`), как оригинал. В test-client.sh добавлен вывод
  «Unable to load model/Missing textures» по своим модам-портам (в логе этой ошибки не было — missing model молчит).
- Клиент: CLIENT OK (481 с), ошибок по `mod_lavacow`/`necromancersdelight` в логе нет.
  Глазами исправление Mycosis не проверено: в одиночном мире облачного клиента (YSM убран, мир создан кнопками) вход
  обрывается «Сервер отправил неверный пакет» сразу после входа; клиентская причина в latest.log не пишется — осмотр
  Mycosis (оба варианта) остаётся владельцу/следующему потоку.

### Bosses of Mass Destruction + Cerbon's API (поток 9, 2026-10-12, решение владельца В12 «а»)
Владелец ответил «оба», затем «а»: вернуть Cerbon's API и добавить BoMD, с регрессионной проверкой спавна; если у владельца
спавн мобов снова пропадёт — **сразу убрать оба мода** (`mr cerbons-api`, `mr bosses-of-mass-destruction-forge` и Cloth Config,
если его больше никто не использует).
- BoMD Forge 1.1.2 жёстко требует **Cerbon's API ≥ 1.1.0** (`ModLoadingException: requires cerbons_api 1.1.0 or above`) и Cloth Config 11.x.
  Cerbon's API поток 10 убирал из-за общих (не клиентских) миксинов коллизий (`AABB.intersects`, `Shapes.create`, `VoxelShape.collide`,
  `Entity.getBoundingBox/setPosRaw`); теперь возвращён со стороной **both** (на сервере он обязателен для BoMD).
- **Регрессия спавна** (`scripts/tests/spawncheck.js`, свежий мир, сид 12345): с Cerbon's API + BoMD + Cloth Config числа в пределах шума относительно базы —
  summon cow/zombie/iceandfire:troll/alexsmobs:crow OK, яйцо овцы OK; места естественного спавна: зомби 62/200 (база 50), тролль 54/200 (база 47),
  корова 200/200 (база 200); ошибок 0. Просадки нет. Тест проверяет место для моба (`checkSpawnRules` + `noCollision`), а не сам цикл
  `NaturalSpawner` (на сервере без игроков он не работает) — жалобу «не спавнятся мобы» в игре это не исключает, поэтому условие выше остаётся.
- `test-server.sh` — `SERVER OK` (Done за 91 с на свежем мире с генерацией). Параметры боссов в конфиге `bosses_of_mass_destruction.json5`
  (замеры `bossdump.js`): Ночной лич 300 HP / ракета 9 / броня 0; Обсидилит 300 / 16 / 14 (4.4×2); Перчатка незера 250 / 16 / 8 (4×5);
  Цветок пустоты 350 / 12 / 4 (10×8). В пределах Cataclysm-боссов (400–600 HP), отдельный баланс не нужен; конфиг оставлен по умолчанию.
- Арены: `lich_tower` (Overworld), `gauntlet_arena` (Незер), `obsidilith_arena` (Край), Цветок пустоты — в пещере (блок-призыватель).
  Лич включает «вечную ночь» на время боя (`eternalNighttime`), кометы и ракеты с замедлением рвут блоки (`comet.explosionStrength` 4).
- Русификация: у мода `ru_ru` 98.7 %, недостающие 2 строки экрана конфига — в `pack/resourcepacks-src/russian-moded/assets/bosses_of_mass_destruction/`.
- **Регрессионный тест спавна** `scripts/tests/spawncheck.js` (`EXTRA_SERVER_SCRIPTS`, поток 9): `/summon` ванильных и модовых мобов, яйцо
  призыва фейковым игроком Forge, доля допустимых мест для естественного спавна (`SpawnPlacements.checkSpawnRules` +
  `level.noCollision` — то, что ломают миксины коллизий) на тёмной и освещённой площадке. Настоящий `NaturalSpawner` на сервере без
  игроков не работает (нужен ближайший игрок), поэтому проверяется место, а не сам цикл спавна.
  **База (интегратор без Cerbon's API, 2026-10-12):** summon cow/zombie/iceandfire:troll/alexsmobs:crow — OK; яйцо овцы — OK (`CONSUME`);
  места: зомби ночью на тёмной площадке 50/200, тролль 47/200 (остальное отсекает свет), корова на освещённой 200/200, ошибок 0.
  После возврата Cerbon's API прогнать снова: заметное падение долей или ошибки — повод не возвращать.
- **Клиент с BoMD + Cerbon's API**: `test-client.sh` — `CLIENT OK` (442 с). Ошибок BoMD и Cloth Config в логе клиента нет. В логе есть
  `NetworkDirection channel cerbons_api:packets already registered` в `FMLCommonSetupEvent` — но то же самое (повторная регистрация
  в `FMLCommonSetupEvent`) на этом тестовом клиенте происходит у 44 модов сразу (Forge, Aether, Ad Astra, Alex's Mobs, Mowzie's, Ice and Fire…),
  то есть это особенность стенда (событие, похоже, отправляется дважды), а не конкретного мода; на сервере таких ошибок нет. Выше замечание про
  `Duplicate registration … iceandfire:hippogryph` — из той же серии.

## Атлас блоков не помещался в 16384×16384 (поток 13, 2026-10-13)
**Симптом** (облачный `test-client.sh`, Mesa llvmpipe, `GL_MAX_TEXTURE_SIZE` 16384 — как у встроенной графики Intel/AMD APU):
первая загрузка ресурсов падает `Requested atlas size 32768x16384 exceeds maximum of 16384x16384` →
`StitcherException: Unable to fit: superbwarfare:item/lod/bocek`; Minecraft откатывается и грузит ресурсы **без пользовательских
паков** (два «Reloading ResourceManager», в `options.txt` остаётся `resourcePacks:[]`) — слетают MPLOC/RTF+/RTF Extension.
С принудительными паками (ветка `claude/ru-force-packs`, не слита) вместо отката — краш «Stitching». На RTX 2060 (предел 32768) помещалось.

**Причина** — не моды с огромными текстурами сами по себе, а два чужих `assets/minecraft/atlases/blocks.json`, источники которых
не ограничены своим namespace (тип `directory` сканирует папку во **всех** модах):
- Mana and Artifice (`mna`): `{"type":"directory","source":"entity"}` — в атлас блоков попадают **все** `textures/entity/**`
  всех модов: Lycanites Mobs 85 Мпкс (728 спрайтов, почти все 1024²), Alex's Caves 11,5, Cataclysm 8,9, Alex's Mobs 7,2 …;
- Blood Magic: `{"type":"directory","source":"models"}` — все `textures/models/**`: Ice and Fire 48,8 Мпкс (631 спрайт), Blood Magic 10 …

Собственные текстуры предметов/блоков (Superb Warfare 23 Мпкс, Arknights Endfield 19, Arknights Furniture 18) переполнения не дают:
блоки+предметы всей сборки ≈ 97 Мпкс. Свой jar у Lycanites/Ice and Fire атласов не объявляет.

**Исправление** — `pack/kubejs/assets/minecraft/atlases/blocks.json` (ресурс KubeJS; его пак стоит выше `mod_resources`, источники
атласа складываются по всем пакам снизу вверх, поэтому наш `minecraft:filter` срабатывает после `mna` и Blood Magic):
- убрать `entity/**` у `lycanitesmobs`, `alexscaves`, `alexsmobs`, `cataclysm`;
- убрать `models/**` у `iceandfire`, кроме `models/ghost/ghost_chest` (частица блока «Призрачный сундук»).
Эти моды рисуют мобов своими `RenderType` по прямому пути к png, а не из атласа: проверено, что ни одна модель предмета/блока во
всех jar не ссылается на их `entity/`/`models/` (кроме сундука), и что их код не берёт такие спрайты из атласа блоков.
Свои `entity/`-текстуры у `mna` и `models/` у Blood Magic не тронуты (им они нужны). Jar не правились, качество текстур не менялось.

**Замеры** (сумма площадей спрайтов по списку из лога + итоговый размер):
| | спрайтов | площадь | от 16384² | атлас |
|---|---|---|---|---|
| до (без пользовательских паков, после отката) | 35 715 | 285,7 Мпкс | 106 % | не помещается (32768×16384) |
| до (с паками, данные потока 6) | 35 721 | 293,5 Мпкс | 109 % | не помещается |
| после | ~33 440 | ~125 Мпкс | ~47 % | `Created: 16384x8192x2 minecraft:textures/atlas/blocks.png-atlas` |

**Проверка**: `test-client.sh` — `CLIENT OK`, в логе 0 строк `Unable to fit`/`StitcherException`/`exceeds maximum`, одна загрузка
ресурсов со всеми паками (`ru_lang`, just-some-translations, russian-delight, RTF, MPLOC, RTF Extension), `options.txt` сохраняет их
список, меню по-русски. Сервер не менялся (атласы — только клиент).
Если в игре у мобов этих модов, у предметов Ice and Fire или в эффектах Alex's/Cataclysm появится фиолетово-чёрная «missing»-текстура —
это первое подозрение: вернуть нужный путь, сузив регулярное выражение в фильтре.
Запас: новые моды с большими текстурами в `block/`/`item/` или новые «всеобщие» `directory`-источники снова увеличат атлас — после
добавления модов смотреть в логе клиента строку `Created: …blocks.png-atlas` (должно быть ≤ 16384×16384).

## Катаклизмы: Weather2 + CoroUtil, Natural Disasters!, «Оберег от катаклизмов» (поток 15, 2026-10-13)

Идея владельца: «мод на катаклизмы — торнадо, цунами». Решение владельца (В15): первый вариант ставим, третий и четвёртый на усмотрение, нужны разные эффекты,
дубли убрать, постройки **должны ломаться**, нужен блок защиты (только креатив), создающий зону без катаклизмов.
Выбор из 4 вариантов — таблица в PR/докладе. Все моды — Modrinth (`url` в `.pw.toml`, сторона `both`), чужие jar в репозиторий не кладём.

### Weather2 2.8.3 + CoroUtil 1.3.7 (Corosus / ProtoManly, All Rights Reserved)
Штормовые фронты по температурам биомов, торнадо и циклоны F0–F5/C0–C5, град, песчаные и снежные бури, ветер, листопад, сирены, датчик торнадо,
флюгер, анемометр, «Отражатель бурь». Заменяет ванильные облака, дождь и снег частицами (`lockServerWeatherMode = 0`, Serene Seasons работает по температуре биомов).
**Настройки сборки** (`pack/config/Weather2/Tornado.toml`, `Storm.toml`; формат TOML, мод создаёт остальные файлы сам):
- `Storm_Tornado_grabBlocks = true`, `GrabCond_List = true`: торнадо **рвут постройки** по списку (деревянное: заборы, двери, ступени, доски, шерсть, кровати, знаки,
  листва + брёвна, стекло, кнопки, посевы, ковры), но **не** сундуки/бочки/печи/блоки земли и камня (содержимое не пропадает);
- подхват игроков, мобов и жителей включён, урон от падения выключен; лимиты: 200 летящих блоков, 5 блоков за тик;
- шансы F4/C4 = 10 %, F5/C5 = 5 % (в оригинале 20/10); частота — по умолчанию (шторм-«убийца» на сервер раз в час, без перепада климата — раз в ~3,3 часа), молнии огонь не ставят.
Отключить разрушения: `Storm_Tornado_grabBlocks = false`; только ветер и листва: `Aesthetic_Only_Mode = true` (`Misc.toml`).

### Natural Disasters! 2.0.0 (MCreator, YouTuber, All Rights Reserved)
Бедствия — сущности `natural_disasters:*`: метеор и метеоритный дождь, цунами, лесной пожар, кислотный дождь, воронка, землетрясение (+ торнадо и песчаная буря).
Настроек у мода нет (MCreator). Вручную: меню по клавише (**бинд «Открыть меню бедствий»**), яйца призыва, `/summon`.
**Найдено**: «случайный спавн» (галка в меню, в мире по умолчанию выключена) бросает кубик **каждые ~100 тиков (5 с) на игрока** и спавнит бедствие в ±200 блоков — непригодно.
Наш мод `disaster-ward` включает галку один раз при первом запуске мира (`WardData.naturalInit`) и управляет паузами: бросок раз в **36 000–96 000 тиков (30–80 мин) на игрока**
(`naturalDisasters.minTicks/maxTicks`; механика: таймер `NaturalSpawningNaturalDisastersTimer` в данных игрока не даёт дойти до нуля, пока не прошла наша пауза; на отдельный бросок
приходится одно из 10 бедствий, торнадо и песчаная буря отсеиваются). Выключить: `naturalDisasters.enabled = false`.
**Дубли убраны**: `disabledEntities = [natural_disasters:tornado, natural_disasters:sandstorm]` — события `EntityJoinLevelEvent` отменяются везде (в меню мода кнопки «Торнадо»/«Песчаная буря» ничего не делают).
Разрушение построек у его бедствий — встроенное (метеоры, цунами, пожар, землетрясение), отключить нельзя; содержимое контейнеров он может разрушить вместе с блоком.

### Оберег от катаклизмов — `mods-src/disaster-ward` (наш мод, MIT)
Блок `disaster_ward:ward`: **нет рецепта и лута** (`noLootTable`, при ломании ничего не падает), взрывоустойчив, свет 7; берётся только из творческой вкладки («Функциональные блоки»/«Операторские»)
или `/give @s disaster_ward:ward`. Ставится и снимается кем угодно; позиции — `SavedData` мира (`data/disaster_ward.dat`, переживают рестарт).
Зона — **квадрат по X/Z на всю высоту**, радиус `ward.radius` (по умолчанию 64, в `config/disaster_ward-common.toml`):
- **Weather2**: ~~оберег регистрируется как «Отражатель бурь» (радиус Weather2 — 128)~~ — с потока 22 бури разворачивает сам оберег по единому радиусу, см. «Паразиты»;
- **Natural Disasters!**: сущности пространства имён `natural_disasters` не появляются в радиусе `radius + edgeMargin` (16) и убираются, если зашли (проверка раз в 10 тиков);
  уже сделанное (вода цунами, воронки, лава) остаётся;
- Ограничение: «апокалипсисы»/вулканы Extreme Natural Disasters не ставим, поэтому ими не управляем.

**Extreme Natural Disasters 1.5 НЕ ставим**: землетрясения, провалы и метеориты дублируют Natural Disasters!, остальное — вулканы и WIP-«апокалипсисы» (потоп, солнечный, снежный, помечены автором как лагучие);
его бедствия — не сущности, защиту пришлось бы делать миксинами в чужой код. Если владелец захочет вулканы — отдельный шаг.
Метеориты/цунами других авторов (Skyfall, This Tsunami) тоже не добавлены: Natural Disasters! уже даёт метеоры и цунами.

**Нагрузка** (`disasterload.js`, тестовый сервер, свежий мир seed 12345, застройка The Lost Cities; машина медленная — базовый такт ~50–85 мс при догенерации, поэтому важна разница):
| что идёт 600 тиков (30 с) | мс/тик среднее | p95 | вывод |
|---|---|---|---|
| торнадо Weather2 стадии F2 над городом (без Natural Disasters!) | 49,7 – 49,9 (до: 50,1 – 50,6) | 68 – 69 | **нагрузки нет**, сервер держит 20 TPS; торнадо за 30 с унёс 376 из 1352 досок 13×13×8 «домика» под собой |
| метеоритный дождь + землетрясение + лесной пожар Natural Disasters! вместе | 205 (до: 67) | 450 | **~5 TPS**, из 128×128 выборки пропало ~13 % непустых блоков |
| то же, но лимит `maxConcurrent = 2` (третье бедствие отклонено) | 163 (до: 87) | 383 | ~6 TPS |
Вывод: Natural Disasters! тяжёлый — по умолчанию `maxConcurrent = 1` (одновременно идёт одно бедствие на измерение; для одного бедствия замер не делался), случайный бросок — раз в 30–80 мин на игрока.
Админ, которому нужно больше, ставит `maxConcurrent = 0` (без лимита). Лимит действует и на ручной призыв. Торнадо Weather2 с этим лимитом не связан.
Оба замера и схема прогона — в `scripts/tests/disasterload.js` (в «режимах» `weather2` / `nd` / `both`, константа `DL_MODE`).

**Русификация**: `weather2`, `coroutil`, `natural_disasters` — `pack/resourcepacks-src/russian-moded/assets/…` (`lang_validate` 0 ошибок); оберег — собственный `ru_ru.json` в его jar.

**Тест** `scripts/tests/disasterward.js` (+ `disasterload.js`; запуск: `EXTRA_SERVER_SCRIPTS=<папка только с этими двумя файлами> TEST_COMMANDS=<«#sleep 260»+list> scripts/test-server.sh <папка>`): оберег ставится; зона внутри/снаружи;
бедствие у зоны не появляется; вне зоны появляется; `tornado`/`sandstorm` Natural Disasters! отключены; бедствие, телепортированное внутрь, исчезает; Weather2 видит отражатель (радиус 128) и перестаёт видеть после ломания;
галка случайных бедствий включена; оберег ничего не роняет; после ломания зона пропадает. Все проверки `DWCHECK … OK`.

**Проверка клиента** (поток 15, `test-client.sh`, сборка с Weather2, CoroUtil, Natural Disasters!, disaster-ward): `CLIENT OK` (492 с). В логе клиента нашлась единственная
претензия к нашим модам — `Skipped language file: disaster_ward:lang/ru_ru.json` (лишняя запятая в JSON); исправлено после прогона (правка только файла перевода в jar оберега, повторный прогон клиента не делался).
Предыдущий `Mixin apply failed lycanitesmobs.mixins.json:LightTextureMixin` — прежний (см. запись про Lycanites выше). Что смотреть глазами: `docs/client-checklist.md` + вид штормов Weather2 (облака-частицы, дождь) с шейдерами и Distant Horizons,
блок «Оберег от катаклизмов» в творческой вкладке «Функциональные блоки» (текстура, русское название, подсказка с радиусом).

## Паразиты: Fungal Infection: Spore, SRP System; Оберег против заражения (поток 22, 2026-10-17, решение владельца В24)

### Fungal Infection: Spore 2.2.0j (Harbinger, All Rights Reserved) — `both`, Modrinth
Заражение мицелием, заражённые люди/жители/разбойники, эволюция в «эволюционировавших» и «гипер», курганы (Mound), Гастгебер, Протомозг-улей,
бедствия-«калимити». Русский перевод — в самом jar (914 из 917 строк), недостающие 3 — `pack/resourcepacks-src/russian-moded/assets/spore`.
**Ограниченное распространение** — `pack/config/sporeconfig.toml` (заголовок файла перечисляет правки):
| что | было | стало | зачем |
|---|---|---|---|
| курган: кулдаун заражения блоков / взросление | 30 с / 900 с | 120 с / 2400 с | в 4 раза реже заражает, взрослеет ~40 мин |
| радиус кургана по возрастам | 5/10/15/20 | 4/6/8/10 | пятно заражения вдвое меньше |
| Гастгебер: радиус / период | 25 / 30 с | 10 / 120 с | — |
| эволюция: таймер / убийств | 300 с, 1 | 600 с, 3 | эволюция требует, чтобы заражённый реально охотился |
| гипер-эволюция | 600 с, 7 | 1200 с, 10 | — |
| «мир меняется» (Proto World Modifier) | 3 Протомозга | 6 | всемирное усиление — только при запущенной вспышке |
| Протомозг и калимити грузят чанки | да | **нет** | заражение не живёт в пустых чанках, нет фоновой нагрузки |
| шанс рейда Протомозга | 3 % | 1,5 % | — |
| лимиты числа: обычные/эволюц./гипер/органоиды | 60/35/20/40 | 40/20/10/20 | потолок нагрузки |
| мобкап спавна заражённых | 40 | 25 | — |
| «выключить ванильную музыку», музыка в меню | да, да | нет, нет | у нас своя музыка/моды звука |

**Заражение мобов наших модов**: Spore превращает умершего с мицелием только по своему списку (ваниль, гвардейцы, рекруты). Добавлено datapack-ом
`pack/kubejs/data/spore/spore_mob_conversion/mm_moded.json` по тегам `disaster_ward:spore_to_licker` (животные → `spore:licker`, 249 видов)
и `disaster_ward:spore_to_claw` (монстры → `spore:claw`, 433 вида): Ice and Fire, Lycanites, Cataclysm, Mowzie's, Aether (+Redux/Deep/Ancient/Lost),
Alex's Mobs/Caves, Twilight Forest, Undergarden, Blue Skies, Quark, Bumblezone, Deeper and Darker, Arknights-моды, ванильные животные.
Генератор — `scripts/spore_infection_map.py <выгрузка EDUMP>` (KubeJS `ServerEvents.loaded` → `ForgeRegistries.ENTITY_TYPES`, строка `EDUMP <id> <категория> boss=<…>`);
он же пишет `infection_mappings` в конфиг SRP System. Записи тегов `required: false` — пропавший мод не ломает тег.
Не заражаются нигде (тег `disaster_ward:infection_immune`, 40 видов + `forge:bosses`): драконы Ice and Fire, морской змей, гидра, циклоп, горгона, Лич,
Феррус/Фростмо/Умвути/Нага (Mowzie's), боссы Lycanites, Watcher/Prowler/Ignited Revenant/Coralssus/Ender Golem (Cataclysm), Warden, Elder Guardian и т. п.
**Fungal Infection Spore: MINI additions НЕ ставим**: это datapack-мод с 16 tick-функциями (`@e`-селекторы каждый тик) и «ордалиями»-рейдами Протомозга —
против «ограниченного распространения» и лишняя нагрузка. Его идея (животные → licker) перенесена в наш datapack (Minigato668, MIT). Другие аддоны
(Spore:SRP!, Unhinged, Cataclysm-аддон) — не ставили, это усиление, а не связки.
Дубли: у Spore нет `forge:`-тегов металлов/пыли — Almost Unified объединять нечего, `hardrefs.py` не нужен.

### SRP System 0.0.1 («One-Click Parasite Transformation», MIT) — `both`, Modrinth
«Вселение в любых» из Scape and Run: Parasites: существо с мицелием Spore получает эффект «Заражение паразитом», при ≤ 30 % здоровья превращается
(по `infection_mappings`, иначе в `spore:inf_human`); перерождение и «колония» Протомозга. На Modrinth помечен «только сервер», но **регистрирует эффекты
и звуки** — без мода на клиенте реестры не совпадут, поэтому `both` (клиенту он ничего не добавляет, кроме названий эффектов).
**Найдено в коде и выключено** (`pack/config/srpsystem-common.toml`):
- «минимальный урон» ставил здоровье цели напрямую (`setHealth`) мимо брони — убитый так игрок умирал **без события смерти** (вещи не выпадали
  и пропадали при возрождении, могилы не срабатывали) → `target_mod_ids = []` (заодно выключены «Вздутие»-взрывы, они на том же списке);
- «колония ослабляет лечение»: на **каждое** лечение любого существа искал колонию в радиусе 100 → `enable_colony_heal_reduction = false`, радиус колонии 32;
- превращение боссов/драконов при 30 % здоровья — защищает disaster-ward (`immuneBosses`, тег выше; проверено на визере).
Перевод эффектов — `pack/resourcepacks-src/russian-moded/assets/srpsystem` (в jar нет ни одного lang-файла). Звук «колонии» в jar назван
`node.ogg`, а `sounds.json` ссылается на `nude` — звука не будет (ошибка мода, на игру не влияет).
**Решение: ставим** — совместим после этих настроек, нагрузка — см. замер ниже.

### Оберег (disaster-ward 1.1.0) — доработка
- **Единый радиус** `ward.radius` = **96** (было 64 у Natural Disasters! и зашитые 128 у Weather2). Оберег больше не регистрируется «Отражателем бурь»
  Weather2 (там радиус зашит в коде), старые записи из сохранения снимаются при запуске. Бури Weather2 (стадия «формируется» и выше) разворачивает сам оберег,
  когда центр бури ближе `radius + edgeMargin` (раз в секунду, `aimAwayFromCoords`). Отражатели Weather2, которые крафтят игроки, работают как раньше.
- **Бедствие снаружи не ломает блоки внутри** (`protectBlocks`):
  - Natural Disasters! и паразиты Spore — «контекст бедствия»: миксин на `ServerLevel.tickNonPassenger/tickPassenger` отмечает, что тикает существо
    из `protectedNamespaces`/`parasites.namespaces`, миксин на `Level.setBlock`/`destroyBlock` отклоняет изменения в зоне (в том числе `/setblock`/`/fill`,
    которые MCreator-бедствия запускают от своего имени); взрывы (`ExplosionEvent.Detonate`) в этом контексте или от такого существа не рушат блоки зоны
    (иначе выпал бы лут без разрушения). Без оберега в измерении — одна проверка поля.
  - Weather2 — торнадо рвёт блоки через отменяемое `BreakEvent` от `weather2FakePlayer` (включено `blockBreakingInvokesCancellableEvent = true`
    в `pack/config/Weather2/Misc.toml`), в зоне событие отменяется.
  - **Не защищено**: вода цунами и огонь пожара, поставленные снаружи, дальше растекаются/распространяются по ванильным правилам и могут зайти в зону;
    песок от песчаной бури Weather2; падающие блоки землетрясения, упавшие в зону.
- **Заражение Spore в зоне**: блоки не заражаются (тот же контекст — курган/Гастгебер/Протомозг снаружи не трогают блоки внутри), существа Spore
  (заражённые, курганы, ульи, споры-«запахи», снаряды) не появляются ближе `radius + edgeMargin` (16), эффекты заражения (мицелий, SRP) в зоне не накладываются
  и снимаются с вошедших (`cureInZone`, включая игроков).
- **Заражённые не входят в зону** — выбран вариант «отталкивание в полосе + убрать внутри»: в полосе `edgeMargin` у края паразит раз в 5 тиков получает толчок
  наружу, сбрасывает путь и цель внутри зоны; если всё же оказался внутри (телепорт, падение, призыв в обход) — убирается без лута. Почему так: чистое
  отталкивание не держит телепортирующихся/летающих калимити, а деспавн на границе позволил бы «стирать» боссов, подманивая их к краю; полоса снаружи
  отталкивает, удаление — только внутри. Ограничение: стрелки и плевки заражённых из полосы могут долететь в зону (снаряд убирается проверкой раз в 5 тиков).
- Интеграция без зависимостей: Spore/SRP узнаются по пространству имён и id эффектов, Weather2 — рефлексией; без этих модов оберег работает и не падает.
- Конфиг `pack/config/disaster_ward-common.toml` (новые: `protectBlocks`, `steerStorms`, раздел `[parasites]`).

**Тест** `scripts/tests/sporeward.js` (запуск: `EXTRA_SERVER_SCRIPTS=<папка только с ним> TEST_COMMANDS=<файл «#sleep 420»> scripts/test-server.sh <папка>`,
свежий мир). Все проверки `SWCHECK … OK`: радиус 96 и граница; паразит в центре и курган у края не появляются, снаружи появляется; корова в зоне не получает
мицелий, снаружи получает мицелий и SRP-заражение, после входа в зону эффекты сняты; визер (босс) не заражается; заражение блоков Spore (`SpreadInfection`
кургана в его контексте) — внутри 0 блоков, снаружи 131; взрыв из контекста бедствия на краю — внутри 0 разрушено, снаружи разрушено;
телепортированный внутрь паразит убран; паразит в полосе вытолкнут наружу (x 104 → 115); `BreakEvent` торнадо Weather2 в зоне отменён, снаружи нет;
буря Weather2 у края развёрнута; оберег не в списке отражателей Weather2; **землетрясение Natural Disasters! у угла зоны** за ~15 с разрушило 651 блок
диагонали снаружи и 0 внутри (отклонено 449 изменений). `disasterward.js` обновлён (проверка отражателя Weather2 → «не отражатель»).
**Не проверено скриптом**: настоящий торнадо Weather2, рвущий постройку на краю зоны (проверено только событие разрыва и разворот бури); метеоры/цунами/пожар
целиком (механизм тот же, что у землетрясения); естественное распространение кургана во времени (проверен вызов его метода заражения в контексте тика);
отталкивание калимити и летающих; вход клиента на сервер с SRP System (клиентский прогон не делался).

### Оберег и заражение: фактическая проверка, оберег 1.2.1 (поток 52, 2026-10-19, просьба владельца)
Вопрос владельца: «блокирует ли наш Оберег распространение мицелия и лечит ли заражённых игроков». Проверено на тестовом сервере (1.20.1, Forge 47.4.26, сборка целиком,
свежий мир): `scripts/tests/wardinfect.js` (запуск и конфиг для «настоящего кургана» — в шапке файла), игрок — Forge `FakePlayer` в режиме **выживания**, добавленный в мир
(`level.players` его видит), мобы — настоящие. 32 проверки `WICHECK … OK`, 0 `FAIL` (до исправления 1.2.1 две проверки про выгруженный чанк оберега были `FAIL`). Оберег (0,150,0), радиус 96: внутри x,z ∈ [−96; 96], запас `edgeMargin` 16 (до 112).

**Что есть в сборке** (по jar): у Spore нет заражения биомов и нет «заражённых» биомов — только блоки (`spore:infested_*`, `biomass_block`, мембраны, фолиаж; тег `spore:fungal_blocks`), биом при заражении не меняется
(`dark_forest → dark_forest` после 2000+ заражённых блоков). Распространяют блоки существа `spore:*` (по коду jar: Курган, Гастгебер, Протомозг, Опухоль улья, Щупальце; метод `SpreadInfection`
в тике существа), а также игрок предметом **грибная костная мука**. «Scape and Run Parasites» (SRP) как мод в сборке **нет** — стоит только SRP System (эффекты и превращение); у Chaos Persists
механики заражения мицелием нет (по составу jar: случайные тики — у урожаев, «кротовьей земли», кристальных муравьёв и т. п.; биомы — статичные измерения мода).

**1. Мицелий и блоки заражения**
| что | результат |
|---|---|
| заражение внутри зоны, включая последний столбец x = 96 | **0 блоков**: и ручной вызов `SpreadInfection` в контексте кургана (центры x = 100, 97, 96, 60), и **настоящий курган** снаружи (x = 113, кулдаун 1 с, радиус 30 из тестового конфига, 17 с: снаружи 2038 блоков, внутри 0 — контрольный курган вне зоны заразил 645 блоков на тех же x ≤ 96) |
| первый столбец снаружи x = 97 и полоса запаса 97–112 | **заражается** (запас у края защищает от *появления* паразитов и отталкивает их, но блоки в полосе не защищены: защита блоков — ровно по радиусу) |
| заражение снаружи заходит внутрь | **нет**: курган в 113 с радиусом 30 дотягивается до x = 83 — заражение обрывается на x = 97 |
| уже лежавшее внутри заражение | **остаётся** (оберег его не убирает и не лечит; блок, поставленный командой, цел и через 17 с) |
| биомы | не меняются (ни Spore, ни оберег биомы не трогают) |
| **не блокируется** | действие игрока: грибная костная мука в руке — в зоне заразила 134 блока, снаружи 297 (это не тик паразита; сознательно не закрываем — игрок сам решает) |

**2. Заражённые игроки (выживание)**
- Снаружи на игрока ложатся все 14 эффектов Spore и SRP System; при **входе в зону** снимаются **`spore:mycelium_ef`** и **`srpsystem:infection`** — через **≤ 5 тиков (0,25 с)** (проверка раз в 5 тиков; в тесте ровно 5). Повторно в зоне эти два эффекта не накладываются (событие `MobEffectEvent.Applicable` → отказ).
- Край: x = 96,4 — вылечен, x = 97,4 — не вылечен (граница лечения = граница зоны, без запаса +16).
- **Остаются** (это не «заражение», а боевые эффекты существ Spore/SRP; список — `infectionEffects` в конфиге оберега): `spore:biled`, `spore:corrosion`, `spore:frostbite`, `spore:ignitable`, `spore:madness`, `spore:marker`,
  `spore:starvation`, `spore:symbiosis`, `spore:uneasy`, `srpsystem:boom`, `srpsystem:nude`, `srpsystem:reborn`. Они сами заканчиваются по времени; новые наложить в зоне можно (паразиты в зону не заходят, поэтому на практике их источника нет).

**3. Мобы**: заражённые снаружи житель и зомби (мицелий + SRP) после входа в зону лечатся (за те же ≤ 5 тиков); паразиты `spore:*` (человек, житель, рыцарь, прыгун, курган, хаск), телепортированные внутрь, **убираются** (6 из 6);
в полосе запаса паразита выталкивает (`sporeward.js`). Боссы не заражаются нигде (`immuneBosses`, визер).

**4. Ограничения**
- **Измерения**: оберег действует **только в том измерении, где стоит** (таблица оберегов — по измерениям). Оберег в Верхнем мире Нижний мир и Энд не закрывает: там курган на тех же координатах появился и заразил 208 блоков.
  Поставленный в Нижнем мире — работает так же (0 блоков, курган убран); в Энде — ставится и действует. Нужен свой оберег в каждом измерении, где нужна защита.
- **Выгруженные чанки**: защита блоков (`setBlock` в контексте паразита) от загруженности чанка оберега не зависит. **Найдено и исправлено в 1.2.1**: проверка раз в 5 тиков (лечение, удаление и выталкивание паразитов)
  пропускала оберег, чей чанк выгружен (`level.isLoaded`), — при обереге в 96 блоках от принудительно загруженного угла зоны житель с мицелием **не лечился**, а `spore:inf_human` **не убирался** (на тесте FAIL до исправления);
  теперь проверка идёт всегда (в выгруженных чанках сущностей нет — стоит копейки).
- В незагруженных чанках зоны ничего не тикает: ни курган, ни мобы — заражаться нечему.
- Заражение блоков остаётся возможным для действий вне «контекста паразита»: костная мука игрока, команды `/setblock`/`/fill` (так и задумано).

**Таблица для владельца: что Оберег снимает с игрока** (`scripts/tests/wardeffects.js`: эффект наложен снаружи зоны на игрока в выживании, игрок перенесён в зону, через 25 тиков проверка; затем попытка наложить в зоне). «Источник» — по названию/описанию в jar.
| id | мод | что делает | снимает? (тест) | в зоне накладывается? | предложение |
|---|---|---|---|---|---|
| `spore:mycelium_ef` («Мицелий») | Spore | заражение мицелием: голод, затем урон `mycelium_overtake`, смерть → заражённый | **да** (≤ 5 тиков) | нет | уже снимается |
| `srpsystem:infection` («Заражение паразитом») | SRP System | при ≤ 30 % здоровья превращает в заражённого | **да** | нет | уже снимается |
| `spore:madness`, `spore:uneasy` | Spore | безумие/тревога: галлюцинации, помехи; наносят заражённые и калимити | нет | да | **нет**: боевые дебаффы существ, в зоне источника нет; проходят сами |
| `spore:marker`, `spore:starvation`, `spore:biled`, `spore:corrosion`, `spore:ignitable` | Spore | метка для охотников, голод, жёлчь, коррозия, воспламеняемость | нет | да | **нет**, то же |
| `spore:frostbite`, `spore:symbiosis` | Spore | «полезные» (BENEFICIAL) эффекты для заражённых/симбионтов | нет | да | **нет**: не вред |
| `spore:stunt` | Spore | есть в lang, **в реестре нет** | — | — | — |
| `srpsystem:reborn`, `srpsystem:nude`, `srpsystem:boom` | SRP System | возрождение заражённым, «обнажение», вздутие-взрыв (выключено `target_mod_ids = []`) | нет | да | **нет** |
| `lycanitesmobs:plague` («Чума») | Lycanites | яд и **заражает ближних существ** чумой на уровень ниже (единственный по описанию «заразный» эффект вне Spore) | нет | да | **на решение владельца**. За «добавить»: настоящая зараза. Против: в зоне Lycanites-мобы разрешены, игрок станет неуязвим к их чуме (баланс боёв). Рекомендация: **нет** (оставить как боевой яд) |
| `lycanitesmobs:decay`, `ebwizardry:decay` | Lycanites, Wizardry Redux | «гниение»: меньше исцеления / урон со временем | нет | да | **нет** |
| `cataclysm:ghost_sickness` («Призрачная болезнь») | Cataclysm | дебафф от призрачных мобов | нет | да | **нет** (боевой дебафф босса) |
| `irons_spellbooks:blight` («Порча») | Iron's Spells | −5 % урона и −10 % лечения за уровень | нет | да | **нет** |
| `clanginghowl:neurotoxin`, `ars_elemental:venom`, `necromancersdelight:poisonous_spore` | Clanging Howl, Ars Elemental, Necromancer's Delight | яды/нейротоксин/ядовитые споры (от оружия, заклинаний, еды) | нет | да | **нет** |
| `bobsoriginiumdream:distortion`, `oristop`, `oristormeffect`, `afraid`, `bleed` | Bob's Originium Dream | дебаффы ориджиниума и бури (искажение, запрет, буря, страх, кровотечение) | нет | да | **нет**: бури и рост ориджиниума Оберег и так не пускает в зону |
| `minecraft:poison`, `wither`, `hunger`, `nausea`, `weakness` | ваниль | обычные яды (контроль) | нет | да | нет |
| **атрибут `bobsoriginiumdream:orillness`** («Орипатия», индекс рудной болезни) | Bob's Originium Dream | накапливается от урона `oridamage` (кристаллы, мобы, буря), гейт — игровое правило `oriillness`; лечится лекарствами мода | **нет** (30 → 30 в зоне) | значение не блокируется | **на решение владельца**. Это прогрессирующая болезнь с лекарствами, а не эффект; бесплатный сброс в зоне обесценит медицину Bob's. Рекомендация: **нет**; источники (рост ориджиниума, ядра, буря) в зоне и так закрыты |
| атрибут `bobsoriginiumdream:oridisease` (тип болезни) | то же | тип рудной болезни, ставится при заражении | нет (2 → 2) | — | как орипатия |
| атрибуты `orillnessprotect`, `oricompletelyprotect` | то же | защита от орипатии (броня «oriprotect», чары) | не затрагиваются | — | — |
Список снимаемых эффектов — `parasites.infectionEffects` в `pack/config/disaster_ward-common.toml`; добавление id туда — одна строка (применяется и к «не накладывается в зоне», и к «снимается»). Контроль настоящих SRP (Viral, Primitive и т. п.): мода Scape and Run Parasites в сборке нет, этих эффектов нет.
Alex's Mobs, Mowzie's, Cataclysm (кроме призрачной болезни), Iron's (кроме порчи): заразных эффектов/болезней по названиям и описаниям эффектов в jar не найдено (просмотрено 999 эффектов сборки по ключевым словам infect/disease/plague/virus/parasite/fung/spore/mycel/sick/pathogen/toxin/blight/decay/corrupt/fever).

**Исправление в оберег 1.2.1**: `WardEvents.onLevelTick` — убрана проверка `level.isLoaded(ward)` (см. выше). Версия мода 1.2.0 → 1.2.1, jar `pack/mods/disaster-ward-1.2.1.jar`. Откат — revert PR (вернётся 1.2.0 с дырой для выгруженного чанка оберега).
Версию сборки не поднимали (правило потока 47 ещё не влито).
**Варианты, которые НЕ делали** (меняют поведение): (а) очищать уже лежащее заражение в зоне (периодический обход блоков `spore:infested_*` → исходные; нагрузка и «возврат» блоков — решение владельца);
(б) защищать полосу запаса 97–112 от заражения блоков; (в) запретить костную муку в зоне; (г) добавить в `infectionEffects` боевые эффекты (`spore:madness`, `spore:marker`, …); (д) если появится настоящий SRP (`srparasites`) — добавить его в `parasites.namespaces`.

## Ориджиниумная буря Bob's Originium Dream + оберег 1.2.0 (поток 32, 2026-10-18, решение владельца)
Владелец: «пусть буря имеет небольшой шанс произойти, однако монстры не могут появляться на территории оберега, но проходить могут сквозь неё»;
постройки в зоне от падающих блоков и молний бури защитить, ночь от бури не трогать. Позже (по #89): «Правила на рост ореджиниума включи, пусть растёт
потихоньку, медленно не заходя на зону оберега».

**Как устроена буря** (код 1.1.1, MCreator; переменные `bobsoriginiumdream_worldvars` — отдельно на каждое измерение):
- Запуск — `OristormpredictProcedure` на `PlayerXpEvent.XpChange`: каждое получение опыта (каждая сфера) +1 к счётчику `ori_storm`; при
  `ori_storm ≥ oristormfrequency` (по умолчанию 200) центр бури — ±100 блоков от игрока, сообщение «源石风暴将在附近发生», через `oriwait`
  (12000 тиков = 10 мин, ожидание `queueServerWork` — в памяти) ставится ночь (`setDayTime(13000)`) и `oristorm = true`. Шанса нет — это счётчик,
  общий для всех игроков измерения; ферма опыта вызывала бы бурю постоянно.
- Тик бури — `OristormbeginProcedure` (`LevelTickEvent`, END), призывы на высоте 200 в квадрате **±300** от центра, `S = oristormsummon`:
  червь `evildustoriworm` (иммунен к падению) и большой огненный шар вниз — раз в S/4 тиков; ядро ориджиниума (падающий блок) — раз в S/2;
  молния — раз в S; **блок бури** (падающий) — раз в 2·S, через 100 тиков после приземления ставит шип `oristorm_spike` **50×53×57**
  (взрыв силы 4 без разрушения + структура поверх рельефа). Длительность **5000 − 10·S** тиков. Чем больше S, тем реже призывы и короче буря:
  | S | длительность | черви и шары | шипы |
  |---|---|---|---|
  | 10 | 4900 тиков (4 мин) | ~2450 + ~2450 | ~245 |
  | 40 (по умолч.) | 4600 (3,8 мин) | ~460 + ~460 | ~57 |
  | **200 (сборка)** | **3000 (2,5 мин)** | **~60 + ~60** | **~7** |
  | ≥500 | 0 — буря сразу кончается | — | — |
- Ошибка мода: если сервер выключили во время ожидания `oriwait`, флаг `oristorm_begin` остаётся в сохранении, и буря в этом измерении больше не начинается.
- Прочие правила: `alloworigrow` — рост ориджиниума (ядра разрастаются блоками, урон 8 рядом, из ориджиниума появляются мобы); `oribreak` —
  снаряды сарказа-заклинателя (`orimagic`) ломают блок, куда попали (к буре не относится).

**Настройки сборки** (`pack/kubejs/server_scripts/oristorm_rules.js`, один раз на мир, флаг `mm_oristorm_rules` в persistentData сервера —
потом правила можно менять вручную): `oristorm=true`, `oristormfrequency=100000` (опытом бурю практически не вызвать), `oristormsummon=200`,
`alloworigrow=true` (рост — «потихоньку», см. ниже), `oribreak=false`. Поручение предлагало `oristormsummon≈10` — по коду это в ~40 раз больше призывов (таблица выше), поэтому 200.

**Оберег 1.2.0** (`mods-src/disaster-ward`, `OriStorm.java`, раздел `[oriStorm]` в `disaster_ward-common.toml`):
- **Шанс вместо счётчика** (`roll`): раз в `rollTicks` (12000 = 10 мин) в Overworld, если там есть игрок в выживании, бросок с шансом
  `rollChance` (0,055) → запуск бури у случайного такого игрока тем же кодом мода (`OristormpredictProcedure.execute`). Среднее время до бури
  12000 / 0,055 ≈ 218 000 тиков **≈ 3 часа игры** (+10 мин предупреждения). Выключить бури: `/gamerule oristorm false`.
- **Зона** (`protect`): наши обработчики `LevelTickEvent` END с приоритетами HIGHEST/LOWEST окружают тик бури; призывы из `stormEntities`
  (червь, огненный шар, молния, падающий блок) ближе `radius + edgeMargin` отменяются (`EntityJoinLevelEvent`, HIGHEST), изменения блоков в зоне
  в это время отклоняются (контекст `WardGuard`). Тик блока бури (`ServerLevel.tickBlock`, миксин) — тоже контекст: шип не ставит блоки в зоне,
  сам блок бури в зоне убирается (иначе взрывался бы раз в 5 с). Червь, зашедший снаружи, и черви из яиц/команд/обычного спавна не трогаются.
- **Незагруженные чанки** (`skipUnloaded`): призывы бури в незагруженных чанках пропускаются. Причина — замер: мод при падающем блоке сначала
  ставит воздух в точке появления (`FallingBlockEntity.fall` → `setBlock`), а Animus на появлении молнии читает блок под ней — оба **синхронно
  грузят/генерируют чанк** в тике сервера (jstack: `ServerChunkCache.getChunkBlocking` из `OristormbeginProcedure` и `AnimusEventHandler.onLightningStrike`).
- **Зависший запуск** (`fixStuckStart`): при старте сервера снимается `oristorm_begin` без идущей бури.
- Ночь во всём измерении от бури не трогаем.

**Рост ориджиниума** (`alloworigrow=true`; оберег 1.2.0, `OriGrowth.java`, раздел `[oriGrowth]`; @Pseudo-миксины на процедуры Bob's) — факты из кода 1.1.1:
- **Шаг роста** (`oriblockb`, `OrigrowProcedure`): раз в 2400 тиков (2 мин), только если в 50 блоках есть игрок (или правило `redstoneaction`).
  Блок становится `oldoriblock`, на **случайную соседнюю клетку** (x±1, z±1, тот же y) ставит новый `oriblockb` — **заменяет любой блок**, в том числе
  постройку игрока (проверка «твёрдый сосед» делается по другим случайным клеткам; у сундуков и т. п. содержимое выпадает по ванильным правилам),
  и с шансом 30 % ставит **ядро на клетку над собой**, тоже заменяя что там стоит. Каждый шаг даёт не больше одного нового фронта; в воздухе рост затухает.
- **Откуда растущие блоки:** шипы бури (по 37 `oriblockb` в каждом), жидкость пылевого червя при уроне (`oriblockb` под ней). Рудные жилы `oriblockb`
  в биоме `oridesert` (добавлен модом в Overworld) от генерации не растут — им не назначается тик.
- **Ядро** (`oriblock_core`, `Origrow2Procedure`) на каждом случайном тике (~раз в 68 с, только у игрока): урон 8 всем мобам и игрокам в выживании
  в радиусе 4 и призыв монстров — originiutant (40 %, +40 % translationbase) или oripuppt (60 %, +40 % каменный паук-мутант). Originiutant при
  `mobGriefing` **ломает 8 блоков вокруг себя без дропа**. Ядро ломается алмазной киркой.
- **Жидкость ориджиниума** (`oriliquid`, ставит пылевой червь у себя под ногами при уроне) при любом обновлении соседа **ставит воздух на 1–3 блока над собой**.
- Ещё мобы Bob's взрываются (`MOB`-взрывы — подчиняются `mobGriefing`, как криперы) — к росту не относится, не трогали.

**«Потихоньку»** — у мода нет настроек скорости, поэтому шанс в обереге: шаг роста выполняется с шансом `growChance` = 0,25 (пропущенный шаг не теряется —
блок сам переназначает себе тик через 2 мин): в среднем шаг раз в 8 мин вместо 2. Случайный тик ядра — с шансом `coreChance` = 0,1 (~раз в 11 мин вместо 68 с).
**Зона:** в квадрате `radius + edgeMargin + 2` (соседняя клетка) отменяются шаг роста, тик ядра, жидкость червя, её «воздух над собой», ядро на месте
заражённого (`Ori_infect*`, `Infectoriman`) и ломание блоков originiutant'ом; шип бури в полосе `edgeMargin` тоже не ставит блоки.

**Тест** `scripts/tests/oristormward.js` (`EXTRA_SERVER_SCRIPTS=<папка только с ним> TEST_COMMANDS=<файл «#sleep 1080»> scripts/test-server.sh <папка>`):
ward в (0,200,0), фейковый игрок в центре зоны, `OriStorm.start`, `oriwait 100`. Все проверки `OSW … OK`: правила мира выставлены скриптом;
блок бури в зоне не ставит шип (0 блоков Bob's), снаружи — ставит (2802 блока); буря идёт 3000 тиков, призывов 172: **26 отменено в зоне**,
112 пропущено в незагруженных чанках (в тесте нет игроков — загружены только чанки `forceload`); после бури в зоне 0 червей/падающих блоков бури;
червь, заведённый снаружи (`tp`), и червь из команды в зоне остаются. **Тик сервера**: до бури 22,0 мс; во время бури **без** пропуска
незагруженных чанков — 309–405 мс в среднем, пики 924–2133 мс; **с пропуском — 18,4 мс, максимум 22,9 мс**. `SERVER OK`.
**Рост** (тот же тест, `redstoneaction=true` вместо игрока рядом, 6,2 мин = 3 тика роста; два прогона): ряд из 39 семян у края снаружи (x = 115,
зона+полоса — 112): в зоне **0** блоков ориджиниума, ближайший к зоне — x = 114; поле из 100 семян в камне: **62–67 шагов роста** (≈ 6–6,5 шага на семя
в час; у мода без оберега было бы ~30), 79–84 активных `oriblockb`, 14–15 новых ядер; пропущено броском 70–74 % попыток при шансе 0,25.
**Ядра** (случайные тики без живого игрока не идут — тест вызывает `randomTick` сам, 20 ядер снаружи и 10 в зоне по 10 раз): в зоне все 100 тиков отменены,
монстров ориджиниума в зоне 0; снаружи из 200 тиков сработали 20 (10 %), призванные монстры падают с висящих в воздухе тестовых ядер (выжил 1).
Тик: до бури 21–22 мс, во время бури 15,6–17,6 мс (макс 23,5), после бури с ростом 22,3–26,8 мс (единичные пики 228–311 мс). `SERVER OK`.
Не проверено: бросок по времени в долгой игре (механизм запуска тот же `OriStorm.start`), снятие зависшего запуска после перезапуска,
вид бури у игроков (клиент — `docs/client-checklist.md`).

## WorldEdit 7.2.15 (2026-10-13, решение владельца В18)
Modrinth `1u6JkXh5`, версия `Wrlqaul6`, Forge 1.20.1, сторона `both`, в `pack/modlist.txt`. `test-server.sh`: `SERVER OK` (Done 32 с), в логе «WorldEdit for Forge (version 7.2.15) is loaded», команды зарегистрированы, ошибок нет.
Команды `//…` — по правам OP (разрешений-мода в сборке нет, действует уровень оператора). Клиентский прогон не делался (мод серверный по сути, интерфейса нет). Инструкция переноса построек — `docs/friends.md` («Администратору»).

## Clanging Howl 1.1.0 (поток 20, 2026-10-17, решение владельца В23)
Автор — Mongoose_artist (владелец), Polarice3; CurseForge project 1367022, ModJam 2025, лицензия All Rights Reserved, **стороннее скачивание
запрещено** (в API нет `downloadUrl`) → jar `pack/mods/clanging-howl-1.20.1-1.1.0.jar` лежит в репозитории (правило CLAUDE.md), строка `#jar` в
`modlist.txt`. Единственный мод с таким названием; Forge 1.20.1, сторона **both**. Зависимости: GeckoLib (≥84) и Curios (≥5.3.4) — уже в сборке;
JEI необязательна. Добавляет: метеоритные дожди, внеземные объекты/гнёзда/исследовательские станции, мобов-техноплоть (гематома, охотник, туша,
кровораспространитель…), энергогаджеты (curios-слоты heart/legs/feet), броню-инструменты из внеземной стали.
Конфликты: теги `forge:ingots`/`ores` содержат только свои предметы (Almost Unified не затрагивается — `steel` в `unify.json` это `forge:ingots/steel`);
слоты Curios `replace:false` — с остальными модами складываются. Русификация — см. docs/russification.md.

**Прогон `test-server.sh` (max-tick-time=-1): `Done (48.6s)`**, 152 ERROR в логе — фоновые, как у остальных модов; строк с `clanginghowl` уровня ERROR/exception нет.
Единственное — WARN «config/clanginghowl.toml исправлен до значений по умолчанию» (первый запуск: метеоритный дождь включён, раз в 15 дней).
Не проверено: клиент (рендер GeckoLib, перевод в игре), реальный метеоритный дождь и спавн мобов/структур в мире, поведение рядом с Lycanites/Cataclysm.

## Chaos Persists 0.9.1 — ремейк OreSpawn (поток 23, 2026-10-17, решение владельца В16)
CurseForge 1460238, файл 9130290, Astryxion, All Rights Reserved. Jar `pack/mods/chaospersists-1.20.1-0.9.1.jar`, сторона both, обязательных зависимостей нет.
Полное сравнение с OreSpawn 1.7.10 и находки — **`docs/orespawn.md`**. Коротко:
- потолок здоровья 1024 обрезал бы King, Queen, Mobzilla → добавлен **AttributeFix** (mr `attributefix`, both);
- рецепты ремейка создаются в коде и не видны KubeJS и Almost Unified;
- металлы (уран, титан, соль, рубин, аметист) не стоят в тегах `forge:` и **намеренно не объединяются**;
- `chaospersists:utopia` добавлен в `#minecraft:is_overworld` — туда попадут мобы и руды других модов.

**Прогоны `test-server.sh`:**
- `Done (81.8s)` — первый запуск, 153 ERROR, от ремейка один (потолок здоровья);
- с AttributeFix — `Done (35.3s)`, 152 ERROR.

Первый тик после Done ~136 с (WorldEdit + 6 новых измерений; `max-tick-time=-1` обязателен).
Не проверено: клиент, измерения и бои в игре, HP боссов в бою.

**Доводка (поток 25, 2026-10-17, ветка `claude/orespawn-tune`)** — подробности и числа в `docs/orespawn.md`, раздел «Доводка»:
- у мода **нет в конфиге весов естественного спавна** (они зашиты в `EntityRegistry.addSpawn`), `LessLag` режет только декор (бабочки, комары, кукуруза, муравьи), а не спавн;
  поэтому спавн мобов в Overworld прореживает наш KubeJS-скрипт `orespawn_spawn_thin.js` (оставляет 25% попыток);
- `LessOre=1` делит число попыток генерации каждой руды на 3 (`ChunkOreGenerator`); размер жилы устроен нелинейно (эллипсоид, радиус ∝ clumpsize):
  clumpsize 4→3 даёт ещё −90% блоков, clumpsize 2 — **ноль** блоков; поэтому жилы мельчим осторожно;
- сообщений «конфиг прочитан» мод в лог не пишет; применение подтверждено подсчётом руды на новых чанках (`scripts/tests/orecount.js`);
- русский перевод ремейка дописан: 427 строк (`pack/resourcepacks-src/russian-moded/assets/chaospersists/lang/ru_ru.json`), `lang_validate` — 0 ошибок;
- `test-server.sh` с итоговым конфигом и скриптом — `SERVER OK: Done (21.3s)` (мир уже создан), 153 ERROR = прежний фон 152 + известная строка ремейка про потолок здоровья; ошибок KubeJS нет.


## Iron Chests 14.4.4 (поток 26, 2026-10-17, решение владельца)
Оригинал alexbegt (Modrinth `iron-chests`, GPL-3.0, both, `ironchest-1.20.1-14.4.4.jar`): сундуки медь/железо/серебро/золото/алмаз/кристалл/обсидиан и улучшения.
- Зависимости только Forge ≥47 и Minecraft 1.20.1; ошибок и предупреждений от `ironchest` в логе нет.
- Дублей нет: Iron Chests: Restocked, Upgraded Iron Chests, Metal Barrels, Sophisticated Storage в сборке не стоят; Quark добавляет только сундуки по породам дерева. Аддонов-связок под 1.20.1 Forge не найдено — не добавляли.
- Русский перевод: `ru_ru.json` внутри jar покрывает все 36 ключей en_us — наш пак не менялся.
- `test-server.sh`: `SERVER OK: Done (50.9s)`, 153 ERROR в логе — как до мода (ни одной от ironchest).
- Не проверено: крафт улучшений сундуков и рецепты с серебром (зависят от тегов `forge:ingots/silver`, Almost Unified) — в игре.

## «Охотники Бездны»: прыжок 10 блоков → 3 (поток 28, 2026-10-17, просьба владельца)
Жалоба: у «Охотников Бездны» прыжок ≈10 блоков, неудобно. Разбор:
- Раса `arks:seahunter` (Arknights Races 1.5.3) **прыжка не даёт** (силы `seahunter/modify|status|waterful` — здоровье, урон, плавание, регенерация, вода; в `data/arks/` нет ни `jump`, ни атрибута прыжка).
- Источник — мод **Arknights_Weapon 1.5.6** (MCreator, всё зашито в байткоде): эффект `arknights_weapon:abyssal_hunters` («Глубинный охотник», игла генной модификации) через 6 с после наложения выдаёт на 1800 тиков
  Прыгучесть с усилением **10** (+уровень эффекта; союзникам рядом то же) = «Прыгучесть XI», ≈12 блоков. Сверх того броня образца «Агор» (набор «Охотника из бездны»): **ботинки** — Прыгучесть усиление 6 (VII, ≈7 блоков),
  **поножи** — 3 (IV, ≈4 блока). Датапаком/конфигом это не меняется (значения в коде), поэтому — патч байткода.
- **Сделано:** `patches/abyssal-jump/` (ASM, `build.sh <тестовый сервер>`): усиление Прыгучести в этих трёх классах → **2** («Прыгучесть III», ≈3,3 блока: ваниль 1,25 → I 1,8 → II 2,5 → III 3,3). Эффект: `10 + уровень` → `2 + уровень`.
  Остальные эффекты (скорость, сила, сопротивление, регенерация, ночное зрение…) не тронуты. Применено к `pack/mods/arknights_weapon-1.5.6-mmport.jar` (порт для Rise-процедуры сохранён; патч поверх), `packwiz refresh`.
- Другие источники Прыгучести в сборке (не менялись, не «Охотники Бездны»): `SnowSuitLeggingsProcedure` (Arknights_Weapon, поножи набора «Снежный», усиление 7), Caerula Arbor — `NetherseaBuffFunc`, `EatArmaticoffee`
  (кофе), `NetherseaWalkerExtraFunc`, `DamagedByNethseabrand`. Ванильные Jump Boost зелья/маяк — как прежде.
- Проверка: `scripts/tests/abyssaljump.js` (фейковый игрок; запуск `TEST_COMMANDS` с `#sleep 220` — первый тик после Done ≈2 мин). До патча: `effect amp=10`, `boots amp=6`, `leggings amp=3`; после: `OK amp=2` во всех трёх;
  `SERVER OK: Done (32.3s)`. Не проверено: реальный прыжок игрока на высоту (ожидание по формуле ванильной физики — 3,3 блока), клиентский показ уровня эффекта.
- Побочное: при проверке на «чистой» папке один раз `ConcurrentModificationException` в Aether при common_setup (гонка загрузчика, ModernFix `MappedRegistry`); повторный запуск прошёл — к патчу не относится.

## Ars Nouveau и аддоны: «Incorrect key … was corrected» (поток 28, 2026-10-17)
Жалоба: в логах игроков сотни WARN `ForgeConfigSpec: Incorrect key general.cost was corrected from null to its default`. Разбор
(Ars Nouveau 4.12.7, Ars Elemental 0.6.8, Ars Additions 1.6.7, Ars Technica, Ars Creo, Ars Instrumentum и др.):
- **В репозитории нет ни одного конфига Ars или его аддона** (`pack/config/`, `pack/defaultconfigs/`) — стартовых значений мы не задавали,
  поэтому ключей, не совпадающих со схемой, у нас нет, и править нечего (значения не менялись). Смысл настроек не тронут.
- Источник шума — **создание файлов при первом запуске**: Ars пишет по файлу на каждый глиф/форму/эффект (`config/ars_nouveau/glyph_*.toml`,
  `ars_elemental/`, `tomeofblood/`…), Forge создаёт файл и для каждого ключа пишет WARN «corrected from null». Все 13 973 строки первого прогона
  сервера (и 7 454 на клиенте) — именно «from null»; ни одной «устаревший/лишний/не того типа ключ». Это не вина Ars: так ведёт себя любой
  мод на `ForgeConfigSpec` при первом запуске (в списке и Bumblezone, Zombie Have Ears, Alex's Caves, Clanging Howl…).
- Проверка (сервер, папка вне репо, `scripts/test-server.sh` дважды подряд на одной папке): запуск 1 — 13 973 WARN «Incorrect key» (все `from null`),
  `SERVER OK: Done (58.7s)`; **запуск 2 — 3 WARN, ни одного от Ars**, `SERVER OK: Done (29.9s)`.
  Клиент (`scripts/test-client.sh`, `.mrpack`, дважды): запуск 1 — 7 454 WARN (все `from null`), запуск 2 — 2 WARN, `CLIENT OK` оба раза
  (в первом `Mixin apply failed … lycanitesmobs LightTextureMixin` — прежняя известная строка, см. «затемнение Lycanites»).
- Остаток (2–3 строки при каждом запуске, не Ars): Mechanical Botania `rpmvalues` и Legendary Survival Overhaul `temperature.wetness.Wetness Immunity
  Mounts` — Forge считает списки невалидными и «исправляет» их на то же значение (`from [8,16,32,64,128] to its default [8,16,32,64,128]`);
  `soulsearchers_lens.creatureModifiers` (`[minecraft:villager,1.5]` → то же). Безвредны; поменять значения тут нечем — формат списка задан модом.
- Если у игрока WARN повторяются **при каждом запуске** — значит, лаунчер каждый раз начинает с пустой папки `config/` (новый экземпляр/«чистая»
  переустановка/удаление `config`), а не конфиг сборки неверен. Проверка: открыть `config/ars_nouveau/` после первого запуска — файлы должны остаться.
  Класть в `pack/config/` сгенерированные по умолчанию файлы Ars (≈240 штук) **не стали**: они заморозят значения по умолчанию и при обновлении Ars
  дадут настоящие «Incorrect key» (устаревшие ключи); к тому же `packwiz` перезаписывал бы у игроков их правки.
- Если понадобится менять значения Ars (стоимость глифов и т. п.) — править через KubeJS/датапак либо класть в `pack/config/` только нужные файлы целиком (Forge допишет недостающие ключи с одним WARN «from null»).

## Клиентские удобства: mm-perf 0.2.0, Controlling, Potato Craft 8x (поток 28, решения владельца В27/В28/В30)
Всё в клиентском моде `mods-src/mm-perf` (`pack/mods/mm-perf-0.3.6-client.jar`, на сервер не попадает: серверный zip и `test-server` его не содержат).
- **Режим слабого ПК** (`LowSpecMode`): кнопка «Режим слабого ПК» / «Вернуть как было» внизу слева на экранах настроек видео (ваниль и Embeddium) и «Настройки»; клавиша `key.mm_perf.lowspec`
  (не назначена). Ставит: дальность 5, симуляция 5, графика «Быстро», облака выкл., частицы «минимум», мягкий свет выкл., тени сущностей выкл., сглаживание биомов 0, mipmap 0, лимит 60 FPS, VSync выкл.;
  Embeddium — погода/листва «Быстро», виньетка выкл. (через `SodiumClientMod.options().quality`, `writeChanges`), Oculus — `Iris.toggleShaders(false)`, Distant Horizons — `DhApi.Delayed.configs.graphics().renderingEnabled(false)`
  (все три — отражением, нет мода или API — шаг пропускается). Прежние значения — `config/mm-perf-lowspec.json` до «Вернуть». Анимации текстур: у ванили нет настройки, у Embeddium `animateOnlyVisibleTextures` уже включено.
- **Клавиши модов: ваниль + JEI** (`ModKeys`, решение владельца 01.12 вместо возврата заводских 30.11, а то было вместо В28): назначенными остаются только ванильные клавиши и клавиши JEI (`key.jei.*`), у всех остальных модов назначение сброшено на «Не назначено» — нужное игроки назначают сами. Миграция однократная (флаг `config/mm-perf-restore.json`, поле `unbound_mods`; назначенное игроком вручную тоже сбросилось, но только раз — после неё ничего не трогается). Заводские значения при этом не перезаписываются: «Сбросить» в «Управлении» возвращает заводские клавиши мода; снять клавишу во время игры: «Настройки → Управление → Клавиши…», клик по клавише, затем Esc. 02.12 (решение владельца): клавиши пульта Stellar Remote (`key.shooting_star_demo.stellar_remote.*` — 12 навыков The Shooting Star и аддонов SA Series/SS-21 Quasar/SX-01 Solar Flare) исключены из сброса и возвращены к заводским один раз (поле `stellar_restored`, 0.3.6). Меню пульта — тоже исключение: в 0.3.7 искали `key.shooting_star_demo.skill_menu` (это только строка перевода, клавиши с таким именем нет) — 0.3.8 исправлено на реальное `key.rimulib.skill_menu`, заводская — H (поле `rimulib_menu_restored`); 0.3.9 добавлен скип катсцен `key.rimulib.cutscenes`, заводская — J (поле `cutscenes_restored`). История: В28 перезаписывал заводские значения на «Не назначено» (ломал «Сбросить» — R-023); 30.11 — возврат заводских всем модам (0.3.3/0.3.4; в 0.3.3 флаг миграции не проверялся и возврат срабатывал при каждом запуске); 01.12 — только ваниль+JEI (0.3.5); 02.12 — + Stellar Remote (0.3.6).
- **Память** (`MemoryWatch`): тост в главном меню, если Xmx < ~7 ГБ или > 70 % физической ОЗУ (`com.sun.management.OperatingSystemMXBean`); в мире — если занято > 90 % кучи **после** последней сборки мусора около 30 с,
  тост «Память почти закончилась — включите Режим слабого ПК» (не чаще раза в 10 минут).
- **Controlling 12.0.2 + Searchables 1.0.3** (MIT, client): поиск по названию в экране «Управление» и кнопка «только конфликты». Поиск по моду: у 372 из 384 клавиш модов своя категория (группируются по моду),
  в ванильных общих категориях только 12 (`key.dragon_*`, `natural_disasters`, `contigency_contract`, `special_ability`, `create_sa`) — 3 %, подпись мода не добавляли.
- **Ресурспак низких текстур**: Potato Craft-8x v1.4 (автор — Saransh, https://modrinth.com/resourcepack/potato-craft-8x; CC-BY-4.0, изменений нет; ванильные 8×8, текстуры модов не меняет — выигрыш небольшой), лежит в `pack/resourcepacks/`, в `options.txt` **не включён**.
  Других подходящих по лицензии с покрытием модов не нашлось (Potato Graphics, 1x1 Potato — All Rights Reserved).
- **Distant Horizons по умолчанию полегче**: радиус 48, качество LOW/LOW, потоков 1 (`pack/config/DistantHorizons.toml`).
Проверка: сборка `./gradlew build` без ошибок; `test-client.sh` из нового `.mrpack` с `-Dmm_perf.selftest=true` — `CLIENT OK` (565 с), строки `MMPERF-SELFTEST`: ванильных клавиш 34 (назначено 32, `key.forward=W`),
клавиш модов 385, назначено 0, заводское не пустое 0; отвязано заводских 240; Режим: `rd 10→5, sim 6→5, graphics fancy→fast, clouds FAST→OFF, particles→MINIMAL, ao→false, fps 120→60, vsync→false`, после «Вернуть» всё как было (`restored=true`).
Второй прогон (`-Dmm_perf.selftest.assign=key.create_sa.flying` — клавиша, «назначенная игроком» F9): остаётся F9, отвязано 239 остальных. `test-server.sh`: `SERVER OK: Done (29.0s)`.
**Не проверено:** нажатие кнопки мышью и горячей клавиши (нет `xdotool`; логика та же `LowSpecMode.toggle()`, вызывается из самотеста); тосты на экране; применение Embeddium/Oculus/DH в реальном рендере (без GPU) —
ошибок отражения в логе нет, но DH к меню ещё не запущен (шаг пропускается, как задумано); вид Controlling-экрана.

## Первый тик после Done ≈ 2 минуты — виновник WorldEdit (поток 28, 2026-10-17)
Метод: `scripts`-стенд без репозитория — сервер `run.sh` на готовом мире, сразу после `Done` `jstack` потока `Server thread` каждые 5 с (40 дампов, 3,5 мин).
- `Done (29.9s)` в 18:18:37; поток сервера занят до ≈18:20:50 (**≈130 с**), затем первые нормальные тики (Northstar `PlanetTracker.updateOrbits` — доли секунды, остальное ожидание).
- **Все 25 дампов с 18:18:38 по 18:20:46 — один и тот же стек:** `ForgeWorldEdit.serverStarted` (ServerStartedEvent) → `PlatformManager.handleNewPlatformReady` → `Capability$4.ready` (WORLD_EDITING)
  → для каждого `BlockType` из реестра `getAllStates()` → `BlockType.getBlockStatesMap` → `BlockState.generateStateMap/populate/withValue` (Guava `ImmutableMap.build/equals`, `HashMap$TreeNode.find` — коллизии хэшей карт состояний) →
  `BlockStateIdAccess.register(state, id)` для каждого состояния. Это построение таблицы состояний блоков **всех модов** (десятки тысяч блоков × состояния), целиком на главном потоке, до обработки тиков.
  Мы уже встречали то же как «WorldEdit делает первый тик >60 с, сторож убивает сервер» (`max-tick-time=-1`, PR #52) — причина та же.
- Других заметных потребителей в первом тике нет: OreSpawn/DH/Spore/KubeJS в дампах не встречаются.
- Версия WorldEdit 7.2.15 — последняя для 1.20.1 Forge на Modrinth; обновлять нечем.
Варианты (не применены, нужен выбор):
1. **Оставить** (сервер всё равно запускается; игроки ждут «Done» и первые 2 мин сервер не отвечает на тики — вход возможен только после; на сильном железе время меньше).
2. **Убрать WorldEdit** с сервера/из сборки (схематики нужны администратору — `docs/friends.md`; можно держать как отдельный серверный мод, включаемый вручную) — выигрыш 130 с на каждый запуск сервера и встроенного сервера клиента.
3. **Миксин в `mm-compat`** на `Capability$4.ready`: выполнить обход в фоновом потоке (после Done сервер сразу тикает). Риск: `BlockStateIdAccess.TO_STATE` (`Int2ObjectOpenHashMap`) и `LazyReference` не потокобезопасны; команда WorldEdit в первые 2 минуты (или WE-код, читающий таблицу) может увидеть недостроенную таблицу.
   Защита: подставить блокировку/ожидание завершения в `//`-команды (`ForgeWorldEdit` `PlatformManager.getPlatformManager().getPlatformCommandManager()`), либо `synchronized` вокруг `register`. Средний объём, нужен тест `//set` под нагрузкой.

**Решение (Координатор, 2026-10-17): вариант 2.** WorldEdit — необязательный мод, по умолчанию выключен у клиента (в одиночной игре встроенный сервер тратил бы те же ≈130 с на каждый вход в мир):
`pack/mods/worldedit.pw.toml` — `[option] optional = true, default = false` (packwiz-installer спрашивает пользователя); формат `.mrpack` не знает «выключено по умолчанию», а Prism/Modrinth App ставят и optional-моды,
поэтому `scripts/mrpack-optional.py` (вызывается из `export-pack.sh`) ставит таким модам `env.client = unsupported` в `modrinth.index.json`. Сервер (`fetch-mods.py`, серверный zip) WorldEdit получает как раньше.
Включение у администратора — `docs/friends.md`, «Администратору: перенос построек».
Проверка: `export-pack.sh` — в `.mrpack` WorldEdit с `env.client = unsupported`, в серверном zip он есть; `test-server.sh` — `SERVER OK: Done (28.6s)`, WorldEdit загружен;
`test-client.sh` из нового `.mrpack` — `CLIENT OK` (582 с), `worldedit` в `game/mods` нет. **Не измерено:** вход в одиночный мир без 130 с — в стенде нет `xdotool`, а `--quickPlaySingleplayer` мир не создал
(клиент остался в меню); ожидание следует из стека (всё время первого тика — WorldEdit).

## Northstar Structures удаляло всех существ в «кратерах» Обычного мира (поток 30, 2026-10-17, баг владельца «мобы не спавнятся»)
**Симптом** (одиночная игра, новый обычный мир; суперплоский и Сумеречный лес работали): `/summon` без ответа, яйцо — только звук, естественного спавна нет.
**Причина** — `com.northstar_structures.NorthstarStructures.onEntityJoinLevel` (Create: Northstar — Structures 1.0.0): для каждого не-игрового живого существа
вызывает `ProtectedCraterAreas.isInsideProtectedCrater(seed, chunkPos)` и при попадании делает `discard()` + `setCanceled(true)`. «Защищённые кратеры» считаются
только по зерну и координатам чанка (круги радиусом 150–250 блоков в каждой ячейке 64×64 чанка + бассейн Эйткена радиусом 2400) — **измерение не проверяется**,
поэтому на Земле такие круги стали «мёртвыми зонами»: ни одно существо там не появляется и не живёт. Найдено на dedicated: корова, добавленная `addFreshEntity`,
возвращала `false` и была `DISCARDED` в (600,600) snowy_taiga и (-600,-600) jungle, но не в (0,30), (100,100), (300,300), (1000,0), (0,1000); вызов слушателей
`EntityJoinLevelEvent` по одному назвал виновника. Не виноваты: Cerbon's API/BoMD, ModernFix `remove_spawn_chunks`, Оберег, Spore/SRP, `orespawn_spawn_thin.js`.
**Исправление** — `mods-src/mm-compat` 0.5.3: миксин `NorthstarCraterJoinMixin` пропускает обработчик во всех измерениях, кроме Луны (путь измерения `moon`: `northstar:moon`, `ad_astra:moon`).
Кратеры и бассейн (структуры, фичи) — только на Луне, их это не затрагивает. После исправления корова добавляется во всех семи точках, в логе: «mm_compat: Northstar Structures onEntityJoinLevel — только на Луне».
Тесты: `scripts/tests/spawnnat.js` (диагностика + яйца/summon/естественный спавн, два фейковых игрока; `culprit` перебирает слушателей), `scripts/tests/explorecheck.js` (тики при исследовании нового мира).
Побочно: `scripts/test-server.sh` — переменные `EXTRA_CONFIG`, `SERVER_JVM_EXTRA`, `SERVER_XMX`.

## Модели Yes Steve Model: 65 готовых + Priestess, + 19 Azur Lane (поток 32, 2026-10-18, решение владельца В33)
Подробно — `docs/ysm-models.md`. Находки:
- YSM 2.6.5 не пишет в лог, какие модели загрузил и почему отверг. Счёт — по числу записей в серверном кэше
  `config/yes_steve_model/cache/server` (встроенные + свои; базу мерить прогоном с пустым `custom/` — 2026-10-18 было 26);
  неподходящая модель тихо пропадает.
- `AK_Rosmontis_v0.9.ysm` (Elaina69, формат 26) не читается вовсе — не раздаём; остальные 65 из `_Arknights`,
  `_ArknightsEndfield`, `_PunishingGrayRaven` грузятся. Файлы качаются по ссылкам из packwiz-метафайлов в `config/`
  (`scripts/fetch-config-files.py` для сервера; `test-server.sh` и `export-pack.sh` его вызывают).
- Azur Lane (`_AzurLane`, 19 файлов, 2026-10-18): прогон только с ними — кэш 45 = 26 + 19, читаются все; полный `test-server.sh` — `fetch-config-files: 84 файлов`, кэш 111 (было 92), `SERVER OK`.
- Модели-папки (как Priestess) в этот кэш не попадают — их загрузку проверять командой `/ysm export <id>` из консоли (файл появляется в `config/yes_steve_model/export/` только у загруженной модели; зашифрованные `.ysm` не экспортируются). Priestess: `[YSM] Saved as 'export/priestess.ysm'`. Тест `scripts/tests/ysmcheck.js`: теги форм собираются (посохи Iron's/Cataclysm Spellbooks, палочки Wizardry, жезлы Botania → staff; книги Ars → tome; еда → food), команда `ysm molang execute` сервером принимается.
- Клиент YSM в облаке не запускается (К7) — внешний вид и molang-логика Priestess проверены своим рендером
  (`mods-src/ysm-priestess/ysmrender.py`), в игре — по чек-листу в `docs/ysm-models.md`.

**ModernFix не виноват** (проверено): со старым mm-compat 0.5.2 и `remove_spawn_chunks=false` корова так же удаляется в (600,600), (-600,-600), в Энде (-400,400) и в Нижнем мире (-600,-600); с mm-compat 0.5.3 и `remove_spawn_chunks=true` (как в паке) во всех точках Земли, Энда и Нижнего мира сущность добавляется. «Помогло» у владельца — совпадение: «мёртвые зоны» считаются по зерну, новый мир даёт другие. `modernfix-mixins.properties` не менялся.

## Модели Yes Steve Model: +124 Azur Lane из FREE-YSM-AUTHOR (поток 37, 2026-10-18, решение владельца В38 «всё уникальное»)
Подробно и список — `docs/ysm-models.md`. Находки и замеры (облако, 4 ядра, `-Xmx8G`, `scripts/test-server.sh`):
- Сборник организован по авторам (8242 файла), модели в ветке `main`, не в ветке по умолчанию. 66 AL-папок, 148 файлов, 617 МБ → без дублей (Elaina69, внутренние) 136 файлов / 590 МБ → **YSM 2.6.5 не читает 12** (проверено по одному файлу в минимальном сервере только с YSM) → раздаётся **124 файла, 501 МБ**.
- Скачивание: ссылки raw.githubusercontent.com на коммит `17db8b6b` + sha256; `fetch-config-files: 220 файлов` (84 + 136), все прошли проверку хэша целиком, самый большой файл 14 МБ (лимит GitHub raw 100 МБ не затронут). Сорванных загрузок моделей не было (повторные попытки были только у больших jar модов). На клиенте packwiz-installer качает те же ссылки; в облаке клиент с YSM не запускается (К7), поэтому синхронизацию модели клиенту и время входа здесь измерить нельзя.
- Сервер, `Done`: **62,4 с без новых моделей → 62,2 с с ними** (разницы нет). Кэш YSM `config/yes_steve_model/cache/server`: 111 → **233** записи (52 МБ → 471 МБ на диске).
- Куча сервера после `GC.run` на `Done`: **3,23 ГБ → 3,45 ГБ** (+0,22 ГБ) при максимуме 8 ГБ; Metaspace без изменений (585 МБ). OOM и вылетов нет.
- Диск: +501 МБ файлов моделей + ~420 МБ серверного кэша; у игрока в `config/yes_steve_model/custom/` ещё 501 МБ при установке.
- Имена файлов приведены к ASCII (`<автор>_<латиница>`), иначе у трёх авторов совпали бы имена `AL_柴郡_Cheshire.ysm`.

### Нагрузка Spore + SRP System на сервере (поток 30, 2026-10-17)
Числа и вывод — `docs/performance.md`, «Нагрузка от Spore + SRP System». Коротко: без заразы нагрузки нет; один очаг (~50 существ) ≈ +10–25 % тика (11 % потока сервера),
три очага (~70 существ — работает лимит деспавна) ≈ +45–50 % (20 %). Конфиг не меняли. Тест `scripts/tests/sporeload.js`.

### Клиентская проверка Spore, SRP System, Chaos Persists (OreSpawn) (поток 30, 2026-10-17)
Стенд `scripts/test-client.sh` (Xvfb + llvmpipe, без звука; YSM убран, как всегда) из свежего `.mrpack` (интегратор 4aaf3ad + mm-compat 0.5.3): **`CLIENT OK`, 785 с**.
**В мир зашли** — GUI через `xdotool` (в стенд поставлен: `apt-get install xdotool`): Одиночная игра → «Создать новый мир» (тип по умолчанию, нормальная сложность) → окна Origin/Искусства/Класс → мир
на встроенном сервере. Скрипт `scripts/clienttest/clientmobs.js` (кладётся в `<папка клиента>/game/kubejs/server_scripts/` перед запуском, в сборку не входит) призвал по одному мобу **каждого вида**
из пространств имён `spore`, `chaospersists`, `srpsystem` — **254 вида, 0 ошибок призыва** — рядами на ровной площадке, игрок телепортировался вдоль рядов; скриншоты —
`docs/client-check/spore-orespawn-chaos-row.jpg` (мобы Chaos Persists и Spore в ряду, Jade) и `docs/client-check/spore-verfaldrache.jpg` (босс Verfalldrache и заражённые, русские названия и подсказка Jade).
Это же подтверждает фикс Northstar Structures: в новом обычном мире мобы появляются.
**В логе клиента по Spore/SRP/Chaos Persists — без ошибок моделей, текстур, рендереров и lang.** Остались только безвредные предупреждения самих модов:
- `srpsystem:sounds/nude.ogg` и `spore:sounds/bairn_ambient1.ogg` — файла звука нет (ошибка модов);
- анимированные спрайты предметов Spore (`scythe`, `mace`, `great_sword`, `halberd`, `rapier`, `saber`, `armads`) — «Invalid frame index / Unused frames» (в `.mcmeta` лишние кадры);
- `defineId called for …` (Spore: Spitter/Howler/Busser/Vigil/Hinderburg) — предупреждение о порядке регистрации данных сущностей, на работу не влияет;
- `ChaosPersists: failed to raise generic.maxHealth cap` — известное, потолок здоровья снимает AttributeFix;
- Spore/SRP/Chaos пересоздали свои конфиги при первом запуске (`Incorrect key … corrected from null`) — нормально для нового клиента.
Не проверено: звук (в стенде без звука), поведение мобов (призывались без ИИ), анимации ходьбы/атаки, шейдеры, настоящая видеокарта (llvmpipe). В логе клиента есть и чужие «Missing textures»
(Create Big Cannons Additional Types, Refined Storage, Wizardry, Ars Additions, Deep Aether — к Spore/OreSpawn не относятся, не разбирались).


## Моды side=server и одиночная игра (поток 31, 2026-10-17, баг владельца «скалк не реагирует на голос»)
Причина: одиночная игра — это встроенный сервер клиента, а моды `side = "server"` в `.mrpack` получают
`env.client=unsupported` и в клиентский экземпляр не ставятся. Значит Vibrative Voice в одиночке просто не было.
Разбор по jar (мод, нужен ли в одиночке, безопасен ли на клиенте):
| Мод | Решение | Обоснование |
|---|---|---|
| Vibrative Voice 1.2.0 | **both** | плагин SVC + миксины Хранителя; клиентских классов и своих сетевых каналов нет. Зависимости (SVC, Lexiconfig) уже both |
| BaguetteLib 2.0.7 | **both** | библиотека событий (смерть, инвентарь, подбор); все миксины в общей секции, нужна Gravestone x Curios (mandatory-зависимость); `displayTest=IGNORE_ALL_VERSION` |
| Gravestone x Curios API Compat 4.0.2 | **both** | аксессуары Curios попадают в гроб; в одиночке без него гроб теряет их. Зависимости (Gravestone, Curios, BaguetteLib) — both |
| Blue Skies Gravestones Compat 0.1 | **both** | миксин смерти игрока (`SkiesPlayerMixin`); единственный клиентский класс — пустой `onClientSetup` под `Dist.CLIENT`, безопасен |
| Twilight Cave Fix 1.0.0 | **both** | миксин генерации пещер Twilight Forest (`TFCavesCarverMixin`); мир одиночки генерирует встроенный сервер — без мода там нет фикса |
| Sol's AuthLogin | **server** (оставлен) | есть клиентский код (`com.forgeauth.client`) и сетевой канал `AuthNetworkHandler`: на клиенте — экран логина и токены; в одиночке пароль не нужен, а канал мог бы ломать вход. Мод про офлайн-ники на публичном сервере |
| VC Admin, SimpleVoiceChat Broadcast | **server** (оставлены) | чисто административные команды OP для групп/вещания; в одиночке бессмысленны |
Тесты: `scripts/test-server.sh` — `SERVER OK` (Done за 48 с), SVC загрузил плагин `vibrativevoice`; клиент из нового `.mrpack` дошёл до `CLIENT OK`; в его логе Vibrative Voice загружен, SVC зарегистрировал события плагина `vibrativevoice` («Vibrative Voice is present!»), `config/vibrativevoice.toml` создан. Одиночный мир автотестом не открывался (`--quickPlaySingleplayer` в облаке мир не запустил), поэтому «голос → сенсор в одиночке» глазами не проверен — это ручная проверка по инструкции ниже.
Проверка: `packwiz refresh`, `scripts/export-pack.sh` → в `modrinth.index.json` у пяти модов `env.client=required`,
у AuthLogin/VC Admin/Broadcast — `unsupported`; серверный zip содержит все 8 (`fetch-mods.py` берёт `server`+`both`).
`mrpack-optional.py` не затронут (трогает только `option.optional`).

### Vibrative Voice: пороги и как проверить
Конфиг `config/vibrativevoice.toml` создаётся Lexiconfig при первом запуске (в репозитории его нет, действуют значения по умолчанию):
- `weakVibrationThreshold = 400` — громкость пика, с которой идёт слабая вибрация (будит скалк-сенсор и Хранителя), `strongVibrationThreshold = 1500` — сильная (скалк-крикун без сенсора), `cooldownDuration = 20` тиков между сигналами, `peakDuration = 20`, `frequency = 7`;
- `restrictions.whispering = true`, `whisperFactor = 0.8` — шёпот снижает громкость до 80 %;
- `restrictions.sneaking = true`, `sneakFactor = 0.7` — приседание снижает до 70 %;
- `warden.loudnessFactor = 200`, `loudnessRemembrance = 300` тиков — Хранитель переключается на более громкого.
Как проверить игроку (одиночная игра или сервер): подключить голосовой чат (в одиночке SVC работает через
встроенный сервер, порт 24454 локально), поставить рядом скалк-сенсор (калиброванный или обычный) и **громко**
сказать в микрофон стоя рядом, не приседая и не в режиме шёпота (оба режима глушат голос); сенсор должен
сработать (сигнал редстоуна / звук). Если не реагирует — проверить, что микрофон не выключен (M) и порог
активации голосом не слишком высок.
Voice Chat Interaction (наш порт) остаётся `enabled=false` в `pack/config/vcinteraction/`, чтобы не было двойных вибраций.

## WorldEdit выключен по умолчанию и на сервере (поток 36, 2026-10-18, решение владельца В36)
- `scripts/fetch-mods.py`: моды с `[option] optional=true, default=false` кладутся в `mods/optional/` (Forge вложенные папки не читает). Это попадает и в `server.zip` (`mods/optional/worldedit-mod-7.2.15.jar`), и в `test-server.sh`. Включить = перенести jar в `mods/`.
- `test-server.sh` без WorldEdit: **SERVER OK** (Done 58,9 с на холодном старте; в логе WorldEdit не упоминается).
- `EXTRA_MODS=<папка с worldedit-mod-7.2.15.jar> test-server.sh` (WorldEdit включён): **SERVER OK** (Done 25,7 с, кэши уже тёплые; в логе WorldEdit есть). Тяжёлый тик WorldEdit (~2 мин, +2,7 ГБ) идёт после `Done`, поэтому время `Done` его не показывает.
- Инструкция «включить на время» — `docs/hosting.md` («Необязательные моды») и `docs/friends.md` («Перенос построек»).

## OOM «Java heap space» при полёте над новыми чанками (поток 34, 2026-10-18, краш у игрока)
Жалоба: одиночная игра, новый мир, Xmx 8 ГБ (ноутбук, 16 ГБ ОЗУ), около (-700, 96, 300) — `Exception in server tick loop` →
`OutOfMemoryError: Java heap space` в `ChunkGenerator.createStructures → JigsawStructure → SinglePoolElement.getTemplate →
ModernFix CachingStructureManager.readStructure → StructureTemplate.load`. Место падения — не виновник: куча была уже забита.
Логи игрока (`Logs.rar`) разобрать не удалось (распаковка RAR в облаке заблокирована) — выводы по воспроизведению.

**Воспроизведение.** `scripts/tests/memroute.js`: область forceload 9×9 чанков летит от (0,0) к (-700,300) и дальше по квадрату
со стороной 3000 (шаг 64 блока, следующий — когда центр предыдущей области сгенерирован), куча — `scripts/memwatch.sh`
(jstat каждые 30 с, `GC.class_histogram` каждые 3 мин). Сервер Xmx 6G (быстрее упирается), новый мир, без WorldEdit (`EXCLUDE_MODS=worldedit`, как у клиента).
DH на выделенном сервере сам ничего не генерирует; в сборке у клиента `generatorPlan = "DISABLED"`, так что DH в одиночке не нагружает генерацию, если игрок не включал её сам.

**Виновники (по убыванию):**
1. **The Lost Cities 1.20-7.5.7 — утечка `BuildingInfo`.** `getXmin/getXmax/getZmin/getZmax` запоминают соседа в полях; все
   BuildingInfo сгенерированных чанков сцепляются в одну сетку, и любой живой держит её целиком — TTL-кэш `ChunkPlanner`
   (`cacheCleanupSeconds`) ничего не освобождает. Без исправления: BuildingInfo 47 тыс. (3 мин) → 306 тыс. (6 мин) → 550 тыс. → **705 тыс.** (12,5 мин),
   `HashMap$Node` 0,23 → 1,6 ГБ, old gen **6,1 / 6,1 ГБ, 52 полные сборки** к 14-й минуте (тики по несколько секунд, до OOM — минуты).
   `cacheCleanupSeconds = 60` не помогает (замерено: рост тот же). **Исправление — `LostCitiesNeighborMixin` (mm-compat 0.5.5)**: сосед не запоминается,
   каждый раз берётся из кэша Lost Cities. Работает и на уже созданных мирах (конфиг мира не нужен).
2. **WorldEdit 7.2.15 — ~2,7 ГБ постоянно** (живая куча после старта 5,4 ГБ против 2,67 ГБ без него): таблицы Guava по каждому из
   **841 тыс. состояний блоков** сборки (Quark 145 тыс., VS Sails 65 тыс., bobsoriginiumdream 59 тыс. — один `plantbox` 57 тыс., Ad Astra 59 тыс.).
   С ним при Xmx 6G OOM тем же стеком, что у игрока, — через 3 минуты маршрута. У клиентов WorldEdit по умолчанию выключен
   (решение от 2026-10-17); на выделенном сервере он есть — рекомендация ниже, решение за Координатором/владельцем.
3. **Гигантские шаблоны структур** (`bobsoriginiumdream`: `orilabortory_key` 2,1 млн блоков, `kingtemple` 1,5 млн, `ori_stele`;
   `caerula_arbor`: `iberiaeye_looted_1` 2,0 млн, `abyssal_lab_2`, `izumik_island`, `drilling_platform`, `cloister`; Aether Villages `olympic_citadel_main_0` 1,4 млн) —
   кубы до 128³, на 86–98 % из воздуха. Загруженный шаблон ~100 МБ (держится в мягком кэше ModernFix `dynamic_structure_manager` — при нехватке
   памяти выгружается), но `StructureTemplate.placeInWorld` для **каждого** чанка структуры копирует все блоки шаблона в `processBlockInfos`
   (BlockPos + StructureBlockInfo + списки — 100+ МБ мусора на чанк на поток генерации). **`StructureTemplatePlaceMixin`** (mm-compat 0.5.5):
   шаблонам от 65 536 блоков в чанк передаются только блоки его коробки по X/Z (то, что placeInWorld всё равно поставил бы; Y не трогаем).
   Отдельно этот миксин не замерялся (выигрыш — пиковый мусор и CPU, не удерживаемая куча).
4. Невиновны по замерам: кэш шаблонов ModernFix (мягкие ссылки), Valkyrien Skies/Bumblezone/Alex's Caves/Lycanites (их классы не растут), Spore.

**Замер «после»** (тот же маршрут, Xmx 6G, без WorldEdit, `cacheCleanupSeconds` по умолчанию 300):
| Время маршрута | без исправлений | mm-compat 0.5.5 |
|---|---|---|
| ~3 мин | old gen растёт, BuildingInfo 47 тыс. | живая куча 2,58 ГБ |
| ~6 мин | BuildingInfo 306 тыс. | 2,76 ГБ |
| ~12,5 мин | BuildingInfo 705 тыс., old gen 6,1/6,1 ГБ, 35 полных сборок | 3,48 ГБ, BuildingInfo нет в топ-45 |
| ~15 мин | 52 полные сборки, сервер почти не тикает | 3,54 ГБ, old gen 3,6/3,8 ГБ, **7** полных сборок, OOM нет |
Прогон с TTL 60 до 19-й минуты: живая куча 3,5–4,6 ГБ, плато (остаток — данные чанков и шаблоны в мягком кэше).

**Что делать игроку:** обновить сборку (mm-compat 0.5.5) — мир пересоздавать не нужно. Xmx 8 ГБ при 16 ГБ ОЗУ остаётся верным.
**Рекомендация по WorldEdit на сервере:** сделать его необязательным и на сервере (класть в `mods/` только на время переноса построек) —
это −2,7 ГБ кучи и −2 мин первого тика; либо оставить и давать серверу Xmx ≥ 10 ГБ (как сейчас в `docs/friends.md`).
Инструменты: `scripts/tests/memroute.js`, `scripts/memwatch.sh`, `scripts/tests/templload.js` (сколько кучи держит шаблон), `test-server.sh` `EXCLUDE_MODS=`.

### mm-compat 0.5.6 — Origin Furs: кэш списка ресурсов (поток 33, 2026-10-18)
`OriginFursReloadCacheMixin` (клиент, `require` по умолчанию 0): `OriginalFurClient.reload` каждые ≈25 с вызывал `ResourceManager.listResources("furs", …)` по всем пакам и zip-модам (≈4 с на ПК игрока, spark клиента);
результат кэшируется до перезагрузки ресурсов. Origin Furs — pandaismyname1 (MIT), здесь только перехват вызова. `CLIENT OK`, миксин применился. Подробности — `docs/performance.md`, «Разбор двух spark-отчётов игрока».

## mm-compat 0.5.7 — фон тика сервера (поток 33, 2026-10-18)
Три миксина с `require = 0` (подробности и замер — `docs/performance.md`, «Фон тика сервера без Spore»): `ArknightsTickThrottleMixin` (Arknights Weapon, `Fire2Procedure`/`Apoptoic3Procedure` раз в 4 тика на существо),
`TorchesMegaStructureSyncMixin` (Torches Become Sunlight: `MegaStructureManager.syncState` не чаще раза в секунду, дописывается при остановке), `TorchesMegaStructureLoadMixin` (бюджет постройки мегаструктур
вчетверо меньше, пока средний тик сервера > 35 мс). `test-server.sh` — `SERVER OK`, миксины применены (счётчики профиля упали), в логе ошибок миксинов нет. Авторство: код модов — их авторов (Torches Become Sunlight — FreeFish и др.,
Arknights Weapon — MCreator-автор), здесь только перехват вызовов.
## Вопросы игрока: агрессия мобов, урон от падения, «квадратные» грибы (поток 35, 2026-10-18)
Тесты — `scripts/tests/mobaggro.js`, `falldamage.js` (через `EXTRA_SERVER_SCRIPTS`, `TEST_COMMANDS` с `#sleep`), `scripts/check_mod_models.py`.

**1. «Крейки, Пугало, Большая Летучая Мышь не бьют в выживании».**
- **Крейк** (`lycanitesmobs:krake`, Lycanites Mobs): в `config/lycanitesmobs/creatures/krake.json` `"peaceful": true`, в описании мода
  «Крейки нейтральны и атакуют только в возбуждённом состоянии» (если бить или бегать рядом). **По задумке не нападает**, баг не найден.
- **Большая летучая мышь** — по описанию это Lycanites **Эпион** (`epion`, «гигантские теневые кровавые летучие мыши», плюются
  пиявками, выходят в полнолуние, на солнце падают и взрываются) или **Балаянг** (`balayang`, «циклопические летучие мыши с клыками»).
  Оба **агрессивны** и на тесте выбирают игрока целью (survival, normal, ночь, 20 с). Если днём «не бьют» — это ИИ Эпиона/ночной спавн.
- **Пугало**: сущности с таким названием **нет** ни в одном ru/en-lang серверных и клиентских jar сборки и ни в `pack/resourcepacks-src`
  (есть лишь предметы «Шляпа/Накидка/Штаны/Ботинки пугала» Iron's Spells). Нужно точное название (англ. из Jade/подсказки) или мод.
- Общий прогон (469 видов мобов Lycanites, FUR, Alex's Mobs/Caves, Spore, Chaos Persists; фейковый игрок survival, normal, ночь, 20 с,
  моб в 6 блоках): выбрали игрока целью 242 (Lycanites 90 из 122, Spore 59/81, Chaos Persists 51/116, Alex's Caves 15/44, FUR 8/13,
  Alex's Mobs 19/91). Ожидаемо не нападают: 14 Lycanites с `peaceful: true` (крейк, ика, висп, аризавр, аспид…) и мирные/водные/дневные виды.
  Не разбирали: Lycanites с `peaceful: false`, но IDLE (barghest, warg, kobold, vespid, wildkin…) — вероятно, условия суши/дня/стаи;
  FUR `mimic`/`mummy`/`weta`. Урон не измеряется (**FakePlayer Forge неуязвим**), признак — `getTarget()`.
  Контроль: ваниль (husk, skeleton, spider), mycosis, unburied, ghoul, wraith — TARGET.

**2. «Урона от падения нет».** Не баг сборки. Расы Arknights Races **Cautus, Feline (`arks:feline`) и Aslan** имеют силу
  `origins:modify_falling` с `take_fall_damage: false` (`data/arks/powers/{cautus,feline,aslan}/modify.json`): `LivingFallEvent` получает
  множитель 0, `causeFallDamage` возвращает false. Без расы / human / `arks:seahunter` / `arks:agir` / `origins:feline` множитель 1 и урон
  проходит (событие `dist=20 mult=1`). Класс **«Авангард»** (Arknights Skills: Charger/Pioneer/Tactician) падение не меняет — только
  `puffish_attributes:jump` (высота прыжка), скорость, добыча. Ни KubeJS, ни наш ASM-патч прыжка (#65), ни конфиги падение не отключают.
  Проверка — `falldamage.js` (ServerPlayer без соединения; замер здоровья у него шумит, надёжны `event mult` и `causeFallDamage`).
  Правок нет: «особенность» трёх рас; чтобы включить падение им, надо править `data/arks/powers/*` датапаком (по решению владельца).

**3. «Грибы иногда превращаются в квадрат».** «Гриб-покров» (`mod_lavacow:veil_shroom`) — **блок-растение**, не моб (как `cordy_shroom`,
  `glowshroom`, `bloodtooth_shroom`; у Mycosis на голове/спине — кордицепс или светящийся гриб). Фикс #71 (слой Mycosis рисует
  блок-состояния через `renderSingleBlock`, а не «дополнительные» модели) относится к мобу; сами блоки-грибы всегда шли обычными
  blockstate-моделями, которым ModernFix `dynamic_resources` не мешает. `check_mod_models.py` по `fishs-undead-rising-port-0.3.0.jar`
  и `necromancers-delight-0.2.0.jar`: blockstate → модель → текстура — 0 проблем (все `age=0/1` у четырёх грибов, предметные модели).
  Воспроизвести фиолетово-чёрный куб **не удалось и в клиенте не проверялось** (облачный клиент входит в мир только с долгой пересборкой
  JEI-индекса, см. «Проверка клиента»). Если у игрока повторится — нужны скриншот, F3 (что за блок/моб) и строки `Unable to load model`
  / `Missing textures` из `logs/latest.log` клиента.

### «Игрок не получает урон вообще» (поток 35, 2026-10-18, жалоба владельца: сложность «Сложная», урон потом «появился» без правки файлов) — **причина не найдена**
- **SRP DamageLimitHandler — не виноват**: слушает `LivingHurtEvent` и режет урон только если *получатель* урона из `[damage_limit].entities` (у нас `spore:proto`) до `maxHealth / min_kill_count`; на игрока не действует.
- HUD «Сложность:» — Contingency Contract (его `ZbHbFuncProcedure` на `EntityJoinLevelEvent` лишь усиливает мобов: зомби/утопленники получают эффекты/атрибуты), «Мысль / Спокойно» — Sarkaz's Furnace Side Fables (HUD «нагрузки мысли», хроника); обнуления входящего урона у них не найдено (Sarkaz `CombatEventHandler`: срезы ×0.88/0.8/0.65 за открытые «концовки», отмена урона между «нарраторами» и ударами Амии).
- `scripts/tests/hurtcheck.js`: события Attack/Hurt/Damage (generic, fall, удар зомби, magic, огонь) через `EVENT_BUS` для свежего `ServerPlayer` на hard — **ни один слушатель не отменяет и не режет** (amount 5 → 5). Постоянного глобального блокера нет; исключения от Mahou Tsukai/Caerula Arbor в тесте — только из-за отсутствия сетевого соединения у тестового игрока.
- Значит, это **временное/условное состояние игрока**. Кандидаты (не подтверждены): расовые силы Arknights Races — Griffin (`arks:griffin`: обнуляет один удар раз в 10 с, ресурс `arks:griffin/time`), Anasa (переключаемый навык, множитель −1), Cautus/Feline/Aslan (только падение); броня Finale/Wuzhou (Sarkaz); эффекты длительностью в десятки минут (Contingency Contract, Mahou Tsukai); ваниль: 60 тиков неуязвимости после входа.
- Что снять у владельца в момент «нет урона» (F3 не нужен): `/effect give` не трогать; `/data get entity @s ActiveEffects`, `/data get entity @s Attributes`, `/data get entity @s abilities`, `/data get entity @s Invulnerable`, `/data get entity @s ForgeCaps` (раса/ресурсы Origins в `ForgeCaps`), `/origin get @s origins:origin`; какая надета броня; вернулась ли вода/Эндер и т. п.

## R-003: ПК завис при загрузке ресурсов, mm-perf 0.2.1 (поток 41, 2026-10-18)
Отчёт игрока (ник не приводим): компьютер завис при загрузке ресурсов, до главного меню; лог оборвался без ошибки, в нём не было ни Xmx, ни объёма ОЗУ.
Вероятная причина — Xmx слишком близко к физической ОЗУ (своп), но по логу это не проверить. Что сделано:
- `MemoryWatch.earlyCheck()` вызывается из конструктора мода (до загрузки ресурсов) и пишет `[mm_perf] память: Xmx …, Xms …, ОЗУ ПК …, свободно ОЗУ …, ядер …, GC …`
  (из аргументов JVM берутся только `-Xmx/-Xms/-XX:+Use*GC`); при Xmx > 70 % ОЗУ или ОЗУ − Xmx < 4 ГБ — WARN по-русски с указанием, где уменьшить (Prism → Настройки → Java → Память).
  Тост в главном меню остался, условие то же.
- `pack/config/fml.toml`: `versionCheck = false` (Forge не ходит за обновлениями модов). Источник HTML-страницы GitHub в логе по jar не установлен; если после этого она останется — искать в конфиге Saturn/другого мода.
- Рекомендация в `docs/friends.md`: Xmx не больше ~60 % ОЗУ, при 16 ГБ — не больше 8 ГБ.

## Версия сборки для игрока: mm-perf 0.3.0, `config/mm_pack_version.txt` (поток 47, 2026-10-19)
Зачем: в форме отчётов есть поле «Версия сборки», а игрок не знал, где её взять (`pack.toml` версию не менял, Prism пакет не показывает).
- **Схема** `ГГГГ.ММ.ДД-N` (дата + номер за день), сейчас `2026.10.19-1`. Задаётся в `pack/pack.toml` (`version`) и в `pack/config/mm_pack_version.txt` — две одинаковые строки;
  правило поднятия и проверка `scripts/check-pack-version.py` — CLAUDE.md, «Сборка (packwiz)». Имя `.mrpack`/`-server.zip` теперь тоже содержит версию.
- **Почему файл в `config/`, а не `pack.toml`** (проверено на собранном `.mrpack` и серверном zip, `scripts/export-pack.sh`): в `.mrpack` `pack.toml` нет (только `modrinth.index.json`,
  где `versionId` = версия пакета, но до игры она не доходит), packwiz-installer кладёт в экземпляр только файлы из `index.toml`, а не сам `pack.toml`/`index.toml`.
  `config/mm_pack_version.txt` лежит в `overrides/config/` `.mrpack`, доставляется packwiz-installer'ом и попадает в `config/` серверного zip.
- **Мод**: `PackVersion` (mm-perf 0.3.0-client) читает файл в конструкторе (до загрузки ресурсов) → строка `[mm_perf] версия сборки: …` в логе; «Minecraft_moded <версия>» — в левом верхнем углу
  главного меню (`ScreenEvent.Render.Post` на `TitleScreen`) и в заголовке окна («Minecraft 1.20.1 | Minecraft_moded …», ставится раз в секунду: ваниль перезаписывает заголовок при смене экрана/мира,
  `Minecraft.createTitle()` приватный — название мира/сервера в заголовке теряется). Нет файла, больше 255 байт или не `[0-9A-Za-z._+-]{1,32}` — «Minecraft_moded: версия неизвестна» + WARN, без падений.
- **Проверка**: `test-client.sh` на собранном `.mrpack` — `CLIENT OK` (586 с), в логе `[mm_perf] версия сборки: 2026.10.19-1`, на скриншоте главного меню в левом верхнем углу «Minecraft_moded 2026.10.19-1»
  (после нажатия «Перейти в главное меню» на экране предупреждений YSM — облачная особенность). Заголовок окна под Xvfb без оконного менеджера не проверялся (код: `Window.setTitle`).
  `test-server.sh` — `SERVER OK: Done (86.5 с)`; файл версии в `config/` сервера есть, mm-perf на сервере нет (клиентский jar).
- Форма отчётов: подсказка к «Версии сборки» теперь про угол меню; `bootstrap()` обновляет её у уже созданной формы (`applyVersionHelp_`, идемпотентно; тест `scripts/tests/report-sheet-test.js`).

## Красное предупреждение «Xmx > 60 % ОЗУ»: mm-perf 0.3.1 (поток 55, 2026-10-19)
Зачем: в R-003 и R-006 игроки ставили Xmx 10 ГБ на ПК с 16 ГБ → своп и фризы; мелкий всплывающий тост (порог 70 %) не замечали.
- **Условие**: `Runtime.maxMemory()` > 60 % `OperatingSystemMXBean.getTotalMemorySize()` (в `earlyCheck`, из конструктора мода). Не удалось узнать ОЗУ (исключение/0) — ничего не показываем и не падаем.
- **Что видит игрок**: красная (0xFF5555) строка с переносом под версией сборки в главном меню (`PackVersion.drawOnTitle`); одно красное сообщение в чат после первого входа в мир
  (`MemoryWatch.tickSecond`, `sendSystemMessage` — только клиенту); WARN в логе `[mm_perf] ВНИМАНИЕ: Xmx … ГБ — это N % физической ОЗУ …, больше порога 60 %…`.
- **Z (рекомендация)**: строго по таблице friends.md (≥28 ГБ → 10, ≥15 → 8, иначе 6; без поправки на «половину ОЗУ» — ниже 6 ГБ сборка уходит в OOM). Предупреждение — только если Xmx > 60 % ОЗУ **и** Xmx > Z + 0,5 ГБ (штатные 6 ГБ на 8 ГБ ОЗУ не ругаем) (правка по ревью #143).
- **Проверка порога**: `-Dmm_perf.mem.threshold=<проценты>` занижает порог (для test-client.sh: `CLIENT_JVM_EXTRA="-Dmm_perf.mem.threshold=1"`).
- Старый тост (Xmx < 7 ГБ, > 70 % или остаётся < 4 ГБ) оставлен как был.
- **Проверка** (сборка `2026.10.19-3`): `test-client.sh` с `CLIENT_JVM_EXTRA="-Dmm_perf.mem.threshold=1"` — `CLIENT OK` (533 с); в логе `[mm_perf] ВНИМАНИЕ: Xmx 5.0 ГБ — это 37 % физической ОЗУ (13.4 ГБ), больше порога 1 %… Рекомендуем не больше 6 ГБ`
  (облачный ПК 13 ГБ → Z = 6). Красная строка в меню и сообщение в чат глазами **не проверены**: скриншот под Xvfb снят на экране предупреждений YSM (облачная особенность), в мир тест не входил.
  `test-server.sh` — `SERVER OK: Done (63 с)`; mm-perf в серверном zip нет (0 совпадений), в логе сервера строк `[mm_perf]` нет.
- **Повторная проверка после правок ревью** (jar пересобран, сборка `2026.10.19-3`): `CLIENT OK` (535 с), WARN в логе есть (порог `-Dmm_perf.mem.threshold=1` отключает защиту «штатного Xmx»); `SERVER OK: Done (66 с)`.

## R-007: чёрно-розовые заглушки — «Заражение паразитом» и «Гриб-покров» (поток 56, 2026-10-19, сборка 2026.10.19-4)
Отчёт игрока (ник не приводим): вместо текстур чёрно-розовые заглушки в двух местах, «каждый раз».
- **Иконка эффекта «Заражение паразитом»** (`srpsystem:infection`, «Вредный», −20 % к скорости, цвет #8b0000) — это эффект мода **SRP System**
  («One-Click Parasite Transformation» 1.0.0, Modrinth), не FUR. **Причина найдена:** в jar вообще нет `textures/mob_effect/` (только звуки и `pack.png`),
  а эффект рисуется спрайтом `srpsystem:textures/mob_effect/infection.png`, которого нет → заглушка в HUD и в инвентаре.
  (Заодно: `srpsystem:sounds/nude.ogg` в `sounds.json` нет — WARN при загрузке звуков, на внешний вид не влияет.)
  **Правка:** иконка 18×18 `pack/resourcepacks-src/russian-moded/assets/srpsystem/textures/mob_effect/infection.png` — нарисована нами (тёмно-красное
  кольцо #8b0000 с зелёной спорой), чужих ассетов нет; в сборку идёт тем же путём, что русский пак (клиентский мод `ru-lang`, пак всегда включён и сверху;
  `scripts/build-ru-pack.sh`). Сервера это не касается.
- **«Гриб-покров»** (`mod_lavacow:veil_shroom`, наш порт Fish's Undead Rising 0.3.0): blockstate (`age=0/1`) → `block/veil_shroom`, `block/veil_shroom_s` →
  `textures/block/veil_shroom(_s).png`, предметная модель `item/veil_shroom` → `block/veil_shroom` — все файлы на месте, текстуры 16×16 RGBA с нормальным
  рисунком (шляпка и сетчатый «покров»), как у `cordy_shroom`. В логе клиента сборки 2026.10.19-3 (CLIENT OK, 595 с) нет `Unable to load model`
  / `Missing textures` ни по `mod_lavacow`, ни по `srpsystem`. Ресурспаки сборки (`just-some-translations`, `mploc-mods-v43`, `russian-moded`) файлов `mod_lavacow`/`srpsystem` (кроме `lang` и новой иконки) не содержат,
  так что подменить модель нечему. **Воспроизвести не удалось, кода-причины нет → правок по блоку не делали.** Поток 35 («модели целы») подтверждён заново.
  Вероятно, игрок видел заглушку именно у иконки эффекта (она рисуется рядом с подсказкой эффектов). Если «Гриб-покров» останется фиолетово-чёрным и
  после 2026.10.19-4 — нужны скриншот, F3 (что за блок/предмет, состояние `age`) и строки `Unable to load model` / `Missing textures` из `logs/latest.log`.
- **Проверка:** сборка 2026.10.19-4 из `export-pack.sh` → `test-client.sh`: **CLIENT OK** (главное меню 582 с, в углу «Minecraft_moded 2026.10.19-4»);
  в логе нет `Unable to load model` / `Missing textures` по `mod_lavacow` и `srpsystem`. Вход в мир в облаке не удался (клиент + интегрированный сервер
  на 15 ГБ ОЗУ: OOM при 5 ГБ кучи, затем cgroup-OOM при 11 ГБ; `xdotool` в облаке не стоит — `apt-get install xdotool`), поэтому саму иконку
  в HUD и блок в мире глазами не видели: иконка проверена по наличию файла в jar `ru-lang` (`resourcepacks/russian-moded/assets/srpsystem/textures/mob_effect/infection.png`)
  и по разбору движка (спрайт эффекта берётся по `<namespace>:textures/mob_effect/<id>.png`). SERVER OK — см. ниже.
- Прочее по `ru-lang`: чтобы поправить иконку позже — править файл в `pack/resourcepacks-src/`, затем `scripts/build-ru-pack.sh`, поднять версию сборки.

## Enchanting System Overhaul: AbstractMethodError на модовой броне (поток 57, 2026-10-19, сборка 2026.10.19-5)
- **Симптом (до порта):** сервер с ESO 1.2.2 не стартует — `Failed to load datapacks`, причина
  `AbstractMethodError: Receiver class de.joh.dmnr.common.item.material.ArmorMaterials does not define or inherit an implementation
  of ... m_6082_()` в `aiefu.eso.data.materialoverrides.MaterialOverrides.<init>`. По очереди так же падали Factions and Curiosities,
  Deep Aether, Ancient Aether (поток 54).
- **Причина:** у этих материалов брони `getName()` помечен `@OnlyIn(Dist.CLIENT)` (проверено `javap -v` у DMnR); на выделенном
  сервере RuntimeDistCleaner вырезает метод, а ESO обходит все предметы реестра и зовёт его у каждой брони.
- **Решение:** порт `patches/jar-ports/eso` (`scall` на `dev.mcmoded.port.eso.EsoPort.materialName`: `getName()`, при вырезанном
  методе — имя enum/класса). Переходник вызывает `getName()` через ссылку на метод: JarPort переписывает и классы-переходники, и прямой
  вызов превратился бы в рекурсию (первая сборка порта так и упала `StackOverflowError`).
- **Проверка:** `SERVER OK` (Done 22–27 с) со всей сборкой; `scripts/tests/esobooks.js` — книги модовых чар выпадают во всех
  20 изменённых таблицах, фейковый игрок изучает чару правым кликом, `/eso` зарегистрирована (`ESOBOOKS_DONE bad=0`);
  `scripts/tests/enchdump.js` — 227 чар. **Проверка клиента:** `CLIENT OK` (535 с) из `.mrpack` 2026.10.19-5 с первой сборкой
  порта (в финальном jar добавлен только `ru_ru.json`); в логе клиента по ESO только безвредное `mixins.eso.json does not specify
  "minVersion"`. Меню стола, оплату и наковальню глазами не смотрели (нужен живой клиент на сервере).
- **Подвох для лута:** Alex's Caves миксином в `EnchantRandomlyFunction` подменяет свои чары на случайные чужие, пока в его конфиге
  `enchantments_in_loot = false` — поэтому книги AC в `eso_enchant_books.js` делаются через `set_enchantments`, не `enchant_randomly`.
  Подробно и таблица «чара → где взять книгу» — `docs/enchanting-table.md`.

## R-009 / R-010: раса Origins, сила `arks:human/ori`, достижения Animus (поток 58, 2026-10-24, сборка 2026.10.24-2)
Отчёты игроков на 2026.10.19-5: «пропал класс и бафы класса» (один раз) и «раса не работает» (каждый раз, без деталей).
В логе у всех: `Power "arks:human/ori" will only be partially loaded: … Unknown registry key: origins:type`.

- **`arks:human/ori`** — сила расы «Человек» из jar Arknights Races 1.5.3 (не наш оверрайд; #124 трогал только
  `arks:*/thought`). Три подсилы `invulnerability` проверяли урон условием `origins:type` + `damage_type` — в Apoli 2.9
  (Origins-Forge 1.10.0.9) такого условия урона нет (типы урона с 1.19.4 — через теги: `origins:in_tag`). Apoli отбрасывал
  эти три подсилы, остальное грузилось: Человек терял **иммунитет к урону ориджиниумом** (`bobsoriginiumdream:oridamage`,
  `origintantdamage`, `oribleed`). Бонус нагрузки мыслей (#124, отдельная сила `thought`) и «Орипатия» (атрибуты
  `orillnessprotect` +20 / `oricompletelyprotect` −1 и сброс `oridisease` раз в 5 с) не задеты.
  Починка: `pack/kubejs/data/arks/powers/human/ori.json` (`loading_priority` 10, копия оригинала) — три подсилы заменены
  одной `immune` с `origins:in_tag` → тег `pack/kubejs/data/arks/tags/damage_type/human_ori_immune.json` (те же три типа урона).
  Предупреждение в логе **остаётся** — Apoli всё равно читает копию из jar, но в реестр попадает наша (`ori_immune` есть, `ori_immune1` нет).
- Другие «partially loaded» на сервере (все силы Origins-паков, кроме этих, читаются чисто):
  `arks:seaborn_endspeaker/modify1` — нет предмета `caerula_arbor:whole_collector_cooked` (в Caerula Arbor 0.12.7.2, видимо,
  `cooked_collector`): у «Глашатая» нет одного бонуса еды (регенерация 60 с), остальное работает; `arks:sankta/status` —
  атрибут `gunsmithlib:reload_speed` (мода нет в сборке): у Санкты нет только ускорения перезарядки. Не чинили — мелочь.
  В слоях Origins есть ссылки на несуществующие происхождения (`arkarts:eldritch`, `arkbranches:defender_guardian`,
  `defender_juggermaut`) — их просто нет в выборе; `defender_fortress` и `defender_ars_protector` есть в jar, но в слой не внесены.
- **Сброс расы** (`scripts/tests/origincheck.js`, фейковый игрок: Человек + Guard + Guard Lord + Fire): после выбора, смерти
  и штатного `PlayerList.respawn`, `/tp` в Незер и обратно, выхода и **перезапуска сервера** (второй запуск того же мира,
  `PlayerList.load`) — все 4 слоя, 13 сил, иммунитет `111` и предел мыслей 25 на месте. В `pack/kubejs`, конфигах и своих модах
  ничего не меняет и не сбрасывает происхождение. Origins-Forge сам стирает происхождение только если его ID или ID слоя
  пропали из реестра (`OriginContainer.deserializeNBT` «Missing origin/layer») — версии модов рас с 18.10 не менялись.
  Причина R-010 не найдена; нужен вывод `/origin get @s origins:arkclass_layers` в момент пропажи и что было до этого.
  У фейкового игрока `PlayerList.respawn` падает NPE в Xaero's lib (нет `ServerPlayerData`) — тест заводит её вручную.
- **Animus** (аддон Blood Magic): `animus:root` — родитель `bloodmagic:recipes/misc/sacrificial_dagger`, а Quark
  «Automatic Recipe Unlock» удаляет все рецептные достижения (13 885) → вся ветка Animus (9 достижений) не грузилась.
  На игру не влияло (только вкладка достижений). Починка: `pack/kubejs/data/animus/advancements/root.json` без родителя —
  своя вкладка с фоном алтаря. Ошибок `Couldn't load advancement animus:*` больше нет.

## R-008: Priestess — ноги «как две палочки»; вылет меню YSM (поток 59, 2026-10-24, сборка 2026.10.24-1)
- **Причина «палочек»:** наша собственная модель (папка, `mods-src/ysm-priestess/build.py`, не `.ysm`): в v2 ноги сделаны 3,1×3,2 (бедро) и 2,9×2,9 (голень) при высоте 10 px — прямые столбики. UV, привязка анимаций и версия YSM ни при чём (кости ног — от скелета YSM default).
- **Исправление (v5):** бедро 4,0×3,8, голень 3,5×3,4, остальное без изменений. Проверено своим рендером (`previews.py`), в игре глазами — нет. Авторство — `docs/ysm-models.md`.
- **Проверка:** `SERVER OK` (Done 60 с, `SERVER_XMX=5G`; с 8G контейнер убил java по `oom-kill` на ~6 ГБ — это лимит памяти облака, не сборка), `CLIENT OK` (514 с) из `.mrpack` 2026.10.24-1.
- **Вылет меню YSM (отчёт автора):** на текущей сборке воспроизвести нельзя: клиент YSM в облаке не запускается (`YSM client cannot run under a virtual machine`, `[YSM] Unsatisfied runtime environment`), меню моделей под Xvfb не открывается. Других ошибок YSM в логе клиента нет. Ждём лог вылета от автора.

## «Из любого моба падают железные/алмазные блоки, звёзды Незера» — бонусные мобы Contingency Contract (поток 60, 2026-10-24, сборка 2026.10.24-3)
- Жалоба владельца: самые поздние ресурсы выпадают почти из любого моба, даже обычного — ломает прогрессию.
- Воспроизведено тестом `scripts/tests/mobdrops.js` (по 100 зомби/скелетов/пауков/кур/коров, смерть от фейкового игрока и `kill()`;
  плюс 1000 бросков таблиц `entities/*` с GLM Forge). Таблицы лута и глобальные модификаторы **чистые** (LOOTROLL без ценностей);
  лишнее падает **только при убийстве игроком**: на 500 мобов — 45 алмазов, 11 незеритового лома, 5 железных и 4 алмазных блока,
  звезда Незера, 4 зачарованных золотых яблока, сердце моря, трезубец, яйца нюхача, осколки эха, око Эндера, пузырьки опыта.
- Причина — штатная механика **Contingency Contract Lite** (Arknights, в сборке с PR #94): `ZbHbFuncProcedure` на `EntityJoinLevelEvent`
  с шансом 10 % помечает каждого моба, кроме игрока, атрибутом `contigency_contract:bonusable = 1` (рядом с ним частицы `bonus_singal`),
  а `DeadFuncProcedure` при убийстве игроком бросает для такого моба таблицу `contigency_contract:gameplay/chronicle_bonus`
  (алмазы 3–7, алмазный блок, незерит, железо 8–16, 1–2 железных блока, звезда Незера, яблоки…; 1 бросок + бонусный).
  Включено по умолчанию (`MapVariables.enableBonus = true`, хранится в мире). Не ESO (#148) и не Loot Integrations (те — только сундуки).
- Исправление: `pack/kubejs/server_scripts/cc_no_mob_bonus.js` — на старте сервера штатная команда мода `/enableBonus false`,
  плюс снятие метки `bonusable` с мобов при входе в мир (уже помеченные животные из старых чанков не деспавнятся). Остальные
  механики мода (усиление мобов, контракты, хроники) не тронуты. Вернуть: удалить файл и `/enableBonus true`. **Заменено потоком 61 (ниже): бонус редкий, 0,1 %.**
- После: `MOBDROPS_DONE bad=0`, `ccbonus=0` у всех 1000 мобов, корова из «старого чанка» (summon с `bonusable = 1`) → `bonusable=0`; дроп — ваниль + задуманные добавки модов (книги заклинаний EBWizardry
  ~1–2 %, «мысли» и `soul_spirit_matter` Sarkaz's Furnace Side Fables при убийстве игроком, филе Arknights Endfield с коров,
  `aggagrit*` Arknights Endfield со скелетов, лук/морковь у зомби). SERVER OK, CLIENT OK (меню за 576 с, llvmpipe).

## Бонусные мобы Contingency Contract — редкие, 0,1 % (поток 61, 2026-10-24, сборка 2026.10.24-4; решение владельца В49 «б»)
- Владелец: «шанс выпадения около 0.1%, оставь шанс на железо, золото, алмазы, но не блоки и очень низкий шанс на звезду незера».
  Заменяет полное выключение из PR #154 (раздел выше).
- Штатно настроить шанс нельзя: конфига у CC Lite нет, шанс пометки зашит в `ZbHbFuncProcedure` (`Math.random() < 0.1`,
  один раз на моба — флаг-атрибут `contigency_contract:tagged`). Штатно настраивается только награда — лут-таблица
  `contigency_contract:gameplay/chronicle_bonus` (её же мод бросает при копании в хронике 99, `DigFuncProcedure`, 4 %).
- Награда — перекрытие датапаком `pack/kubejs/data/contigency_contract/loot_tables/gameplay/chronicle_bonus.json`:
  1-й пул (1 бросок, без bonus_rolls): железо 3–8 (34 %), золото 3–8 (26 %), алмазы 1–3 (13 %), лазурит, уголь, золотая морковь, золотое яблоко (2,5 %);
  2-й пул (0–1 бросок): аметист, пузырьки опыта, раковины наутилуса, `crisis_coin` мода, **звезда Незера — вес 2 из 412 (~0,25 % наград)**.
  Убраны: блоки железа/алмазов, незерит (лом, меч, шаблон), зачарованные яблоки, тотем, трезубец, сердце моря, яйца нюхача, осколки эха, око Эндера.
- Шанс пометки — `pack/kubejs/server_scripts/cc_rare_mob_bonus.js` (вместо `cc_no_mob_bonus.js`): на старте `/enableBonus true`;
  при появлении моба метку мода оставляем с шансом 1 % (снимаем атрибут `bonusable` и эффект-частицы `bonus_sign`) → 10 % × 1 % = 0,1 %.
  Решение одно на моба (флаг `mm_cc_bonus_roll` в persistentData), перезагрузка чанка шанс не повышает. Порядок нашего обработчика
  и обработчика мода не задан, поэтому если метки ещё нет — проверка через тик и при смерти (`EntityEvents.death`).
  Итог на убийство: звезда Незера ≈ 0,1 % × 0,25 % ≈ 1 на 400 000 мобов; алмазы ≈ 1 на 7 700 мобов.
- Тест `scripts/tests/ccbonus.js` (`EXTRA_SERVER_SCRIPTS=<папка только с ним> TEST_COMMANDS=<«#sleep 900»>`): `CCBONUS_DONE bad=0`.
  - ROLL ×100 000 прямых бросков таблицы: блоков/незерита нет; звезда Незера — 257 (2,57 на 1000), алмазы — в 13 %, золотое яблоко — 2,5 %.
  - MARK 20 000 появившихся мобов (зомби/скелет/паук/крипер/корова/курица): помечено 14 (0,070 %; ожидание 20 ± 4,5), флаг броска у всех 20 000,
    частиц без метки — 0.
  - KILL 2000 мобов убиты фейковым игроком через 2 тика после появления: помечен 1, из него алмазы 3; блоков нет.
  - SAME 1000 мобов убиты в тик появления: наград 0 (без проверки при смерти было бы ~100).
  - FORCE 300 помеченных мобов убиты игроком (настоящий путь `DeadFuncProcedure` с новой таблицей): железо 536, золото 447, алмазы 83, аметист,
    `crisis_coin`… — блоков, незерита и пр. нет.
- Откат: полностью выключить — вернуть `cc_no_mob_bonus.js` из PR #154 (`git show 1188f03:pack/kubejs/server_scripts/cc_no_mob_bonus.js`) вместо
  `cc_rare_mob_bonus.js` и `/enableBonus false`; вернуть исходную награду мода — удалить перекрытие таблицы; другой шанс — `CC_KEEP` в скрипте.

## Орипатия Bob's Originium Dream на всех расах, кроме лорно иммунных (поток 62, 2026-10-24, сборка 2026.10.24-5, В50 «б»)
Просьба владельца: «чтобы орипатия работала на все расы», но «не должна действовать на тех, у кого по лору есть к ней иммунитет
(раса Предтеч, Эбисалы… из этой серии)».

**Как устроено (код Bob's 1.1.1):** индекс `bobsoriginiumdream:orillness` +1 за каждый урон `bobsoriginiumdream:oridamage` (кристаллы,
ядра, буря, мобы) любому существу (`OrichangeProcedure`, кроме полного комплекта брони oriprotect, до 150). Тип болезни
`oridisease` 1–3 (бафф + дебафф при уроне, см. `Oripathy1Procedure`/`OrillinessbenefitProcedure`) ставится игроку, **только если
`oricompletelyprotect` ≠ 0** (по умолчанию 1) и правило `oriillness` включено. От расы Bob's сам ничего не зависит.

**Было (тест `scripts/tests/oripathy.js`, 61 раса слоя `origins:origin` + без расы, 40 событий урона `oridamage`):** заражаются все,
кроме `arks:human` («Pre-human» = Предтеча, в моде — Доктор): сила `arks:human/ori` (наш оверрайд #152) — неуязвимость к урону
ориджиниумом, `oricompletelyprotect` −1, сброс `oridisease`. Seaborn/Endspeaker только −10 индекса раз в 5 мин, Abyssal Hunter — обычный.
Ванильные Origins (human, avian, arachnid, blazeborn, elytrian, enderian, feline, merling, phantom, shulk) и игрок без расы — заражаются.

**Стало:** новая сила `pack/kubejs/data/arks/powers/mm_ori_immune.json` («Иммунитет к орипатии»: `oricompletelyprotect` −1,
`orillnessprotect` +20, сброс `orillness` и `oridisease` в 0 раз в 100 тиков; урон ориджиниумом проходит — неуязвимость к самому урону
только у Предтечи, как задумано модом) добавлена расам переопределением `pack/kubejs/data/arks/origins/{seahunter,seaborn,seaborn_endspeaker}.json`
(копии из jar Arknights Races 1.5.3 + `arks:mm_ori_immune`, `loading_priority` 10).

| Раса | Орипатия | Почему |
|---|---|---|
| `arks:human` (Pre-human, Предтеча) | **нет** | лор и задумка мода, сила `arks:human/ori` (без изменений) |
| `arks:seahunter` (Абиссальные охотники) | **нет** | лор: гены Seaborn, `arks:mm_ori_immune` |
| `arks:seaborn`, `arks:seaborn_endspeaker` | **нет** | лор: Seaborn «из той же серии», `arks:mm_ori_immune` (В50 владельцу — подтверждение) |
| `arks:agir` (обычные Эгир) | да | по лору не иммунны, в Эгире просто мало ориджиниума (В50 владельцу — подтверждение) |
| `arks:sankta`, `arks:elf` и остальные 43 расы Arknights | да | по лору заражаются (Эльфы, по описанию мода, особенно уязвимы) |
| 10 рас ванильных Origins, без расы | да | не из Arknights — по решению владельца орипатия на них действует |

Тест «после» (тот же `oripathy.js`, урон → 120 тиков игрока): у трёх иммунных `orillness` 40 → 0, `oridisease` → 0, `complete=0`
`protect=20`; у Предтечи урон не проходит (0/40); у остальных 57 — `orillness` 40, `oridisease` 1–3. Ошибок загрузки новой силы и
рас в логе нет (прежнее `arks:seaborn_endspeaker/modify1` «partially loaded» — см. R-009/R-010).
Тонкость: тест шлёт `LivingHurtEvent` напрямую (фейковый игрок вне мира для ванильного `hurt()` неуязвим), неуязвимость Origins проверяет
`InvulnerablePower.isInvulnerableTo`. Между ударом и сбросом (≤ 5 с) индекс у иммунных может ненадолго подняться — эффектов это не даёт.
- Откат: удалить `pack/kubejs/data/arks/powers/mm_ori_immune.json` и папку `pack/kubejs/data/arks/origins/` (расы вернутся к jar).
  Сделать иммунной/неиммунной ещё одну расу: скопировать её `data/arks/origins/<раса>.json` из jar, добавить/убрать `arks:mm_ori_immune`.

## R-011: Priestess — юбка сквозь плащ, разрыв волос, щель в коленях сидя (поток 63, 2026-10-25, сборка 2026.10.25-3)
- **Причины (все — наша модель, `mods-src/ysm-priestess/build.py`):** юбка висит на ногах (`Skirt` ← `DownBody`), плащ — на корпусе,
  клёш юбки шире вертикального плаща; длинные пряди (`LongHair`) начинались на уровне шеи, а у затылка/боков «шапки» были синие
  кончики — полоса-разрыв; голень заканчивалась на оси колена — при сгибе V-вырез.
- **Исправление (v6):** плащ — А-силуэт (постоянные углы в `parallel4`), клёш юбки умереннее; полы отводятся вперёд при приседе
  (`q.is_sneaking`), беге, sit, езде, в лодке; пряди от макушки поверх шапки; продолжение голени выше оси колена. Подробно и
  картинки «было/стало» — `docs/ysm-models.md` (v6), `docs/img/ysm-priestess/r011_*.png`.
- **Проверка:** свой рендер — точек юбки снаружи плаща: стоя/меню/ходьба/бег/прыжок/полёт/лодка 0 (было 1 800–4 400),
  присед/езда/sit ≤ 18 (было 1 500–4 500). `SERVER OK` (Done 77 с, `SERVER_XMX=5G`); `/ysm export priestess` → `Saved as
  'export/priestess.ysm'` (и старая v5 рядом — тоже). Заметка: на первом запуске свежего сервера команда через ~60 с после Done
  ответила `Failed to export model : priestess`, на повторном запуске того же сервера — успешно для обеих версий; это тайминг
  загрузки моделей YSM, не модель. `CLIENT OK` (510 с) из `.mrpack` 2026.10.25-1; ошибок по Priestess в логе нет, клиент YSM
  в облаке по-прежнему отказывается работать (`YSM client cannot run under a virtual machine`, К7). В игре глазами (клиент YSM в облаке не запускается, К7) — по чек-листу в `docs/ysm-models.md`.
- **Откат:** `git revert` коммита PR (модель — генерируемые файлы в `pack/config/yes_steve_model/custom/priestess/`).

## R-012: долгое «Сохранение мира» — замер и mm-perf 0.3.2 (поток 64, 2026-10-25, сборка 2026.10.25-3)
Отчёт: одиночная игра, 4 ядра / 16 ГБ / Xmx 8 ГБ, «завис мир и игра при сохранении», 52 «Saving chunks», последний «Can't keep up» 26 с на автосейве/выходе.
Разбор и таблица — `docs/performance.md`, «Долгое сохранение мира». Коротко: 52 измерения стоят 0,3–0,5 с на сохранение, автосейв ≤ 2 с; долгая пауза —
сохранение с flush (выход из мира) ждёт догенерацию начатых чанков: 47 с во время генерации ~320 чанков против 0,9 с, когда генерация закончилась.
- **Тест** `scripts/tests/savecheck.js` (`EXTRA_SERVER_SCRIPTS`): фазы A (пусто), B/B2 (forceload во всех 52 измерениях, сразу и через 90 с), C (после снятия),
  G (сохранение через 5 с после новых тикетов в несгенерированном месте). KubeJS: `dimension` у уровня — свойство, `java.lang.System` закрыт фильтром классов (время — `Date.now()`).
  Ни одно измерение не держит чанки без игроков/forceload (C и D: 0 чанков во всех 52).
- **mm-perf 0.3.2** (`SaveWatch`, клиент): на экране «Сохранение мира» (`GenericDirtMessageScreen` с `menu.savingLevel`) — «Мир сохраняется — не закрывайте игру»,
  подсказка про полёт/портал (с переносом по ширине окна) и «Идёт N с» с 3-й секунды; в лог `[mm_perf] сохранение мира... / saving world...` и
  `[mm_perf] мир сохранён за N с / world saved in N s` (≥ 10 с — WARN с советом). Само сохранение не меняется. Заодно строки `[mm_perf]` о версии и памяти (INFO/WARN Xmx)
  продублированы латиницей (у части игроков кириллица в `latest.log` приходит битой). Самотест: `-Dmm_perf.selftest.quit=<с>` — «Сохранить и выйти» через N с в одиночном мире.
- **Проверка** (`test-client.sh`, `.mrpack` без jar YSM — облачная особенность, Xvfb + llvmpipe): в логе `[mm_perf] версия сборки: 2026.10.25-1 / pack version: 2026.10.25-1` (проверялось под номером -1; перед PR номер сменён на -3 — -1 и -2 заняли другие потоки),
  `[mm_perf] память: … / memory: Xmx 5G (5.0 GB) …`. Вход в мир: Xmx 5G — `OutOfMemoryError` при создании мира, Xmx 8G — процесс убит OOM-killer контейнера (≈14 ГБ RSS);
  это ограничения стенда, не изменения. С Xmx 6G: `MMPERF-SELFTEST save-and-quit` → экран «Сохранение мира» с подписью и счётчиком (скриншот глазами: строки на месте),
  `[mm_perf] мир сохранён за 5.7 с / world saved in 5.7 s`, 52 «Saving chunks», `All dimensions are saved`. Между нажатием и появлением экрана ещё ~6 с отключения клиента
  (ваниль, экран рисуется после `level.disconnect()`).
- Повтор после переноса строк (jar пересобран): подсказка в две строки по ширине окна (скриншот), `мир сохранён за 4.7 с / world saved in 4.7 s`.
- Тестовый сервер (`test-server.sh`) — `SERVER OK: Done (65 с)`; в серверных модах mm-perf нет, строк `[mm_perf]` в логе сервера нет.
- **Откат**: вернуть `pack/mods/mm-perf-0.3.1-client.jar` из истории git вместо `mm-perf-0.3.2-client.jar`, `packwiz refresh`.

## Priestess v7: одежда по оригиналу Arknights (поток 65, 2026-10-25, сборка 2026.10.25-2)
- **Задача владельца:** изучить облик Priestess (Arknights) и подправить одежду модели. Референс — официальный игровой спрайт
  `avg_npc_083` и CG сюжета (ссылки — `docs/ysm-models.md`, v7; сами изображения в репозиторий не кладутся).
- **Изменено (`mods-src/ysm-priestess/build.py`):** халат светло-серый и до лодыжек, пелерина почти до локтя с чёрной полосой,
  плечи без чёрной кокетки, лацканы; колготки почти чёрные; юбка короче, низ — фиолетовые ремешки крест-накрест; волосы
  тёмно-каштановые, синие кончики приглушены; бейдж справа, пряжка без фиолетового, подвеска-ромб. Длинный халат: в приседе полы,
  бока и спинка отводятся, при езде — спинка (иначе уходили в землю / в лошадь).
- **Проверка:** `mods-src/ysm-priestess/skirtcheck.py` (R-011, юбка внутри плаща): idle/бег/прыжок/полёт/лодка/присед/езда 0,
  ходьба 2 (как в v6), sit 0 (v6 — 102), gui 44 (v6 — 36; та же стойка ×2, граница допуска). `SERVER OK` (Done 111 с,
  `SERVER_XMX=5G`); `/ysm export priestess` на первом запуске свежего сервера — `Failed to export model` (тайминг, как в R-011),
  на повторном — `Saved as 'export/priestess.ysm'` (123 КБ). JSON модели валиден.
  `CLIENT OK` (515 с) из `.mrpack` 2026.10.25-2; ошибок по Priestess в логе нет, клиент YSM в облаке по-прежнему не работает
  (`YSM client cannot run under a virtual machine`, К7) — в игре глазами смотреть по чек-листу `docs/ysm-models.md`.
- **Откат:** `git revert` коммита PR.
- **v7.1 (сборка 2026.10.25-5, поток 65):** только текстура — цвета волос (синий из кончиков перенесён в нижний слой у шеи),
  ремешков юбки и колготок по замеру спрайта (`docs/ysm-models.md`, v7.1). `SERVER OK` (Done 27 с), `/ysm export priestess` →
  `Saved`; JSON модели не менялся; skirtcheck — как у v7. Клиент не перезапускал (изменён только PNG текстуры).


## Chunky — прегенерация мира (поток 64, 2026-10-25, решение владельца В51, сборка 2026.10.25-6)
Chunky 1.3.146 (popcraft, GPL-3.0, Modrinth, сторона `both`: сервер и клиент для одиночной игры). Строка в `pack/modlist.txt` («Оптимизация»), `pack/mods/chunky.pw.toml`.
Инструкция игрокам — `docs/friends.md`, «Прегенерация мира (Chunky)»; энциклопедия — «Оптимизация», карточка Chunky.
- **Найдено: падение сервера при старте** с Distant Horizons 3.3.3: DH на первой загрузке чанка (`ServerApi.serverChunkLoadEvent` →
  `AbstractChunkyAccessor.tryRunFirstTimeSetup` → `ChunkyAccessor.bindOnGenerationProgressEvent`) вызывает `ChunkyProvider.get()`, а Chunky на Forge
  создаётся позже → `IllegalStateException: Chunky is not loaded` внутри `ChunkEvent.Load` → краш «Exception during promotion of chunk to FULL status»
  через несколько секунд после `Done` (воспроизводилось в 2 из 2 запусков). **Исправление — mm-compat 0.5.8, `DhChunkyBindMixin`**: пока `ChunkyProvider.get()` бросает,
  `tryRunFirstTimeSetup` отменяется без флага `listenerBound`, DH повторяет на следующем чанке (в логе один раз
  `mm_compat: Distant Horizons ждёт запуска Chunky…`). Подписка DH нужна только чтобы выключать собственную генерацию DH на время Chunky (у нас она и так выключена).
- **Найдено попутно: `scripts/test-server.sh` писал `SERVER OK` при краше после `Done`** (смотрел только на строку `Done`). Теперь при файле в `crash-reports/` — `SERVER FAILED: crash after start`.
- **Автозапуска нет**: `config/chunky/config.json` по умолчанию `"continueOnRestart": false` (файл сборкой не переопределяется). Проверка: задача радиуса 400 запущена,
  сервер остановлен на 50 %, после перезапуска через 2 мин `/chunky progress` → `[Chunky] No tasks running.` Задача лежит в `config/chunky/tasks/` и продолжается только `/chunky continue`.
- **Скорость и место** (тестовый сервер, 4 общих ядра, Xmx 8G, верхний мир у (0,0) с Lost Cities): 1 319 чанков за ~4 мин — в начале 7–9 чанков/с, к концу 3,5
  (города); мир 75 МБ (регионы 47 МБ + LOD Distant Horizons 12 МБ + прочее) → ориентир ≈ 50 КБ на чанк. Пока Chunky работает — «Can't keep up» до 8 с (7 раз за 4 мин):
  запускать, когда никто не играет.
- **Проверка**: `test-server.sh` — `SERVER OK` (краш-отчётов нет) в двух запусках подряд и после переименования в 0.5.8 (0.5.7 занят в PR #80), `[Chunky] Task started… Task running… Task stopped`.
- **Клиент** (`test-client.sh`, Xmx 6G, `.mrpack` без jar YSM): одиночный мир открыт, игрок в мире (экран выбора происхождения), краша нет; во встроенном сервере
  Chunky успевает загрузиться раньше DH — строки `mm_compat: Distant Horizons ждёт…` нет. DH писал в чат «Distant Horizons: Chunky detected… LODs to have holes» —
  выключено в `pack/config/DistantHorizons.toml`: `[common.logging.warning] showModCompatibilityWarningsOnStartup = false` (остальные предупреждения DH — о памяти — включены);
  про «дыры» в LOD — строка в friends.md.
- **Откат**: удалить строку `mr chunky` из `pack/modlist.txt` и `pack/mods/chunky.pw.toml`, `packwiz refresh` (mm-compat 0.5.8 без Chunky безвреден — миксин
  срабатывает только если DH создал адаптер Chunky).

## Create Nuclear — ядерный реактор на Create (поток 66, 2026-10-26, сборка 2026.10.26-1)
Решение владельца: «если сильно не нагрузит сборку, то добавляй» (вариант «в» из `docs/ntm.md`). Мод `createnuclear` 2.0.1
(Modrinth, LGPL-3, Create Nuclear Team), сторона both, jar 9,1 МБ, зависимость — Create `[6.0.7,)` (у нас 6.0.8); JEI/REI/EMI необязательны.

**Замер на одном стенде** (4 ядра, 15 ГБ, сервер `-Xmx8G`; база — свежая основная 2026.10.25-6, тот же seed):

| | без мода | с модом | критерий |
|---|---|---|---|
| старт сервера, перезапуск существующего мира (`Done`, 3 прогона) | 27,9 / 25,9 / 27,8 с, ср. 27,2 | 26,0 / 27,8 / 26,6 с, ср. 26,8 | +≤5 % — **ок** (разница в шуме) |
| старт сервера, новый мир | 91,2 с (холодный кэш диска) | 69,5 с | не показателен |
| Old Gen после `spark gc` (перезапуски) | 2,4 / 2,6 / 2,6 ГБ | 2,6 / 2,4 / 2,4 ГБ | +≤150 МБ — **ок** (разница меньше шума ±200 МБ) |
| старт клиента до меню (Xvfb + llvmpipe) | 516 с | 506 с | **ок** |
| MSPT, 8 собранных реакторов T1 в 88 загруженных чанках | 13,4–13,9 мс (реакторы убраны) | 14,6–15,2 мс | TPS 20,0; «Can't keep up» в окне замера нет — **ок** |

«Can't keep up» есть в обоих вариантах только в первую минуту после старта (догрузка мира, как и раньше). Реактор с нагрузкой (чертёж,
стержни, вода) запустить без игрока нельзя — старт только ПКМ чертежом по контроллеру; замерен собранный, но не горящий реактор
(≈0,15 мс/тик на реактор). Горящий реактор стоит проверить на живом сервере (`spark profiler`).

**Настройки сборки:**
- **Взрыв реактора не ломает блоки** — `pack/kubejs/server_scripts/createnuclear_no_grief.js`. Мод ставит сущности взрыва
  `noGriefing = !mobGriefing`; ключ `explosion.type` в конфиге мод 2.0.1 не читает (класс `CExplode` нигде не используется).
  Выключать `mobGriefing` целиком нельзя, поэтому скрипт включает `noGriefing` только сущности `createnuclear:nuclear_explosion`.
  Остаются: урон и радиация существам рядом, облучённый биом (радиус ~30, лечится Biome Restore Cell мода), разрушение контроллера.
  Тест `scripts/tests/cn_nogrief.js`: взрыв размером 3 у каменной колонны — `noGriefing=true`, колонна цела.
- **Руды свинца и урана мода выключены** (`pack/kubejs/data/createnuclear/forge/biome_modifier/{lead,uranium}_ore.json` → `forge:none`):
  их уже генерирует Mekanism. Торий, селитра и слоистые залежи (`striated_ores_overworld`) Create Nuclear генерируются.
- **Almost Unified:** слитки/самородки свинца и стали, сырой уран, урановая пыль мода объединяются к Mekanism (приоритет create → mekanism).
  `scripts/hardrefs.py` по jar: прямых ссылок на `createnuclear:lead_ingot`, `steel_ingot`, `raw_uranium`, `uranium_powder` в рецептах нет;
  есть только `createnuclear:thorium_ingot` (стержень тория) — торий не объединяется, рецепт рабочий.
- KubeJS при загрузке пишет «Failed to parse recipe createnuclear:smithing/default_anti_radiation_*… Falling back to vanilla» —
  предупреждение, рецепты перекраски костюма работают через ванильный разбор (то же у Deeper and Darker).

**Совместимость:** Create 6.0.8 — ок, Mekanism — ок (свой уран/радиация; костюм Mekanism от радиации Create Nuclear не защищает —
защита идёт через атрибут `createnuclear:irradiated_resistance`, который даёт костюм мода; эффект «Йод» мода — тоже его защита). Орипатия и ориджиниум
Bob's не затронуты, иммунитеты рас не менялись. В моде есть код совместимости взрыва с Alex's Caves.
Энциклопедия: карточка в `docs/encyclopedia/tech.md`, `build.py --check` — ОК. Игрокам — `docs/friends.md` «Ядерный реактор Create Nuclear и радиация».

**Откат:** удалить строку `createnuclear` из `pack/modlist.txt`, `pack/mods/createnuclear.pw.toml`, `pack/kubejs/data/createnuclear/`,
`pack/kubejs/server_scripts/createnuclear_no_grief.js`, ключ из `scripts/encyclopedia/categories.toml`, поднять версию, `packwiz refresh`.
Блоки мода в мире после удаления пропадут (станут воздухом), предметы — исчезнут.

## Один защитный костюм: Create Nuclear вместо Hazmat Mekanism (поток 66, 2026-10-26, сборка 2026.10.26-2, В54)
Решение владельца (В54): «связывай, пусть будет один, с самым сложным крафтом, другой можно удалять».

**Сравнение крафта (полный костюм из 4 частей):**

| | Hazmat Mekanism | антирадиационный костюм Create Nuclear |
|---|---|---|
| ингредиенты | 24 свинцовых слитка + 4 красителя | 10 латуни + 17 свинца (с усиленным стеклом) + 4 стекла + 16 стали + 8 графена |
| станки | верстак | миксер Create с горелкой (латунь), механический пресс (графен из угольной пыли — дробилка/жернов), механический крафтер 3×4 (2 графитовых стержня), верстак |
| этапов | 1 | 3–4 |

Остаётся **костюм Create Nuclear**. Hazmat Mekanism **не удалён из реестра** — уже существующий в мирах работает как раньше.

**Что сделано:**
- `mods-src/mm-compat` **0.5.10** (0.5.9 занят Потоком 67), `RadiationSuitShielding` (без миксина): на все части костюма Create Nuclear вешается capability
  Mekanism `IRadiationShielding` с долями Hazmat (`ItemHazmatSuitArmor.getShieldingByArmor`: шлем 0,25, нагрудник 0,4, поножи 0,2,
  ботинки 0,15 — полный костюм 100 %). От своей радиации костюм защищает сам (атрибут `createnuclear:irradiated_resistance`).
  Покраска костюма — NBT того же предмета, защита сохраняется.
- KubeJS, общий список логических дублей `pack/kubejs/startup_scripts/dedup_list.js` (`global.mmDedup`: убранный → оставшийся):
  `server_scripts/dedup.js` убирает рецепты Hazmat и подставляет оставшийся предмет в чужие рецепты — модуль MekaSuit
  «Inhalation Purification Unit» теперь со **шлемом Create Nuclear** вместо маски Hazmat; `client_scripts/dedup.js` прячет Hazmat в JEI;
  `startup_scripts/dedup_list.js` убирает его из вкладки креатива Mekanism.
- Достижение Mekanism `radiation_prevention` («надеть полный костюм») переписано на костюм Create Nuclear —
  `pack/kubejs/data/mekanism/advancements/radiation_prevention.json`.
- Лут, торговля жителей, квесты: Hazmat нигде не встречается (поиск по всем jar сервера и `pack/`), трогать нечего.
- MekaSuit не менялся (его защита от радиации Mekanism — свой модуль).

**Тест** `scripts/tests/radsuit.js` (фейковый игрок; `EXTRA_SERVER_SCRIPTS=<папка с файлом>`, `TEST_COMMANDS` с `#sleep 60`), `SERVER OK`, краш-отчётов нет:
`none mek_dose=1.000 cn_resist=0.00`, `createnuclear mek_dose=0.000 cn_resist=1.00`, `hazmat_old mek_dose=0.000` (старый Hazmat
по-прежнему защищает от Mekanism), `recipes hazmat_out=0`, `module_inhalation cn_helmet=true hazmat_mask=false` — всё OK.

**Откат:** удалить 4 строки Hazmat из `global.mmDedup` (`startup_scripts/dedup_list.js`) и
`pack/kubejs/data/mekanism/advancements/radiation_prevention.json`, поднять версию, `packwiz refresh`. mm-compat 0.5.10 можно оставить
(костюм CN просто дополнительно защищает от Mekanism) или вернуть 0.5.8.

## Слияние PR #80 (mm-compat 0.5.12, сборка 2026.10.26-3)
Решение владельца В35 «а»: фон тика сервера (Arknights Weapon — раз в 4 тика; Torches Become Sunlight — `syncState()` не чаще раза в секунду и урезанный бюджет при тике > 35 мс) влит в основную.
mm-compat пересобран из объединённых исходников (0.5.7 из #80 + 0.5.8 Chunky/DH + 0.5.10 костюм Create Nuclear/радиация) под номером **0.5.12** — выше всех номеров в основной
(0.5.11 оставлен Потоку 67). Код миксинов #80 — Поток 33; в `mm_compat.mixins.json` теперь ещё `DhChunkyBindMixin`. Откат — revert слияния и возврат `mm-compat-0.5.10.jar`.

## Автообновление сервера с git: mm-autoupdate 0.1.0 (поток 67, 2026-10-26, сборка 2026.10.26-4)
Зачем и как устроено — `docs/hosting.md`, «Автообновление сервера с git». Здесь — находки.
- **packwiz-installer без GUI (`-g`) включает все необязательные моды** (`CLIHandler.showOptions`: «Accepting option … as option choosing is not
  implemented in the CLI») — WorldEdit встал бы в `mods/`; мод после прогона переносит его в `mods/optional/`, установщик качает его снова при каждом
  прогоне (5,8 МБ), потому что файла нет на месте.
- **Сторону простых файлов индекса установщик не знает** (`side` есть только у метафайлов) — `mm-perf-*-client.jar`, `ru-lang-*-client.jar`, `options.txt`,
  `resourcepacks/*.zip` ставятся и на сервер; клиентские jar мод удаляет после прогона (`remove_after`), остальное безвредно.
- Файл сборки, правленный на сервере, **не перезаписывается**, пока его хэш в `index.toml` не изменился (`DownloadTask.updateFromCache`: хэш из манифеста
  совпал → файл не трогается, диск не проверяется); пропавший с диска файл качается заново. Первый прогон без `packwiz.json` сверяет всё по хэшу и
  приводит к сборке. `config/voicechat/voicechat-server.properties` → `preserve = true` в `pack/index.toml` (кладётся только если файла нет; `packwiz refresh` флаг сохраняет).
- **Оборванный прогон оставляет сироты**: установщик пишет манифест только в конце, новая версия jar качается до удаления старой → после повтора в `mods/`
  две версии одного мода (Forge не стартует). Мод после успешного прогона удаляет jar с тем же `modId`, что у файла из манифеста, если сам он не из сборки.
- Свой мод со `side = "server"`: `pack/mods/mm-autoupdate.pw.toml` с `url` на raw GitHub ветки сборки + jar в `pack/mods/`, но в `.packwizignore`
  (иначе jar как простой файл индекса ушёл бы и клиентам). `fetch-mods.py` берёт такой jar из `pack/mods/` по хэшу, не ходя в сеть (до слияния PR ссылка
  на ветку сборки ещё не существует). `packwiz modrinth export`: raw.githubusercontent.com в белом списке Modrinth — в `.mrpack` мод идёт внешней ссылкой с `env.client = unsupported`.
- **Windows-checkout и хэши**: при `core.autocrlf=true` файлы `pack/` в рабочей копии с CRLF, а packwiz считает хэши по байтам; перед `packwiz refresh`
  они приведены к LF (`git ls-files --eol`), хэш `index.toml` в `pack.toml` снова совпадает с LF-версией, которую отдаёт GitHub.
- Проверка: Windows, голый Forge 47.4.26 + мод + тестовый пак на локальном HTTP — остановка/обновление/повтор на старте/выход с кодом 0 (подробно — hosting.md).
  `scripts/test-server.sh` с полной сборкой на Linux в этом потоке не прогнан (на машине нет Linux/Docker/WSL) — ждёт облачного прогона.
- **0.2.0 (по ревью #172, сборка 2026.10.26-9):** `enabled = false` по умолчанию; источник — тег `autoupdate-stable` (hosting.md «Как одобряем выкладку»);
  «всё или ничего»: перед установщиком копия `mods/`, `config/`, `kubejs/`, `defaultconfigs/` и `packwiz.json` в `.mm-autoupdate.backup/`
  (проверка места на диске, одна копия), при ошибке/таймауте — полный откат, маркер снимается, статус `failed … rolled-back`; маркер и повтор
  на старте остаются только при `backup = false` или неудачном откате. Проверено на Windows `Cli` с тестовым паком на локальном HTTP: успех
  (копия сделана, `preserve`-файл цел), 404 → откат изменённого файла и манифеста, таймаут 1 с → откат, `--no-backup` → маркер остаётся.
  Linux-прогон `test-server.sh` с остановкой — за Ревью/облаком.
- **0.2.1 (Linux-прогон 0.2.0 в облаке, сборка 2026.10.26-10):** `test-server.sh` на Linux с `enabled = true`, оба сценария. **Находка:** при локали
  JVM без UTF-8 (`LANG` не задан, `sun.jnu.encoding=ANSI_X3.4-1968` — обычное дело в Docker-образах хостингов) копия срывалась:
  `InvalidPathException: Malformed input or input contains unmappable characters: yes_steve_model/builtin/wine_fox/09_hailuo/avatar/….avif` →
  `failed … backup-error`, обновление отменялось (mods/ цел, но обновиться на таком хосте нельзя никогда). Файлы с иероглифами в именах создаёт сам
  YSM в `config/yes_steve_model/builtin/` при каждом старте сервера (не сборка и не установщик: в индексе их нет, `packwiz-installer` их не трогает).
  Причина — `copyTree` складывал пути через `String` (`dst.resolve(src.relativize(f).toString())`): обход каталога отдаёт имена байтами, а обратно
  из строки в `Path` имя при такой локали не превращается. Исправлено: `resolve(Path)` без `toString()`; в `pruneDuplicates` имя файла из манифеста —
  строкой без `Path.of` (иначе при той же локали манифест с не-ASCII именами не читался и дубли не проверялись). `-Dsun.jnu.encoding=UTF-8` на Java 17
  не помогает (свойство не переопределяется), `-Dfile.encoding` к путям отношения не имеет. С UTF-8-локалью 0.2.0 работало: «успех» — копия 2796 МБ
  13 с, установщик 20 с (673 файла по хэшу, 18 скачаны), после `stop` до `обновление завершено` 36 с, `*-client.jar` удалены, WorldEdit → `optional/`,
  `voicechat-server.properties` (`port=13021`) цел, `mm-autoupdate` не удалён как дубль; «откат» (404 на `pack.toml`) — 4 папки и `packwiz.json`
  вернулись из копии за 1,2 с, статус `failed … exit=1 rolled-back`, маркера и копии нет. Копия после успеха остаётся на диске (2,8 ГБ).

- **0.2.2 (ревью 0.2.0 на Linux, дефекты 2–3, сборка 2026.10.26-9):** откат переписан синхронизацией поверх с повторами (3 × 2 с):
  в сценарии «битый хэш в index.toml → Hash invalid, код 1» откат `config/` падал на `DirectoryNotEmptyException: config/yes_steve_model` —
  YSM пишет `cache/server` после `ServerStoppedEvent`, пока `deleteTree` стирает каталог; теперь файлы копии копируются поверх, лишние
  удаляются по одному, неудаляемые — `WARN`, успех по наличию всех файлов копии; манифест копируется, не переносится. `copyTree`/`treeSize`
  не падают на исчезнувшем во время обхода файле (`NoSuchFileException` — временные файлы чужих модов). `pack/mods/mm-autoupdate.pw.toml`:
  `url` на `refs/tags/autoupdate-stable/…` вместо живой ветки (хэш из тега должен совпадать с файлом по ссылке). После успешного обновления
  копия `.mm-autoupdate.backup/` удаляется (`keep_backup = false`, ~2,5–3 ГБ на диске хостинга). Проверено на Windows тестовым классом
  поверх jar: копия → изменение/добавление/удаление файлов в `config/` (включая имя с иероглифами) и «чужой» каталог, который держит открытый
  файл → откат возвращает все файлы копии, лишнее удаляет, неудаляемое помечает `WARN`, не падает. Linux-прогон A/B/POSIX — за Ревью.

- **0.3.0 — режим `on_start` (поток 71, сборка 2026.10.31-3):** на Millida панель убивает процесс через 60 с после «Остановить» (≈5 с после
  «Перезапустить»), и обновление при остановке обрывалось (273/715 файлов). Новый ключ `mode` (`on_start` по умолчанию, `on_stop` — как раньше):
  на `FMLDedicatedServerSetupEvent` sha256 `pack.toml` по ссылке сравнивается с `packFileHash` в `packwiz.json` (packwiz-installer 0.5.14 пишет туда
  именно sha256 байтов `pack.toml`: `{"type":"sha256","value":…}`, проверено); изменилось — копия → установщик → `System.exit(0)`, ошибка — откат и запуск
  дальше. Защита от цикла — `.mm-autoupdate.attempt` (sha256 + время), `start_cooldown_minutes = 15`. Linux-прогон A/B/C/D и замеры — hosting.md,
  «Как проверено: 0.3.0». `scripts/test-server.sh` печатает `server exit code`.

- **0.4.0 — ветка вместо тега и ночное окно (поток 78, сборка 2026.10.31-6, В79 «а + б»):** облачные сессии не могут пушить теги (403),
  поэтому источник по умолчанию — ветка `claude/autoupdate-stable` (`refs/heads/claude/autoupdate-stable/pack/pack.toml`; jar мода в
  `.pw.toml` — оттуда же). «/» в имени ветки raw GitHub и packwiz-installer 0.5.14 понимают (проверено на основной ветке). Новые ключи
  `update_window` (по умолчанию `23:00-00:59`) и `update_window_tz` (`UTC`): вне окна — ни запроса к GitHub, ни обновления (`skipped …
  outside-window`), в `on_start` и `on_stop`; ошибка в значении — тоже пропуск (`bad-window`); повтор по маркеру окна не ждёт. `Cli`
  без `--window` окна не знает (start.sh/start.bat не меняются). Прогоны A/B/C — hosting.md, «Как проверено: 0.4.0».

- **0.5.1 — чистка логов чистки дублей + эталон конфига (поток автообновления, 2026-11-03):** чистка дублей (`cleanDuplicateMods`)
  трижды логировала один файл: jar mm-compat с `modId="forge"` в mods.toml мультимод-jar попадал в список под одним id несколько раз —
  первый `Files.delete` удалял, две последующие попытки падали с `NoSuchFileException` (1 × «удалён дубль» + 2 × «не удалён», WARN в каждом
  логе millida). Теперь `modIds()` возвращает id без повторов (`LinkedHashSet`), а удаление — `Files.deleteIfExists` (лог только при
  реальном удалении). Попутно эталон `mm-autoupdate.toml` (`mm-millida-test`) поправлен: `keep_backup = false` стоял после `java_args`,
  то есть внутри `[installer]`, где такого ключа нет — Forge при каждом старте «исправлял» конфиг (WARN «keep_backup corrected from null»,
  «installer.keep_backup corrected from false»); теперь ключ верхнего уровня, до `[installer]`; в hosting.md (таблица ключей) — примечание.
  Сборка jar 0.5.1 и выкладка на `claude/autoupdate-stable` — после ревью.

## Блокирующая догрузка чанков: Serene Seasons Plus, Falling Tree, Weather2 — mm-compat 0.5.13 (поток 67, 2026-10-26, сборка 2026.10.26-4)
Нагрузочный тест `scripts/tests/perfload.js` (3 фейковых игрока появляются в несгенерированных местах): тик 54–58 с. JFR (`scripts/jfr/JfrGrep.java … getChunkBlocking`):
главный поток ждёт генерации чанков, которые синхронно запросили моды из своих тиков — Serene Seasons Plus 5.1.4 (`ActiveSnowUpdateService`, снег/таяние вокруг игрока, 91 %),
затем Falling Tree 4.3.4 (`LeafBreakingHandler.onBlockUpdate`: `getChunk` соседа до проверки `hasChunk`) и Weather2 2.8.3 (`StormObject.initFirstTime`: биом в точке новой тучи).
Тот же класс бага, что у Mana and Artifice (`MnaChunkTickMixin`, 0.5.2). Исправления в mm-compat 0.5.13 (`SspSnowChunkMixin`, `FallingTreeLeafChunkMixin`, `Weather2StormBiomeMixin`, все `@Pseudo`, `require = 1`):
не готовый (не FULL) чанк пропускается в этом тике; Weather2 берёт биом из источника биомов генератора без загрузки. Авторы модов: Gabou (SSP), RakSrinaNa (Falling Tree, LGPL-3.0),
Corosus (Weather2) — здесь только перехват вызовов.
- Замер до/после (сборка 2026.10.26-3, тот же стенд): макс. тик при появлении игроков 57,9 → 7,8 с, ср. MSPT 81,6 → 65,0; полёт ср 130,6 → 93,0, макс. 10,8 → 4,0 с. Подробности — `docs/performance.md`, «Поток 67».
- Проверка: `test-server.sh` — `SERVER OK`, краш-отчётов нет, в логе `mm_compat: Serene Seasons Plus — снег/таяние только в готовых чанках…`, ошибок миксинов нет.
- Остаток синхронных догрузок (не трогали): ванильный `CatSpawner` и соседние обновления от `ChaosPersists.setBlockFast` у края загруженной области.
- Откат: `pack/mods/mm-compat-0.5.12.jar` из истории git вместо 0.5.13, `packwiz refresh`.

## The Lost Cities: `City.isCityCenter` без `new Random` — mm-compat 0.5.14 (поток 67, 2026-10-26, сборка 2026.10.26-7)
`City.isCityCenter` (The Lost Cities 1.20-7.5.7, McJty, MIT) создавал `new Random(seed)` на каждый вызов; через `getCityFactor` он вызывается для всей окрестности
каждого чанка — ~26 % времени потоков генерации и ~110 МБ/с мусора. `LostCitiesCityCenterMixin` (`@Redirect` конструктора, `require = 1`) отдаёт
`ReusableRandom` текущего потока с тем же сидом: алгоритм `java.util.Random` без `AtomicLong`, последовательность совпадает бит-в-бит (5 млн сидов — 0 расхождений).
Генерация мира Chunky: 4,9–5,3 → 7,7 чанка/с. `SERVER OK`, ошибок миксинов нет. Подробности — `docs/performance.md`, «Поток 67».
Откат: `pack/mods/mm-compat-0.5.13.jar` вместо 0.5.14, `packwiz refresh`.

## Логические дубли, пачка dedup-1: медные инструменты, лазуритовая броня, насос (поток 66, 2026-10-26, сборка 2026.10.26-8)
Решение владельца (после В54): из логических дублей оставляем один предмет с самым сложным крафтом; аудит и цифры — `docs/dedup.md`.

| Группа | Убрано (без рецептов, JEI, креатива) | Оставлено | Сложность, ед. (убрано → оставлено) |
|---|---|---|---|
| О1 медные инструменты | Ice and Fire `copper_sword/pickaxe/axe/shovel/hoe` | Create Stuff Additions `copper_*` | 25 → 25 (равны; у Create SA полный комплект с бронёй — подтверждено координатором) |
| О2 лазуритовая броня | Mekanism Tools `lapis_lazuli_helmet/leggings/boots` | Chaos Persists `lapis_helmet/leggings/boots` | 19 → 147 |
| О3 насос воды | Ad Astra `water_pump` | Mekanism `electric_pump` | 25 → 30 |

Как сделано (общий механизм для всех пачек):
- список `global.mmDedup` в `pack/kubejs/startup_scripts/dedup_list.js`; `server_scripts/dedup.js` убирает рецепты убранного и подставляет
  оставшийся в чужие рецепты; `client_scripts/dedup.js` прячет из JEI; вкладка креатива — по реестру вкладок (`MM_DEDUP_TABS`:
  `iceandfire:items`, `ad_astra:main`, остальные `мод:мод`);
- **теги**: оставшийся предмет получает item-теги убранного (`global.mmDedupTags`, генерирует `scripts/dedup-audit/tagcopy.py`) — у медных
  инструментов Create SA своих тегов не было вовсе (`minecraft:axes`, `forge:tools`…), без этого они не годились бы для рецептов «любой топор»
  (Farmer's Delight и ещё 70 рецептов); лазурит Chaos Persists получил `forge:armors/*`, костюм Create Nuclear — `forge:armors/*/hazmat`.
  Поиск тегов прямо в событии KubeJS 2001.6 не работает (`TagWrapper.getObjectIds()` пуст), поэтому список статический;
- **лут**: медный меч Ice and Fire лежал в сундуках кладбища и гнезда молниевого дракона — таблицы переопределены
  (`pack/kubejs/data/iceandfire/loot_tables/chest/{graveyard,lightning_dragon_roost,lightning_dragon_female_cave}.json`, меч Create SA вместо него); Loot Integrations
  берёт лут из этих же таблиц. Торговли жителей и квестов с этими предметами нет.
- предметы из реестра не удалены: уже лежащие в мирах остаются рабочими (насос Ad Astra продолжает качать воду).

**Тест** `scripts/tests/dedupcheck.js` (для каждого убранного: рецептов на выходе 0, ни один рецепт не требует именно его, оставшийся
существует): `DEDUPCHECK total ok=13 fail=0` (4 части Hazmat из #168 + 9 новых), `SERVER OK`, краш-отчётов нет.

**Откат:** удалить строки группы из `global.mmDedup` и `global.mmDedupTags` (`startup_scripts/dedup_list.js`), для О1 — ещё
`pack/kubejs/data/iceandfire/loot_tables/chest/`, поднять версию, `packwiz refresh`.

## Логические дубли, пачка dedup-2: защита, ранцы, дыхание, противогаз, парашюты (поток 66, 2026-10-26, сборка 2026.10.26-11, В70, mm-compat 0.5.15)
Решение владельца по спорным группам `docs/dedup.md` (В70): п.1, 3, 4, 5, 8 — делать по рекомендации; п.2 (хранилища), 6 (трубы),
7 (телепорты), 9 (дробилки) — не трогать.

| Группа | Убрано (без рецептов, JEI, креатива, лута) | Оставлено | Сложность, ед. (убрано → оставлено) | Связка механик |
|---|---|---|---|---|
| п.1 защита от радиации | Hazmat Alex's Caves (4 части) | костюм Create Nuclear | 58 → 61 | mm-compat `AlexsCavesHazmatMixin`: части CN засчитываются в `HazmatArmorItem.getWornAmount` — облучение и кислота AC |
| п.3 реактивные ранцы | Mekanism `jetpack`, `jetpack_armored` | Create SA латунный и незеритовый ранцы | 21 / 35 → 45,8 / ≈52 | модуль ранца MekaSuit (`module_jetpack_unit`) делается из латунного ранца Create SA; Jet Suit Ad Astra не трогали |
| п.4 дыхание под водой | Create `copper_diving_helmet` | Mekanism `scuba_mask` (+ баллон) | 7 → 12 (+31 баллон) | незеритовый шлем Create — кузнечный рецепт теперь из маски Mekanism; бак Create остаётся (питает инструменты Create) |
| п.5 противогаз | Create Big Cannons `gas_mask` | Spore `gas_mask` (шерсть, губки, железо) | 6 → 8 (губки — только из подводных храмов) | mm-compat `GasMaskCompat`: `GasMaskItem.addIsWearingPredicate` CBC — маска Spore защищает от газовых снарядов |
| п.8 парашюты | Aether `cold_parachute`, `golden_parachute` | Superb Warfare `parachute` | 5 / 9 → 21 | лут Aether и Ancient Aether (стартовый набор при входе в Aether, 6 таблиц данжей) выдаёт парашют SBW |

**Общее:** `global.mmDedup` (+13 строк) и `global.mmDedupTags` (теги убранного → оставшемуся; не переносятся `aether:deployable_parachutes`
— иначе Aether раскрывал бы парашют SBW своей логикой — и `curios:head`). Вкладки креатива — `MM_DEDUP_TABS` (Aether — две вкладки).
**Лут и достижения** генерирует `scripts/dedup-audit/overrides.py` (копии таблиц из jar с заменой id в `pack/kubejs/data/`, кроме
`loot_tables/blocks/` — уже стоящий блок выпадает собой): сундуки Токсичных руин AC (части Hazmat → части костюма CN), Aether/Ancient Aether
(парашюты), третья таблица Ice and Fire с медным мечом (`lightning_dragon_female_cave`, пропущена в dedup-1), достижения
`alexscaves:hazmat_armor`, `mekanism:radiation_prevention`, `mekanism:hydrogen_powered_flight`, `mekanismtools:alternate_armor`,
`create:diving_suit` (у последнего только значок — срабатывает по встроенному триггеру Create). Торговли жителей и квестов с этими предметами нет.

**Тест** (`EXTRA_SERVER_SCRIPTS` = `scripts/tests/{hazardgear,dedupcheck,radsuit}.js`, `#sleep 60`), `SERVER OK`, краш-отчётов нет:
`HAZARDGEAR ac_none 0`, `ac_createnuclear_suit 4`, `ac_createnuclear_helmet_only 1`, `ac_old_hazmat 4`, `cbc_none false`,
`cbc_spore_mask true`, `cbc_old_mask true` — всё OK; `DEDUPCHECK total ok=23 fail=0`; `RADSUIT` — всё OK.

**Откат** группы: удалить её строки из `global.mmDedup` / `global.mmDedupTags` (`startup_scripts/dedup_list.js`) и её файлы в `pack/kubejs/data/`
(список печатает `scripts/dedup-audit/overrides.py --dry`), поднять версию, `packwiz refresh`. Миксин и предикат mm-compat можно оставить —
они только добавляют защиту.
## «Быстрый голод» — Legendary Survival Overhaul (поток 67, 2026-10-26, баг владельца; исправлено конфигом, В72 «б»)
Жалоба владельца: голод тратится быстро везде (сервер и одиночка), при любых действиях, без значков эффектов, «было всегда».
**Причина — умолчания Legendary Survival Overhaul 2.4.7** (`config/legendarysurvivaloverhaul/legendarysurvivaloverhaul-common.toml`, сборка его не переопределяет):
`[food] "Base Food Exhaustion" = 0.05`, `"Sprinting Food Exhaustion" = 0.1`, `"On Attack Food Exhaustion" = 0.1`. По байт-коду (`FoodCapability.tickUpdate`):
каждые 10 тиков, **если игрок сместился больше чем на 1 блок**, добавляется `Base` (при беге — `Sprinting`, при смене режима — среднее), за удар — `On Attack`.
Стоя LSO голод не тратит; при ходьбе (в ванили ходьба голод не тратит вообще) — +6 единиц усталости в минуту = 1,5 деления голода/насыщения в минуту.

**Замер** — `scripts/tests/hungercheck.js` (тестовый сервер, настоящий `ServerPlayer` с ручным тиком, суша, биом frozen_peaks, 30 с на фазу, пересчёт на минуту;
4 единицы усталости = 1 деление). A — сборка как есть, B — три ключа LSO выше = 0:
| Без расы, усталость за минуту | ваниль | A (как есть) | B (LSO food = 0) | вклад LSO |
|---|---|---|---|---|
| стоит | 0 | 0,8 | 0,8 | 0 |
| ходьба 4,3 бл/с | 0 | **8,4** | 2,4 | **+6,0** |
| бег 5,6 бл/с | ≈ 34 | **48** | 36 | **+12 (+35 %)** |
| прыжок раз в 0,5 с | 6 | 9,2 | 8,4 | +0,8 |
Час ходьбы: A ≈ 126 делений (≈ 5 полных шкал голода с насыщением), B ≈ 36. Остаток 0,8–2,4/мин в B — холодный биом (вторичные эффекты температуры LSO)
и расы, не исследовался дальше.

**Прочие источники (не «всегда»):**
- Расы Arknights (`origins:modify_exhaustion` в силах рас) — задумка рас: `arks:human`/`feline`/`hippogryph` ≈ без доп. расхода; `arks:draco`, `arks:sarkaz`
  — примерно ×2 (стоя 5–6/мин, бег 66–72 при LSO = 0).
- Mahou Tsukai: `MANA_REGEN_HUNGER_FACTOR = 1.0` — восстановление маны тратит голод (только у магов с неполной маной).
- Остальные моды с вызовами `causeFoodExhaustion` (Spore, Botania, Blood Magic, Ars, Alex's Caves и др.) тратят голод только на конкретные действия/заклинания.
- KubeJS, датапаки и gamerule сборки голод не трогают; явной ошибки (двойного начисления) нет — это настройки LSO.

**Решение — за владельцем** (вопрос Координатора В##): а) как в ванили — три ключа LSO = 0 (температура, жажда, здоровье LSO остаются); б) чуть быстрее
ванили — уменьшить (например `Base 0.015`, `Sprinting 0.03`, `On Attack 0.03`: ходьба ≈ +1,8/мин, бег +3,6/мин); в) оставить. Владелец выбрал «б» (В72).
Как проверить после правки: `EXTRA_SERVER_SCRIPTS=<папка с hungercheck.js> TEST_COMMANDS=<«#sleep 900»> scripts/test-server.sh <папка вне репо>`, строки `HUNGER …`.

**Сделано (В72 «б», версия 2026.10.31-1):** в сборку добавлен `pack/config/legendarysurvivaloverhaul/legendarysurvivaloverhaul-common.toml`
(копия сгенерированного LSO 2.4.7, изменены только три ключа): `"Base Food Exhaustion" = 0.015`, `"Sprinting Food Exhaustion" = 0.03`,
`"On Attack Food Exhaustion" = 0.03`. Температура, жажда, здоровье LSO, расы (draco/sarkaz) и Mahou Tsukai не тронуты.
`"Wetness Immunity Mounts" = ["alexscaves:submarine"]` — это и есть умолчание для нашей сборки: в коде мода список ещё с четырьмя машинами
`immersive_machinery:*`, но проверка LSO отбрасывает id отсутствующих модов (Immersive Machinery в сборке нет) — с полным списком Forge пишет
«is not correct. Correcting» и переписывает файл на `["alexscaves:submarine"]` (проверено на тестовом сервере 2026-10-31).
Повторный замер C (тот же `hungercheck.js`; мир с другим сидом — биом dark_forest, тёплый, поэтому фонового «холодного» расхода как в A/B нет):
| Без расы, усталость за минуту | ваниль | A (было) | C (стало) | вклад LSO в C |
|---|---|---|---|---|
| стоит | 0 | 0,8 | **0** | 0 |
| ходьба 4,3 бл/с | 0 | 8,4 | **1,8** | +1,8 (было +6,0) |
| бег 5,6 бл/с | ≈ 34 | 48 | **37,2** | ≈ +3,2 (было +12) |
| прыжок раз в 0,5 с | 6 | 9,2 | **6,0** | 0 |
Час ходьбы: было ≈ 126 делений, стало ≈ 27 (≈ одна шкала голода с насыщением). `arks:draco`: стоя 1,6, ходьба 3,9, бег 66 (было 6,3 / 10,9 / 81) —
двойной расход расы остаётся (задумка расы, не трогали). Тестовый сервер — `Done`, без crash-report.
**Откат:** удалить папку `pack/config/legendarysurvivaloverhaul/` (LSO сгенерирует умолчания 0.05/0.1/0.1) или вернуть в файле эти три значения;
на уже запущенном сервере — поправить `config/legendarysurvivaloverhaul/legendarysurvivaloverhaul-common.toml` и перезапустить; поднять версию сборки.

## Логические дубли, пачка dedup-3: энергия (поток 66, 2026-10-26, сборка 2026.10.26-12, В69)
Решение владельца (В69): энергию не трогать, кроме групп с **явной разницей цена ↔ выработка** — там слабый предмет без крафта, JEI и лута.
Единая энергия в сборке и так одна — FE (`docs/dedup.md` «Энергия»). Цена — единицы базовых ресурсов по графу рецептов (`scripts/dedup-audit`).

| Убрано | Цена | Пропускная / выработка | Оставлено | Цена | Пропускная / выработка |
|---|---|---|---|---|---|
| Ad Astra стальной кабель `steel_cable` | 1,6 | 150 FE/т | Mekanism базовый универсальный кабель | 1,4 | 3 200 FE/т (8 000 J/т) |
| Ad Astra деш-кабель `desh_cable` | 1,9 (деш — с Луны) | 500 FE/т | Mekanism улучшенный универсальный кабель | 3,1 | 51 200 FE/т (128 000 J/т) |
| Ad Astra короб для кабеля `cable_duct` | 5,8 | — (оболочка кабеля Ad Astra) | Mekanism базовый универсальный кабель | 1,4 | — |
| Ad Astra угольный генератор `coal_generator` | 34 | 20 FE/т | Mekanism тепловой генератор (горит любое топливо, + лава рядом) | 18 | 80 FE/т (200 J/т) и выше с лавой |

**Не тронуто** (разницы нет или механика другая): солнечные панели (у Ad Astra выработка зависит от планеты), накопители Create Crafts & Additions
против энергокубов Mekanism, батареи Superb Warfare (предметы для техники), генераторы Superb Warfare, Creating Space, Mekanism (биогенератор,
газовый, большие More Machine), кабели и накопители AE2/Refined Storage (это сеть данных, а не энергия).

Уже проложенные кабели и стоящие генераторы Ad Astra продолжают работать и выпадают собой. Достижения Ad Astra `ad_astra` (корень ветки)
и `carbon_footprint` теперь засчитываются за тепловой генератор Mekanism (`scripts/dedup-audit/overrides.py`).
**Тест** `scripts/tests/dedupcheck.js`: `ok=27 fail=0` (вместе с dedup-1/2), `hazardgear`/`radsuit` — OK, `SERVER OK`, краш-отчётов нет.
**Откат:** удалить 4 строки «В69» из `global.mmDedup` и `pack/kubejs/data/ad_astra/advancements/{ad_astra,carbon_footprint}.json`, поднять версию,
`packwiz refresh`.

## Модель YSM «Vivi» — девушка-волчица (поток 69, 2026-10-26…31, сборка 2026.10.31-1)
Новая модель-папка `pack/config/yes_steve_model/custom/vivi/` (генератор `mods-src/ysm-vivi/build.py`, подробности и
превью — `docs/ysm-models.md`, раздел «Vivi»). Модель Priestess не менялась (общий с ней движок `Geo` и рендер только
импортируются). Меч — ножны до колен (В71 «б»); на ходьбе, беге, в приседе низ ножен отводится от ног и пол.
- **Проверка без игры** (`mods-src/ysm-vivi/vivicheck.py`): пальто, хвост и меч не проходят сквозь ноги и друг друга —
  0 точек почти во всех позах (ходьба и бег — 1 точка между ключевыми кадрами). Известное: ползком (`climb`/`climbing`)
  рукоять задевает запрокинутую голову (280/101 точка) и пальто (64/57). Ноги внутри корпуса — только из поз default
  (свинья 12, лодка 28, лестница 110); посадка, лодка и присед для Vivi поправлены (у default сидя было 1977, лодка 1440, присед 595).
- **Сервер (2026-10-26, вариант «а»):** `SERVER OK`, `/ysm export vivi` → `Saved`, `/ysm export priestess` → `Saved`; на первом
  запуске свежего сервера экспорт — `Failed to export model` (команды до первого тика, как у Priestess в R-011), с паузой 300 с — `Saved`.
  **Клиент (2026-10-26):** `CLIENT OK` (574 с), папка модели ставится, mm-perf показывает версию; клиент YSM в облаке не работает (К7) —
  в игре смотреть по чек-листу `docs/ysm-models.md` («Vivi: …»).
- **Сервер (2026-10-31, вариант «б», сборка 2026.10.31-1):** `SERVER OK` (Done 46 с), `/ysm export vivi` → `[YSM] Saved as 'export/vivi.ysm'` (105 КБ), crash-reports нет. Клиент не перезапускал (изменилась только папка модели).
- **Откат:** `git revert` PR #181 (папка модели, генератор, превью, docs).

## SCP: Ultimate и SCP: Foundation Requisites (поток 73, 2026-10-31, сборка 2026.10.31-4, В74 «а и б»; тесты — на 2026.10.31-3 до слияния с основной)
Исследование — `docs/scp.md` (поток 70). Оба мода — MCreator, side=both, зависимостей нет.
- **SCP: Ultimate 1.2.4** (onneim, All Rights Reserved, только CurseForge 1134764 без стороннего скачивания) — jar в `pack/mods/`.
  **SCP: Foundation Requisites 3.2** (Egorich) — Modrinth (`scp-foundation-requisites.pw.toml`).
- **Ломание блоков — как в оригинале** (В74): ничего не смягчали; своих конфигов и gamerule у модов нет, действует общий `mobGriefing`.
- **Не внутри городов Lost Cities.** `pack/defaultconfigs/lostcities-server.toml`: `avoidStructures` = 6 значений Lost Cities по умолчанию +
  `scp_ultimate:scp_site_1..3`, `facility_natural_1..3` и 5 наземных комнат Requisites (`hcz_armory`, `med_bay`, `scp_294_chamber`, `scp_330_chamber`,
  `storage_room`). По байткоду `StructureAvoidance.hasAvoidedStructure` Lost Cities смотрит **ссылки** структур (`ChunkAccess.getAllReferences`),
  т.е. город не строится ни в одном чанке, через который проходит постройка (комплекс ~110×115 — до 8×8 чанков), а не только в чанке старта.
  Подземные комнаты Requisites (Y −60…0) не добавлены — они ниже подвалов и метро, иначе в городах были бы лишние дыры. Действует только на **новый** мир.
- **Дубли** (`docs/dedup.md`, `global.mmDedup`): противогаз Ultimate → противогаз Spore (mm-compat 0.5.16 `ScpGasMaskMixin`: в процедурах
  `ScpGuardprocedure1`, `Playertickguard1`, `SCP008OnTickUpdate2` маска Spore на голове считается противогазом SCP — охрана и SCP-008; оверлей не трогаем);
  FN P90 и патроны 5.7×28 → TACZ (рецепт патронов убран; лут — `pack/kubejs/data/scp_ultimate/loot_tables/loot1.json` и `entities/scp_guard.json`
  без них, охрана теперь ничего не роняет). Requisites: 43 ствола и 18 видов патронов → TACZ (рецептов и лута у них нет — только скрыты из JEI и
  вкладки `scpfr:weapons_and_armor`). Не трогали: очки ночного видения, фонарик, шприцы, ключ-карты (у каждого мода свои считыватели), броня/инструменты
  телекилла и титана, электрошокер, Jailbird, Particle Disruptor, гранаты, броня MTF/ПХ/класса D/охраны/учёных (РП-форма — вопрос координатору).
  Противогаз SCP по-прежнему выдают интерфейсы самого мода (торговля учёных) — предмет рабочий, правка — только миксином, не стоит того.
  `dedupcheck.js`: **91/91 OK**.
- **Almost Unified / теги**: forge-тегов предметов у Ultimate нет, у Requisites только `forge:keycards` (свой); все теги `replace:false`; общих руд нет
  (телекилл, титан Requisites без `forge:ingots/*`) — объединять нечего, `hardrefs.py` не нужен (конфиг AU не менялся).
- **Биом Requisites.** Requisites встраивает свой биом `scpfr:blue_forest` в источник биомов Overworld (MCreator-инъекция параметров климата) — сервер
  с ним стартует нормально; это меняет генерацию только новых чанков.
- **Перевод**: `russian-moded/assets/scp_ultimate/lang/ru_ru.json` (2 196 ключей) и `assets/scpfr/lang/ru_ru.json` (3 863; устаревшие `tile.*` не нужны в 1.20) —
  переведено нами (поток 73), термины — по русской вики Фонда SCP; `lang_validate.py` 0 ошибок. Длинные описания в каталоге Ultimate разбиты автором
  на строки-кнопки GUI — стыки могут читаться неидеально.
- **Сервер** (2026-10-31): `SERVER OK` (Done 37–56 с), crash-reports с SCP нет. Безвредные ошибки самих модов в логе: ачивки
  `scpfr:i_am_the_most_powerful_here` (`scpfr:plasma`) и `scp_ultimate:scp_513ad` (`deleted_mod_element`) не грузятся.
- **Клиент** (2026-10-31): `CLIENT OK` (512 с до меню, раньше ≈570 с — разброс машины), ошибок `scp_ultimate`/`scpfr` в логе нет, mm-perf — версия 2026.10.31-3;
  на экране только известное предупреждение YSM о виртуальной машине. В игре глазами не смотрели — чек-лист ниже, в итоге координатору.
- **Нагрузка** (`scripts/tests/scpload.js`, новый мир): все 6 построек Ultimate найдены в 900–2000 блоках от (0,0) (`facility_natural_1` −880,240 …
  `scp_site_3` 624,576). Покой — **6,4 мс/тик**; 6 построек одновременно загружены (9×9 чанков каждая, сущности тикают) — **43–44 мс** (p95 62),
  453 SCP-сущности (≈75 на постройку): больше всего `chara` (180, служебные «сиденья» стульев), крысы 71, SCP-019-2 32, SCP-772 27, класс D 23, охрана 20.
  Итого ≈ **+6 мс на каждую загруженную постройку**; у одной-двух баз рядом с игроками — приемлемо. Если будет мешать — spark и, при необходимости,
  троттлинг процедур `chara`/крыс в mm-compat (как Arknights).
- **Находка не по SCP**: при первом замере поиск структур с радиусом 60 ячеек сетки подгрузил дальние чанки, и Torches Become Sunlight упал
  (`MegaStructureTask.placeBlockInLevelChunk` → воронка обновляет соседа в незагруженном чанке → `Chunk not there when requested`, мегаструктура
  `sankta_holy_city`). Может повториться у игроков на краю загрузки — отдельная задача (сообщено координатору).
- **Откат**: `git revert` PR (jar, `.pw.toml`, строки `dedup_list.js`, `kubejs/data/scp_ultimate`, `avoidStructures`, переводы, mm-compat 0.5.16).

## Индекс packwiz: потеря `preserve = true` (поток 77, 2026-10-31)
- Симптом: после автообновления Millida `voicechat-server.properties` получил порт сборки 24454 вместо порта хостинга 13021 — в индексе
  у файла пропал `preserve = true` (был с #172, исчез к a3f48df). Заодно `refresh` на Linux добавлял `mods/mm-autoupdate-*.jar` вопреки `.packwizignore`.
- Проверка на Linux (packwiz из `go install`): штатный `packwiz refresh` флаг **сохраняет** — и при неизменном файле, и при смене хэша файла. Значит,
  флаг терялся не самим refresh, а при пересборке индекса «с нуля»/разрешении конфликта слияния индекса не в пользу ветки с флагом. Точную команду восстановить не удалось.
- Защита: `scripts/check-pack-index.py` (падает, если у файлов из `REQUIRED_PRESERVE` нет `preserve = true` или в индексе есть записи по шаблонам
  `.packwizignore`; зовут `export-pack.sh` и `test-server.sh`) и обёртка `scripts/refresh.sh` (refresh + возврат флагов + вычистка игнорируемых записей).
  Новый файл «обязательно preserve» — дописать в `REQUIRED_PRESERVE`. После слияния веток с правкой `pack/index.toml` — прогнать `check-pack-index.py`.

## Vampirism (поток 75, 2026-10-31, сборка 2026.10.31-7, В78 «а по возможности»)
Поставлен **Vampirism 1.20.1-1.10.17** (both, Modrinth; TeamLapen-lib внутри jar) целиком, с настройками по умолчанию. Оборотни, Vampirism Integrations
и аддон Iron's — не ставились (условие В78). Оценка до установки — `docs/vampirism.md`, итог — там же «Итог установки».
- **Lost Cities:** все 9 построек (`vampirism:crypt`, `vampire_hut`, `vampire_altar`, `mother`, `hunter_camp`, `hunter_outpost_{plains,desert,badlands,vampire_forest}`)
  дописаны в общий `avoidStructures` (`pack/defaultconfigs/lostcities-server.toml`, тот же массив, что у SCP — поток 73). Проверено: список целиком попал в
  `world/serverconfig/lostcities-server.toml` нового мира; все 9 построек находятся в мире (`scripts/tests/vampcheck.js`, ближайшие: лагерь охотников 160,−144;
  алтарь 144,−496; аванпост на равнине −688,112; хижина −704,672; склеп −800,1856; логово Матери −2736,−5040).
- **Origins / Arknights Races:** фейковый игрок с расой `arks:sarkaz_vampire` (слой `origins:origin`) + вампир Vampirism 5-го уровня — 400 тиков днём под открытым
  небом, исключений нет; здоровье 16 → 24 (атрибуты расы и вампира складываются), еда 10 (урезание еды расы), кровь 20. Урон от солнца у фейкового игрока не
  сработал (`isGettingSundamage=false`) — **проверить в игре** (у настоящего игрока счётчик солнца считается при тике с клиентом).
- **Логический дубль по смыслу:** в Arknights Races уже есть подраса «Саркас-вампир» (`arks:sarkaz_vampire`: вампиризм при ударе, урезанная еда). Предметов-дублей нет,
  механики разные (сила Origins против фракции Vampirism) — не тронуто, сообщено координатору.
- **Миксины:** `Method overwrite conflict for getHiddenEffect in vampirism.mixins.json:MixinMobEffectInstance, previously written by apoli StatusEffectInstanceMixin` —
  Vampirism пропускает свою перезапись (её заняла Apoli). Не краш; возможно, у вампира при наложении двух одинаковых эффектов (ночное зрение) скрытый эффект ведёт себя как в Apoli.
- **LSO:** вампир Vampirism ест кровь, вода/температура LSO остаются — два счётчика (ожидаемо по оценке; LSO ослаблен В72). Двойного урона в тесте нет (тест без жажды) — смотреть в игре.
- **Serene Seasons Plus / Weather2:** Vampirism проверяет день и видимость неба, не сезон; в модовых измерениях (Ad Astra, Northstar и др.) урона солнца нет
  (`sundamageUnknownDimension = false` по умолчанию).
- **Iron's / Wizardry:** общих хуков нет (оценка §2), аддон крови-маны не ставили.
- **Almost Unified:** у Vampirism из общих тегов только `forge:crops/garlic`; других модов с чесноком в сборке нет, правок объединения не нужно (`hardrefs.py` не требовался).
- **Дубли (`docs/dedup.md`):** предметов-дублей нет.
- **Перевод:** `ru_ru` в jar есть, не хватало 45 строк (умения, броня вампира, торговля жителей, сообщения сервера) — `pack/resourcepacks-src/russian-moded/assets/vampirism/lang/ru_ru.json`.
  13 строк книги-справочника (`vampirismguide`) не переводились — книга требует Guide-API, его в сборке нет.

**Нагрузка** (стенд как в `docs/performance.md`: `perfload.js`, Xmx 6G, 4 ядра, свежий мир сид 12345; без Vampirism — сборка 2026.10.31-3, с ним — она же + Vampirism; по одному прогону):
| Фаза | без | с Vampirism | Δ |
|---|---|---|---|
| Покой без игроков, MSPT ср / p95 | 3,9 / 7,1 | 5,3 / 12,8 | +1,4 мс |
| 3 игрока, покой: ср / p95 | 89,5 / 146 | 89,6 / 185 | 0 % |
| Полёт 3×10 бл/с (генерация): ср / p95 | 89,1 / 154 | 108,4 / 213 | **+22 %** |
| Покой после полёта: ср / p95 | 125,9 / 203 | 141,8 / 240 | **+13 %** |
| `save-all flush` | 47,3 с | 39,8 с | — |
| Сущностей (3 игрока / после полёта) | 1018 / 1010 | 1007 / 945 | общий счёт мобов не вырос |

Шум стенда ±10 %, поэтому +13–22 % — «заметно хуже» по ориентиру В78. Цифры и вариант «б» (заражение только по желанию, вампиры только в Вампирском лесу,
без захватов деревень) отправлены координатору; **владелец (В80): «а» — оставить целиком.** Сервер: `SERVER OK`, краш-отчётов нет (оба прогона и короткий запуск `vampcheck.js`).
**Клиент** (`scripts/test-client.sh`, сборка 2026.10.31-6 — до слияния #195, моды те же): `CLIENT OK` (594 с до меню, холодный старт под llvmpipe), ошибок Vampirism в логе нет.
**Как переключить на «б» (если будет тормозить):** одним PR, без удаления мобов, поднять версию сборки.
1. `pack/defaultconfigs/vampirism-server.toml` (Forge копирует в `world/serverconfig/` только нового мира; на работающем сервере — править
   `world/serverconfig/vampirism-server.toml` и перезапустить): `disableMobBiteInfection = true`, `disableFangInfection = true`, `playersCanTurnPlayers = false`
   (взять целиком сгенерированный модом файл и поменять значения — ключи лежат в своих секциях, частичный файл Forge «исправит» умолчаниями). В `vampirism-balance.toml` того же каталога — `randomRaidChance = 0.0`.
2. `pack/config/vampirism-common.toml`: `villageTotemFactionChance = 0.0` (новые деревни нейтральные, захват не начинается сам).
3. Вампиры только в Вампирском лесу — два тега с заменой: `pack/kubejs/data/vampirism/tags/worldgen/biome/has_spawn/vampire.json` и
   `…/has_spawn/advanced_vampire.json` с содержимым `{"replace": true, "values": ["vampirism:vampire_forest"]}` (по умолчанию — `#minecraft:is_overworld`). Спавн уже существующих биомов меняется сразу после перезапуска.
Постройки и Вампирский лес остаются; выигрыш ожидается в покое с игроками, на генерации — почти нет (её цену дают постройки и лес).
**Откат:** удалить `pack/mods/vampirism.pw.toml`, `pack/resourcepacks-src/russian-moded/assets/vampirism/`, `vampirism:*` из `avoidStructures`, строку modlist;
пересобрать ru-lang, поднять версию. В существующем мире блоки и мобы Vampirism пропадут (Forge предупредит о недостающих записях реестра).
## Torches Become Sunlight: падение сервера «Chunk not there when requested» при постройке мегаструктуры — mm-compat 0.5.17 (поток 76, 2026-10-31, сборка 2026.10.31-8)
**Симптом** (нашёл поток 73 при нагрузочном тесте SCP): через несколько секунд после того, как рядом с мегаструктурой `sankta_holy_city`
(seed 12345 — ≈ −602, 3654) загрузилась часть чанков, сервер падает:
`IllegalStateException: Chunk not there when requested` ← `ServerChunkCache.getChunk` ← `Level.getBlockState` ← `HopperBlock.checkPoweredState` ← `HopperBlock.onPlace`
← `LevelChunk.setBlockState` ← `MegaStructureTask$ChunkPlacementWriter.placeBlockInLevelChunk` ← `MegaStructureManager.tickGenerationTasks`.
У игроков — то же на краю прогрузки (TBS строит мегаструктуру только в уже загруженных чанках, а соседний может быть ещё не FULL).

**Причина.** Обычные блоки TBS пишет прямо в секцию чанка, без `onPlace` (как генерация мира). Блоки с блок-сущностью (воронки, сундуки, …)
идут через `LevelChunk.setBlockState(pos, state, false)` — он зовёт `onPlace`, и `onPlace` воронки читает редстоун-сигнал соседей. Сосед за краем
чанка, чанк не загружен → `getBlockState` синхронно грузит его прямо из тика мегаструктуры → исключение. Флаг `isMoving` здесь не помогает
(воронка его не смотрит), флаги `2|16` у `LevelChunk.setBlockState` нет.

**Исправление (mm-compat, код TBS не тронут):**
- `TorchesChunkEdgePlaceMixin` — `@Redirect` вызова `LevelChunk.setBlockState` в `placeBlockInLevelChunk`: если в 2 блоках от позиции есть чанк,
  который ещё не FULL (`getChunkNow == null`, без загрузки), блок ставится с поднятым `level.captureBlockSnapshots` — Forge в этом режиме
  не зовёт `onPlace` (так он ставит блоки при снимках). Блок, его блок-сущность и NBT из шаблона ставятся как обычно — **ничего не теряется**,
  пропускается только реакция блока на соседей. Вдали от края (почти все блоки) — без изменений. Случайные снимки Forge, если `onRemove`
  старого блока успел позвать `setBlock`, убираются.
- `TorchesPostProcessEdgeMixin` — та же ловушка в пост-обработке TBS (`MegaStructureManager.runPostProcessRepair`): после постановки блока
  она зовёт `level.blockUpdated` (`updateNeighborsAt` без проверки загрузки) и `level.updateNeighbourForOutputSignal` (Forge читает блок через два
  от позиции без проверки), а потом сама обходит 6 соседей с проверкой `isLoaded`. У края незагруженного чанка (те же 2 блока) первые два вызова
  пропускаются (`@Redirect`), обход соседей с проверкой у TBS остаётся — соседи в загруженных чанках обновляются как раньше (`blockUpdated`
  их и так дублирует), в незагруженных — нет, как у обычной генерации на границе с ещё не созданным чанком.
- Почему не «откладывать блоки до загрузки соседа»: TBS держит задачу, пока все её блоки не поставлены, а соседний чанк за краем
  мегаструктуры без игрока может не загрузиться никогда — задача не закончилась бы. Тикеты TBS не трогаем (решение В67).
- В логе (раз в 500 случаев): `[mm_compat] Torches Become Sunlight: блок мегаструктуры у незагруженного соседнего чанка поставлен без onPlace … всего N`
  и `… пост-обработка у незагруженного соседнего чанка без updateNeighborsAt … всего N`.

**Проверка** (seed 12345, `scripts/tests/tbsedge.js`: в конфиге TBS на тест оставлена только `sankta_holy_city` — иначе TBS строит естественные
мегаструктуры по одной, ближайшая к (0, 0) первой, и sankta оказывается третьей, через час+; во время постройки скрипт волнами грузит чанки
±26 вокруг центра до `STRUCTURE_STARTS`, как поиск структур с большим радиусом у потока 73):
- **До фикса** (mm-compat 0.5.16) падение **не воспроизвелось** за 3 прогона (scpload.js с радиусом 60; ручная задача + forceload — заблокирована
  естественными; sankta + tbsedge.js): мегаструктура ставилась на 100 %. Падение плавающее: синхронная догрузка соседа обычно успевает, а
  исключение бывает, когда чанк в этот момент выгружается или застрял на промежуточном статусе (у потока 73 — после поиска с радиусом 60 ячеек
  в мире, где TBS уже строил sankta).
- **С фиксом** (тот же сценарий): за постройку **≈2000 блоков с блок-сущностью** стояли у не-FULL соседнего чанка — без фикса каждый такой `onPlace`
  синхронно грузил чанк из тика мегаструктуры (это и есть место падения, плюс фриз), пост-обработка у края без `updateNeighborsAt` — ≈95 тыс. блоков
  (финальный прогон на сборке 2026.10.31-8; постройка ≈45 мин без игроков: placement ≈10 мин, finalize ≈35 мин).
  `placement=100.0%`, `finalize` до конца, `Natural mega-structure plan: 1/1 completed`, `No active mega-structure generation or save tasks`;
  «Chunk not there» в логе нет, crash-reports нет, `SERVER OK`. Число поставленных блоков (`placed=`) от прогона к прогону и без фикса гуляет
  (6,16–6,23 млн, в финальном 6,18 млн — считаются только изменённые блоки, зависит от рельефа под шаблоном), блоки не теряются: фикс не меняет, какие блоки и
  куда ставятся, только пропускает реакцию на соседей.
- **Находка по пути (не связана с TBS):** один старт сервера упал на загрузке модов — Aether `AetherPlacementModifiers.register` в `commonSetup`
  пишет в ванильный реестр без `enqueueWork`, `ConcurrentModificationException` в `MappedRegistry` (гонка с другим модом, параллельная инициализация).
  Повторный запуск — нормально. Исправлено в mm-compat 0.5.18 — раздел «Aether: гонка в commonSetup» ниже.
- **Откат:** убрать `TorchesChunkEdgePlaceMixin` и `TorchesPostProcessEdgeMixin` из `mm_compat.mixins.json` (или `git revert` PR), пересобрать mm-compat.
- Авторство: Torches Become Sunlight — FreeFish и др., здесь только перехват вызовов; код мода не изменён.

## Aether: гонка в `commonSetup` — «Mod loading error» при старте, mm-compat 0.5.18 (поток 76, 2026-10-31, сборка 2026.10.31-10)
**Симптом** (плавающий: 1 из 8 стартов сервера у потока 76): сервер не стартует, `Mod loading error has occurred`, `-- MOD aether --`,
`ExceptionInInitializerError` ← `AetherPlacementModifiers.<clinit>` ← `Registry.register` ← `MappedRegistry` → `ConcurrentModificationException`
в `HashMap.computeIfAbsent`.
**Причина.** The Aether 1.20.1-1.5.2 в `Aether.commonSetup` (параллельная фаза загрузки модов, несколько потоков) вызывает
`Reflection.initialize(...)` для `SunAltarWhitelist`, `AetherPlacementModifiers` (статическая запись в ванильный реестр типов модификаторов
размещения), `AetherRecipeBookTypes`, `AetherBlockPathTypes`, `AetherMobCategory` (расширение enum). Ванильные реестры и enum не потокобезопасны:
если в ту же миллисекунду другой мод пишет туда же — исключение.
**Исправление.** `AetherSetupRaceMixin` (`@Redirect` всех 5 вызовов `Reflection.initialize` в `commonSetup`): инициализация переносится в
`event.enqueueWork` — на главный поток после параллельной фазы, порядок тот же. Если что-то из Aether обратится к классу раньше, JVM
инициализирует его сама (как и было).
**Проверка:** `test-server.sh` — `SERVER OK`, миксин применился без ошибок, модификаторы `aether:*` зарегистрированы (worldgen Aether загрузился
без ошибок про неизвестный тип). Гонку прогоном не доказать (плавающая) — проверено, что вызовы больше не в параллельной фазе.
**Откат:** убрать `AetherSetupRaceMixin` из `mm_compat.mixins.json`. Авторство: The Aether — The Aether Team; здесь только перенос вызовов.

## Печать Возвышения: дорогой крафт, ритуал Occultism и усиленный босс (поток 80, 2026-10-31, сборка 2026.10.31-11)
Пилот «дорогих крафтов» (В75 «а»), спецификация — `docs/expensive-crafts.md`, раздел 3, «Пример 2»; для игроков — `docs/encyclopedia/own/ascension-sigil.md`.
Файлы: `pack/kubejs/startup_scripts/mm_items.js` (первые свои предметы KubeJS: `mm:ascension_sigil_blank`, `mm:ascension_sigil`, `mm:ascended_heart`),
`pack/kubejs/server_scripts/mm_ascension.js` (рецепты, ритуал, выпадение), `pack/kubejs/assets/mm/` (текстуры из ассетов Cataclysm, ru_ru/en_us). Новых модов нет.
- **Цепочка:** Cataclysm `weapon_fusion` (Глаз чудовища + Ядро пустоты) → Ars Nouveau `enchanting_apparatus` (+8 трофеев, 10 000 источника) →
  Occultism `occultism:ritual` / `occultism:summon`, пентаграмма `occultism:summon_marid`, печать — `activation_item` (расходуется).
- **`entity_nbt` в Occultism 1.20.1 (1.158.0) есть** — запасной вариант (правый клик печатью в KubeJS) не понадобился. Порядок в `SummonRitual.finish`:
  `createSummonedEntity` → `prepareLivingEntityForSpawn` (там `finalizeSpawn`) → `applyEntityNbt` (`saveWithoutId` → `merge` → `load`) → `spawnEntity`.
  NBT ложится **после** спавна, поэтому `Attributes[].Base` перекрывают значения Cataclysm (`setConfigattribute` в конструкторе, множители конфига —
  по умолчанию 1). Список `Attributes` при merge заменяется целиком, остальные атрибуты сущности при `load` не трогаются.
- **AttributeFix:** `config/attributefix.json` (создаётся при первом запуске) — `minecraft:generic.max_health` max = 1 000 000, `attack_damage` — 1 000 000.
- **Тест** `scripts/tests/ascension.js` (повторяет шаги ритуала: create → finalizeSpawn → merge NBT **из загруженного рецепта** → addFreshEntity; рядом контрольное
  обычное чудовище): `max_health=6000 base=6000 hp=6000`, `attack_damage base=50 value=50` (×2 от 25), `tags=[mm_ascended]`, имя, `persistent=true`;
  контроль — 600 / 25, без тега. Финальный прогон — на чистом мире, все строки `ASCENSION … → OK`, `SERVER OK`. Через 5 с ни Chaos Persists, ни другие моды атрибуты не переписали. После `kill()` сердце выпадает у вызванного
  босса (1 шт.) и не выпадает у обычного; обычный лут Cataclysm (Infernal Forge, рог, Lava Power Cell, мясо Lender's Delight) выпадает у обоих.
- **Грабли Rhino (KubeJS 6), найдены тестом:** `const` внутри `if` в обработчике тика → «redeclaration of var»; `Entity.moveTo(5 чисел)` и
  `spawnAtLocation(ItemStack[, float])` — неоднозначные перегрузки (ItemLike/ItemStack, int/float). Сердце создаётся через `new ItemEntity(level, x, y, z, stack)`.
  Тест в старом мире: сохранённые сердца прошлых прогонов снова «входят» в мир при загрузке чанков — считаются только появившиеся после убийства.
- **Не проверено:** сам ритуал на построенной пентаграмме (нужен игрок и мультиблок) — проверен тот же путь применения NBT; рецепты в JEI глазами
  (рецепты загружены на сервере; Cataclysm/Ars/Occultism показывают свои типы в JEI, см. `docs/jei.md`); баланс боя (damageCap/dpsCap Cataclysm
  ограничивают урон за удар — 6000 HP ≈ в 10 раз больше ударов); текстуры в игре.
- **Откат:** удалить `mm_items.js`, `mm_ascension.js`, `pack/kubejs/assets/mm/`. Предметы `mm:*`, лежащие в мирах, после отката станут пустыми (это предметы KubeJS).
- Авторство: босс и исходные текстуры — L_Ender's Cataclysm (L_Ender); ритуал — Occultism (klikli-dev); здесь только рецепты и NBT.

## Клиенты не запускались после обновления: CRLF-хэши индекса packwiz (поток автообновления, 2026-11-05, сборка 2026.11.05-1, PR #208)
После #206 у игроков packwiz-installer падал до загрузки игры: `Invalid mod file hash` × 453 (YSM-модели AL_/AK_ и все текстовые метаданные с изменившимися байтами), Prism обрывает старт. Причина: `packwiz refresh` в #206 выполнялся на Windows-клоне с `core.autocrlf=true` — индекс получил хэши CRLF-байтов, GitHub raw отдаёт LF. Серверные проверки мимо (`fetch-mods.py` не ходит через index), millida успел обновиться до поломки; сам набор модов запускается (клиент до меню, `Game took 187 s`, Windows-стенд с реальным GPU).
- **Фикс:** `core.autocrlf false` в клоне, worktree нормализован в LF, `refresh.sh` — индекс от LF-байтов; 17 блобов с CRLF (анимации priestess/vivi, kubejs-data json) переведены в LF; `.gitattributes` `* -text` — EOL-нормализация выключена навсегда.
- **Проверка:** симуляция «как у ребят» (packwiz-installer v0.5.14 + bootstrap v0.0.3, sha256 сверены; база 31-3 из git-архива, `-s client` на живую основную): до фикса 453 × Invalid hash, после — `Finished successfully!`, 754/754 файлов, 526 jar, модели на месте. Сверка index↔GitHub raw по 748 файлам — 0 несовпадений.
- **Правило:** `packwiz refresh`/`refresh.sh` — только в клоне с `core.autocrlf=false` и `.gitattributes * -text`; клиентский тест сборки (fetch-mods) не проверяет index-хэши — после refresh с новой машины сверять индекс с GitHub raw или гнать `packwiz-installer -s client` со старой базы.

## Chaos Persists: реже появляются богомол, пчела и банкир (поток автообновления, 2026-11-06, сборка 2026.11.06-1, отчёт R-014)
Игрок пожаловался на сложность: богомол и пчела почти ваншотят, «банкир» (criminal) крадёт выпавшие вещи. Решение владельца: силу мобов НЕ менять, сделать спавн реже. У мода нет конфига веса; оверворлдные спавны богомола/пчелы/банкира идут из код-модификатора `chaospersists:legacy_overworld_spawns` (веса в коде), банкир в деревнях — датапак `criminal_village.json` (вес 15).
- **Фикс (датапак KubeJS, без правки мода):** `pack/kubejs/data/mm/forge/biome_modifier/mm_rare_chaos_remove.json` — `forge:remove_spawns` (entity_types: mantis, bee, criminal) в `#minecraft:is_overworld`; три файла `mm_rare_*.json` — `forge:add_spawns` тех же мобов с весом 2 (соседи по модам: 4–15), группы 1. `pack/kubejs/data/chaospersists/forge/biome_modifier/criminal_village.json` — переопределение файла мода тем же путём: вес 15→4, группы 2→1. Фазы Forge применяются ADD→REMOVE, поэтому remove после код-добавлений срабатывает.
- **Ловушка:** поле называется `entity_types` (сверено с ForgeBiomeModifiers.java 1.20.x); с `entity` сервер отказывается стартовать (Registry loading errors) — громко, не тихо.
- **Проверка:** `test-server.sh` свежий стенд — `SERVER OK, Done 68.9 с`, `Registry loading errors` 0, crash нет; до фикса прогон с `entity` падал на старте.

## ModernFix 5.27.87 → 5.27.91: кандидат против «квадратов» FUR (поток автообновления, 2026-11-09, сборка 2026.11.09-1)
Жалобы на чёрно-розовые квадраты у грибов/предметов Fish's Undead Rising (R-015, владелец 07.11): аудит jar порта — все файлы целы, зависимости от света в коде нет; механизм — ModernFix `dynamic_resources` (выгрузка моделей; им же объяснялся фикс Mycosis 004d82b). Глобальное отключение замерено и отклонено: старт 84 → 184 с, ОЗУ 4.5 → 8.4 ГБ (A/B на Windows-клиенте). Точечных исключений у ModernFix 5.27.87 нет (blacklist только для JEI-плагинов). **Кандидат:** обновление ModernFix 5.27.87 → 5.27.91 (patch-цепочка за октябрь) — точечное, без изменения конфигов.
- **Проверка:** сервер — `SERVER OK, Done 172 с`, FATAL 0, crash 0; клиент — старт до меню 74 с (на 87 было 84 с), FATAL 0. Замеры на Windows-стендах; RAM-сравнение некорректно из-за моментов снятия (после GC) — влияние на ОЗУ оценивается как нейтральное (механизм тот же).
- **Смысл:** пусть игроки посмотрят на 5.27.91 — если квадраты сохранятся, следующий шаг по решению владельца (запрос лога у R-015 / возврат к вопросу отключения dynamic_resources с осознанной ценой).

## Polymorph 0.49.11: выбор крафта при конфликтах рецептов (поток автообновления, 2026-11-13, сборка 2026.11.13-2)
Жалоба владельца: «офисный потолок» (SCP: Foundation Requisites) и «обшивка» (Create) — один рецепт крафта на два блока, верстак крафтит только один. **Polymorph** (TheIllusiveC4, LGPL-3.0, 26 млн загрузок) добавляет кнопку в верстак/печку и список всех вариантов рецепта — выбор за игроком. Зависимостей нет, side=both (UI на клиенте, синхронизация рецептов на сервере).
- modlist.txt → pack/mods/polymorph.pw.toml (Modrinth tagwiZkJ, version 5lNATnbO, sha512 сверен). Сборка 2026.11.13-2.
- Проверка: сервер со сборкой 13-2 — Done, мод загружен (конфиг-ключи polymorph созданы), FATAL 0, crash 0, стабильная работа пост-Done. Выбор рецепта в UI — проверка владельцем в игре (кнопка polymorph слева от сетки верстака).
- Известная пара-конфликт для проверки глазами: «Офисный потолок» × «Обшивка» Create.

## Парниковые газы: Pollution of the Realms (AdPother 8.1.53 + ForgeEndertech 11.1.11, поток автообновления, 2026-11-13, сборка 2026.11.13-3)
По запросу владельца: мод «парниковые газы» — **Pollution of the Realms** (современное имя файлов — AdPother, EnderLabs, LGPL-3.0, Modrinth SN8xUUfR + библиотека ForgeEndertech EgS8gGp8). Видимые облака загрязнения (углерод/сера/пыль) поднимаются на высоту концентрации, дрейфуют по ветру; кислотные осадки; эффекты на сущности порогами 30→90 % (усталость → голод → слабость → отравление → иссушение); у углерода стимул травы BONEMEAL при низком уровне. Зависимость ForgeEndertech обязательная; Advanced Chimneys (фильтры/трубы) — НЕ ставлен, опция на будущее.
- **Баланс «мягкого старта»** (pack/config/adpother/Pollutants/{carbon,dust,sulfur}.cfg): `emissionRate=0.5` (накопление вдвое медленнее), `criticalAmount=768` (порог макс. эффектов на 50 % выше дефолта). **Решение владельца 13.11 (вторая итерация):** `dissipateExcessive=false` (избыток НЕ рассеивается — управление загрязнением осмысленное), `lowerExplosiveLimit` — дефолты мода возвращены (углерод 16, пыль 20, сера 8): скопления газа при источнике огня взрываются, у игрока есть фильтры (листва → чёрный краситель, filter materials) и респираторы. Полный каталог конфигов `pack/config/adpother/` (~1040 файлов: Emitters по каждому блоку сборки — точечный контроль выбросов владельцем; Sources: горение/лава/взрывы/еда; Fuels; Impacts).
- **Конфликт-проверка:** конфликт рецептов «офисный потолок (SCP) × обшивка (Create)» — решён отдельным модом Polymorph 0.49.11 (см. выше, 2026.11.13-2); PoTR с ним не пересекается. Serene Seasons (дожди/сезоны) — конфликтов в логах нет; кислотный дождь PoTR идёт своей системой осадков. Create-машины: PoTR генерирует Emitters-конфиги по каждому блоку — значения дефолтные, владелец может править выборочно.
- **Проверка:** первый прогон (генерация конфигов) — SERVER OK Done 529.9 с; прогон с тюнингом — SERVER OK Done 389.9 с, FATAL 0, crash 0, `emissionRate=0.5` на стенде. Облака/кислотный дождь/эффекты в мире — проверка владельцем в игре (демо-сценарий: несколько печей с топками работают рядом в одной точке → облако поднимается к высоте концентрации).
- **Как править баланс:** `pack/config/adpother/Pollutants/*.cfg` — `emissionRate` (скорость накопления), `criticalAmount` (порог макс. эффектов), `lowerExplosiveLimit` (0 = без взрывов); `pack/config/adpother/Emitters/<мод>$<блок>.cfg` — точечные выбросы конкретных машин; `Impacts/livings.cfg` — пороги эффектов. Правится одним PR.

## Re:Avaritia 1.4.4 + MoreAvaritia 2.5 + Draconic Evolution (вариант C+B+, поток автообновления, 2026-11-14, сборка 2026.11.14-1)
Решение владельца (13.11, по видео «Самый ВЕЧНЫЙ мод» ИВанчелы — из его сборки GribSMP на 1.21.1 NeoForge, 14 модов): Re:Avaritia с баланс-скриптом (вариант B — убраны рецепты брони бесконечности и меча, `mm_reavaritia_balancer.js`) + MoreAvaritia 2.5 (аддон) + **Draconic Evolution 3.1.2.621** (вариант C, «контент, пробивающий Avaritia») + Brandon's Core + CodeChicken Lib. Сам Lost Infinity Stones (мод из видео) — только 1.16.5/1.21.1 NeoForge, на наш 1.20.1 Forge порта нет; вариант A (порт) — на будущее.
- Проверка: сервер — SERVER OK, Done 434.9 с, KubeJS-скрипты 0 errors, FATAL 0, crash 0. Draconic: энергосети/реактор — создаются игроками, TPS-мониторинг в игре (у DE крупные фермы энергии — следить).
- UI выбора конфликта рецептов — Polymorph (см. выше). Инфинити-броня/меч: крафт удалён, предметы недоступны в выживании; возврат — удалением `mm_reavaritia_balancer.js`.

## Canary × Celestia/CodeChickenLib: краш при старте — фикс отключением двух секций (поток автообновления, 2026-11-22, сборка 2026.11.22-1)
Сервер с Celestia + Re:Avaritia/MoreAvaritia + Draconic/BC/CCL падал при старте: FATAL `canary.mixins.json:ai.replace_streams.storage.PersistentEntitySectionManagerMixin` — «PRIVATE @Overwrite method m_157568_» (и ранее — alloc.deep_passengers/m_146920_). Причина: **CodeChicken Lib-трансформер меняет видимость приватных методов Entity, которые Canary перезаписывает** — обе секции Canary (alloc.deep_passengers, ai.replace_streams) крашат сервер. Фикс: `pack/config/canary.properties` — `mixin.alloc.deep_passengers=false` + `mixin.ai.replace_streams=false` (две мелкие оптимизации из ~40 — остальные Canary-оптимизации сохранены).
- Проверка: сервер с Celestia + Re:Avaritia + MoreAvaritia + DE/BC/CCL и обоими отключениями — Done 401 с, FATAL 0, crash 0.
- Примечание: более ранний фикс отключал только alloc.deep_passengers — недостаточно; надо ОБЕ секции.

## Unbound 0.15.4: космос с лором — 26 миров (поток автообновления, 2026-11-23, сборка 2026.11.23-1)
По запросу владельца: **Unbound** (Moltea, AGPL-3.0, Forge 1.20.1) — космическая rose-сюжетная экспансия: 26 измерений (планеты Солнечной системы и локации лора — от Меркурия до Плутона, «Interstellar», «Depths» и др.), планеты видны в реальном ночном небе, ракеты, исследования/прогрессия. GeckoLib 4.8.4 — совпадает с нашей. CF-only (forgecdn): jar 21 МБ committed в git напрямую (CurseForge file 9652402), sha512 сверён.
- **Пересечения:** с Ad Astra/Northstar — namespaces раздельные (`unbound:*` vs `ad_astra:*`/`northstar:*`), свои Луна/Марс/планеты не конфликтуют — на стенде сгенерировались 35 папок `world/dimensions/unbound/` рядом с `ad_astra/` и `northstar/`; правило Northstar Structures «кратерные сущности только на Луне» не задевает миры Unbound (их Луна — другой namespace). С Canary/CCL — конфликтов нет (фикс canary.properties от 22-1 уже в сборке), FATAL-миксинов нет.
- **Проверка:** сервер со сборкой 23-1 — Done, FATAL 0, crash 0, все измерения Unbound инициализированы (8.9 МБ данных мира), пост-Done работа стабильна («Can't keep up» единичные при генерации новых миров — норма для генерации).
- Полёт/ракеты/исследования в мирах Unbound — проверка владельцем в игре. Порталы/прогрессия Unbound × Create: Cross-mod взаимодействий в логах не замечено.

## Unbound: смерть при входе в звездолёт в выживании — граница мира общая для всех измерений, mm-compat 0.5.19 (поток автообновления, 2026-11-25, сборка 2026.11.25-1, R-020)
**Симптом.** В выживании игрок погибает сразу при входе в звездолёт («вошёл на корабль, что стоит на Земле, — мгновенно убивает»), после гибели в космосе «невозможно пользоваться ни новым, ни старым звездолётом». В логе сервера — три гибели одного игрока за вечер с текстом «left the confines of this world» (ванильный `death.attack.outsideBorder` — урон от границы мира; пустота — это «fell out of the world»), каждая в тот же такт, что и смена режима с творческого на выживание. В творческом режиме на борту всё работало.
**Причина.** В 1.20.1 граница мира одна на все измерения (своей у каждого она стала только в 1.21.9). Граница обычного мира 2000×2000 (R-013, решение владельца 06.11) действовала и в `unbound:*`: палубы кораблей лежат в измерении `unbound:aboard` с шагом 4096 блоков, космос (`unbound:solar_system`) — на огромных координатах. Урон границы растёт с расстоянием за ней — за тысячи блоков смерть мгновенная; в творческом режиме граница не бьёт. Скафандр ни при чём. Сам мод не виноват: границу мира он не трогает, палуба у него дышащая.
**Исправление.** `mods-src/mm-compat`, класс `UnboundBorder`: в измерениях `unbound:*` урон границы не наносится (`LivingAttackEvent`), а после старта сервера их граница возвращается к стандартной (центр 0; 0, полный размер) — у клиентов не рисуется стена. Обычный мир и остальные измерения не тронуты: их граница по-прежнему общая с обычным миром.
**Проверка.** **Проверка.** Полная сборка на стенде (`/d/mm-sky-test`): три запуска — `Done`, FATAL 0, крашей нет; `UnboundBorder` после старта перевёл 35 измерений `unbound:*` на стандартную границу; после Done основной поток отвечает (статус-пинг). Поведение — на минимальном сервере (Forge + Unbound + Ad Astra + mm-compat, 30 с до Done), командой `/damage <цель> 10 minecraft:outside_border`: в обычном мире урон наносится, в `unbound:aboard` и `unbound:solar_system` — «Target is invulnerable to the given damage type» (отменён), обычный урон там же проходит. Големов как зонд самой границы использовать нельзя: в принудительно загруженных чанках они не тикают и урона границы не получают даже в обычном мире. Команды через `TEST_COMMANDS` (stdin) на полном стенде в этот раз до сервера не дошли — причина не выяснена (не зависание: сервер на пинг отвечает); если повторится — включать на стенде RCON. Итог в игре (вход в звездолёт в выживании) — проверка игроком после сборки 2026.11.25-1.
**Откат:** `pack/mods/mm-compat-0.5.18.jar` вместо 0.5.19, `packwiz refresh`. Своё (MIT); Unbound — moltea.

## Атлас текстур переполнен: краш при запуске на слабых GPU — mm-compat 0.5.20 (поток автообновления, 2026-11-27, сборка 2026.11.27-1, R-021)
**Симптом.** В лаунчере главное меню — вместо букв квадратики; следующие запуски — вылет через 30 с — 5 мин. В логах три одинаковых краша: `StitcherException: Unable to fit: scpfr:block/atlas_woodcardboard_albedo - size: 2048x2048` (стичер текстур ModernFix `faster_texture_stitching` посчитал атлас больше максимума видеокарты). GPU игрока — GTX 750 Ti (2 ГБ видеопамяти).
**Причина.** Сборка кладёт в стартовый текстурный атлас 44 148 спрайтов суммарной площадью ~274 Мп — за предел атласа 16384² (268 Мп), который отдаёт видеокарта. Раньше запас был, с 2026.11.23 (Unbound, +5343 спрайта) контент превысил предел: у игроков с современными GPU динамические ресурсы ModernFix срезают большую часть контента, на слабых — атлас собирается целиком и крашит. Ложный след — мод SCP: Foundation Requisites: его 2048×2048 «альбедо»-текстуры лишь первые в списке не влезших (ещё spore — 59 Мп, superbwarfare, chaospersists, arknights, caerula_arbor и др.; всего 106 текстур >512 в 12 модах).
**Исправление.** mm-compat 0.5.20 (`TextureShrinkPack`): встроенный ресурс-пак «mm_texfix», включённый принудительно (`AddPackFindersEvent`, required), с уменьшенными до 512 копиями всех текстур сборки крупнее 1024 (12 файлов: chaospersists, scpfr, spore, superbwarfare; одна анимированная пропущена). Пак перекрывает оригиналы у всех клиентов; на средних/сильных GPU визуально неотличимо (блок 16px, в дальних видах — и подавно), память атласа падает вместе с площадью. Оригиналы не изменены.
**Проверка.** Сервер полный (`/d/mm-sky-test`, мир свежий): Done, FATAL 0, крашей нет; серверная ветка `TextureShrinkPack` отключена (Dist.CLIENT), сервер mini-стенда с 0.5.20 — Done. Клиентская часть: компиляция против Forge 1.20.1 (official mappings). Прогон клиентом — проверка владельцем/игроками (краш Никиты локально не воспроизвести: нужен GPU с малым лимитом атласа; математика packRects: 187 Мп < 268 Мп с запасом ~1.4×).
**Откат:** `pack/mods/mm-compat-0.5.19.jar` вместо 0.5.20, `packwiz refresh`. Своё (MIT); текстуры — производные копии для внутренней сборки (оригиналы в модах их авторов).

## The Shooting Star: серия «Stellar Remote» — орбитальные удары (поток автообновления, 2026-11-30, сборка 2026.11.30-2)
По просьбе игрока (видео-обзор SilentCraft «SHOOTING STAR Updated | All Addons Included»): серия модов rimuru_dev/фан-аддонов Adamko-10 — предмет **Stellar Remote** (звёздный пульт): наведение перекрестья + навык = космический удар с кинематикой (камера улетает в космос, удар из-за пределов Галактики). Базовый мод The Shooting Star [Demo] 1.6.1 (rimuru_dev, ARR — для приватной сборки ок) + библиотека rimulib 1.3.1 (тот же автор) + фан-аддоны: SA Series 1.9.1 (Adamko-10, 4 навыка: Halley/Luna/Proxima/Stellar Convergence), SS-21 Quasar 1.8.0, SX-01 Solar Flare 1.1.2 (обе — «Made with AI»-фан-аддоны). Все — Forge 1.20.1, jar от CurseForge committed в pack.
- **Нюанс загрузки:** аддон SS-21 Quasar при модлоадинге attach'ится к пульту раньше базового мода (jar-алфавит) и падает с IllegalStateException — на живом сервере ретраит и прицепляется («SS-21 Quasar joined the Stellar Remote as skill #14»); jar Quasar переименован `zz-ss21-quasar-1.8.0-forge.jar` для гарантии порядка. Библиотека rimulib на CDN CurseForge отдаёт 403 (файлы rimuru на его S3 с битой политикой) — jar 1.3.1 получен от автора напрямую (файл в pack, версии rimulib на CF не использовать).
- **Проверка:** мини-стенд Done/FATAL 0; полный сервер Done, FATAL 0, крашей нет; навыки: Solar Flare #7, SA-01/02/04/00 (SA Series), SS-21 Quasar #14 — все прицепились к Stellar Remote. Не пересекается с Unbound (разные механики). Удары — визуально разрушительные: вопрос баланса (урон по ландшафту) — на усмотрение игроков/владельца.
- **Настройка:** /celestia-аналогов нет; частота потока Celestia не трогалась. Команды оператора от rimuru: /celestia (slow speed, power) — опционально.

## Хоррор: The Void Edition — выбор владельца 01.12 (сборка 2026.12.01-4, mm-compat 0.5.21)
Из хоррор-сборки [The Void Edition](https://minecraft-inside.ru/modpacks/197403-the-void-edition.html) (FadeVIP, Forge 1.20.1) владелец выбрал набор (jar из архива сборки committed в pack): **The Knocker** 1.5.2 (сталкер, «знает, где ты живёшь», посещает спящего), **The Watching Shade** 1.4.1 (ночью/в пещерах ломает факелы, строит артефакты), **Who's There?: Ghost Players** 1.4.1 (призраки с никами, White Eyes; не атакуют), **Minesis** 2.0.2 (мимик: копирует скин/ник через Mojang API и голос через SVC, 1 на сервер, кулдаун 15–60 мин, ≥50 клипов), **Better Blood Overlay** 2.2.0, **Hardcore Revival** 20.1.19 (лежишь 2 мин, друг поднимает), **Let Your Friend Eating!** 1.1.3 + **Hold to Feed** 1.0.1, **Ping Wheel** 1.12.1, **wonderland.jar (The Wonderland)** 3.0.3 (ARG-хоррор: 25 уровней-измерений, 32 сущности утаскивают игрока; выход — белый Pillar), **Nostalgic Tweaks** 2.0.0-beta.922 (только стамина), **Enhanced Celestials 2** (Core 1.0.3.3 + Default Lunar Events 1.0.0.6 + Shaders 1.0.0.4, требует Corgilib 4.0.3.6 + Data Anchor 1.0.0.23; Shaders требует oculus/embeddium — наши версии совпадают с их сборкой), **Voice Chat Recording** 2.1 (запись голосового в WAV — питает мимика) и **Voice Physics** 2.12.3. Не взяты: Paranormal Activity (заброшен, бьёт сквозь стены — решение владельца передано мне), Corpse (дублирует GraveStone), From The Fog, fake_join_leave, клиентская «ностальгия» их сборки (FancyMenu и пр.).
- **Minesis и limanov7kiy** (решение владельца 01.12 — «игнорировал»): у мода нет опции игнора; mm-compat 0.5.21, `MinesisPlayerFilterMixin` (@Pseudo @Redirect на `PlayerList.m_11314_` в `ServerEvents.onServerTick` и `findDistantAppearanceSource`) — владелец не выбирается ни жертвой, ни донором внешности, и мимик ему «не отвечает» голосом; `MinesisGuard` (LivingChangeTargetEvent) — отмена смены цели на владельца при провокации. Если мода нет — миксин no-op (@Pseudo). Скины YSM мимик НЕ копирует (техограничение YSM: рендер подменяется только у реальных игроков) — копируется ванильный скин через Mojang API, что среди YSM-игроков само по себе подозрительно.
- **Wonderland и граница мира:** измерения `the_wonderland:*` (решение владельца 01.12 — «не ставь ограничения именно на эти измерения») добавлены в исключение `UnboundBorder` (mm-compat 0.5.21): урон границы в них отменён, граница переводится на стандартную при старте (лог: «в unbound:* и the_wonderland:* … N измерений»). Известные баги мода: кастомный туман ломается с оптимизаторами (у нас Embeddium/Oculus), фолл-дамаг при TPS-просадках — сообщать в Таблицу.
- **Стамина (Nostalgic Tweaks, решение владельца 01.12 — «главное, чтобы была стамина»):** включён только твик `staminaSprint` (бег 23 с, восстановление 12 с, NORMAL при движении, бесконечная в мирном) + HUD-полоса; вся остальная «ностальгия» мода (звуки, GUI, old-механики вроде `oldDamageValues`/`disableCooldown`/`oldNightmares`) выключена в `pack/config/nostalgic_tweaks/` (server + client, сгенерированы из дефолтных и вычищены); `serverSideOnly: true` — сервер форсит стамину всем.
- **Голос и записи:** Voice Chat Recording пишет голосовой чат в WAV на диск сервера/клиента — клипы накапливаются и используются мимиком (согласовано владельцем в составе «голосового стека»). Simple Radio у нас уже стоял (та же версия 4.5.7.9), Sound Physics Remastered тоже был — их jar из The Void Edition не копировались; voicechat у нас новее (2.6.24 против их 2.6.22).
- **Проверка:** полный сервер — Done, FATAL 0, крашей нет; в логе — «граница мира в unbound:* и the_wonderland:* не действует». Клавиши новых модов сбрасываются на «Не назначено» (mm-perf 0.3.5, ModKeys) — игроки назначают сами (whats-new W22/W23).


## Паучья волна: Nyf's Spiders + ConRad's Scary Spiders + ArPhEx (решение владельца 07.12, сборка 2026.12.02-1)
Хоррор-пауки по запросу владельца «реалистичные и жуткие»: Nyf's Spiders 3.0.2 (Modrinth, 8 млн загрузок, ноль зависимостей — ванильные пауки/пещерные лазают по стенам/потолкам, умный AI), ConRad's Scary Spiders (6 пауков-апекс + босс Mother + гнёзда-данжи с пленёнными жителями + Cobweb/Venom Gun; modId radioactive_spiders; GeckoLib), ArPhEx 6.0.4-beta (25 членистоногих + сталкер-боссы + паук-мотылёк dweller; deps ZoNiEx 1.2.1, The Obsessed 1.5.2g, awcapi 1.0.3, Mini-boss Boss Bars 1.0.181, GeckoLib). Спавны ArPhEx uncommon; паук-мотылёк dweller отключается в конфиге ArPhEx при жалобах. Стенд: Done 3663 с (старт с новым миром ~61 мин — размер мира вырос, это норма), FATAL 0, крашей 0.

## Мимик Minesis в YSM-модели игрока: форк YSM 3.0 + mm-compat 0.5.24 (решение владельца 08.12; включено в сборку 2026.12.09-3)
**Задача.** Мимик копирует только ванильный скин через Mojang API, среди игроков в YSM-моделях он сразу выделяется (см. «Хоррор: The Void Edition»): YSM 2.6.5 подменяет модель только у реальных игроков. Сделан форк снапшота YSM 3.0 — в нём неигровая сущность может «носить» текущую модель игрока.
**Форк.** [limanov7kiy/YesSteveModel](https://github.com/limanov7kiy/YesSteveModel), ветка `dev/1.20`, коммит `1de3ddf` (2026-12-07; снапшот 3.0, Apache-2.0); исходники правок опубликованы: ветка `fork/3.0-snap2-mm1`, коммит `cc24a19` (24 файла, +907/−21). Собран как `ysm-3.0-snap2-forge+mc1.20.1-mm1.jar` (53,9 МБ, sha256 `338da114…`, Temurin 17.0.7). 24 файла, +907/−21: на сервере `PlayerLikeModelService.setAppearance(сущность, uuid)` — сущность объявляется «представляющей» игрока, и по её тику перечитывается его выбор (модель, адрес в каталоге, текстура); на клиенте `PlayerLikeSubject` + `PlayerLikeAnimatableCapability` рисуют её теми же контроллерами и рендерером, что и игрока; в протоколе у назначения сущности появилось поле «рисовать как игрока» (`VehicleModelState`, поле 7) и текстура донора (поле 6). **Рендер настоящих игроков не менялся** — новая ветка включается только для сущности с таким назначением. Сборка воспроизводима: 4564 нетронутые записи jar (3830 класса) побайтно равны официальному снапшоту, изменены 16 классов, добавлены 7.
**Мост — mm-compat 0.5.23, `MinesisYsmBridge` (уже в HEAD).** Minesis не знает про YSM, форк — про Minesis, поэтому связка в нашем моде: по `EntityJoinLevelEvent` мимик берётся на учёт, каждые 10 тиков читается его образ (донор внешности, иначе цель) и отдаётся форку; в hostile-режиме связь снимается — мимик рисуется родным рендером. Оба мода необязательны: без Minesis или с YSM без этого API (2.6.5) мост бездействует. Обращение к обоим модам — через отражение, jar Minesis не менялся (ARR).
**Что ломалось при замене 2.6.5 → 3.0 и что исправлено (mm-compat 0.5.24):**
- **Каталог моделей.** 3.0 читает модели только из `<игра>/ysm/model` (и глобального `%LOCALAPPDATA%\ysm\model`), старый `config/yes_steve_model/custom` не сканирует и сам не переносит — сервер остался бы без 235 моделей сборки. `YsmLegacyModels`: на выделенном сервере зеркалит туда файлы сборки (236 файлов, 575 МБ) ещё при загрузке модов — первый скан YSM идёт уже в `FMLCommonSetupEvent`, поэтому на `ServerAboutToStartEvent` поздно (первая попытка: скан закончился 29 встроенными моделями до переноса). Список перенесённого — `config/mm_compat-ysm-model-mirror.txt`: изменившие размер файлы обновляются, пропавшие из сборки удаляются, положенные в `ysm/model` руками не трогаются. Импорт каталога на первом старте ≈5 мин (на стенде 02:20:11 → 02:25:31), на втором — 8 с (кэш `ysm/cache`, ≈330 МБ; старая папка остаётся — packwiz продолжает её раздавать).
- **Вспышка глаз Priestess в чат.** `/ysm molang execute` в 3.0 удалён намеренно: сервер больше не рассылает клиентам molang, до других игроков доходят только `v.roaming.*`, которые пишет сам клиент. `YsmChatGlow` (клиентская часть mm-compat): в `ClientChatEvent` ставит у своей модели `v.roaming.chat_glow = 1` тем же путём, что `/ysmclient molang execute`, и снимает через 2,5 с; модель читает обе переменные (`mods-src/ysm-priestess/build.py`, `GLOW`), серверный скрипт `ysm_chat_glow.js` остался для 2.6.5.
- **Генераторы моделей** (`ysm-priestess/build.py`; `ysm-vivi` пользуется его `ysm_default`) брали jar YSM по метафайлу сборки — после замены они искали бы скелет «default» в jar 3.0, где встроенные модели лежат иначе. Теперь jar 2.6.5 закреплён в скрипте, метафайл используется, только пока в сборке YSM 2.x.
- **Сторонние модели** 3.0 импортирует как legacy, не меняя файлы. `ysm model errors` — 2 ошибки «Duplicate model identity»: `azur_lane_ysmauthor/0005_Unknown_Rei-Ayanami.zip` (рядом принят одноимённый `.ysm`) и `0045_AL_Fusou_v2.5.2.ysm` (принята вторая версия того же архива, `…_1.ysm`) — в меню на две записи меньше. Ещё 95 сторонних моделей (и 13 встроенных в YSM) импортируются с предупреждением `MOLANG_SYNTAX_DEGRADED` (старый molang не компилируется статически) — возможны отличия в анимациях, смотреть в игре. Наши Priestess и Vivi импортируются без предупреждений.
- **Прочее, чинить нечего:** своего конфига YSM у сборки не было (только модели); выбор модели в 3.0 хранится локально у клиента, так что после перехода игрокам нужно выбрать модель заново; в одиночной игре и LAN моделей сборки не будет (перенос работает только на выделенном сервере, а клиенту 3.0 модели раздаёт сервер) — если одиночка кому-то нужна, модели кладутся в `ysm/model` клиента руками, решение за владельцем.
**Проверка (стенды без клиента; jar Minesis не менялся).**
- **A** — форк поверх сборки (mm-compat 0.5.23, модели заранее в `ysm/model`): Done 3309 с, FATAL 0, крашей 0, ERROR 332 — тот же набор, что у базы на 2.6.5; скан каталога `processed=244 accepted=235 errors=2 warnings=108`.
- **B** — сборка в виде внедрения (форк лежит в `pack/mods`, 2.6.5 убран, mm-compat 0.5.24, на сервере до этого не было ни YSM 3, ни `ysm/`): перенесены 236 файлов (сверены по sha256 — равны), скан 5 мин 20 с с тем же итогом; Done 2937 с, FATAL 0, крашей 0, ERROR 333 против 332 у базы — набор сообщений тот же (262 = 262), разница в одном повторе уже бывшего в базе `PoseStack` DISTXFORM; остановка штатная. Клиентский класс mm-compat на сервере не загружается (DISTXFORM по нашим классам — 0).
- **C** — второй старт того же сервера (форк + 0.5.24): переноса нет и список не тронут, скан каталога 8 с (03:25:42 → 03:25:50) с тем же итогом; Done 2941 с, FATAL 0, крашей 0, ERROR 333 — тот же набор сообщений (262 = 262), расходятся только числа повторов двух уже бывших в базе DISTXFORM-ошибок (`HumanoidModel` 14 против 11, `PoseStack` 26 против 28): это разброс порядка загрузки классов, а не следствие форка; остановка штатная.
- **Мимик.** Призыв через `/summon` с NBT, как его сохраняет Minesis. На стенде B призыв формально прошёл, мост увидел сущность и нашёл API обоих модов — строк «YSM player presentation API is unavailable» и «Minesis → YSM presentation failed» нет ни на одном стенде. На стенде C (чанк подгружен `forceload`) мимик прожил 17 с и тикал (`[mm_test] mimic-alive`, `TargetPlayerName` = `mm_test`), снят командой `kill`. Контроль: зомби, призванный там же без `forceload`, селектором не находился; после загрузки чанка нашёлся, а вместе с ним появился мимик стенда B — он всё это время лежал в незагруженном чанке и сохранился при остановке. Так что «исчезновение» на стенде B — не удаление и не ошибка форка. Модель без игрока-донора мимик не получает (выбор читается только с онлайн-игрока) — сам рендер проверяется только с клиентом.
- **D** — рабочее дерево ровно в том виде, в каком оно идёт на проверку: YSM 2.6.5 + mm-compat 0.5.24 + правка модели Priestess, через исправленный `test-server.sh` с `TEST_COMMANDS=scripts/tests/ysm_mimic_commands.txt`. Переноса моделей нет (список и `ysm/model` не тронуты); Done 2794 с, FATAL 0, крашей 0, ERROR 331 против 332 у базы — не стало ровно ошибки консоли, числа повторов двух прежних DISTXFORM-ошибок гуляют на ±2 от запуска к запуску. Мимик на 2.6.5 ведёт себя так же, как с форком: прожил 18 с, снят `kill`; `stop` дошёл, остановка штатная, `SERVER OK: Done (2793.626s)`.
- **Стенд на Windows не принимал команды — починено (`scripts/test-server.sh`).** `TEST_COMMANDS` и `stop` до сервера не доходили: поток консоли падает на первом же чтении (`Server console handler`: `IOException: Неверный дескриптор`, через две минуты после старта). Причина: скрипт подаёт серверу stdin из fifo напрямую (`cmd //c run.bat nogui < .stdin`), а `java.exe` на Windows дескриптор fifo не читает. То же было в базовом стенде потока автообновления (там «причина не выяснена») — иначе говоря, на этой машине сервер никогда не останавливался штатно, его убивал `timeout`. Теперь fifo держит `cat` и отдаёт строки обычным pipe (`cat .stdin | timeout …`). Проверено на минимальной модели с тем же способом чтения stdin и на стенде D: падения потока нет, команды дошли, остановка штатная. Путь в `TEST_COMMANDS` — только абсолютный (скрипт переходит в папку стенда). На стендах B и C команды подавались attach-агентом в наш тестовый JVM. Ещё одна ловушка стенда: в сборке включён `mixin.perf.remove_spawn_chunks` (ModernFix), без игроков чанк точки спавна не загружен — сущность, призванная с консоли по `~ ~ ~`, не тикает и не находится селектором; в `scripts/tests/ysm_mimic_commands.txt` чанк подгружается `forceload`.
**Не проверено (нужен клиент).** (1) Сам рендер мимика в модели донора: без игрока в образе модель не назначается — нужен игрок с выбранной моделью рядом с мимиком. (2) Вспышка глаз на Priestess в 3.0: пишет клиент того, кто говорит в чат; проверять вдвоём. (3) Сторонние модели после legacy-импорта (95 с деградацией molang). (4) Одиночная игра. Клиент и сервер должны быть одной сборки: с другой версией YSM клиент после входа показывает только встроенные модели (заметки к снапшоту). Снапшот авторы называют нестабильным — перед переходом нужна резервная копия мира, конфигов и моделей.
**Как внедрить** (чат поддержки): выложить jar форка (Release в репозитории форка) и сделать на него packwiz-метафайл вместо `pack/mods/yes-steve-model.pw.toml` (`side = "both"`, как у 2.6.5), mm-compat 0.5.24, `scripts/refresh.sh`, версия сборки в обоих местах, стенд, PR. На сервере первый старт дольше на импорт каталога и +0,9 ГБ на диске (зеркало 575 МБ и кэш 330 МБ).
**Откат:** вернуть метафайл 2.6.5 и убрать jar форка, `scripts/refresh.sh`. mm-compat 0.5.24 можно оставить (с 2.6.5 обе новые части не работают), папку `ysm/model` на сервере тоже — 2.6.5 её не читает.

## Обрезка шаблонов-фич на границе региона генерации: The Shade, ConRad's Scary Spiders — mm-compat 0.5.26 (30.12, сборка 2026.12.30-2)
**Задача.** После сброса мира 30.12 журнал прода заполнился `Detected setBlock in a far chunk … currently generating: the_shade:tunnel |
the_shade:wide_tunnel | radioactive_spiders:small_spider_layer_feature` — 1208 строк за 3,5 минуты (29.12 за один прогон — 6140).
Просьба владельца: «настроить, чтобы всё нормально генерировалось» (и воспользоваться Chunky — `docs/hosting.md`).
**Причина.** Оба мода сделаны в MCreator: фича `<мод>:structure_feature` ставит NBT-шаблон в случайную точку чанка со случайным
поворотом и отражением (`place` → `template.placeInWorld(level, origin, origin, settings, random, 2)`) без проверки границ.
На этапе фич писать можно только в свой чанк и 8 соседних (`ChunkStatusTasks.generateFeatures`: регион 3×3, `writeRadiusCutoff = 1`);
для остальных блоков `WorldGenRegion.ensureCanWrite` в Forge пишет ошибку и возвращает `false` — блок не ставится (ванилла там бросает
`IllegalStateException`; байткод сверен по `forge-1.20.1-47.4.26-server.jar`). Тоннель длиной 32 в зоне 48 блоков помещается целиком
лишь при 2 из 16 положениях на ось — обрезался почти всегда, а при повороте на 90°/180° коробка уходит в отрицательные координаты,
поэтому «дальний» чанк бывает и на 2–3 позади. Шаблоны обоих модов не длиннее 32 блоков (паучьи гнёзда 18–22) — в зону помещаются все.
Моды стоят с 01.12 и 07.12, ошибка не новая: проявляется на каждом новом чанке (`#is_overworld`, rarity 10), просто после сброса мира
всё вокруг генерируется заново.
**Исправление — mm-compat 0.5.26, `McreatorTemplateFitMixin` + `TemplateFit`.** `@Redirect` на вызов `placeInWorld` в `place` обоих классов
(`net.mcreator.theshade.world.features.StructureFeature`, `net.mcreator.radioactivespiders.world.features.StructureFeature`; `@Pseudo`,
`require = 1`, имена SRG: `place = m_142674_`, `placeInWorld = m_230328_`). Если уровень — `WorldGenRegion`, коробка шаблона
(`getBoundingBox(settings, pos)` — уже с поворотом и отражением) сдвигается так, чтобы целиком лечь в зону записи — центральный чанк
и по одному соседу в каждую сторону (`ChunkStatus.FEATURES` создаёт `WorldGenRegion(…, 1)`); если и так помещается, точка не меняется,
иначе новая точка равномерно выбирается среди допустимых (шаблон больше зоны центрировался бы). Вне генерации мира — без изменений.
Первое срабатывание для каждого мода пишет одну строку `[mm_compat] net.mcreator.theshade.world.features.StructureFeature: шаблон-фича
MCreator ставится целиком в зоне записи генерации, первый сдвиг …`. Сборка mm-compat — под JDK 17 (`JAVA_HOME=<JDK 17> ./gradlew build`;
в PATH Java 8), иначе `net.neoforged.moddev.legacyforge` не применяется.
**Первая версия не сработала — почему.** Границы зоны я взял через `WorldGenRegion.hasChunk`, а на этапе фич регион составляет **17×17**
чанков (соседи нужны фичам для чтения высот и биомов), и `hasChunk` отвечает «да» на все; писать же можно только в 3×3. Поэтому почти
каждый шаблон «и так помещался» (запуск 9 стенда: 86 ошибок, ни одного сдвига). Зона записи — ровно центр ± `writeRadiusCutoff` (= 1).
**Мини-сервер для отладки** (`D:/mm-scratch/mini-fit`: копия `D:/mm-r020-mini` — Forge 47.4.26, Ad Astra с зависимостями, GeckoLib, Unbound;
сверху mm-compat 0.5.26, `the_shade-1.4.1`, `scaryspider…`, `Chunky`; старт 33 с; RCON на порту 25599): воспроизвил то же (262 ошибки на
спавне, миксин в экспорте классов `-Dmixin.debug.export=true` применён верно), после исправления — свежий участок 257×257 и 513×513 — **0** ошибок;
для пауков тестовым датапаком в мире (`world/datapacks/nesttest`: те же placed-фичи без `rarity_filter`) гнёзда сделаны частыми — на равнине
десятки гнёзд 22×21 и 18×20, **0** ошибок, обе строки mm_compat на месте (гнездо высунулось на 2 блока за зону — сдвинуто).
**Проверка (стенд `D:/mm-scratch/test-fn`, выделенный сервер, без клиента; Chunky 1.3.146, свежие участки).**
- **До** (mm-compat 0.5.25, запуск 8): участок 257×257 (радиус 128, центр 20000 20000) — 289 чанков за 2,5 мин (2–3 чанка/с на
  перегруженной машине), **160** строк «far chunk».
- **После** (0.5.26 финальный, запуск 10: Done 2789 с, FATAL 0; mm-origins-custom 1.1.0 рядом, ошибок загрузки его сил нет): участок 257×257
  (радиус 128, центр 20768 20000) — 289 чанков за 2,5 мин, **0** строк «far chunk»; строка mm_compat на месте (`…первый сдвиг 20646 3 20010
  -> 20646 3 20015 (1x32)`). Тест снят: стенд остановлен штатно, RCON выключен.
- Ловушка стенда (та же, что в разделе про мимик): с `mixin.perf.remove_spawn_chunks` (ModernFix) без игроков точка спавна не тикает;
  тестовая чанка держится `forceload add 96 -32 111 -17` (аргументы — координаты блоков, не чанков: `forceload add 6 -2` даёт чанк [0, −1]),
  и существо надо ставить внутрь неё (`positioned 104 150 -24`): призванное по `~ ~ ~` с консоли оказывается на границе чанков, и эффекты
  с `HurtTime` стоят на месте. Для серий команд — `D:/mm-scratch/codec/rconseq.py` (одно подключение, команды через `;;`, `sleep N`):
  отдельный запуск Python на перегруженной машине идёт 5–10 с, а волк «Summon» живёт 30 с.
**Откат:** `pack/mods/mm-compat-0.5.25.jar` вместо 0.5.26, `scripts/refresh.sh` (с ним обрезка возвращается — прегенерацию после отката не делать).

## Epic Fight: исследование под 1.20.1 Forge (02.01, в сборку не добавлен)
Отдельный стенд `D:/mm-scratch/test-ef` (копия `test-fn`: `mods` — жёсткие ссылки на jar стенда + `epic-fight-20.15.5-mc1.20.1-forge.jar`,
RCON 25575 включён). Полная запись — `docs/STATE.md`, 02.01.
**Зависимости (по `mods.toml`):** только Forge ≥ 47.4 и Minecraft 1.20.x, сторона BOTH — обязателен и на сервере, и у каждого клиента;
ни одного обязательного мода. Встроенные связки: Better Third Person, KubeJS, Curios, Iris, Geckolib, AzureLib (версия 3 не поддержана:
«Azure Lib version 3 is not supported yet»), PlayerAnimator, Vampirism, Ice and Fire, 3D Skin Layers, First Person Model, Controlify.
**Смесь с нашими модами — статическая сверка миксинов** (`D:/mm-scratch/codec/mixin_audit.py`, отчёт `codec/ef/audit.out`): 49 классов-
миксинов, 46 целей; общие точки с 51 модом (130 пар «класс, метод»), у 8 — обе стороны меняют инструкции в одном методе. Единственная
рискованная точка — `MouseHandler.turnPlayer` (клиент): Epic Fight делает `@Redirect` вызова `LocalPlayer.turn(DD)V`, этот же вызов правят
Unbound 0.15.4 (`@ModifyArg`), TACZ 1.1.8 и наш порт Cataclysm Spellbooks 1.2.9 (`@WrapOperation`). MixinExtras сцепляет `Redirect`
и `WrapOperation`, поэтому краш не обязателен; проверяется только клиентом. Если клиент падает с «Critical injection failure» на
`MouseHandler` — в mm-compat заменить этот `Redirect` совместимым инжектором (обработчик Epic Fight: `if (!camera.turnCamera(x, y))
player.turn(x, y)`).
**Гонка при загрузке:** первый запуск стенда упал на CONSTRUCT с `ConcurrentModificationException` в `ForgeRegistrationService.register`
у Enhanced Celestials 2 (Core и Default Lunar Events регистрируют звуки параллельно). Это гонка внутри EC2 — при повторном запуске не
повторилась; на проде не встречалась. Если после добавления любого мода сервер падает так на старте — просто перезапустить.
**YSM:** Epic Fight анимирует стандартную модель игрока, YSM её подменяет — нужна связка EpicYSM (клиент; сделана под YSM 2.6.5,
с нашим форком 3.0-snap2 проверять на клиенте).
**Что проверять только на настоящем ПК:** поворот мыши/камера (Unbound, TACZ, Cataclysm Spellbooks), стрельба TACZ и каст Iron's Spells
в руках, корабли Valkyrien Skies и сиденья Create, боевые силы подклассов Arknights (удары, рипосты), FPS на слабых видеокартах.

## Дополнения к модам: Hex Casting, магия, TACZ, Create (сборки 2027.01.02-1 и -2, решение владельца 02.01)
**Решение владельца:** «ставь всё, где нету проблем и конфликтов, тестируй, проверь почему у Guns' Lights проблема, если возможно
исправить, то ставь с исправлением». Список и отбраковка — `docs/STATE.md` 02.01, `pack/modlist.txt` (раздел «Дополнения к модам»).
**Метод отбора (132 кандидата):** Modrinth API — последний релиз под Forge 1.20.1 и обязательные зависимости; затем
`D:/mm-scratch/codec/addon_audit.py` — по каждому jar: обязательные зависимости из `mods.toml` с диапазонами против версий сборки
и сверка миксинов с 196 модами сборки, у которых есть миксины (общие «класс-цель, метод»; рискованные пары, где обе стороны меняют
инструкции; совпадение самой инструкции). Ни у одного принятого кандидата нет совпадения инструкций с модами сборки.
**Гонка загрузки Hex Casting (HexThings, MieHex, MoreIotas).** Hex Casting 0.11.4 (Forge) создаёт свои реестры в конструкторе мода:
`ForgeHexInitializer.initRegistries` размораживает `BuiltInRegistries.REGISTRY`, регистрирует `hexcasting:iota_type` и другие, замораживает
снова. У трёх аддонов зависимость от hexcasting объявлена с `ordering = NONE`: при параллельной загрузке их конструктор может сработать
раньше конструктора Hex Casting, первый же доступ к `HexIotaTypes` пытается создать реестр при замороженном корне —
`Registry is already frozen (trying to add key ResourceKey[minecraft:root / hexcasting:iota_type])`, дальше `NoClassDefFoundError:
Could not initialize class HexIotaTypes`. На полном стенде это случилось с первого запуска; на мини-стенде (9–14 модов) не
воспроизводится — там порядок «везёт». Исправление — порты `pack/mods/*-mmport.jar`: в `META-INF/mods.toml` только
`ordering = "AFTER"` у зависимости hexcasting, остальное содержимое байт-в-байт (MIT); скрипт — `D:/mm-scratch/codec/jar_patch_ordering.py`.
Отсюда правило: **аддоны Hex Casting проверять только полным стендом.**
**Снят при выпуске:** HexTweaks 5.3.3 — «grand spells» (более мощные варианты обычных заклинаний) без выключателя в конфиге: баланс, решение владельца (в первом обзоре 02.01 описан неверно).
**Отбраковано:** Create: Design n' Decor 0.4.0b — собран под Create 0.5.1, на Create 6 падает на загрузке (`NoClassDefFoundError:
com/simibubi/create/content/kinetics/BlockStressDefaults`); Sophisticated Storage 1.5.35 — требует Sophisticated Core ≥ 1.5.54, в сборке
1.5.6 (обновлять ядро нужно вместе с Backpacks — отдельно); Create Railways Navigator 0.10.2-beta — бета и тянет Create: Dragons Plus.
**Guns' Lights под Starlight (mm-compat 0.5.27).** TaCZ x Guns Lights Addon 2.9.0 подсовывает свет пуль в ванильный
`BlockLightEngine.getEmission` (свой `LightEngineMixin`) и дёргает `LevelLightEngine.checkBlock`; Starlight заменяет блочный свет
своим движком — миксин мода попадает в неиспользуемый класс, свет не появляется, краша нет (на странице мода: «не работает со
Starlight»). Связка: `GunsLightsStarlightMixin` (клиент) — `@WrapOperation` на `BlockState.getLightEmission` в
`BlockStarLightEngine.checkBlock` и `calculateLightValue`, значения берёт из реестра мода (`LightPositionRegistry.getOrMinusOne`,
отражение — без мода связка молчит), только на потоке клиента. Имена: `getLightEmission` — метод Forge без SRG-имени, поэтому строка
инъекции не ремапится; записи в refmap у этого миксина нет — это нормально. MixinExtras в компиляцию добавлена явно
(`io.github.llamalad7:mixinextras-common:0.3.6`): в игре библиотеку приносят другие моды (jar-in-jar, в сборке до 0.5.5), наша банка её
не содержит. Сторона мода в packwiz поправлена вручную на `client` (Modrinth пишет `client_only_server_optional` — packwiz этого
не понимает и ставит `both`). **Сам свет проверяется только в игре (W49).**
**Мини-стенд `D:/mm-scratch/mini-hex`** (Hex Casting + paucal, inline, patchouli, caelus, architectury, cloth-config, kotlin; Done за 11 с;
прогон — `D:/mm-scratch/codec/mini-hex-run.sh <имя> <аддоны>`, останавливает сервер по Done, журналы в `results/`): 12 вариантов —
каждый аддон отдельно, оригиналы против портов, все вместе, связки с Iron's Spells и Ars Nouveau — все зелёные.
**Полный стенд `D:/mm-scratch/test-add`** (копия `test-fn` + 20 jar дополнений + mm-compat 0.5.27): запуск 1 — падение CONSTRUCT
(Design n' Decor, HexThings, MieHex — причины выше); запуск 2 — порты прошли CONSTRUCT, но сервер упал на «FAILED TO BIND TO PORT»:
я запустил его одновременно с мини-стендом на том же порту 25565 (ловушка: у всех стендов порт один; полный стенд теперь на 25566);
запуск 3 — **Done (3463 с)**, FATAL 0, ошибок применения миксинов нет, far-chunk 0. Две новые безобидные строки в журнале:
`EventSubclassTransformer: Could not find parent io/yukkuric/hexparse/…` (классы необязательной интеграции Hex-Ars Linker с HexParse —
его в сборке нет) и `Couldn't parse data file cataclysm_tools:ignitium_*` ×5 — пустые файлы рецептов в `deeper_and_darker_to_cataclysm`
(давно в сборке, на проде те же строки; рецепты Cataclysm Tools называются `*_recipe.json` и грузятся).
**Ещё одна ловушка — обратные кавычки в тексте внутри bash:** строка для `docs/STATE.md` с фрагментами в `…` внутри двойных кавычек
bash выполнил как подстановки команд и записал в файл с дырами (поймано перечитыванием). Тексты с `…` для файлов писать только
инструментом Edit/Write, не через `python -c "…"` в bash.
**Ловушка `scripts/add-mods.sh`:** скрипт пропускает только те моды, у которых уже есть `mods/<слуг>.pw.toml`; в modlist были четыре
строки со слугом, не совпадающим с именем файла в паке (`pollution-of-the-realms` → `adpother.pw.toml`, `wonderland-jar` →
`the_wonderland.pw.toml`, `more_avaritia` → `moreavaritia.pw.toml`, `celestia-sky` → `celestia.pw.toml`), и при первом же запуске скрипта
он добавил их вторично (дубликаты модов — на сервере и клиентах это краш) и заодно обновил ForgeEndertech через зависимость.
**Прод (2027.01.02-1):** сервер завис на остановке при самоперезапуске (JVM жив, игрокам «Server is still starting») — снят кнопкой
«Перезапустить сервер» на панели; обновление на старте прошло, но защита от дублей mm-autoupdate удалила на сервере
`Dimensions-of-Alex's-Caves-1.20.1-1.0.4.jar` (апостроф в имени установщик экранирует как `Alex\u0027s`, защита читает сырой текст).
Исправление — 2027.01.02-2: этот jar лежит в паке как raw-файл `mods/dimensions-of-alexs-caves-1.20.1-1.0.4.jar`; у клиентов старые pw.toml и
jar убирает сам установщик по манифесту. Подробности и что делать при зависании — `docs/hosting.md` («Если обновление оборвалось»).
Слуги в modlist выровнены по файлам в паке (теперь скрипт идемпотентен); после любого запуска скрипта сверять `git status pack/mods`
с ожидаемым списком. На базовом стенде `test-fn` лежит лишний `connectivity-1.20.1-7.7.jar` (в сборке его нет с 14.12) — на результат
не влияет, но список модов стенда и индекса расходится на один файл.
