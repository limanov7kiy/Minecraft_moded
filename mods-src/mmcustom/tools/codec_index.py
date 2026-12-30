# -*- coding: utf-8 -*-
"""Индекс кодеков Origins/Apoli — какие типы зарегистрированы и какие поля ждёт каждый.

Источник — байткод настоящих jar (javap из JDK 17), поэтому индекс отражает то, что реально загружает игра:
  1) реестры типов: «apoli:action_on_hit» → где задаётся форма типа (класс конфигурации и его кодек);
  2) поля каждой конфигурации: обязательные (fieldOf / required) и необязательные (optionalField / optional / …);
     тип поля — вложенный реестр (например ConfiguredEntityAction), другая конфигурация или скаляр.
Поля читает маленький интерпретатор байткода метода, собирающего instance.group(...): он повторяет стек JVM — так
обрабатываются вложенные записи без ключа (forGetter), пары имён («modifier»/«modifiers»), обёртки list/either/xmap,
значения по умолчанию и фабрики («() -> new XxxAction()», статические методы другого класса).
Результат — codec_index.json рядом со скриптом; его читает validate_origins.py.

Запуск: в рабочую папку WORK положить jar-ы (origins-forge-…-all.jar, puffish_skills_origins-….jar и т. п.),
вложенные (apoli, calio) из META-INF/jarjar извлекутся сами; нужен JDK 17+ (javap в PATH или в ~/.gradle/jdks).
  python -I codec_index.py
  python -I codec_index.py --sounds <jar сервера Minecraft>   → добавить в индекс звуки ванили (SoundEvents)

"""
import glob
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = Path('D:/mm-scratch/codec')
OUT = HERE / 'codec_index.json'
TRACE = False
SAFE_ARG = re.compile(r'^[A-Za-z0-9_/$.:+;\\ -]+$')
SOUND_ID = re.compile(r'^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$')

CODEC_DESCRIPTORS = (
    'Lcom/mojang/serialization/Codec;', 'Lcom/mojang/serialization/MapCodec;',
    'Lcom/mojang/serialization/Decoder;', 'Lcom/mojang/serialization/Keyable;',
)
# методы построения кодека, принимающие (кодек, «имя поля»[, умолчание])
KEYED_REQUIRED = {'fieldOf', 'flatFieldOf', 'required'}
KEYED_OPTIONAL = {'optionalField', 'optionalFieldOf', 'lenientOptionalField', 'lenientOptionalFieldOf', 'optional'}
# обёртки: результат — тот же кодек
WRAPPERS = {'either', 'optional', 'xmap', 'validate', 'promotePartial', 'comapFlatMap', 'flatComapMap', 'flatXmap',
            'parse', 'pointwise', 'dispatch', 'partialDispatch', 'mapCodec', 'codec', 'orElse'}
LIST_WRAPPERS = {'list', 'listOf'}
DISPATCH = {
    'ConfiguredPower': 'power', 'ConfiguredEntityAction': 'entity_action', 'ConfiguredBiEntityAction': 'bientity_action',
    'ConfiguredItemAction': 'item_action', 'ConfiguredBlockAction': 'block_action', 'ConfiguredEntityCondition': 'entity_condition',
    'ConfiguredBiEntityCondition': 'bientity_condition', 'ConfiguredDamageCondition': 'damage_condition',
    'ConfiguredItemCondition': 'item_condition', 'ConfiguredBlockCondition': 'block_condition',
    'ConfiguredFluidCondition': 'fluid_condition', 'ConfiguredBiomeCondition': 'biome_condition',
    'ConfiguredModifier': 'modifier',
}
SDATA_DISPATCH = {
    'POWER': 'power', 'ENTITY_ACTION': 'entity_action', 'BIENTITY_ACTION': 'bientity_action', 'ITEM_ACTION': 'item_action',
    'BLOCK_ACTION': 'block_action', 'ENTITY_CONDITION': 'entity_condition', 'BIENTITY_CONDITION': 'bientity_condition',
    'DAMAGE_CONDITION': 'damage_condition', 'ITEM_CONDITION': 'item_condition', 'BLOCK_CONDITION': 'block_condition',
    'FLUID_CONDITION': 'fluid_condition', 'BIOME_CONDITION': 'biome_condition', 'MODIFIER': 'modifier',
}
# типы Calio SerializableDataType, которые на самом деле — записи с полями
SDATA_RECORDS = {
    'ATTRIBUTED_ATTRIBUTE_MODIFIER': {'record': 'io/github/apace100/apoli/util/AttributedEntityAttributeModifier', 'field': '*'},
    'HUD_RENDER': {'record': 'io/github/apace100/apoli/util/HudRender', 'field': 'CODEC'},
    'STATUS_EFFECT_INSTANCE': {'record': 'calio/StatusEffectInstance', 'field': '*'},
    'KEY': {'record': 'io/github/edwinmindcraft/apoli/api/power/IActivePower$Key', 'field': 'BACKWARD_COMPATIBLE_CODEC'},
    'KEYBINDING': {'record': 'io/github/edwinmindcraft/apoli/api/power/IActivePower$Key', 'field': 'BACKWARD_COMPATIBLE_CODEC'},
    'ATTRIBUTE': {'scalar': 'Attribute'},
    'ATTRIBUTE_MODIFIER': {'record': 'io/github/edwinmindcraft/apoli/api/power/IModifierOperation', 'field': '*'},
}
CONST_OPS = {'aconst_null', 'iconst_m1', 'iconst_0', 'iconst_1', 'iconst_2', 'iconst_3', 'iconst_4', 'iconst_5',
            'lconst_0', 'lconst_1', 'fconst_0', 'fconst_1', 'fconst_2', 'dconst_0', 'dconst_1', 'bipush', 'sipush', 'iinc'}

INSTR = re.compile(r'^\s+(\d+): ([a-z][a-z0-9_]*)(?:\s+#\d+(?:,\s*\d+)?)?(?:\s+(-?\d+))?\s*(?://\s*(.*))?$')
METHOD = re.compile(r'^  (?:[\w$.<>?@]+[, ]+)*([\w$.<>]+)\((.*)\)(?: throws [\w$., ]+)?;\s*$|^\s+static \{\};\s*$')
BOOT_HEAD = re.compile(r'^  (\d+): #\d+ (\S+)')
BOOT_REF = re.compile(r'^\s+#\d+ (REF_\w+) (\S+?)\.("?[\w$<>]+"?):')
CLASS_HEAD = re.compile(r'^(?:public |private |protected |final |abstract |static |sealed |non-sealed )*(?:class|interface|enum|record) ([\w.$]+)', re.M)


def is_codec_desc(desc):
    """Дескриптор поля — кодек DFU (Codec, MapCodec и их подтипы вроде PrimitiveCodec)."""
    return desc in CODEC_DESCRIPTORS or (desc.startswith('Lcom/mojang/serialization/') and desc.endswith('Codec;'))


def short(owner):
    return owner.replace('/', '.').split('.')[-1]


