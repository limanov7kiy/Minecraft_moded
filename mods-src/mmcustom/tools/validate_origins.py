# -*- coding: utf-8 -*-
"""Проверка JSON сил Origins/Apoli по индексу реальных кодеков (codec_index.json — его строит codec_index.py).

Зачем: DFU молча игнорирует незнакомые ключи записи, поэтому опечатка в имени поля (entity_action вместо
bientity_action) не даёт ошибки в журнале — сила просто не работает. Здесь такие вещи ловятся до запуска игры:
  ошибка    — неизвестный тип origins:/apoli:, тип не из того реестра, нет обязательного поля, неверный вид значения
              (не объект у поля-реестра, не список у списка, объект у скаляра), незнакомое поле (когда форма известна);
  предупреждение — тип другого мода вне индекса, форма не разобрана (проверка таких мест мягкая).
Общие поля любой силы (PowerData): type, name, description, hidden, condition, loading_priority (+ conditions);
у любого условия — inverted. Модификатор — объект {operation, value, …} без «type» (ConfiguredModifier).

Запуск:  python -I validate_origins.py [--index codec_index.json] [--quiet] <jar | папка data | файл.json>…
Выход: 0 — ошибок нет, 1 — есть ошибки. Из build.py вызывается validate_files()."""
import io
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INDEX = os.path.join(HERE, 'codec_index.json')
COMMON_POWER_KEYS = {'type', 'name', 'description', 'hidden', 'condition', 'loading_priority',
                     'conditions', 'fabric:load_conditions', 'forge:conditions'}
COMMON_CONDITION_KEYS = {'inverted'}
MODIFIER_KEYS = {  # ModifierData + ключ диспетчеризации; attribute/name — у модификатора атрибута
    'operation': {'scalar': 'STRING'}, 'value': {'scalar': 'DOUBLE'}, 'resource': {'scalar': 'IDENTIFIER'},
    'modifiers': {'modifier': True}, 'name': {'scalar': 'STRING'}, 'attribute': {'scalar': 'Attribute'},
}
INT_SCALARS = re.compile(r'^(POSITIVE_)?(NON_NEGATIVE_)?INT$')
FLOAT_SCALARS = re.compile(r'^(POSITIVE_)?(NON_NEGATIVE_)?(FLOAT|DOUBLE)$')
OBJECT_SCALARS = {'NBT', 'ITEM_STACK', 'DAMAGE_SOURCE_DESCRIPTION'}  # скаляры, значением которых бывает JSON-объект
SINGLE_OR_LIST = {'ENTITY_TYPE', 'ENCHANTMENT', 'STATUS_EFFECT', 'ITEM', 'BLOCK', 'Fluid', 'EQUIPMENT_SLOT'}
# перечисления (значения из байткода Apoli: ResourceOperation, Comparison, Shape) — имя не из списка игра не читает
ENUM_VALUES = {
    'RESOURCE_OPERATION': {'add', 'set'},
    'COMPARISON': {'==', '<', '>', '<=', '>=', '!='},
    'enumValue:Shape': {'cube', 'chebyshev', 'euclidean', 'manhattan', 'sphere', 'star'},
    'MODIFIER_OPERATION': {'addition', 'multiply_base', 'multiply_total'},  # ванильные имена — только у модификаторов АТРИБУТОВ
}
# звуки, которых нет в 1.20.1 (поймано на стенде 30.12): запасная проверка на случай индекса без списка SoundEvents;
# имена звуков пишутся через точку (entity.wolf.howl), с подчёркиванием их нет
BAD_SOUNDS = {'minecraft:entity.wolf_howl', 'minecraft:entity.wolf_growl'}
ATOM_SCALARS = re.compile(r'^(POSITIVE_)?(NON_NEGATIVE_)?(INT|FLOAT|DOUBLE)$|^(BOOL|BOOLEAN|STRING|IDENTIFIER|PowerReference|'
                          r'Attribute|RESOURCE_OPERATION|COMPARISON|SIDE|ENCHANTMENT|ENTITY_TYPE|DIMENSION|ENTITY_GROUP|'
                          r'SOUND_EVENT|registryKey|Fluid|BLOCK|ITEM|MODIFIER_OPERATION)$')
# имя поля-реестра → ключ реестра в индексе (регистрации типов разложены по реестрам)
REGISTRY_OF = {'power': 'POWER_FACTORIES', 'entity_action': 'ENTITY_ACTIONS', 'bientity_action': 'BIENTITY_ACTIONS',
               'block_action': 'BLOCK_ACTIONS', 'item_action': 'ITEM_ACTIONS', 'entity_condition': 'ENTITY_CONDITIONS',
               'bientity_condition': 'BIENTITY_CONDITIONS', 'block_condition': 'BLOCK_CONDITIONS',
               'item_condition': 'ITEM_CONDITIONS', 'fluid_condition': 'FLUID_CONDITIONS',
               'biome_condition': 'BIOME_CONDITIONS', 'damage_condition': 'DAMAGE_CONDITIONS'}


