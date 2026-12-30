# -*- coding: utf-8 -*-
"""Сборка класса-контейнера мода mm-origins-custom (mods-src/mmcustom): регистрация предметов-иконок веток.

Исходник — mods-src/mmcustom/src/mmcustom/MmCustomMod.java, результат — mods-src/mmcustom/resources/mmcustom/MmCustomMod.class
(Java 17, class 61; build.py кладёт его в jar как есть). Компиляция — javac из JDK 17 (~/.gradle/jdks/eclipse_adoptium-17-*),
classpath — все jar библиотек локального стенда (STAND/libraries: Forge, FML, eventbus, Minecraft SRG). Промежуточные файлы —
во временной папке scratch; других путей скрипт не касается.

Запуск:  python -I scripts/build-modclass.py
"""
import glob
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / 'mods-src' / 'mmcustom' / 'src' / 'mmcustom' / 'MmCustomMod.java'
CLS = REPO / 'mods-src' / 'mmcustom' / 'resources' / 'mmcustom' / 'MmCustomMod.class'
STAND = Path('D:/mm-scratch/test-fn')          # выделенный сервер с установленным Forge 1.20.1-47.4.26
WORK = Path('D:/mm-scratch/modclass')           # временная папка компиляции (вне репозитория)


def javac_jdk17():
    found = sorted(glob.glob(str(Path.home() / '.gradle' / 'jdks' / 'eclipse_adoptium-17*' / 'bin' / 'javac.exe')))
    if found:
        return found[0]
    if shutil.which('javac'):
        return shutil.which('javac')
    raise SystemExit('javac JDK 17 не найден (~/.gradle/jdks/eclipse_adoptium-17-*) или в PATH')


def main():
    modules = sorted(p for p in (STAND / 'libraries').rglob('*.jar'))
    if not modules:
        raise SystemExit('в %s/libraries нет jar — нужен установленный сервер стенда' % STAND)
    classpath = ';'.join(p.as_posix() for p in modules)
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    argfile = WORK / 'javac.txt'
    argfile.write_text('--release\n17\n-encoding\nUTF-8\n-cp\n"%s"\n-d\n"%s"\n"%s"\n'
                       % (classpath, WORK.as_posix(), SRC.as_posix()), encoding='utf-8')
    r = subprocess.run([javac_jdk17(), '@' + str(argfile)], capture_output=True, text=True, encoding='utf-8', errors='replace',
                       shell=False, check=False)
    if r.returncode != 0:
        raise SystemExit('javac: код %d\n%s%s' % (r.returncode, r.stdout[-2000:], r.stderr[-4000:]))
    built = WORK / 'mmcustom' / 'MmCustomMod.class'
    CLS.write_bytes(built.read_bytes())
    print('ok %s: %d байт (classpath: %d jar)' % (CLS, CLS.stat().st_size, len(modules)))


if __name__ == '__main__':
    main()