def field_parts(comment):
    """'Field a/b/C.NAME:Ltype;' → ('a/b/C', 'NAME', 'Ltype;')"""
    body = comment[len('Field '):]
    owner_name, desc = body.rsplit(':', 1)
    owner, name = owner_name.rsplit('.', 1)
    return owner, name, desc


def normalize(comment, owner):
    """javap печатает члены собственного класса без имени класса («Field CODEC:…») — добавляем владельца."""
    for kind in ('Field ', 'Method ', 'InterfaceMethod '):
        if comment.startswith(kind):
            body = comment[len(kind):]
            name, desc = body.rsplit(':', 1)
            if '.' not in name:
                return kind + owner + '.' + name + ':' + desc
    return comment


def parse_class(text, owner):
    """Текст javap -v -p одного класса → (методы: имя → [инструкции], bootstrap: индекс → (kind, owner, name))."""
    methods, boot = {}, {}
    cur, in_boot, boot_cur = None, False, None
    for line in text.splitlines():
        if line.startswith('BootstrapMethods:'):
            in_boot, cur = True, None
            continue
        if in_boot:
            m = BOOT_HEAD.match(line)
            if m:
                boot_cur = int(m.group(1))
                continue
            m = BOOT_REF.match(line)
            if m and boot_cur is not None and boot.get(boot_cur) is None:
                boot[boot_cur] = (m.group(1), m.group(2), m.group(3).strip('"'))
            continue
        m = METHOD.match(line)
        if m:
            cur = methods.setdefault(m.group(1) or '<clinit>', [])
            continue
        m = INSTR.match(line)
        if m and cur is not None:
            cur.append((m.group(2), normalize((m.group(4) or '').strip(), owner)))
    return methods, boot


def callee(comment):
    """'Method a/b/C.name:(desc)' или 'InterfaceMethod …' → (owner, name, desc); иначе None."""
    if comment.startswith(('Method ', 'InterfaceMethod ')):
        owner_name, desc = comment.split(' ', 1)[1].rsplit(':', 1)
        owner, name = owner_name.rsplit('.', 1)
        return owner, name.strip('"'), desc  # конструктор javap печатает в кавычках: C."<init>"
    return None


def indy_index(comment):
    """Номер точки вызова invokedynamic из комментария javap: «InvokeDynamic #8:get:()…» → 8."""
    m = re.search(r'#(\d+):', comment)
    return int(m.group(1)) if m else None


def nargs(desc):
    """Число параметров метода по дескриптору «(Ljava/lang/String;IZ)V» → 3."""
    params = desc[1:desc.index(')')]
    n, i = 0, 0
    while i < len(params):
        c = params[i]
        if c == 'L':
            i = params.index(';', i) + 1
        elif c == '[':
            j = i
            while params[j] == '[':
                j += 1
            i = params.index(';', j) + 1 if params[j] == 'L' else j + 1
        else:
            i += 1
        n += 1
    return n


def is_codec(item):
    return item[0] in ('codec', 'sdata', 'altcodec', 'inline', 'either')