def _swap_ns(tid, ns):
    head, _, path = tid.partition(':')
    return ns + ':' + (path or head)


def _atom(name):
    """Скаляр, значением которого точно не бывает объект/список (по имени типа данных Calio)."""
    return bool(ATOM_SCALARS.match(name)) and name not in ('NBT', 'ITEM_STACK', 'DAMAGE_SOURCE_DESCRIPTION', 'VEC3I', 'VEC3D')


def _kind(value):
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return 'true/false'
    if isinstance(value, dict):
        return 'объект'
    if isinstance(value, list):
        return 'список'
    if isinstance(value, str):
        return 'строка'
    return 'число'


class Index:
    def __init__(self, path):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        self.types, self.records = data['types'], data['records']
        self.sounds = set(data.get('sounds') or ())

    def type_form(self, tid, registry):
        """Форма типа «ns:path» в данном реестре → (форма, замечание). Форма: словарь полей, {} (полей нет),
        None (тип неизвестен). origins:xxx и apoli:xxx взаимозаменяемы — Origins сам пишет и так, и так."""
        reg = REGISTRY_OF.get(registry)
        for cand in (tid, _swap_ns(tid, 'apoli'), _swap_ns(tid, 'origins')):
            entries = self.types.get(cand)
            if not entries:
                continue
            for entry in entries:
                if entry['reg'] == reg:
                    spec = entry['form']
                    if 'keys' in spec:
                        return spec['keys'], None
                    if 'record' in spec:
                        return self.record_form(spec['record'], spec['field']) or {}, None
                    return {}, None
            others = ', '.join(sorted({e['reg'] for e in entries}))
            return None, f'тип «{tid}» относится к реестру {others}, а поле ждёт {registry}'
        return None, None

    def record_form(self, record, field):
        if record.endswith('CodecSet'):  # ссылка на элемент динамического реестра — идентификатор строкой
            return {'@scalar': {'scalar': 'IDENTIFIER'}}
        return self.records.get(record, {}).get(field)


