#!/usr/bin/env python3
"""Скачивает jar-файлы модов из pack/mods/*.pw.toml в указанную папку.
Моды с [option] optional=true, default=false кладутся не в <папка>, а в <папка>/optional/ (Forge вложенные папки не читает):
включить = перенести jar на уровень выше, в mods/.
Свой мод с .pw.toml и url на raw GitHub (mm-autoupdate, side=server): если jar лежит в pack/mods/ и хэш совпал — берётся оттуда,
без сети (до слияния PR ссылка на ветку сборки ещё не работает).
Использование: fetch-mods.py <server|client> <папка>"""
import hashlib, http.client, os, pathlib, sys, time, tomllib, urllib.request, zipfile as _zipfile
side, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
pack = pathlib.Path(__file__).resolve().parent.parent / "pack" / "mods"
want = {"server": {"server", "both"}, "client": {"client", "both"}}[side]
keep = set()
metas = {f: tomllib.loads(f.read_text()) for f in sorted(pack.glob("*.pw.toml"))}
via_meta = {m["filename"] for m in metas.values()}   # jar, у которых сторона задана метафайлом
for f, m in metas.items():
    if m.get("side", "both") not in want:
        continue
    o = m.get("option", {})
    off = bool(o.get("optional")) and not o.get("default", True)
    d = m["download"]; dst = (out / "optional" if off else out) / m["filename"]; keep.add(dst)
    if off: dst.parent.mkdir(exist_ok=True)
    if dst.exists() and hashlib.new(d["hash-format"], dst.read_bytes()).hexdigest() == d["hash"]:
        continue
    local = pack / m["filename"]
    if local.is_file() and hashlib.new(d["hash-format"], local.read_bytes()).hexdigest() == d["hash"]:
        dst.write_bytes(local.read_bytes()); print("copied", dst.name); continue
    url = d.get("url")
    if not url:  # CurseForge: прямая ссылка по file-id
        fid = str(m["update"]["curseforge"]["file-id"])
        url = f"https://mediafilez.forgecdn.net/files/{fid[:4]}/{int(fid[4:])}/{m['filename']}"
    for attempt in range(4):  # большие файлы иногда обрываются — повторяем
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Minecraft_moded"})).read()
            break
        except (http.client.IncompleteRead, OSError) as e:
            print(f"retry {m['filename']}: {e}"); time.sleep(2 ** attempt)
    else:
        sys.exit(f"download failed: {m['filename']}")
    if hashlib.new(d["hash-format"], data).hexdigest() != d["hash"]:
        sys.exit(f"hash mismatch: {m['filename']}")
    dst.write_bytes(data); print("got", dst.name)
for j in pack.glob("*.jar"):  # собственные jar сборки (патчи, библиотеки-замены) — на обе стороны,
    if side == "server" and j.name.endswith("-client.jar"):  # кроме клиентских (*-client.jar)
        continue
    if j.name in via_meta:  # сторона задана в .pw.toml — обработан выше
        continue
    keep.add(out / j.name)
    if not (out / j.name).exists() or (out / j.name).read_bytes() != j.read_bytes():
        (out / j.name).write_bytes(j.read_bytes()); print("copied", j.name)
for j in [*out.glob("*.jar"), *(out / "optional").glob("*.jar")]:  # лишнее (и устаревшее в optional/) удаляем
    if j not in keep:
        j.unlink(); print("removed", j.name)

# Правило владельца 11.12: названия клавиш/настроек в меню «Управление» — английские (иначе поиск
# по английскому имени не работает: «Yes Steve Model» ищется как «Да стив модель»). Вычищаем key.*
# записи из ru_ru скачанных jar — сами описания/предметы остаются русскими (ru pack).
import hashlib as _h
stripped = 0
for jp in sorted(out.glob("*.jar")):
    try:
        zz = _zipfile.ZipFile(str(jp))
        changed = {}
        for x in zz.namelist():
            if x.endswith("ru_ru.json"):
                try:
                    dd = json.loads(zz.read(x).decode("utf-8", "surrogateescape"))
                except Exception:
                    continue
                kk = [k for k in dd if k.startswith("key.")]
                if kk:
                    for k in kk:
                        del dd[k]
                    changed[x] = json.dumps(dd, ensure_ascii=False).encode("utf-8", "surrogateescape")
        zz.close()
        if changed:
            tmp = str(jp) + ".tmp"
            zin = _zipfile.ZipFile(str(jp))
            with _zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as o:
                for it in zin.infolist():
                    o.writestr(it, changed.get(it.filename, zin.read(it.filename)))
            zin.close()
            os.replace(tmp, str(jp))
            stripped += sum(changed.values())
    except Exception:
        pass
if stripped:
    print(f"stripped key.* ru_ru: {stripped}")