def keys_of(instrs, describe, seed=None, stop=None):
    """Поля кодека: повторяем стек метода, собирающего instance.group(...). Результат: имя → {req, …тип}.
    seed — имя поля, подставляемое вместо параметров метода (фабрики вида FloatEntityAction.ofLiving(…, "amount")).
    stop — номер инструкции: вместо полей вернуть снимок стека перед ней (так читают аргументы помощника register(...))."""
    stack, passed = [], []
    for i, (op, comment) in enumerate(instrs):
        if i == stop:
            return list(stack)
        if TRACE:
            print('%-14s %-60s %s' % (op, comment[:60], [s[:3] for s in stack[-3:]]))
        if op == 'getstatic' and comment.startswith('Field '):
            owner, name, desc = field_parts(comment)
            if is_codec_desc(desc):
                stack.append(('codec', owner, name, frozenset()))
            elif desc.endswith('SerializableDataType;'):
                stack.append(('sdata', name))
            else:
                stack.append(('const',))
        elif op == 'putstatic' and stack:
            stack.pop()
        elif op.startswith('ldc'):
            if comment.startswith('String '):
                stack.append(('str', comment[len('String '):]))
            elif comment.startswith('class '):
                stack.append(('cls', comment[len('class '):]))
            else:
                stack.append(('const',))
        elif op in CONST_OPS:
            stack.append(('const',))
        elif op == 'new':
            stack.append(('const',))
        elif op == 'dup':
            if stack:
                stack.append(stack[-1])
        elif op in ('pop', 'pop2', 'checkcast'):
            if op == 'pop' and stack:
                stack.pop()
            elif op == 'pop2':
                del stack[-2:]
        elif op.startswith('astore') or op in ('istore', 'lstore', 'fstore', 'dstore'):
            if stack:
                stack.pop()
        elif op.startswith('aload') or op in ('iload', 'lload', 'fload', 'dload'):
            if seed is not None:
                stack.append(('str', seed))
            elif op.startswith('aload'):
                stack.append(('param', int(op[6:]) if len(op) > 5 else None))  # параметр метода (N из aload_N)
            else:
                stack.append(('const',))
        elif op == 'invokedynamic':
            desc_indy = comment.rsplit(':', 1)[1]
            n_indy = nargs(desc_indy) if desc_indy.startswith('(') else 0
            if n_indy:  # makeConcatWithConstants(«modifier») съедает аргумент; лямбда-заглушка — без аргументов
                del stack[len(stack) - n_indy:]
            stack.append(('lambda',))
        elif op.startswith('invoke'):
            cal = callee(comment)
            if cal is None:
                continue
            owner, name, desc = cal
            n = nargs(desc)
            args = stack[len(stack) - n:] if n else []
            if n:
                del stack[len(stack) - n:]
            recv = None
            if op != 'invokestatic' and stack:
                recv = stack.pop()  # объект, у которого вызван метод
            if op == 'invokespecial' and name == '<init>':
                # конструктору (обычно родителя) передали кодек — для класса это и есть его форма
                passed.extend([a for a in args if a[0] in ('key', 'altcodec', 'codec', 'sdata', 'inline', 'fields')])
                continue
            if op == 'invokestatic' and desc.endswith('SerializableDataType;'):  # фабрика типов Calio: enumValue(Shape.class)
                tag = name + (':' + short(args[-1][1]) if args and args[-1][0] == 'cls' else '')
                stack.append(('sdata', tag))
                continue
            # кодеком может быть и объект, у которого вызван метод (codec.fieldOf(…)), и аргумент
            pool = ([recv] if op != 'invokestatic' and recv else []) + args
            codecs = [a for a in pool if is_codec(a)]
            keys_in = [a for a in pool if a[0] == 'key']
            strs = [a[1] for a in args if a[0] == 'str']
            ret = desc.rsplit(')', 1)[1]
            result = ('unknown',)
            keyed = (name in KEYED_REQUIRED or name in KEYED_OPTIONAL) and not (
                name in ('mapCodec', 'codec') and owner.endswith('ListConfiguration'))  # это пара имён, а не одно поле
            if not keyed and len(strs) == 1 and (codecs or keys_in or short(owner) in DISPATCH):
                # единое правило: метод, возвращающий кодек и принявший кодек (или готовую запись) с одним текстовым
                # аргументом — поле с этим именем (FieldConfiguration.optionalCodec, TagConfiguration.codec, …)
                keyed = ret.endswith(('Codec;', 'Decoder;'))
            if keyed:
                if not codecs and short(owner) in DISPATCH:
                    codecs = [('codec', owner, 'CODEC', frozenset())]  # ConfiguredXxx.optionalField("ключ")
                if (codecs or keys_in) and strs:
                    # со третьим аргументом-умолчанием (FieldConfiguration.codec(INT, "amount", 1)) поле необязательное
                    result = ('key', 'optional' not in name.lower() and len(args) - len(strs) < 2,
                              (codecs + keys_in)[0], strs[0])
                elif keys_in:  # HolderConfiguration.required(x) — обёртка над готовой записью, форма та же
                    k = keys_in[0]
                    result = k if name in KEYED_REQUIRED or k[0] != 'key' else ('key', False, k[2], k[3])
            elif name == 'forGetter':
                if keys_in:
                    k = keys_in[0]
                    result = ('field', k[1], k[2], k[3])
                elif recv and recv[0] == 'key':  # PropagatingDefaultedOptionalFieldCodec.forGetter(…): поле у приёмника
                    k = recv
                    result = ('field', k[1], k[2], k[3])
                elif recv and recv[0] in ('codec', 'sdata', 'inline', 'either', 'altcodec'):
                    result = ('field', True, recv, None)  # вложенная запись без ключа: поля «вливаются»
                elif recv and recv[0] == 'param':
                    result = ('field', True, recv, None)  # поле-параметр: имя подставит вызывающая фабрика
            elif name == 'group':
                result = ('fields', [a for a in args if a[0] == 'field'])
            elif name == 'apply':
                cand = recv if recv and recv[0] == 'fields' else (args[0] if args else None)
                if cand and cand[0] == 'fields':
                    result = cand
            elif name in ('mapCodec', 'codec') and owner.endswith('ListConfiguration') and strs and codecs:
                # одно значение или список: два имени (второе может собираться конкатенацией — «modifier» + «s»)
                result = ('altcodec', codecs[0], strs[0], strs[1] if len(strs) >= 2 else strs[0] + 's')
            elif name in ('mapCodec', 'codec') and owner.endswith('PowerReference') and strs:
                result = ('key', True, ('codec', owner, 'PowerReference', frozenset()), strs[0])  # ссылка на силу по имени
            elif name == 'either' and len(codecs) >= 2:
                result = ('either', codecs[0], codecs[1])
            elif name in LIST_WRAPPERS:
                c = codecs[0] if codecs else None
                if c and c[0] == 'codec':
                    result = ('codec', c[1], c[2], c[3] | {'list'})
                elif c:
                    result = ('list', c)
            elif (ret.endswith(('Codec;', 'Decoder;')) and not owner.startswith('io/github/edwinmindcraft/') and not codecs
                  and not keys_in):
                result = ('codec', owner, name, frozenset())  # Codec.intRange(1, MAX), registry.holderNameCodec()… — скалярный кодек
            elif name in WRAPPERS:
                if pool and pool[0][0] in ('codec', 'sdata', 'altcodec', 'key', 'field', 'fields', 'inline', 'either'):
                    result = pool[0]
            elif (ret.endswith(('Codec;', 'Decoder;')) and owner.startswith('io/github/')
                  and short(owner) not in ('CalioCodecHelper', 'SerializableDataTypes', 'ApoliDataTypes')):
                # фабрика класса мода, собирающая кодек: остальные поля — в самом классе, переданные записи добавятся;
                # единственный текстовый аргумент фабрики (ListConfiguration.modifierCodec("modifier")) — имя поля
                result = ('inline', owner, [a for a in args if a[0] in ('key', 'altcodec')],
                          (name, strs[0]) if len(strs) == 1 else None)
            elif desc.endswith(')V'):
                continue
            stack.append(result)
    top = stack[-1] if stack else None
    if not top or top[0] not in ('fields', 'key', 'field', 'altcodec', 'inline', 'either', 'codec', 'sdata'):
        top = passed[-1] if passed else None  # форма — кодек, переданный в конструктор родителя
    keys = {}
    if top and top[0] == 'fields':
        fields = [f[1:4] for f in top[1]]
    elif top and top[0] in ('key', 'field'):
        fields = [top[1:4]]  # запись из одного поля: без instance.group(...)
    else:
        fields = []
    n_flat = 0
    for req, base, key in fields:
        spec = describe(base)
        if not spec:
            continue
        if key is None:  # без ключа: поле-параметр (@flatten:N) или «влитая» запись (@flatten)
            key = '@flatten:%s' % base[1] if base[0] == 'param' else ('@flatten' if not n_flat else '@flatten%d' % n_flat)
            n_flat += 1
        keys[key] = {'req': req, **spec}
    if top and top[0] == 'altcodec':  # ListConfiguration.codec(x, "effect", "effects")
        spec = describe(top[1])
        if spec:
            keys[top[2]] = {'req': True, **spec}
            keys[top[3]] = {'req': True, 'list': spec}
    elif top and top[0] == 'inline':
        extra = []
        for _, req, base, name in top[2]:
            spec = describe(base)
            if spec:
                extra.append({name: {'req': req, **spec}})
        info = {'cls': top[1], 'extra': extra}
        if len(top) > 3 and top[3]:
            info.update(method=top[3][0], seed=top[3][1])
        keys = {'@inline': info}
    elif top and top[0] in ('either', 'codec', 'sdata'):  # вся форма — не запись полей, а готовый кодек
        spec = describe(top)
        if spec:
            keys = {'@alias' if 'record' in spec else '@scalar': spec}
    return keys


def sdata_keys(instrs):
    """Устаревший формат Calio SerializableData: add(ключ, тип) — обязательное, add(ключ, тип, умолчание) — необязательное."""
    keys, pending, last_type = {}, None, None
    for op, comment in instrs:
        if op.startswith('getstatic') and comment.startswith('Field '):
            owner, name, _ = field_parts(comment)
            if short(owner) in ('SerializableDataTypes', 'ApoliDataTypes'):
                last_type = name
            continue
        if op.startswith('ldc') and comment.startswith('String ') and pending is None:
            pending = comment[len('String '):]
            continue
        if pending is None:
            continue
        cal = callee(comment)
        if cal is None:
            continue
        name, desc = cal[1], cal[2]
        if name.startswith('add'):
            t = last_type or '?'
            kind = {'dispatch': SDATA_DISPATCH[t]} if t in SDATA_DISPATCH else {'scalar': t}
            keys[pending] = {'req': nargs(desc) <= 2, **kind}
        pending, last_type = None, None
    return keys