class Validator:
    def __init__(self, index):
        self.index = index
        self.errors, self.warnings, self.checked, self.soft = [], [], 0, 0

    # ---------- значение против описания поля ----------
    def check_value(self, where, value, spec):
        if not spec:
            self.soft += 1
            return
        if spec.get('_one') and isinstance(value, list):  # одиночный ключ пары («effect»): список игра не читает
            self.errors.append(f'{where}: под этим ключом — строго одно значение (список — под ключом множественного числа)')
            return
        if 'either' in spec:
            fails = []
            for part in spec['either']:
                before = len(self.errors)
                self.check_value(where, value, part)
                if len(self.errors) == before:
                    return
                fails.append(self.errors[before:])
                del self.errors[before:]
            self.errors.append(f'{where}: не подошло ни под один из вариантов — {fails[0][0].split(": ", 1)[-1]}')
            return
        if 'list' in spec:
            if not isinstance(value, list):
                self.errors.append(f'{where}: ожидается список, а там {_kind(value)}')
                return
            for i, item in enumerate(value):
                self.check_value(f'{where}[{i}]', item, spec['list'])
            return
        if 'dispatch' in spec:
            self.check_typed(where, value, spec['dispatch'])
            return
        if spec.get('modifier'):
            self.check_modifier(where, value)
            return
        if 'scalar' in spec:
            self.check_scalar(where, value, spec['scalar'])
            return
        if 'record' in spec:
            form = self.index.record_form(spec['record'], spec['field'])
            if not form:
                self.soft += 1  # форма не разобрана — мягко
                if not isinstance(value, dict):
                    self.warnings.append(f'{where}: ожидался объект (форма не разобрана), там {_kind(value)}')
                return
            self.check_object(where, value, form)
            return
        self.soft += 1  # param и прочее служебное

    def check_typed(self, where, value, registry):
        """Значение поля-реестра: объект с «type» и полями этого типа (или просто строка-идентификатор типа без полей)."""
        common = COMMON_POWER_KEYS if registry == 'power' else (COMMON_CONDITION_KEYS if registry.endswith('condition') else None)
        if isinstance(value, str):
            form, note = self.index.type_form(value, registry)
            if note or form is None:
                self.errors.append(f'{where}: неизвестный тип «{value}» ({registry})' + (f' — {note}' if note else ''))
            elif any(v.get('req') for k, v in form.items() if not k.startswith('@')):
                self.errors.append(f'{where}: тип «{value}» требует поля, а дана только строка')
            return
        if not isinstance(value, dict):
            self.errors.append(f'{where}: ожидается объект с «type» ({registry}), а там {_kind(value)}')
            return
        tid = value.get('type')
        if not isinstance(tid, str) or not tid:
            self.errors.append(f'{where}: нет строки «type» ({registry})')
            return
        form, note = self.index.type_form(tid, registry)
        if note:
            self.errors.append(f'{where}: {note}')
            return
        if form is None:
            if tid.partition(':')[0] in ('origins', 'apoli'):
                self.errors.append(f'{where}: неизвестный тип «{tid}» в реестре {registry}')
            else:
                self.warnings.append(f'{where}: тип «{tid}» не в индексе (другой мод) — не проверялся')
                self.soft += 1
            return
        self.checked += 1
        if form:
            self.check_object(f'{where}({tid})', value, form, common, typed=True)
        else:
            self.soft += 1

    def check_modifier(self, where, value):
        """Модификатор: {operation, value, resource?, modifiers?, name?, attribute?} либо устаревший список."""
        if isinstance(value, list):
            self.soft += 1
            return
        self.check_object(where, value, MODIFIER_KEYS)

    def check_scalar(self, where, value, name):
        if name == 'SOUND_EVENT':
            # звуки модов не проверить; ванильные — по списку SoundEvents из индекса (--sounds), без него — только чёрный список
            if value in BAD_SOUNDS or (self.index.sounds and value.startswith('minecraft:') and value[10:] not in self.index.sounds):
                self.errors.append(f'{where}: звука «{value}» нет в 1.20.1 (сверено по SoundEvents)')
            return
        if name in ENUM_VALUES:  # перечисление: только известные имена (иначе сила не загрузится целиком)
            if value not in ENUM_VALUES[name]:
                self.errors.append(f'{where}: «{value}» не входит в {name} ({", ".join(sorted(ENUM_VALUES[name]))})')
            return
        if name in SINGLE_OR_LIST and isinstance(value, list):  # Calio: идентификатор или список идентификаторов
            for i, item in enumerate(value):
                self.check_scalar(f'{where}[{i}]', item, name)
            return
        if name in OBJECT_SCALARS or not _atom(name):
            return  # объектные и незнакомые скаляры не проверяем
        if isinstance(value, (dict, list)):
            self.errors.append(f'{where}: ожидается {name} (одно значение), а там {_kind(value)}')
        elif INT_SCALARS.match(name) and (isinstance(value, bool) or not isinstance(value, int)):
            self.errors.append(f'{where}: ожидается целое {name}, а там {_kind(value)}')
        elif FLOAT_SCALARS.match(name) and (isinstance(value, bool) or not isinstance(value, (int, float))):
            self.errors.append(f'{where}: ожидается число {name}, а там {_kind(value)}')
        elif name == 'BOOL' and not isinstance(value, bool):
            self.errors.append(f'{where}: ожидается true/false, а там {_kind(value)}')

    # ---------- объект против формы (словарь «поле → описание») ----------
    def check_object(self, where, obj, form, common=None, typed=False):
        if '@scalar' in form:
            self.check_value(where, obj, form['@scalar'])
            return
        if '@either' in form:
            self.check_value(where, obj, {'either': form['@either']})
            return
        if not isinstance(obj, dict):
            self.errors.append(f'{where}: ожидается объект, а там {_kind(obj)}')
            return
        if '@power_map' in form:  # apoli:multiple: каждый ключ, кроме общих полей силы, — вложенная сила
            for key, value in obj.items():
                if key == 'type' or (common and key in common):
                    continue
                self.check_value(f'{where}.{key}', value, {'dispatch': 'power'})
            return
        allowed, unresolved, groups = {}, False, []
        self._collect(form, allowed, groups)
        if any(k.startswith('@') for k in allowed):
            unresolved = True
            allowed = {k: v for k, v in allowed.items() if not k.startswith('@')}
        for key, value in obj.items():
            if key == 'type' and typed:
                continue
            if common and key in common:
                if key == 'condition':
                    self.check_value(f'{where}.condition', value, {'dispatch': 'entity_condition'})
                continue
            if key in allowed:
                self.check_value(f'{where}.{key}', value, allowed[key])
            elif unresolved:
                self.soft += 1
            else:
                self.errors.append(f'{where}: незнакомое поле «{key}» (игра его молча проигнорирует)')
        for key, spec in allowed.items():
            if spec.get('req') and key not in obj:
                self.errors.append(f'{where}: нет обязательного поля «{key}»')
        for group in groups:
            if not any(k in obj for k in group):
                self.errors.append(f'{where}: нужно одно из полей: {", ".join(group)}')

    def _collect(self, form, allowed, groups, depth=0):
        """Разворачивает форму: «влитые» записи (@flatten) без ключа добавляют свои поля сюда же;
        пары имён («modifier»/«modifiers») запоминает как группы «нужно одно из»."""
        for key, spec in form.items():
            if not key.startswith('@'):
                allowed[key] = spec
                continue
            if 'alt' in spec:  # пара имён (ListConfiguration): «effect» — строго одно значение (стенд 30.12: список из двух
                # не читается), а «effects» принимает и список, и одно значение (так пишет arknights_races и это работает)
                allowed[spec['single']] = {**spec['alt'], 'req': False, '_one': True}
                allowed[spec['plural']] = {'either': [{'list': spec['alt']}, spec['alt']], 'req': False}
                if spec.get('req'):
                    groups.append((spec['single'], spec['plural']))
                continue
            if 'record' not in spec or depth > 6:
                allowed[key] = spec
                continue
            sub = self.index.record_form(spec['record'], spec['field'])
            if not sub:
                allowed[key] = spec  # форма не разобрана — помечаем объект как мягкий
                continue
            self._collect(sub, allowed, groups, depth + 1)
            if spec.get('req'):
                for k, v in sub.items():
                    if not k.startswith('@') and v.get('req'):
                        allowed[k] = v  # обязательные поля влитой записи обязательны и здесь
        for key in list(allowed):  # ListConfiguration.codec(x, «effect», «effects») в индексе — два обязательных поля
            if key.endswith('s') and key[:-1] in allowed and isinstance(allowed[key].get('list'), dict):
                groups.append((key[:-1], key))
                allowed[key[:-1]] = {**allowed[key[:-1]], 'req': False, '_one': True}   # одно значение — строго одно
                allowed[key] = {'either': [allowed[key], allowed[key]['list']], 'req': False}  # список — или одно значение


