# -*- coding: utf-8 -*-
"""Тестовая сборка jar: селектор игроков @a[ заменяется на существо-исполнителя (по умолчанию @e[type=minecraft:pig,).

Зачем: логику списка союзников (ally_*.mcfunction, ауры ally_action) нужно гонять на стенде без людей, а фейковые игроки Forge
селектором @a не выбираются (они не в списке игроков сервера; на полном стенде ещё и роняют сервер — Unbound шлёт пакеты всем
игрокам мира). В тестовой сборке роли игроков исполняют свиньи: тот же код, другие исполнители.
Заменяются только команды: *.mcfunction и JSON сил (data/<ns>/powers/**). Строки с tellraw не трогаются — он обращается только
к игрокам (иначе функция не загружается: «Only players may be affected by this command»); без игроков сообщения просто некому показать.
В сборку такой jar не кладётся — имя получает «-test».

Запуск:  python -I test_selectors.py <jar мода> [<существо: minecraft:pig>]   → рядом <имя>-test.jar
"""
import os
import re
import sys
import zipfile

POWERS_PREFIX = 'data/mmcustom/powers/'
COMMAND = re.compile(r'("command": ")((?:[^"\\]|\\.)*)(")')


def swap(text, old, new):
    return text.replace(old, new)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    src = os.path.abspath(sys.argv[1])
    entity = sys.argv[2] if len(sys.argv) > 2 else 'minecraft:pig'
    dst = src[:-4] + '-test.jar'
    old, new = b'@a[', ('@e[type=%s,' % entity).encode('ascii')
    # «ближайший игрок» в summon-функциях (@e[type=minecraft:player,…) — то же существо
    old2, new2 = '@e[type=minecraft:player,', '@e[type=%s,' % entity
    changed = total = 0
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.endswith('.mcfunction'):
                out = []
                for line in data.decode('utf-8').split('\n'):
                    if 'tellraw' not in line:
                        total += line.count('@a[')
                        line = swap(swap(line, '@a[', new.decode('ascii')), old2, new2)
                    out.append(line)
                data = '\n'.join(out).encode('utf-8')
                changed += 1
            elif info.filename.startswith(POWERS_PREFIX) and info.filename.endswith('.json'):
                text = data.decode('utf-8')

                def fix(m):
                    nonlocal total
                    if 'tellraw' in m.group(2):
                        return m.group(0)
                    total += m.group(2).count('@a[')
                    return m.group(1) + swap(swap(m.group(2), '@a[', new.decode('ascii')), old2, new2) + m.group(3)
                text = COMMAND.sub(fix, text)
                data = text.encode('utf-8')
                changed += 1
            zout.writestr(info, data)
    print('тестовая сборка: %s — файлов с командами %d, замен @a[ → %s: %d' % (os.path.basename(dst), changed, new.decode(), total))
    return 0


if __name__ == '__main__':
    sys.exit(main())
