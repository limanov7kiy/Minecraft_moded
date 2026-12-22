#!/usr/bin/env python3
"""Решение владельца (11.12): названия клавиш и их категорий в «Управлении» остаются английскими — по английскому
имени клавиша ищется поиском («Yes Steve Model» иначе ищется как «Да стив модель»). Наш пак (ru-lang) стоит выше
родного ru модов, MPLOC/RTF+ и паков игрока, поэтому пишем в него английское значение (en_us из jar) для каждого
ключа-клавиши, у которого есть русский перевод: в самом моде, в одном из русских ресурсовпаков (--packs) или в нашем паке.
Сами jar и ресурспаки не правятся. Ваниль (minecraft) не трогаем: «Вперёд», «Атака» остаются русскими.
Ключ-клавиша: `key.*` (стандарт, включая `key.categories.*`), `<ns>.key.<имя>`, `<ns>.keybind(ing).*`. Ключ с окончанием
`.desc`/`.description`/`.tooltip`/`.context` — описание, а не название, если рядом есть такой же ключ без окончания
(`key.jei.quickMove.description` к клавише `key.jei.quickMove`); у Yes Steve Model окончание `.desc` входит в название самой клавиши.
Исключение: `jei.key.*` — подписи кнопок JEI, не клавиши (его клавиши — `key.jei.*`). По одному слову «key» в имени нельзя: так
захватываются тултипы («Press the %s key to open»), опции конфига TACZ (`config.tacz.client.key.*`), предмет «Железной ключ».
Русские сокращённые подписи из lang_shorten_keys.py этим заменяются — после них его не запускать.
Использование: lang_keep_en_keys.py <папка jar> [<папка jar> ...] [--packs a.zip ...] [--dry]
Первой указывать pack/mods (исходные jar сборки; при одинаковых именах берётся первый), затем папку с остальными jar.
Затем: lang_validate.py lang <пак> <папка jar с en_us>, scripts/build-ru-pack.sh. Повторять после обновления модов."""
import argparse, collections, json, pathlib, sys, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lang_audit import LANG_RE, load_json, load_lang  # noqa: E402

SUFFIX = (".desc", ".description", ".tooltip", ".context")
NOT_KEYBIND = ("jei.key.",)
VANILLA = "minecraft"


def is_key(ns, k, en):
    """Название клавиши или её категории — то, что показывается в «Управлении»; en — все ключи мода в en_us."""
    k, ns = k.lower(), ns.lower()
    if k.startswith(NOT_KEYBIND):
        return False
    for s in SUFFIX:
        if k.endswith(s) and k[:-len(s)] in en:
            return False
    if k.startswith("key."):
        return True
    if k.startswith(ns + ".key."):
        return ".category." in k or k.count(".") == ns.count(".") + 2
    return k.startswith((ns + ".keybind.", ns + ".keybinding.")) or k == ns + ".keybinds"


ap = argparse.ArgumentParser()
ap.add_argument("jars", nargs="+"); ap.add_argument("--packs", nargs="*", default=[]); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
pack = pathlib.Path(__file__).resolve().parent.parent / "pack/resourcepacks-src/russian-moded"


def langs(z, code):
    """ns → {ключ: значение} для одного кода языка во всех assets/<ns>/lang/ архива."""
    out = collections.defaultdict(dict)
    for n in z.namelist():
        m = LANG_RE.match(n)
        if m and m.group(2).lower() == code:
            raw = z.read(n)
            d = load_json(raw) if m.group(3).lower() == "json" else load_lang(raw)
            if d:
                out[m.group(1)].update(d)
    return out


def load(path):
    with zipfile.ZipFile(path) as z:
        return langs(z, "ru_ru")


ru_packs = collections.defaultdict(set)
for p in a.packs:
    for ns, d in load(p).items():
        ru_packs[ns] |= set(d)
ours = {f.parent.parent.name: set(json.loads(f.read_text("utf-8"))) for f in pack.glob("assets/*/lang/ru_ru.json")}

keys = collections.defaultdict(dict)   # ns → {ключ: английское значение}
seen = set()
for folder in (pathlib.Path(f) for f in a.jars):
    for j in sorted(folder.glob("*.jar")):
        if j.name in seen:
            continue
        seen.add(j.name)
        try:
            z = zipfile.ZipFile(j)
        except Exception:
            continue
        en, ru, n = langs(z, "en_us"), langs(z, "ru_ru"), 0
        for ns, d in en.items():
            if ns == VANILLA:
                continue
            en_keys = {x.lower() for x in d}
            for k, v in d.items():
                if isinstance(v, str) and v.strip() and is_key(ns, k, en_keys) and (k in ru.get(ns, {}) or k in ru_packs.get(ns, ()) or k in ours.get(ns, ())):
                    keys[ns][k] = v; n += 1
        if n:
            print(f"{j.name}: {n}")

total = replaced = added = 0
for ns, d in sorted(keys.items()):
    f = pack / "assets" / ns / "lang" / "ru_ru.json"
    text = f.read_text("utf-8") if f.exists() else ""
    cur = json.loads(text) if text else {}
    was_sorted = list(cur) == sorted(cur)     # порядок ключей и последний перевод строки — как в файле, чтобы не переписывать чужие строки
    for k, v in d.items():
        replaced += k in cur and cur[k] != v; added += k not in cur
        cur[k] = v
    total += len(d)
    if not a.dry:
        f.parent.mkdir(parents=True, exist_ok=True)
        items = dict(sorted(cur.items())) if was_sorted else cur
        with open(f, "w", encoding="utf-8", newline="\n") as fh:   # в паке LF независимо от ОС
            fh.write(json.dumps(items, ensure_ascii=False, indent=2) + ("\n" if not text or text.endswith("\n") else ""))
print(f"итого английских клавиш: {total} (заменено русских значений {replaced}, добавлено {added}) в {len(keys)} пространствах имён"
      + (" — dry" if a.dry else ""))