def nested_nodes(spec):
    """Все вложенные записи в описании поля (учитывает обёртки list / alt / either)."""
    if not isinstance(spec, dict):
        if isinstance(spec, list):  # список форм (например «или»): проверить каждую
            for item in spec:
                yield from nested_nodes(item)
        return
    if 'list' in spec:
        yield from nested_nodes(spec['list'])
    elif 'alt' in spec:
        yield from nested_nodes(spec['alt'])
    elif 'either' in spec:
        for part in spec['either']:
            yield from nested_nodes(part)
    elif 'record' in spec:
        yield spec


def run_javap(classpath, names):
    """javap -v -p для списка классов; имена и classpath проверены символами, оболочка не используется."""
    for arg in [classpath] + names:
        if not SAFE_ARG.match(arg):
            raise SystemExit('недопустимый аргумент javap: %r' % arg[:80])
    proc = subprocess.run(['javap', '-v', '-p', '-classpath', classpath] + names, shell=False, check=False,
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    return proc.stdout


def use_jdk():
    """Чтобы вызывать javap по имени: если его нет в PATH, добавляет bin первого JDK из ~/.gradle/jdks."""
    if shutil.which('javap'):
        return
    found = sorted(glob.glob(str(Path.home() / '.gradle' / 'jdks' / '*' / 'bin' / 'javap.exe')))
    if not found:
        raise SystemExit('javap не найден: нужен JDK 17+ в PATH или в ~/.gradle/jdks')
    os.environ['PATH'] = str(Path(found[0]).parent) + os.pathsep + os.environ.get('PATH', '')


def main():
    use_jdk()
    jars = sorted(p for p in WORK.glob('*.jar') if p.is_file())
    if not jars:
        raise SystemExit('в %s нет jar' % WORK)
    nested_dir = WORK / 'nested'
    nested_dir.mkdir(exist_ok=True)
    all_jars = []
    for jar in jars:
        all_jars.append(jar)
        try:
            with zipfile.ZipFile(jar) as z:
                for n in z.namelist():
                    if n.startswith('META-INF/jarjar/') and n.endswith('.jar'):
                        target = nested_dir / n.rsplit('/', 1)[-1]
                        if not target.exists():
                            target.write_bytes(z.read(n))
                        all_jars.append(target)
        except zipfile.BadZipFile:
            pass
    cp = ';'.join(str(p) for p in all_jars)
    cache = {}

    def disassemble(classes):
        todo = [c for c in classes if c not in cache and SAFE_ARG.match(c)]
        for i in range(0, len(todo), 60):
            out = run_javap(cp, [c.replace('/', '.') for c in todo[i:i + 60]])
            heads = [m.start() for m in re.finditer(r'^Classfile \S+', out, re.M)] + [len(out)]
            for j in range(len(heads) - 1):
                body = out[heads[j]:heads[j + 1]]
                m = CLASS_HEAD.search(body)
                if m:
                    name = m.group(1).replace('.', '/')
                    cache[name] = parse_class(body, name)

    def find_classes(pred):
        names = set()
        for jar in all_jars:
            with zipfile.ZipFile(jar) as z:
                for n in z.namelist():
                    if n.endswith('.class') and pred(z.read(n), n):
                        names.add(n[:-6])
        return sorted(names)

    # 1) классы-реестры: регистрируют типы через DeferredRegister.register с текстовым ключом (только Origins/Apoli)
    registry_classes = find_classes(lambda d, n: b'DeferredRegister' in d and b'register' in d
                                    and n.startswith(('io/github/edwinmindcraft/', 'io/github/apace100/')))
    disassemble(registry_classes)
    def dr_of_method(cls, instrs):
        """DeferredRegister, с которым работает метод (первый getstatic …DeferredRegister; в теле)."""
        for op, comment in instrs:
            if op == 'getstatic' and comment.endswith('DeferredRegister;'):
                ref = comment[len('Field '):].rsplit(':', 1)[0]
                # поле собственного класса javap печатает без имени класса — добавляем класс реестра
                return ref if '.' in ref else cls + '.' + ref
        return None

    registers, field_owners = {}, set()
    for cls in registry_classes:
        methods, boot = cache[cls]
        order = (['<clinit>'] if '<clinit>' in methods else []) + [m for m in methods if m != '<clinit>']
        for mname in order:  # регистрации бывают и в <clinit>, и в отдельном методе (OriginRegisters.register)
            last_field, last_key, last_indy = None, None, None
            instrs = methods[mname]
            for i, (op, comment) in enumerate(instrs):
                cal = callee(comment)
                if op == 'getstatic' and comment.endswith('DeferredRegister;'):
                    last_field = dr_of_method(cls, [('', comment)])
                elif op.startswith('ldc') and comment.startswith('String ') and last_key is None and last_indy is None:
                    last_key = comment[len('String '):]  # первая строка после прошлой регистрации — ключ типа
                elif op == 'invokedynamic' and last_key is not None:
                    idx = indy_index(comment)
                    last_indy = boot.get(idx) if idx is not None else None
                elif op == 'invokevirtual' and '.register:' in comment and last_key and last_indy:
                    last_field = last_field or dr_of_method(cls, methods.get('<clinit>', []))
                    if last_field:
                        registers.setdefault(cls, []).append((last_field, last_key, last_indy))
                        field_owners.add(last_field.rsplit('.', 1)[0])
                    else:
                        print('нет реестра у регистрации %s(%r) — пропуск' % (short(cls), last_key))
                    last_key, last_indy = None, None
                elif op == 'invokestatic' and cal and cal[0] == cls and cal[1] == 'of' and last_key:
                    last_key = None  # of(«and») — общие типы, они внесены в индекс вручную (MetaFactories)
                elif (op == 'invokestatic' and cal and cal[0] == cls and last_key and cal[1] != 'of'
                      and cal[2].startswith('(Ljava/lang/String;')):
                    # помощник реестра: register("tamed", предикат), registerFloat("brightness", …),
                    # register("entity_type", MapCodec, …) — поле и форму ищем по стеку и телу помощника
                    helper = cal[1]
                    # реестр — в теле помощника или того, кому он переадресует (registerLiving → register)
                    field = dr_of_method(cls, methods.get(helper, [])) or next(
                        (dr_of_method(cls, ins) for mn, ins in methods.items() if mn.startswith(helper[:8])), None)
                    if field is None:
                        print('нет реестра у помощника %s.%s(%r) — пропуск' % (short(cls), helper, last_key))
                        last_key, last_indy = None, None
                        continue
                    items = [a for a in keys_of(instrs, None, stop=i) if a[0] == 'key']
                    params = re.findall(r'L[^;]+;', cal[2])
                    if 'Ljava/util/function/Supplier;' in params:  # register("power_active", () -> new Xxx(…))
                        impl = last_indy or ('helper', cls, helper)
                    elif 'Ljava/util/function/Function;' in params:  # registerInt / registerFloat: сравнение числа
                        num = 'INT' if 'Int' in helper else 'FLOAT'
                        impl = ('keys', [(True, ('codec', 'com/mojang/serialization/Codec', 'STRING', frozenset()), 'comparison'),
                                         (True, ('codec', 'io/github/edwinmindcraft/calio/api/network/CalioCodecHelper', num, frozenset()),
                                          'compare_to')])
                    elif 'Ljava/util/function/Predicate;' in params:  # register("tamed", predicate): без полей
                        impl = None
                    else:  # register("entity_type", ENTITY_TYPE.fieldOf("entity_type"), …): одно поле
                        impl = ('keys', [(a[1], a[2], a[3]) for a in items]) if items else ('helper', cls, helper)
                    registers.setdefault(cls, []).append((field, last_key, impl))
                    field_owners.add(field.rsplit('.', 1)[0])
                    if TRACE:
                        print('регистрация %s.%s(%r): %s' % (short(cls), helper, last_key, impl))
                    last_key, last_indy = None, None
    # неймспейс каждого реестра: DeferredRegister.create(…, "modid") в классе-владельце поля
    disassemble(sorted(field_owners))
    ns_of_field = {}
    for cls in field_owners:
        last_str = None
        for op, comment in cache[cls][0].get('<clinit>', []):
            if op.startswith('ldc') and comment.startswith('String '):
                last_str = comment[len('String '):]
            elif op == 'putstatic' and comment.startswith('Field '):
                ns_of_field[comment[len('Field '):].rsplit(':', 1)[0]] = last_str

    types, records, pending, queued, requeued, registries = {}, {}, [], set(), {}, {}

    def add_type(tid, reg, spec):
        """Тип в реестре. Один идентификатор бывает зарегистрирован в нескольких реестрах (execute_command —
        действие и над сущностью, и над блоком), поэтому типы хранятся списком по реестрам."""
        types.setdefault(tid, []).append({'reg': reg, 'form': spec})
        registries.setdefault(reg, []).append(tid)

    def want(cls, field):
        key = (cls, field)
        if cls and field and key not in queued and field not in records.get(cls, {}):
            queued.add(key)
            pending.append(key)

    def requeue(cls, field):
        """Вернуть поле в очередь, когда его источник ещё не готов; цепочка ожиданий конечна, поэтому не больше 8 раз."""
        n = requeued.get((cls, field), 0)
        if n < 8:
            requeued[(cls, field)] = n + 1
            pending.append((cls, field))

    def remember(cls, field, keys):
        """Запомнить форму поля и поставить в очередь вложенные записи."""
        records.setdefault(cls, {})[field] = keys
        for spec in keys.values():
            for node in nested_nodes(spec):
                want(node['record'], node['field'])

    def factory_shape(owner, name, seed):
        """Форма, которую собирает фабрика name класса owner (с текстовым аргументом seed или встроенный кодек «*»):
        (метка формы, поля или None, если встроенный кодек ещё не разобран)."""
        tag = '%s(%s)' % (name, seed) if seed is not None else '*'
        done = records.get(owner, {}).get(tag)
        if done is not None:
            return tag, done
        if seed is None:
            want(owner, '*')
            return tag, None
        if owner not in cache:
            disassemble([owner])
        done = keys_of(cache.get(owner, ({}, {}))[0].get(name, []), describe, seed=seed)
        remember(owner, tag, done)
        return tag, done

    def codec_fields(methods):
        """Статические поля-кодеки, которым <clinit> присваивает значение."""
        return sorted({c[len('Field '):].rsplit(':', 1)[0].rsplit('.', 1)[1] for op, c in methods.get('<clinit>', [])
                       if op == 'putstatic' and c.startswith('Field ') and is_codec_desc(c.rsplit(':', 1)[1])})

    def resolve(static):
        owner, name = static
        s = short(owner)
        if s == 'ConfiguredModifier':
            return {'modifier': True}  # ConfiguredModifier.CODEC = dispatch по «operation» внутри объекта, без «type»
        if s in DISPATCH or s == 'IModifierOperation':  # ModifierOperation.CODEC.dispatch("operation", …)
            return {'dispatch': DISPATCH.get(s, 'modifier')}
        if (owner.startswith(('com/mojang/', 'net/minecraft/')) or s.endswith(('Codec', 'CodecHelper', 'PowerReference', 'ResourceLocation',
                                                                  'LootItemConditionType', 'LootItemFunctionType',
                                                                  'SerializableDataTypes', 'ApoliDataTypes',
                                                                  'OverlayConfiguration$DrawMode', 'OverlayConfiguration$DrawPhase'))):
            return {'scalar': name}
        return {'record': owner, 'field': name}

    def describe(item):
        if not item:
            return None
        if item[0] == 'param':
            return {'param': item[1]}
        if item[0] == 'inline':
            return {'record': item[1], 'field': '*'}
        if item[0] == 'either':
            parts = [p for p in (describe(x) for x in item[1:3]) if p]
            return {'either': parts} if parts else None
        if item[0] == 'list':
            inner = describe(item[1])
            return {'list': inner} if inner else None
        if item[0] == 'altcodec':
            base = describe(item[1])
            return {'alt': base, 'single': item[2], 'plural': item[3]} if base else None
        if item[0] == 'sdata':
            t = item[1]
            if t in SDATA_DISPATCH:
                return {'dispatch': SDATA_DISPATCH[t]}
            if t in SDATA_RECORDS:
                return dict(SDATA_RECORDS[t])
            return {'scalar': t}
        spec = resolve((item[1], item[2]))
        return {'list': spec} if item[3] else spec

    def codec_statics(cls):
        """Кодеки (owner, поле), на которые ссылается класс (конструктор, статическая инициализация), по порядку."""
        out = []
        for instrs in cache.get(cls, ({}, {}))[0].values():
            for op, comment in instrs:
                if op == 'getstatic' and comment.startswith('Field '):
                    o, f, d = field_parts(comment)
                    if d in CODEC_DESCRIPTORS or (d.startswith('Lcom/mojang/serialization/') and d.endswith('Codec;')):
                        out.append((o, f))
        return out

    def schema_from_method(cls, mname, depth=0):
        """Чем задаётся форма типа, который создаётся в методе mname класса cls."""
        methods, boot = cache.get(cls, ({}, {}))
        instrs = methods.get(mname, [])
        for op, comment in instrs:  # (а) статический кодек — обычно класс конфигурации
            if op == 'getstatic' and comment.startswith('Field '):
                o, f, d = field_parts(comment)
                if (d in CODEC_DESCRIPTORS or (d.startswith('Lcom/mojang/serialization/') and d.endswith('Codec;'))) \
                        and 'record' in resolve((o, f)):
                    return {'record': o, 'field': f}
        for op, comment in instrs:  # (б) кодек собирает лямбда, переданная в конструктор (FloatEntityAction и т. п.)
            if op == 'invokedynamic':
                idx = indy_index(comment)
                impl = boot.get(idx) if idx is not None else None
                if impl and impl[0] == 'REF_invokeStatic' and impl[1] == cls:
                    k = keys_of(methods.get(impl[2], []), describe)
                    if k:
                        return {'keys': k}
        news = [(comment[len('class '):], i) for i, (op, comment) in enumerate(instrs) if op == 'new' and comment.startswith('class ')]
        if news:  # (в) создаётся класс: его кодек — статическое поле («record/field») или встроенный («*»)
            nc, pos = news[0]
            disassemble([nc])
            ctor = cache.get(nc, ({}, {}))[0].get(nc.replace('/', '.'))
            seed = None  # имя поля может передаваться конструктору текстом: new IntegerEntityAction(…, "duration")
            for op, comment in instrs[pos:]:
                if op.startswith('ldc') and comment.startswith('String '):
                    seed = comment[len('String '):]
                elif op == 'invokespecial' and callee(comment) and callee(comment)[1] == '<init>':
                    break
            k = keys_of(ctor, describe, seed=seed) if ctor else {}
            if k:
                return {'keys': k}
            refs = [r for r in codec_statics(nc) if 'record' in resolve(r)]
            if refs:
                return {'record': refs[0][0], 'field': refs[0][1]}
            return {'record': nc, 'field': '*'}
        if depth < 3:  # фабрики в других классах
            for i, (op, comment) in enumerate(instrs):
                if op != 'invokestatic':
                    continue
                o, n, d = callee(comment)
                if o == cls:
                    continue
                if nargs(d) == 0:  # (г) статическая фабрика без аргументов
                    disassemble([o])
                    s = schema_from_method(o, n, depth + 1)
                    if s:
                        return s
                elif nargs(d) in (1, 2) and i > 0 and instrs[i - 1][0].startswith('ldc') and instrs[i - 1][1].startswith('String '):
                    # (д) фабрика «одно поле»: FloatEntityAction.ofLiving(…, "amount") — имя поля передано аргументом;
                    #     кодек собирает сам метод, его лямбда или конструктор создаваемого класса
                    disassemble([o])
                    seed = instrs[i - 1][1][len('String '):]
                    om, ob = cache.get(o, ({}, {}))
                    k = keys_of(om.get(n, []), describe, seed=seed)
                    for c2, (oop, ocomment) in enumerate(om.get(n, [])):
                        if not k and oop == 'invokedynamic':
                            idx = indy_index(ocomment)
                            impl = ob.get(idx) if idx is not None else None
                            if impl and impl[0] == 'REF_invokeStatic' and impl[1] == o:
                                k = keys_of(om.get(impl[2], []), describe, seed=seed)
                        if not k and oop == 'new' and ocomment.startswith('class '):
                            k = keys_of(om.get(ocomment[len('class '):].rsplit('/', 1)[-1], []), describe, seed=seed)
                    for mn2, ins2 in om.items():  # конструктор класса с полем-параметром
                        if not k and mn2 == o.replace('/', '.'):
                            k = keys_of(ins2, describe, seed=seed)
                    if k:
                        return {'keys': k}
        return None

    for cls, entries in registers.items():
        methods, _ = cache[cls]
        for field, key, impl in entries:
            if cls.endswith('ArgumentTypes') or field.endswith('.ORIGINS'):
                continue  # типы аргументов команд и сама раса — не силы/действия/условия
            tid = '%s:%s' % (ns_of_field.get(field, 'origins'), key)
            reg = field.rsplit('.', 1)[1]
            if impl and impl[0] == 'helper':  # форма создаёт лямбда помощника: new XxxCondition(…) или фабрика
                hm, hb = cache.get(impl[1], ({}, {}))
                ref = None
                for hop, hcomment in hm.get(impl[2], []):
                    if hop == 'invokedynamic':
                        ref = hb.get(indy_index(hcomment))
                        break
                impl = ref or ('REF_invokeStatic', impl[1], impl[2])
            if impl and impl[0] == 'keys':  # register("entity_type", ENTITY_TYPE.fieldOf("entity_type"), …)
                s = {'keys': {name: {'req': req, **describe(base)} for req, base, name in impl[1] if describe(base)}}
                add_type(tid, reg, s)
                continue
            if not impl:
                add_type(tid, reg, {})
                continue
            if impl[0] != 'REF_invokeStatic':
                # ссылка на конструктор (XxxPower::new, XxxAction::new): форма — в самом классе,
                # а если её там нет (вложенная запись Impl интерфейса) — во внешнем классе
                disassemble([impl[1]])
                refs = [r for r in codec_statics(impl[1]) if 'record' in resolve(r)]
                if not refs and '$' in impl[1]:
                    disassemble([impl[1].split('$')[0]])
                    refs = [r for r in codec_statics(impl[1].split('$')[0]) if 'record' in resolve(r)]
                s = {'record': refs[0][0], 'field': refs[0][1]} if refs else {'record': impl[1], 'field': '*'}
            else:
                s = schema_from_method(cls, impl[2])
                if not s and impl[1] != cls:
                    disassemble([impl[1]])
                    s = schema_from_method(impl[1], impl[2])
            s = s or {}
            if 'keys' in s and list(s['keys']) == ['@alias']:  # весь кодек — поле другой записи
                s = dict(s['keys']['@alias'])
            if '/common/modifier/' in s.get('record', ''):  # поля любой операции модификатора — общая запись ModifierData
                s = {'record': 'io/github/edwinmindcraft/apoli/api/power/ModifierData', 'field': 'CODEC'}
            if tid == 'apoli:multiple':  # формат задаёт MultipleMapCodec: каждый ключ, кроме общих полей силы, — сила
                s = {'keys': {'@power_map': True}}
            s = s or {}
            add_type(tid, reg, s)
            if 'record' in s:
                want(s['record'], s['field'])
            for per in ([s['keys']] if 'keys' in s else []):
                for spec in per.values():
                    for node in nested_nodes(spec):
                        want(node['record'], node['field'])

    # общие («мета») типы действий и условий — MetaFactories.defineMetaActions / defineMetaConditions: своя форма
    # на каждый реестр; поля — из классов конфигураций (ExecuteMultiple, Chance, IfElse, IfElseList, Choice, Delay, Side,
    # Constant). Элементы if_else_list и choice — тоже записи, по одной на реестр действий.
    def d(reg):
        return {'dispatch': reg}
    META_CONDITIONS = {
        'constant': {'value': {'req': True, 'scalar': 'BOOL'}},
        'and': {'conditions': {'req': True, 'list': d('C')}},
        'or': {'conditions': {'req': True, 'list': d('C')}},
    }
    ACTION_REGISTRIES = (('ENTITY_ACTIONS', 'entity_action', 'entity_condition'),
                         ('BIENTITY_ACTIONS', 'bientity_action', 'bientity_condition'),
                         ('BLOCK_ACTIONS', 'block_action', 'block_condition'),
                         ('ITEM_ACTIONS', 'item_action', 'item_condition'))
    CONDITION_REGISTRIES = (('ENTITY_CONDITIONS', 'entity_condition'), ('BIENTITY_CONDITIONS', 'bientity_condition'),
                            ('BLOCK_CONDITIONS', 'block_condition'), ('ITEM_CONDITIONS', 'item_condition'),
                            ('FLUID_CONDITIONS', 'fluid_condition'), ('BIOME_CONDITIONS', 'biome_condition'),
                            ('DAMAGE_CONDITIONS', 'damage_condition'))
    for reg, act, cond in ACTION_REGISTRIES:
        records['apoli:meta:if_else@' + act] = {'*': {'condition': {'req': True, **d(cond)}, 'action': {'req': True, **d(act)}}}
        records['apoli:meta:weighted_action@' + act] = {'*': {'element': {'req': True, **d(act)},
                                                               'weight': {'req': False, 'scalar': 'INT'}}}
        meta_actions = {
            'and': {'actions': {'req': True, 'list': d(act)}},
            'chance': {'action': {'req': True, **d(act)}, 'chance': {'req': True, 'scalar': 'FLOAT'}},
            'if_else': {'condition': {'req': True, **d(cond)}, 'if_action': {'req': True, **d(act)},
                        'else_action': {'req': False, **d(act)}},
            'if_else_list': {'actions': {'req': True, 'list': {'record': 'apoli:meta:if_else@' + act, 'field': '*'}}},
            'choice': {'actions': {'req': True, 'list': {'record': 'apoli:meta:weighted_action@' + act, 'field': '*'}}},
            'delay': {'action': {'req': True, **d(act)}, 'ticks': {'req': True, 'scalar': 'INT'}},
            'side': {'action': {'req': True, **d(act)}, 'side': {'req': True, 'scalar': 'SIDE'}},
            'nothing': {},
        }
        for name, spec in meta_actions.items():
            add_type('apoli:' + name, reg, {'keys': spec})
    for reg, cond in CONDITION_REGISTRIES:
        for name, spec in META_CONDITIONS.items():
            add_type('apoli:' + name, reg, {'keys': {k: {**v, 'list': d(cond)} if 'list' in v else v for k, v in spec.items()}})
    # тип, зарегистрированный не по шаблону «ldc-строка → DeferredRegister.register» — вручную по исходникам мода
    # (puffish_skills_origins 0.2.1: UnlockCategoryPower — Identifier.CODEC.fieldOf("category"))
    add_type('puffish_skills_origins:unlock_category', 'POWER_FACTORIES',
             {'keys': {'category': {'req': True, 'scalar': 'IDENTIFIER'}}})

    # записи, заданные вручную по исходникам (их кодеки собираются не через instance.group или читают Gson напрямую):
    # экземпляр статусного эффекта (Calio SerializationHelper.readStatusEffect), элементы if_else_list и choice
    records['calio/StatusEffectInstance'] = {'*': {
        'effect': {'req': True, 'scalar': 'IDENTIFIER'}, 'duration': {'req': False, 'scalar': 'INT'},
        'amplifier': {'req': False, 'scalar': 'INT'}, 'is_ambient': {'req': False, 'scalar': 'BOOL'},
        'show_particles': {'req': False, 'scalar': 'BOOL'}, 'show_icon': {'req': False, 'scalar': 'BOOL'}}}

    # 2) поля конфигураций, пока не исчерпываются вложенные
    guard = 0
    while pending and guard < 20000:
        guard += 1
        cls, field = pending.pop(0)
        methods, boot = cache.get(cls, ({}, {}))
        result = {}
        if field in methods and field != '<clinit>':  # форма — в методе-фабрике
            k = keys_of(methods[field], describe)
            if k:
                result[field] = k
        outer = cls.split('$')[0]
        if not result and field != '*' and outer != cls and (disassemble([outer]) or True) \
                and field in codec_fields(cache.get(outer, ({}, {}))[0]):
            # вложенная запись (Xxx$Impl) ссылается на кодек внешнего класса — берём его форму
            done = records.get(outer, {}).get(field)
            if TRACE:
                print('alias %s.%s: внешняя форма %s' % (short(cls), field, 'готова' if done is not None else 'ждёт'))
            if done is not None:
                result[field] = done
            else:
                want(outer, field)
                requeue(cls, field)
                continue
        if not result and field == '*':  # встроенный кодек: запись собирает метод класса (конструктор, фабрика),
            for mname, instrs in methods.items():  # либо статическое поле (CODEC / MAP_CODEC), либо конструктор родителя
                if mname != '<clinit>':
                    k = keys_of(instrs, describe)
                    if k and not ('@scalar' in k and len(k) == 1):  # «весь кодек — скаляр» не считается формой
                        result = {'*': k}
                        break
            if not result:
                done = [records[cls][f] for f in codec_fields(methods) if records.get(cls, {}).get(f)]
                if done:
                    result = {'*': done[0]}
                elif codec_fields(methods) and (cls, '*') not in requeued:  # поля ещё не обработаны — вернуться после них
                    for f in codec_fields(methods):
                        want(cls, f)
                    requeue(cls, '*')
                    continue
            if not result:  # поле передаётся в конструктор родителя — кодек собирает родитель
                supers = sorted({callee(c)[0] for ins in methods.values() for op, c in ins if op == 'invokespecial' and callee(c)[1] == '<init>'})
                if supers:
                    disassemble(supers)
                    for sup in supers:
                        for mname, instrs in cache.get(sup, ({}, {}))[0].items():
                            if mname == sup.replace('/', '.'):
                                k = keys_of(instrs, describe)
                                if k:
                                    result = {'*': k}
                                    break
                        if result:
                            break
        if not result and field != '*':  # статическое поле: его инициализирует лямбда, фабрика или другое поле (класса)
            last_indy, last_lambda, last_str, source, either, factory = None, None, None, None, None, None
            gets = []  # кодеки, прочитанные с последнего присваивания
            for op, comment in methods.get('<clinit>', []):
                cal = callee(comment)
                if op == 'getstatic' and comment.startswith('Field ') and is_codec_desc(comment.rsplit(':', 1)[-1]):
                    gets.append(tuple(comment[len('Field '):].rsplit(':', 1)[0].rsplit('.', 1)))
                elif op == 'invokedynamic':
                    idx = indy_index(comment)
                    last_indy = boot.get(idx) if idx is not None else None
                elif op.startswith('ldc') and comment.startswith('String '):
                    last_str = comment[len('String '):]
                elif cal is not None:
                    owner, name, desc = cal
                    last_lambda = name if name.startswith('lambda$') else None
                    if name == 'either' and len(gets) >= 2:  # CODEC = Codec.either(A.CODEC, Codec.STRING)
                        either = gets[-2:]
                    elif (desc.rsplit(')', 1)[1].endswith(('Codec;', 'Decoder;')) and owner.startswith('io/github/')
                          and short(owner) not in ('CalioCodecHelper', 'SerializableDataTypes', 'ApoliDataTypes')):
                        factory = (owner, name, last_str)  # CODEC = ListConfiguration.modifierCodec("modifier")
                    last_str = None
                elif op == 'putstatic' and comment.startswith('Field ') and is_codec_desc(comment.rsplit(':', 1)[-1]):
                    name = comment[len('Field '):].rsplit(':', 1)[0].rsplit('.', 1)[1]
                    if name == field:
                        if last_indy and last_indy[0] == 'REF_invokeStatic' and last_indy[2].startswith('lambda$'):
                            source = ('method', last_indy[2])
                        elif either:
                            source = ('either', either)
                        elif factory:
                            source = ('factory', factory)
                        elif gets:  # CODEC = OTHER.codec() — возможно, поле другого класса
                            source = ('field', gets[-1])
                        elif last_lambda:
                            source = ('method', last_lambda)
                        break
                    last_indy, last_lambda, either, gets, factory = None, None, None, [], None
            if source:
                kind, ref = source
                if kind == 'either':
                    result[field] = {'@either': [resolve(r) for r in ref]}
                elif kind == 'factory':
                    tag, k = factory_shape(*ref)
                    if k is None:  # источник ещё не обработан — вернуться к полю после него (пустым не запоминать)
                        requeue(cls, field)
                        continue
                    result[field] = k
                else:
                    owner, name = (cls, ref) if kind == 'method' else ref
                    if kind == 'method' and ref in methods:
                        k = keys_of(methods[ref], describe)
                        if k:
                            result[field] = k
                    elif name in records.get(owner, {}):
                        result[field] = records[owner][name]
                    else:  # источник ещё не обработан — вернуться к полю после него (пустым не запоминать)
                        want(owner, name)
                        requeue(cls, field)
                        continue
            if not result:
                for instrs in methods.values():  # поле инициализируется в методе-фабрике
                    for op, comment in instrs:
                        if op == 'putstatic' and comment.startswith('Field ') and comment.rsplit(':', 1)[0].rsplit('.', 1)[1] == field:
                            k = keys_of(instrs, describe)
                            if k:
                                result[field] = k
                            break
                    if result:
                        break
        if not result:
            merged = {}  # устаревший формат Calio SerializableData
            for instrs in methods.values():
                merged.update(sdata_keys(instrs))
            if merged:
                result = {'*' if field == '*' else field: merged}
        if not result and field != '*' and '*' not in methods:
            merged = {}
            for instrs in methods.values():
                merged.update(sdata_keys(instrs))
            if merged:
                result = {field: merged}
        # пустой результат тоже запоминаем: форма известна, полей не найдено (проверка таких мест мягкая)
        for f, per in list(result.items()):  # весь кодек — ссылка на поле другой записи: взять его поля
            if '@alias' in per:
                spec = per['@alias']
                done = records.get(spec['record'], {}).get(spec['field'])
                if done is not None:
                    result[f] = done
                else:
                    want(spec['record'], spec['field'])
                    result = {}
                    requeue(cls, field)
                    break
        inline = [(f, per['@inline']) for f, per in result.items() if '@inline' in per]
        for f, info in inline:  # фабрика класса: её собственные поля + записи, переданные при вызове
            tag, star = factory_shape(info['cls'], info.get('method'), info.get('seed'))
            if star is None:  # встроенный кодек класса ещё не разобран — вернуться к полю после него
                requeue(cls, field)
                continue
            merged = {}
            for k, v in star.items():
                if k.startswith('@flatten:'):
                    i = int(k.split(':')[1])
                    if i < len(info['extra']):
                        merged.update(info['extra'][i])
                elif not k.startswith('@flatten'):
                    merged[k] = v
            result = {f: merged}
        records.setdefault(cls, {})[field] = result.get(field, result.get('*', {}))
        if TRACE:
            print('store %s.%s: %d полей' % (short(cls), field, len(records[cls][field])))
        for per in result.values():
            for spec in per.values():
                for node in nested_nodes(spec):
                    want(node['record'], node['field'])
        if pending:
            disassemble([c for c, _ in pending])

    # block_collision: имена «offset_x/y/z» собираются конкатенацией («offset_» + ось) — из байткода не видны
    bcc = records.setdefault('io/github/edwinmindcraft/apoli/common/condition/configuration/BlockCollisionConfiguration', {})
    for field_name in ('CODEC', 'MAP_CODEC'):
        if field_name in bcc:
            for axis in 'xyz':
                bcc[field_name].setdefault('offset_' + axis, {'req': False, 'scalar': 'DOUBLE'})
    index = {'source': [p.name for p in all_jars], 'types': types, 'records': records, 'registries': registries}
    if OUT.exists():  # звуки ванили (--sounds) в индекс добавляются отдельно — при пересборке не теряем
        try:
            old = json.loads(OUT.read_text(encoding='utf-8'))
            for key in ('sounds', 'sounds_source'):
                if old.get(key):
                    index[key] = old[key]
        except (ValueError, OSError):
            pass
    OUT.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')  # LF: файл в репозитории
    empty = sorted('%s@%s' % (t, e['reg']) for t, per in types.items() for e in per if not e['form'])
    print('типов: %d (регистраций %d), классов конфигураций: %d, классов-реестров: %d'
          % (len(types), sum(len(v) for v in types.values()), len(records), len(registers)))
    print('типы без найденной формы (%d): %s' % (len(empty), ', '.join(empty[:40])))
    nokeys = sorted('%s.%s' % (short(c), f) for c, per in records.items() for f, v in per.items() if not v)
    print('формы без разобранных полей: %d' % len(nokeys))
    if nokeys:
        print('  ' + ', '.join(nokeys[:90]))


def vanilla_sounds(jar_path):
    """Имена звуков, зарегистрированных ванилью, — строковые константы класса SoundEvents (его же читает игра при /reload:
    звук, которого там нет, Apoli не загрузит — «will only be partially loaded», поймано на стенде 30.12: entity.wolf_growl).
    Пул констант читается прямо из .class, без javap: тег 1 — Utf8."""
    import struct
    with zipfile.ZipFile(jar_path) as z:
        data = z.read('net/minecraft/sounds/SoundEvents.class')
    count = struct.unpack_from('>H', data, 8)[0]
    i, slot, found = 10, 1, set()
    while slot < count:
        tag = data[i]
        if tag == 1:
            size = struct.unpack_from('>H', data, i + 1)[0]
            text = data[i + 3:i + 3 + size].decode('utf-8', 'replace')
            if SOUND_ID.match(text):
                found.add(text)
            i += 3 + size
        else:
            i += {3: 5, 4: 5, 5: 9, 6: 9, 7: 3, 8: 3, 9: 5, 10: 5, 11: 5, 12: 5, 14: 5, 15: 4, 16: 3, 17: 5, 18: 5, 19: 3, 20: 3}[tag]
        slot += 2 if tag in (5, 6) else 1
    return found


def add_sounds(jar_path):
    """--sounds <jar сервера Minecraft>: добавить в готовый индекс список звуков ванили (для validate_origins.py)."""
    sounds = vanilla_sounds(jar_path)
    if not sounds:
        raise SystemExit('в %s нет net/minecraft/sounds/SoundEvents.class' % jar_path)
    index = json.loads(OUT.read_text(encoding='utf-8'))
    index['sounds'] = sorted(sounds)
    index['sounds_source'] = Path(jar_path).name
    OUT.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    print('звуков ванили: %d (из %s); примеры: %s' % (len(sounds), index['sounds_source'],
          ', '.join(s for s in sorted(sounds) if s.startswith('entity.wolf.'))))


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == '--sounds' and SAFE_ARG.match(sys.argv[2]):
        add_sounds(sys.argv[2])
    elif len(sys.argv) > 1:  # аргументов нет — только пересборка индекса; описание по --help
        print(__doc__)
        sys.exit(0 if '--help' in sys.argv else 2)
    else:
        main()