# ---------- источники файлов ----------
POWER_PATH = re.compile(r'^data/[^/]+/powers/.+\.json$')


def iter_power_files(targets):
    """Файлы сил: из jar-ов (data/<ns>/powers/**.json), папок (рекурсивно) и отдельных файлов."""
    for target in targets:
        target = os.path.abspath(target)
        if os.path.isdir(target):
            for root, _, names in os.walk(target):
                for name in sorted(names):
                    if name.endswith('.json'):
                        full = os.path.join(root, name)
                        yield full.replace('\\', '/'), _read(full)
            continue
        if os.path.isfile(target) and target.endswith('.jar'):
            with zipfile.ZipFile(target) as z:
                for name in sorted(z.namelist()):
                    if POWER_PATH.match(name):
                        yield target.replace('\\', '/') + '!' + name, z.read(name).decode('utf-8')
            continue
        if os.path.isfile(target):
            yield target.replace('\\', '/'), _read(target)


def _read(path):
    with open(path, encoding='utf-8-sig') as f:
        return f.read()


def validate_files(files, index_path=DEFAULT_INDEX):
    """files: {путь: текст JSON} → (ошибки, предупреждения, (проверено типов, мягких мест)). Используется сборщиком."""
    v = Validator(Index(index_path))
    for path, text in sorted(files.items()):
        try:
            obj = json.loads(text)
        except ValueError as e:
            v.errors.append(f'{path}: JSON не читается — {e}')
            continue
        v.check_typed(path, obj, 'power')
    return v.errors, v.warnings, (v.checked, v.soft)


def main(argv):
    args, quiet, index_path = [], False, DEFAULT_INDEX
    it = iter(argv)
    for a in it:
        if a == '--index':
            index_path = next(it)
        elif a == '--quiet':
            quiet = True
        else:
            args.append(a)
    if not args:
        print(__doc__)
        return 2
    files = {path: text for path, text in iter_power_files(args)}
    errors, warnings, (checked, soft) = validate_files(files, index_path)
    out = io.StringIO()
    for e in errors:
        out.write('ОШИБКА   ' + e + '\n')
    for w in warnings:
        out.write('Внимание ' + w + '\n')
    out.write('файлов: %d, проверено типов: %d, мягких мест: %d, ошибок: %d, предупреждений: %d\n'
              % (len(files), checked, soft, len(errors), len(warnings)))
    if not quiet or errors or warnings:
        sys.stdout.buffer.write(out.getvalue().encode('utf-8'))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
