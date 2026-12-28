"""AP246 cross-appearance whole-timeline + effect clone (single-coin minimum).

Replaces one target coin with the donor appearance's entire timeline (body,
camera, sound, voice and effect tracks).  The timeline closure and the effect
subtrees resolved through the donor PlayableDirector are cloned into the
target bundle under fresh content-hash PathIDs; identical Shader/Material/
Texture2D/Sprite (and byte-identical Mesh) objects already present in the
target are reused instead of written again.

The target PlayableDirector keeps its existing entries and gains the donor's
exposed reference names plus scene bindings for the cloned tracks (body tracks
bind to the target's own Animator, effect tracks to their cloned Animator).  Effect root
transforms are parented to the target appearance's DefaultEffectPivot and
registered in its m_Children while keeping the donor's local position, rotation
and scale.  When donor and target body orientation parity differs (body_rig
sign), body animation sprite references are rewritten to horizontally mirrored
standalone sprites/textures and effect root transforms are horizontally
mirrored.  The target coin's motionList timeline reference is rewritten by the
caller's record set; the target AssetBundle record is left untouched when all
cloned MonoBehaviour scripts are already preloaded by the target appearance,
and otherwise prepends any missing MonoScript references to a new preload slice
for that appearance so Unity resolves them before deserializing MonoBehaviours.

All valid appearance forms, built-in story appearances and imported MOD
appearances are accepted as donors (see coin_actions.fx_source_allowed);
split-track aliases still require an explicit action source.
"""
import base64
import hashlib
import json
import math
import re
import struct
import zlib
from collections import Counter
from copy import copy, deepcopy
from pathlib import Path
from types import SimpleNamespace

import coin_battle as b
import coin_timeline as tl

need = b.need
local = b.local


def _ref_pid(ref):
    """Lenient PPtr path id for fields that may legally be null."""
    return int(ref.get('m_PathID', 0) or 0) if isinstance(ref, dict) else 0

# Per-timeline closure ceiling independent of target reuse; the delivered
# record count is additionally bounded by coin_battle.MAX_RECORDS (8192).
MAX_OBJECTS = 1200
ANIMATION_TRACK = ('Unity.Timeline', 'UnityEngine.Timeline', 'AnimationTrack')
PIVOT_NAME = '[Transform]DefaultEffectPivot'
MARKER = 'MOS_FXCLONE:'
INLINE_MARKER = 'MOS_FXINLINE:'

ALLOWED = frozenset((
    'Texture2D', 'Sprite', 'Mesh', 'Material', 'Shader', 'AnimationClip',
    'AnimatorController', 'MonoBehaviour', 'MonoScript', 'GameObject', 'Transform',
    'RectTransform', 'ParticleSystem', 'ParticleSystemRenderer', 'MeshFilter',
    'MeshRenderer', 'SortingGroup', 'Animator', 'SpriteAtlas'))
INLINE_ALLOWED = ALLOWED - {'MonoBehaviour', 'MonoScript'}
TYPE_META_NAME = '__carra2_types.json'
TYPE_META_MAX_BYTES = 8 * 1024 * 1024
MAX_META_FILES = 16
MAX_META_TYPES = 4096
MAX_META_SCRIPT_TYPES = 8192
MAX_META_EXTERNALS = 1024


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _hex_bytes(value):
    return bytes.fromhex(value) if value else b''


def _hex_or_none(value):
    return bytes(value).hex() if value else None


def _dump_type_tree(node, version, endian):
    if node is None:
        return None
    from UnityPy.streams import EndianBinaryWriter
    writer = EndianBinaryWriter(endian=endian)
    node.dump_blob(writer, version)
    return base64.b64encode(writer.bytes).decode('ascii')


def _type_descriptor(serialized_type, index, version, endian, script_type_index=None):
    return {
        'index': int(index),
        'class_id': int(serialized_type.class_id),
        'is_stripped_type': bool(serialized_type.is_stripped_type),
        'script_type_index': int(serialized_type.script_type_index
                                  if script_type_index is None else script_type_index),
        'script_id': _hex_or_none(serialized_type.script_id),
        'old_type_hash': _hex_or_none(serialized_type.old_type_hash),
        'type_dependencies': (list(serialized_type.type_dependencies)
                              if serialized_type.type_dependencies else None),
        'tree': _dump_type_tree(serialized_type.node, version, endian),
    }


def _serialized_type_signature(serialized_type):
    return (
        int(serialized_type.class_id),
        bool(serialized_type.is_stripped_type),
        int(serialized_type.script_type_index),
        bytes(serialized_type.script_id) if serialized_type.script_id else b'',
        bytes(serialized_type.old_type_hash) if serialized_type.old_type_hash else b'',
        tuple(serialized_type.type_dependencies or ()),
    )


def _descriptor_signature(desc):
    return (
        desc['class_id'],
        desc['is_stripped_type'],
        desc['script_type_index'],
        _hex_bytes(desc.get('script_id')),
        _hex_bytes(desc.get('old_type_hash')),
        tuple(desc.get('type_dependencies') or ()),
    )


def _script_type_pairs(assets_file):
    return [[int(item.local_serialized_file_index), int(item.local_identifier_in_file)]
            for item in assets_file.script_types]


def _external_descriptors(assets_file):
    return [{
        'path': item.path,
        'temp_empty': item.temp_empty,
        'guid': _hex_or_none(item.guid),
        'type': item.type,
    } for item in assets_file.externals]


def _encode_type_meta(meta):
    return json.dumps(meta, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def _type_meta_for(s):
    state = getattr(s, '_fx_new_type_state', None)
    if not state or not (state.get('defs') or state.get('externals')):
        return None
    assets_file = state['af']
    version = assets_file.header.version
    endian = assets_file.reader.endian
    types = [_type_descriptor(item, index, version, endian)
             for index, item in enumerate(assets_file.types)]
    types.extend(deepcopy(state['defs']))
    entry = {
        'name': assets_file.name,
        'version': version,
        'endian': endian,
        'type_tree': bool(assets_file._enable_type_tree),
        'types': types,
        'script_types': _script_type_pairs(assets_file) + [
            [int(row[0]), int(row[1])] for row in state['script_types']],
        'externals': _external_descriptors(assets_file) + [
            deepcopy(item) for item in state.get('externals', [])],
    }
    return {'format': 1, 'files': [entry]}


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def _valid_hex_field(value, why, max_chars=512):
    need(value is None or (isinstance(value, str) and 0 < len(value) <= max_chars
                           and len(value) % 2 == 0
                           and re.fullmatch(r'[0-9a-fA-F]+', value) is not None), why)


def _validate_type_meta_shape(meta, why):
    need(isinstance(meta, dict) and set(meta) == {'format', 'files'}, why)
    need(type(meta['format']) is int and meta['format'] == 1, why)
    files = meta['files']
    need(isinstance(files, list) and 0 < len(files) <= MAX_META_FILES, why)
    names = set()
    for entry in files:
        need(isinstance(entry, dict) and set(entry) == {
            'name', 'version', 'endian', 'type_tree', 'types',
            'script_types', 'externals'}, why)
        name = entry['name']
        need(isinstance(name, str) and 0 < len(name) <= 256 and name not in names
             and '/' not in name and '\\' not in name and name not in ('.', '..'), why)
        names.add(name)
        need(type(entry['version']) is int and 0 < entry['version'] < 100, why)
        need(entry['endian'] in ('<', '>'), why)
        need(isinstance(entry['type_tree'], bool), why)
        types = entry['types']
        need(isinstance(types, list) and 0 < len(types) <= MAX_META_TYPES, why)
        for index, desc in enumerate(types):
            need(isinstance(desc, dict) and set(desc) == {
                'index', 'class_id', 'is_stripped_type', 'script_type_index',
                'script_id', 'old_type_hash', 'type_dependencies', 'tree'}, why)
            need(type(desc['index']) is int and desc['index'] == index, why)
            need(type(desc['class_id']) is int
                 and -2147483648 <= desc['class_id'] <= 2147483647, why)
            need(isinstance(desc['is_stripped_type'], bool), why)
            need(type(desc['script_type_index']) is int
                 and -32768 <= desc['script_type_index'] <= 32767, why)
            _valid_hex_field(desc['script_id'], why)
            _valid_hex_field(desc['old_type_hash'], why)
            deps = desc['type_dependencies']
            need(deps is None or (isinstance(deps, list) and len(deps) <= 1024 and all(
                type(item) is int and -2147483648 <= item <= 2147483647 for item in deps)), why)
            tree = desc['tree']
            need(tree is None or (isinstance(tree, str) and 0 < len(tree) <= TYPE_META_MAX_BYTES), why)
            if tree is not None:
                try:
                    decoded = base64.b64decode(tree, validate=True)
                except Exception:
                    raise ValueError(why)
                need(0 < len(decoded) <= TYPE_META_MAX_BYTES, why)
        externals = entry['externals']
        need(isinstance(externals, list) and len(externals) <= MAX_META_EXTERNALS, why)
        for ext in externals:
            need(isinstance(ext, dict) and set(ext) == {'path', 'temp_empty', 'guid', 'type'}, why)
            need(ext['path'] is None or (isinstance(ext['path'], str) and len(ext['path']) <= 4096), why)
            need(isinstance(ext['temp_empty'], (str, int)) and not isinstance(ext['temp_empty'], bool), why)
            _valid_hex_field(ext['guid'], why)
            need(type(ext['type']) is int and 0 <= ext['type'] <= 2147483647, why)
        scripts = entry['script_types']
        need(isinstance(scripts, list) and len(scripts) <= MAX_META_SCRIPT_TYPES, why)
        for row in scripts:
            need(isinstance(row, list) and len(row) == 2
                 and all(type(item) is int and not isinstance(item, bool) for item in row), why)
            need(0 <= row[0] <= len(externals), why)
            need(-9223372036854775808 <= row[1] <= 9223372036854775807, why)


def decode_type_meta(raw, why='Carra2 类型表无效'):
    need(isinstance(raw, (bytes, bytearray)) and 0 < len(raw) <= TYPE_META_MAX_BYTES, why)
    try:
        meta = json.loads(bytes(raw).decode('utf-8'), object_pairs_hook=_unique_json_object)
    except (UnicodeDecodeError, ValueError, TypeError):
        raise ValueError(why)
    _validate_type_meta_shape(meta, why)
    return meta


def validate_type_meta(meta, s, why):
    _validate_type_meta_shape(meta, why)
    stock_sf = s.env.assets[0]
    stock_types = list(stock_sf.types)
    stock_len = len(stock_types)
    need(len(meta['files']) == 1, why)
    entry = meta['files'][0]
    need(entry['name'] == stock_sf.name, why)
    version = stock_sf.header.version
    endian = stock_sf.reader.endian
    need(entry['version'] == version and entry['endian'] == endian
         and entry['type_tree'] == bool(stock_sf._enable_type_tree), why)
    need(len(entry['types']) >= stock_len, why)
    for index, serialized_type in enumerate(stock_types):
        expected = _type_descriptor(serialized_type, index, version, endian)
        need(entry['types'][index] == expected, why)
    stock_scripts = _script_type_pairs(stock_sf)
    scripts = entry['script_types']
    need(scripts[:len(stock_scripts)] == stock_scripts, why)
    stock_script_set = {tuple(row) for row in stock_scripts}
    extra_scripts = [tuple(row) for row in scripts[len(stock_scripts):]]
    need(len(set(extra_scripts)) == len(extra_scripts)
         and not (set(extra_scripts) & stock_script_set), why)
    stock_ext = _external_descriptors(stock_sf)
    externals = entry['externals']
    need(len(externals) >= len(stock_ext)
         and externals[:len(stock_ext)] == stock_ext, why)
    for ext in externals[len(stock_ext):]:
        need(_external_token_from_desc(ext) is not None
             and _external_token_from_desc(ext).startswith('builtin:'), why)
        need(ext['type'] == 0, why)
    refs = target_script_refs(s)
    allowed = set()
    for ref in refs.values():
        if (isinstance(ref, dict) and type(ref.get('m_FileID')) is int
                and type(ref.get('m_PathID')) is int and ref.get('m_PathID')):
            allowed.add((ref['m_FileID'], ref['m_PathID']))
    # A donor-embedded MonoScript cloned into the target bundle is referenced
    # locally as [0, new_monoscript_path_id] in script_types.
    for row in scripts[len(stock_scripts):]:
        if row[0] == 0 and row[1]:
            allowed.add((0, row[1]))
    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
    from UnityPy.streams import EndianBinaryReader
    signatures = {index: _serialized_type_signature(serialized_type)
                  for index, serialized_type in enumerate(stock_types)}
    shapes = {}
    for index in range(stock_len, len(entry['types'])):
        desc = entry['types'][index]
        need(desc['tree'] is not None, why)
        if desc['class_id'] == 114:
            slot = desc['script_type_index']
            need(0 <= slot < len(scripts), why)
            need(tuple(scripts[slot]) in allowed, why)
            need(version < 16 or desc['script_id'], why)
            need(version < 13 or desc['old_type_hash'], why)
        elif desc['class_id'] == 115:
            # MonoScript (Unity class 115) carries no script binding itself;
            # it exists only to host an inline script reference for added
            # MonoBehaviours whose class is not in the target's script bundle.
            need(desc['script_type_index'] == -1 and not desc['script_id'], why)
            need(not desc['is_stripped_type'], why)
            need(version < 13 or desc['old_type_hash'], why)
        else:
            need(False, why)
        try:
            node = TypeTreeNode.parse_blob(EndianBinaryReader(
                base64.b64decode(desc['tree'], validate=True), endian), version)
            shape = _type_shape(node)
        except Exception:
            raise ValueError(why)
        need(shape is not None, why)
        signature = _descriptor_signature(desc)
        need(signature not in signatures.values(), why)
        signatures[index] = signature
        shapes[index] = shape
    return {
        'entry': entry,
        'stock_len': stock_len,
        'type_count': len(entry['types']),
        'signatures': signatures,
        'shapes': shapes,
        'script_types': scripts,
        'externals': entry['externals'],
    }


def _allocate_target_type(target, target_obj, source_type, class_key, script_ref=None):
    assets_file = target_obj.assets_file
    stock_types = assets_file.types
    version = assets_file.header.version
    endian = assets_file.reader.endian
    source_shape = _type_shape(source_type.nodes)
    need(source_shape is not None, '目标包缺少可还原的类型结构')
    if script_ref is None:
        need(class_key in target_classes(target), '来源脚本类在目标包缺失')
        ref = target_script_refs(target).get(class_key)
    else:
        ref = script_ref
    need(isinstance(ref, dict) and type(ref.get('m_FileID')) is int
         and type(ref.get('m_PathID')) is int and ref.get('m_PathID'),
         '来源脚本类在目标包缺失')
    state = getattr(target, '_fx_new_type_state', None)
    if state is None:
        state = {'af': assets_file, 'defs': [], 'slots': {}, 'script_types': []}
        target._fx_new_type_state = state
    else:
        need(state['af'] is assets_file, '目标序列化文件已变化')
    key = (class_key, (ref['m_FileID'], ref['m_PathID']), bool(source_type.is_stripped_type),
           _hex_or_none(source_type.script_id), _hex_or_none(source_type.old_type_hash),
           tuple(source_type.type_dependencies or ()), source_shape)
    if key in state['slots']:
        return state['slots'][key]
    script_id = bytes(source_type.script_id) if source_type.script_id else b''
    old_hash = bytes(source_type.old_type_hash) if source_type.old_type_hash else b''
    need(version < 16 or script_id, '来源脚本类类型标识缺失')
    need(version < 13 or old_hash, '来源脚本类类型哈希缺失')
    full_scripts = _script_type_pairs(assets_file) + [
        [int(row[0]), int(row[1])] for row in state['script_types']]
    pair = [ref['m_FileID'], ref['m_PathID']]
    if pair in full_scripts:
        slot = full_scripts.index(pair)
    else:
        need(len(full_scripts) < MAX_META_SCRIPT_TYPES, '目标脚本类型表超出上限')
        state['script_types'].append(pair)
        slot = len(full_scripts)
    tid = len(stock_types) + len(state['defs'])
    desc = _type_descriptor(source_type, tid, version, endian, script_type_index=slot)
    need(desc['tree'] is not None, '目标包缺少可还原的类型结构')
    state['defs'].append(desc)
    state['slots'][key] = tid
    return tid


def _allocate_builtin_type(target, target_obj, source_type):
    """Append a native type descriptor such as MonoScript (Unity class 115)."""
    assets_file = target_obj.assets_file
    stock_types = assets_file.types
    version = assets_file.header.version
    endian = assets_file.reader.endian
    need(int(source_type.class_id) == 115,
         '目标包缺少或重复的匹配类型：' + str(source_type.class_id))
    source_shape = _type_shape(source_type.nodes)
    need(source_shape is not None, '目标包缺少可还原的类型结构')
    state = getattr(target, '_fx_new_type_state', None)
    if state is None:
        state = {'af': assets_file, 'defs': [], 'slots': {}, 'script_types': []}
        target._fx_new_type_state = state
    else:
        need(state['af'] is assets_file, '目标序列化文件已变化')
    key = ('builtin', int(source_type.class_id), bool(source_type.is_stripped_type),
           _hex_or_none(source_type.script_id), _hex_or_none(source_type.old_type_hash),
           tuple(source_type.type_dependencies or ()), source_shape)
    if key in state['slots']:
        return state['slots'][key]
    tid = len(stock_types) + len(state['defs'])
    desc = _type_descriptor(source_type, tid, version, endian)
    need(desc['tree'] is not None, '目标包缺少可还原的类型结构')
    state['defs'].append(desc)
    state['slots'][key] = tid
    return tid


def _ref(pid):
    return {'m_FileID': 0, 'm_PathID': pid}


def _deterministic_pid(type_id, raw):
    return int.from_bytes(hashlib.sha256(
        type_id.to_bytes(4, 'little') + raw).digest()[:8], 'little') & 0x7fffffffffffffff


def _inline_virtual_pid(cab, pid):
    digest = hashlib.sha256(('MOS_FXINLINE:' + cab + ':' + str(pid)).encode('utf-8')).digest()
    value = int.from_bytes(digest[:8], 'little') & 0x7fffffffffffffff
    return value or 1


def _type_shape(node):
    """Structural type-tree signature used to prove script layouts match."""
    if node is None:
        return None
    return (node.m_Level, node.m_Type, node.m_Name, node.m_MetaFlag,
            tuple(_type_shape(child) for child in node.m_Children))


def _target_mb_type_index(target, assets_file):
    cached = getattr(target, '_fx_target_type_index', None)
    if cached is not None and cached[0] is assets_file:
        return cached[1]
    out = {}
    for pid, obj in target.objects.items():
        if obj.type.name != 'MonoBehaviour' or obj.assets_file is not assets_file:
            continue
        key = script_class(target, obj)
        if key:
            out.setdefault(key, set()).add(obj.type_id)
    target._fx_target_type_index = (assets_file, out)
    return out


def _target_type_id(source_obj, target_obj, donor=None, target=None, inline_script_refs=None):
    """Return the target SerializedFile type index for a cloned object.

    Existing in-range target types are reused.  When a game-installed
    MonoBehaviour script class has no matching entry in the target type table,
    a new slot is allocated beyond the stock table and described in
    ``__carra2_types.json`` for the launcher patcher to append.
    """
    source_type = source_obj.serialized_type
    target_types = target_obj.assets_file.types
    state = getattr(target, '_fx_new_type_state', None)
    key = (source_type.class_id, source_type.is_stripped_type)
    if source_type.class_id == 114:
        key = (source_type.class_id, source_type.script_id)
        source_shape = _type_shape(source_type.nodes)
        # Script-id alone is not enough: a MOD donor bundle built against a
        # different game build can carry an older field layout (old_type_hash
        # and type-tree shape differ) for the same script class.  Reusing the
        # stock type index would deserialize donor bytes with the wrong tree,
        # so require the structural shape to match before reusing.
        matches = [i for i, t in enumerate(target_types)
                   if (t.class_id, t.script_id) == key
                   and source_shape is not None
                   and _type_shape(t.nodes) == source_shape]
        if len(matches) > 1:
            need(False, '目标包缺少或重复的匹配类型：' + str(key))
        if not matches:
            need(donor is not None and target is not None,
                 '目标包缺少或重复的匹配类型：' + str(key))
            class_key = script_class(donor, source_obj, strict=True)
            indices = _target_mb_type_index(target, target_obj.assets_file).get(class_key, ())
            matches = [i for i in indices
                       if source_shape is not None and i < len(target_types)
                       and target_types[i].class_id == 114
                       and _type_shape(target_types[i].nodes) == source_shape]
            if len(matches) != 1:
                need(len(matches) == 0, '目标包缺少或重复的匹配类型：' + str(class_key))
                if class_key in target_classes(target):
                    script_ref = None
                else:
                    script_ref = (inline_script_refs or {}).get(class_key)
                    need(script_ref is not None, '来源脚本类在目标包缺失')
                tid = _allocate_target_type(target, target_obj, source_type, class_key,
                                            script_ref=script_ref)
                state = getattr(target, '_fx_new_type_state', None)
                need(state is not None and 0 <= tid < len(target_types) + len(state['defs']),
                     '目标包类型编号超出范围：' + str(tid))
                return tid
    else:
        matches = [i for i, t in enumerate(target_types)
                   if (t.class_id, t.is_stripped_type) == key]
        if not matches and donor is not None and target is not None:
            need(int(source_type.class_id) == 115,
                 '目标包缺少或重复的匹配类型：' + str(key))
            return _allocate_builtin_type(target, target_obj, source_type)
    need(len(matches) == 1, '目标包缺少或重复的匹配类型：' + str(key))
    tid = matches[0]
    limit = len(target_types) + (len(state['defs']) if state and state['af'] is target_obj.assets_file else 0)
    need(0 <= tid < limit, '目标包类型编号超出范围：' + str(tid))
    return tid


def _tree(s, pid, cache=None):
    if cache is not None and pid in cache:
        return cache[pid]
    patch = getattr(s, '_fx_tree_patch', None)
    if patch is not None and pid in patch:
        tree = patch[pid]
    else:
        tree = s.trees[pid] if pid in s.trees else s.objects[pid].read_typetree()
    if cache is not None:
        cache[pid] = tree
    return tree


def _walk_refs(node, skip=()):
    if isinstance(node, dict):
        if len(node) == 2 and 'm_FileID' in node and 'm_PathID' in node:
            yield node['m_FileID'], node['m_PathID']
            return
        for key, value in node.items():
            if key in skip:
                continue
            yield from _walk_refs(value, skip)
    elif isinstance(node, (list, tuple)):
        for value in node:
            yield from _walk_refs(value, skip)


def _exposed_names(node, out):
    if isinstance(node, dict):
        name = node.get('exposedName')
        if name not in (None, '', '0'):
            out.add(str(name))
        for value in node.values():
            _exposed_names(value, out)
    elif isinstance(node, (list, tuple)):
        for value in node:
            _exposed_names(value, out)


def closure(s, timeline):
    """Local dependency closure of one timeline; m_Father is never followed.

    Returns (objects, exposed_names).  Following m_Father would drag the whole
    donor prefab into the clone, so every Transform parent link is cut here and
    restored explicitly for the effect roots.
    """
    objects = set()
    names = set()
    todo = [timeline]
    while todo:
        pid = todo.pop()
        if pid in objects or pid not in s.objects:
            continue
        objects.add(pid)
        tree = _tree(s, pid)
        _exposed_names(tree, names)
        for fid, ref in _walk_refs(tree, skip=('m_Father', 'm_Script')):
            if ref and not fid and ref not in objects and ref in s.objects:
                todo.append(ref)
    return objects, names


def _components(s, go):
    return [local(c['component']) for c in _tree(s, go).get('m_Component', [])]


def _transform_of(s, go, read=None):
    read = read or (lambda pid: _tree(s, pid))
    node = read(go)
    ids = [local(c['component']) for c in node.get('m_Component', [])]
    transforms = [k for k in ids if s.objects.get(k) is not None
                  and s.objects[k].type.name in ('Transform', 'RectTransform')]
    need(len(transforms) == 1, '来源对象变换不唯一')
    tf = transforms[0]
    need(local(read(tf).get('m_GameObject') or {}) == go, '来源对象变换归属不符')
    return tf


def _director(s, app):
    go = local(app['m_GameObject'])
    hits = []
    for pid, obj in s.objects.items():
        if obj.type.name != 'PlayableDirector':
            continue
        tree = obj.read_typetree()
        ref = tree.get('m_GameObject') or {}
        if not ref.get('m_FileID') and ref.get('m_PathID') == go:
            hits.append((obj, tree))
    need(len(hits) == 1, '外观播放导演表不唯一')
    return hits[0]


def _transform_chain_scale(s, transform_pid, read=None):
    """Product of local scales from the prefab root down to ``transform_pid``."""
    sx = sy = sz = 1.0
    cur, seen = transform_pid, set()
    for _ in range(64):
        need(cur and cur not in seen, '来源变换层级存在循环')
        seen.add(cur)
        node = read(cur) if read else _tree(s, cur)
        scale = node.get('m_LocalScale')
        need(isinstance(scale, dict) and all(k in scale for k in ('x', 'y', 'z')),
             '来源变换缩放缺失')
        values = (scale['x'], scale['y'], scale['z'])
        need(all(math.isfinite(v) and v for v in values), '来源变换缩放无效')
        sx *= values[0]
        sy *= values[1]
        sz *= values[2]
        father = _ref_pid(node.get('m_Father') or {})
        if not father:
            return sx, sy, sz
        cur = father
    raise ValueError('来源变换层级超出上限')


def _scale_effect_transform(tree, ratio, mirror=False):
    """Fit a top-level effect/group transform onto the target rig scale."""
    if ratio != (1.0, 1.0, 1.0):
        pos = tree.get('m_LocalPosition')
        if isinstance(pos, dict) and all(k in pos for k in ('x', 'y', 'z')):
            tree['m_LocalPosition'] = dict(
                pos, x=pos['x'] * ratio[0], y=pos['y'] * ratio[1], z=pos['z'] * ratio[2])
        scale = tree.get('m_LocalScale')
        if isinstance(scale, dict) and all(k in scale for k in ('x', 'y', 'z')):
            tree['m_LocalScale'] = dict(
                scale, x=scale['x'] * ratio[0], y=scale['y'] * ratio[1], z=scale['z'] * ratio[2])
    if mirror:
        _mirror_x_transform(tree)
    return tree


def _fx_closure(s, director, names, timeline_pids, read=None, *, with_extras=False):
    """Resolve exposed effect roots and animated donor scenery into clone subtrees.

    Each exposed root records its donor ancestor chain below the prefab's
    ``DefaultEffectPivot``.  Imported MOD prefabs often group effect roots under
    intermediate transforms (for example ``Caster`` / ``Contact``); flattening
    them would break every AnimationClip path under those groups.  The chain is
    cloned as lightweight wrapper transforms so donor animation paths stay
    valid.  Direct children of the pivot that are animated by timeline clips
    but not exposed (for example mesh scenery) are returned as extra roots.
    """
    table = {}
    for entry in director.get('m_ExposedReferences', {}).get('m_References', []):
        if isinstance(entry, dict):
            key, value = entry.get('first'), entry.get('second')
        else:
            key, value = entry
        table.setdefault(str(key), value)
    cache = {}
    read_node = lambda pid: _tree(s, pid, cache)
    root_go = _ref_pid(director.get('m_GameObject') or {})
    if (root_go not in s.objects or s.objects[root_go].type.name != 'GameObject'):
        apps = getattr(s, 'apps', None)
        if apps:
            first = next(iter(apps.values()))
            if first:
                root_go = _ref_pid(first[0].get('m_GameObject') or {})
    need(root_go in s.objects and s.objects[root_go].type.name == 'GameObject',
         '来源外观根对象无效')
    go_by_tf, tf_by_go, go_path, tf_parent, parent_go = {}, {}, {}, {}, {}
    pivot_tf = None
    stack = [(root_go, '')]
    seen_go = set()
    while stack:
        go, path = stack.pop()
        need(go not in seen_go and len(seen_go) < 8192, '来源外观层级异常')
        seen_go.add(go)
        node = read_node(go)
        name = str(node.get('m_Name', ''))
        need(name, '来源预制体节点名称缺失')
        tf = _transform_of(s, go, read_node)
        go_by_tf[tf] = go
        tf_by_go[go] = tf
        go_path[go] = path
        tf_tree = read_node(tf)
        father = _ref_pid(tf_tree.get('m_Father') or {})
        tf_parent[tf] = father
        if name == PIVOT_NAME:
            need(pivot_tf is None, '来源特效根不唯一')
            pivot_tf = tf
        for child_ref in (tf_tree.get('m_Children') or []):
            child_tf = _ref_pid(child_ref)
            need(child_tf in s.objects, '来源外观子节点缺失')
            child_go = _ref_pid(read_node(child_tf).get('m_GameObject') or {})
            need(child_go in s.objects and s.objects[child_go].type.name == 'GameObject',
                 '来源外观子节点无效')
            cname = str(read_node(child_go).get('m_Name', ''))
            need(cname, '来源外观节点名称缺失')
            parent_go[child_go] = go
            stack.append((child_go, f'{path}/{cname}' if path else cname))

    def is_descendant(go, ancestor):
        cur = go
        while cur:
            if cur == ancestor:
                return True
            cur = parent_go.get(cur)
        return False

    roots = {}
    fx = set()
    exposed_root_gos = []
    for name in sorted(names):
        ref = table.get(name)
        need(isinstance(ref, dict) and not ref.get('m_FileID') and ref.get('m_PathID') in s.objects,
             '来源特效引用无法解析')
        target = ref['m_PathID']
        obj = s.objects[target]
        if obj.type.name == 'GameObject':
            root_go_name = target
        else:
            node = read_node(target)
            go = node.get('m_GameObject') or {}
            need(not go.get('m_FileID') and go.get('m_PathID') in s.objects
                 and s.objects[go['m_PathID']].type.name == 'GameObject', '来源特效挂点不是本地对象')
            root_go_name = go['m_PathID']
        root_tf_exposed = _transform_of(s, root_go_name, read_node)
        chain = []
        cur = _ref_pid(read_node(root_tf_exposed).get('m_Father') or {})
        for _ in range(64):
            if not cur or cur == pivot_tf:
                break
            wgo = go_by_tf.get(cur)
            need(wgo is not None, '来源特效父级无法解析')
            chain.append((wgo, cur))
            cur = _ref_pid(read_node(cur).get('m_Father') or {})
        else:
            raise ValueError('来源特效层级超出上限')
        chain = tuple(reversed(chain)) if cur == pivot_tf else ()
        for wgo, wtf in chain:
            comps = [_ref_pid(c['component'])
                     for c in (read_node(wgo).get('m_Component') or [])]
            need(comps == [wtf]
                 and s.objects[wtf].type.name in ('Transform', 'RectTransform'),
                 '来源特效分组包含不支持的组件')
        roots[name] = (target, root_go_name, root_tf_exposed, chain,
                       go_path[root_go_name])
        exposed_root_gos.append(root_go_name)
        todo = [root_go_name]
        while todo:
            pid = todo.pop()
            if pid in fx or pid in timeline_pids or pid not in s.objects:
                continue
            fx.add(pid)
            skip = ('m_Script', 'm_Father') if pid == root_tf_exposed else ('m_Script',)
            for fid, ref_pid in _walk_refs(read_node(pid), skip=skip):
                if ref_pid and not fid and ref_pid not in fx and ref_pid not in timeline_pids \
                        and ref_pid in s.objects:
                    todo.append(ref_pid)

    extra_roots = []
    transit_gos = set()
    if pivot_tf is not None:
        clip_paths = set()
        for pid in timeline_pids:
            obj = s.objects.get(pid)
            if obj is None or obj.type.name != 'AnimationClip':
                continue
            clip = read_node(pid)
            for binding in ((clip.get('m_ClipBindingConstant') or {}).get('genericBindings') or []):
                if binding.get('path'):
                    clip_paths.add(int(binding['path']))
        # A child Animator's curves are relative to it, not the prefab root.
        bound_animators = set()
        for row in director.get('m_SceneBindings', []):
            track, pid = _ref_pid(row['key']), _ref_pid(row['value'])
            if (track in timeline_pids and pid in s.objects and
                    s.objects[pid].type.name == 'Animator' and
                    script_class(s, s.objects[track]) == ANIMATION_TRACK):
                bound_animators.add(local(row['value']))
        if clip_paths or bound_animators:
            pivot_tree = read_node(pivot_tf)
            import zlib
            candidates = []
            for child_ref in (pivot_tree.get('m_Children') or []):
                child_tf = _ref_pid(child_ref)
                child_go = go_by_tf.get(child_tf)
                if child_go is None or child_go in exposed_root_gos:
                    continue
                if any(is_descendant(go, child_go) for go in exposed_root_gos):
                    continue
                stack2 = [child_go]
                seen2 = set()
                touched = False
                scenery_only = True
                has_renderer = False
                bound = False
                while stack2:
                    go2 = stack2.pop()
                    if go2 in seen2:
                        continue
                    seen2.add(go2)
                    if (zlib.crc32(go_path[go2].encode()) & 0xffffffff) in clip_paths:
                        touched = True
                    for comp_ref in (read_node(go2).get('m_Component') or []):
                        comp_pid = _ref_pid(comp_ref.get('component') or {})
                        comp_obj = s.objects.get(comp_pid)
                        if comp_pid in bound_animators:
                            bound = True
                        if (comp_obj is None or comp_obj.type.name == 'MonoBehaviour'
                                or comp_obj.type.name not in ALLOWED):
                            scenery_only = False
                        elif comp_obj.type.name in ('MeshRenderer', 'ParticleSystemRenderer',
                                                    'SpriteRenderer'):
                            has_renderer = True
                    tf2 = tf_by_go[go2]
                    for ref2 in (read_node(tf2).get('m_Children') or []):
                        cgo2 = _ref_pid(read_node(_ref_pid(ref2)).get('m_GameObject') or {})
                        if cgo2:
                            stack2.append(cgo2)
                if scenery_only and (bound or (touched and has_renderer)):
                    if read_node(child_go).get('m_Name') == 'TransitScenery':
                        transit_gos.update(seen2)
                    candidates.append((str(read_node(child_go).get('m_Name', '')),
                                       child_go, child_tf))
            for _, child_go, child_tf in sorted(candidates):
                extra_roots.append((child_go, child_tf))
                todo = [child_go]
                while todo:
                    pid = todo.pop()
                    if pid in fx or pid in timeline_pids or pid not in s.objects:
                        continue
                    fx.add(pid)
                    skip = ('m_Script', 'm_Father') if pid == child_tf else ('m_Script',)
                    for fid, ref_pid in _walk_refs(read_node(pid), skip=skip):
                        if ref_pid and not fid and ref_pid not in fx and ref_pid not in timeline_pids \
                                and ref_pid in s.objects:
                            todo.append(ref_pid)
    if with_extras:
        return fx, roots, extra_roots, transit_gos
    return fx, roots


def _donor_control_info(donor, d_tid, names, roots):
    """Read donor ControlTracks once, before their scripts are pruned.

    Activation curves replace Control clips without extending script_types.
    Also start the particles that the removed playable would have simulated.
    """
    cache = getattr(donor, '_fx_control_cache', None)
    if cache is None:
        cache = donor._fx_control_cache = {}
    if d_tid in cache:
        return cache[d_tid]
    control_key = ('Unity.Timeline', 'UnityEngine.Timeline', 'ControlTrack')
    playable_key = ('Unity.Timeline', 'UnityEngine.Timeline', 'ControlPlayableAsset')
    tracks, playables, intervals = set(), set(), []
    particle_roots = set()
    muted = set()
    for tp in _tracks(donor, d_tid, muted):
        obj = donor.objects.get(tp)
        if obj is None or obj.type.name != 'MonoBehaviour':
            continue
        if script_class(donor, obj, strict=True) != control_key:
            continue
        tracks.add(tp)
        if tp in muted:
            continue
        tree = _tree(donor, tp)
        need(not (tree.get('m_Children') or []), '暂不支持嵌套 ControlTrack 子轨道')
        for clip in tree.get('m_Clips') or []:
            apid = _ref_pid(clip.get('m_Asset') or {})
            asset = donor.objects.get(apid)
            need(asset is not None and asset.type.name == 'MonoBehaviour'
                 and script_class(donor, asset, strict=True) == playable_key,
                 '来源 ControlTrack 片段类型无效')
            playables.add(apid)
            atree = _tree(donor, apid)
            source = atree.get('sourceGameObject') or {}
            exposed = str(source.get('exposedName', ''))
            need(exposed in roots, '来源 ControlTrack 暴露引用无法解析')
            if not atree.get('active'):
                raise ValueError('暂不支持 ControlTrack 失活区间')
            start = float(clip.get('m_Start', 0.0) or 0.0)
            scale = float(clip.get('m_TimeScale', 1.0))
            end = start + float(clip['m_Duration'])
            need(math.isfinite(start) and math.isfinite(end) and 0 <= start < end
                 and math.isfinite(scale) and scale > 0, '来源 ControlTrack 时间区间无效')
            need(not clip.get('m_ClipIn') and atree.get('postPlayback', 1) == 1
                 and not (atree.get('updateParticle') and scale != 1),
                 '暂不支持 ControlTrack 片段偏移、非失活收尾或粒子变速')
            intervals.append((exposed, start, end))
            if atree.get('updateParticle'):
                particle_roots.add((roots[exposed][2], bool(atree.get('searchHierarchy'))))

    particles, sub_emitters, visited = set(), set(), set()
    while particle_roots:
        tf, descend = particle_roots.pop()
        node = _tree(donor, tf)
        for pid in _components(donor, local(node['m_GameObject'])):
            if donor.objects[pid].type.name != 'ParticleSystem':
                continue
            particles.add(pid)
            module = _tree(donor, pid).get('SubModule') or {}
            if module.get('enabled'):
                sub_emitters.update(_ref_pid(row['emitter']) for row in module['subEmitters'])
        if descend and tf not in visited:
            visited.add(tf)
            particle_roots.update((local(child), True) for child in node['m_Children'])
    info = {'tracks': tracks, 'playables': playables, 'intervals': intervals,
            'particles': particles - sub_emitters}
    cache[d_tid] = info
    return info


def _donor_activation_sources(donor, d_tid, closure_pids):
    """Pick donor templates/parents for the synthetic activation objects."""
    clip_pid = None
    for pid in sorted(closure_pids):
        obj = donor.objects.get(pid)
        if obj is None or obj.type.name != 'AnimationClip':
            continue
        try:
            tree = _tree(donor, pid)
        except Exception:
            continue
        if isinstance(tree, dict) and isinstance(tree.get('m_MuscleClip'), dict) \
                and isinstance((tree['m_MuscleClip'].get('m_Clip') or {}).get('data'), dict):
            clip_pid = pid
            break
    need(clip_pid is not None, '缺少可用于激活曲线的来源动画片段模板')
    track_pid = playable_pid = clip_pid
    play_key = ('Unity.Timeline', 'UnityEngine.Timeline', 'AnimationPlayableAsset')
    for tp in sorted(_tracks(donor, d_tid)):
        obj = donor.objects.get(tp)
        if obj is None or obj.type.name != 'MonoBehaviour':
            continue
        if script_class(donor, obj, strict=True) != ANIMATION_TRACK:
            continue
        tree = _tree(donor, tp)
        for clip in tree.get('m_Clips') or []:
            apid = _ref_pid(clip.get('m_Asset') or {})
            asset = donor.objects.get(apid)
            if asset is not None and asset.type.name == 'MonoBehaviour' \
                    and script_class(donor, asset, strict=True) == play_key:
                track_pid, playable_pid = tp, apid
                break
        if track_pid != clip_pid:
            break
    return track_pid, playable_pid, clip_pid


def _stock_activation_templates(s, model):
    """Find stock target AnimationTrack/AnimationPlayableAsset templates."""
    cached = getattr(s, '_fx_stock_activation_templates', None)
    if cached is not None:
        return cached
    playable_key = ('Unity.Timeline', 'UnityEngine.Timeline', 'AnimationPlayableAsset')

    def pick_clip(track_tree):
        for clip in track_tree.get('m_Clips') or []:
            if not isinstance(clip, dict):
                continue
            apid = _ref_pid(clip.get('m_Asset') or {})
            asset = s.objects.get(apid)
            if asset is None or asset.type.name != 'MonoBehaviour':
                continue
            try:
                acls = script_class(s, asset)
                atree = _tree(s, apid)
            except Exception:
                continue
            if acls == playable_key and isinstance(atree, dict) and 'm_Clip' in atree:
                return asset, atree, deepcopy(clip)
        return None

    def scan_timeline(tl_pid, seen):
        obj = s.objects.get(tl_pid)
        if obj is None or obj.type.name != 'MonoBehaviour':
            return None
        tl_tree = _tree(s, tl_pid)
        if not isinstance(tl_tree, dict) or not isinstance(tl_tree.get('m_Tracks'), list):
            return None
        todo = [local(x) for x in tl_tree.get('m_Tracks') or []]
        while todo:
            tp = todo.pop()
            if not tp or tp in seen or tp not in s.objects:
                continue
            seen.add(tp)
            tobj = s.objects[tp]
            if tobj.type.name != 'MonoBehaviour':
                continue
            try:
                ttree = _tree(s, tp)
                tcls = script_class(s, tobj)
            except Exception:
                continue
            if not isinstance(ttree, dict):
                continue
            todo.extend(local(x) for x in ttree.get('m_Children') or [] if local(x))
            if tcls != ANIMATION_TRACK:
                continue
            picked = pick_clip(ttree)
            if picked is not None:
                playable_obj, playable_tree, clip_entry = picked
                return tobj, ttree, playable_obj, playable_tree, clip_entry
        return None

    result = None
    seen = set()
    app = s.apps.get(model, (None,))[0] if getattr(s, 'apps', None) else None
    if app:
        for row in app.get('motionList') or []:
            for ref in row.get('timelineAssets') or []:
                tl_pid = local(ref)
                if not tl_pid or tl_pid in seen or tl_pid not in s.objects:
                    continue
                seen.add(tl_pid)
                result = scan_timeline(tl_pid, seen)
                if result is not None:
                    break
            if result is not None:
                break
    if result is None:
        for pid, obj in s.objects.items():
            if obj.type.name != 'MonoBehaviour' or pid in seen:
                continue
            try:
                cls = script_class(s, obj)
            except Exception:
                continue
            if cls != ANIMATION_TRACK:
                continue
            try:
                tree = _tree(s, pid)
            except Exception:
                continue
            if not isinstance(tree, dict):
                continue
            picked = pick_clip(tree)
            if picked is not None:
                playable_obj, playable_tree, clip_entry = picked
                result = (obj, tree, playable_obj, playable_tree, clip_entry)
                break
    need(result is not None, '目标包缺少 AnimationTrack 模板')
    track_obj, track_tree, playable_obj, playable_tree, clip_entry = result
    for obj, tree in ((track_obj, track_tree), (playable_obj, playable_tree)):
        need(copy(obj).save_typetree(deepcopy(tree)) == obj.get_raw_data(),
             '目标动画模板不能无损往返')
    cached = s._fx_stock_activation_templates = (
        track_obj, deepcopy(track_tree), playable_obj, deepcopy(playable_tree),
        deepcopy(clip_entry))
    return cached


def _f32(value):
    return struct.unpack('<f', struct.pack('<f', float(value)))[0]


def _float_bits(value):
    return struct.unpack('<I', struct.pack('<f', float(value)))[0]


def _scrub_pptrs(node):
    if isinstance(node, dict):
        if len(node) == 2 and 'm_FileID' in node and 'm_PathID' in node:
            return _ref(0)
        return {key: _scrub_pptrs(value) for key, value in node.items()}
    if isinstance(node, list):
        return [_scrub_pptrs(value) for value in node]
    return node


def _fresh_activation_template(template, name):
    clean = _scrub_pptrs(deepcopy(template))
    clean['m_Script'] = deepcopy(template.get('m_Script') or _ref(0))
    clean['m_GameObject'] = _ref(0)
    clean['m_Enabled'] = 1
    clean['m_Name'] = name
    return clean


def _activation_clip_tree(template, curves, duration, name):
    """Build a stock-compatible generic AnimationClip of step m_IsActive curves.

    ``curves`` is a list of ``(path_crc, [(start, end), ...])`` entries.  Every
    curve is 1 during its merged intervals and 0 otherwise.  The payload uses
    only the streamed continuous lane format already consumed by Unity 6
    generic clips; no PPtr/dense/constant curves are added.
    """
    need(curves and duration > 0 and math.isfinite(duration), '激活曲线参数无效')
    tree = deepcopy(template)
    muscle = tree.get('m_MuscleClip')
    need(isinstance(muscle, dict), '动画片段模板缺少 m_MuscleClip')
    clip_data = (muscle.get('m_Clip') or {}).get('data')
    need(isinstance(clip_data, dict), '动画片段模板缺少曲线数据')
    delta = muscle.get('m_ValueArrayDelta')
    ref_pose = muscle.get('m_ValueArrayReferencePose')
    stream = clip_data.get('m_StreamedClip')
    dense = clip_data.get('m_DenseClip')
    const = clip_data.get('m_ConstantClip')
    need(isinstance(delta, list) and isinstance(stream, dict) and isinstance(dense, dict)
         and isinstance(const, dict), '动画片段模板结构不完整')
    old_words = list(stream.get('data') or [])
    old_dense = list(dense.get('m_SampleArray') or [])
    old_const = list(const.get('data') or [])
    old_ref = list(ref_pose or [])
    orig_size = int(tree.get('m_MuscleClipSize') or 0)
    orig_extra = (8 * len(delta) + 4 * len(old_ref) + 4 * len(old_words)
                  + 4 * len(old_dense) + 4 * len(old_const))
    base_size = orig_size - orig_extra
    need(base_size > 0, '动画片段模板体积字段异常')

    generic = deepcopy(((tree.get('m_ClipBindingConstant') or {}).get('genericBindings') or []))
    template_binding = next((b for b in generic
                             if isinstance(b, dict) and b.get('typeID') == 1
                             and b.get('attribute') == 2086281974), None)
    if template_binding is None:
        template_binding = next((b for b in generic if isinstance(b, dict)), {})
    bindings = []
    merged_by_crc = {}
    for crc, intervals in sorted(curves, key=lambda item: int(item[0])):
        crc = int(crc)
        need(crc not in merged_by_crc, '激活曲线路径冲突')
        normalized = []
        for start, end in sorted((float(a), float(b)) for a, b in intervals):
            start = max(0.0, min(duration, start))
            end = max(0.0, min(duration, end))
            if end <= start + 1e-6:
                continue
            if normalized and start <= normalized[-1][1] + 1e-6:
                normalized[-1] = (normalized[-1][0], max(normalized[-1][1], end))
            else:
                normalized.append((start, end))
        need(normalized, '激活曲线缺少有效区间')
        merged_by_crc[crc] = normalized
        binding = deepcopy(template_binding)
        binding.update({
            'path': crc, 'attribute': 2086281974, 'script': _ref(0),
            'typeID': 1, 'customType': 0, 'isPPtrCurve': 0,
        })
        if 'isIntCurve' in binding:
            binding['isIntCurve'] = 0
        bindings.append(binding)

    count = len(bindings)
    words = [4286578687, count]
    for index in range(count):
        words.extend([index, 0, 0, 0, _float_bits(0.0)])
    events = {}
    for index, (crc, intervals) in enumerate(
            sorted(merged_by_crc.items(), key=lambda item: item[0])):
        for start, end in intervals:
            events.setdefault(_float_bits(_f32(start)), {})[index] = 1.0
            events.setdefault(_float_bits(_f32(end)), {})[index] = 0.0
    for time_bits in sorted(events, key=lambda value: struct.unpack('<f', struct.pack('<I', value))[0]):
        values = events[time_bits]
        words.extend([time_bits, len(values)])
        for index in sorted(values):
            words.extend([index, 0, 0, 0, _float_bits(values[index])])
    words.extend([2139095040, 0])

    muscle['m_StartTime'] = 0.0
    muscle['m_StopTime'] = duration
    muscle['m_LoopTime'] = False
    muscle['m_ValueArrayDelta'] = [{'m_Start': 0.0, 'm_Stop': 1.0} for _ in range(count)]
    muscle['m_ValueArrayReferencePose'] = []
    sample_rate = float(dense.get('m_SampleRate') or 60.0)
    dense['m_FrameCount'] = 1 + round(duration * sample_rate)
    dense['m_CurveCount'] = 0
    dense['m_BeginTime'] = 0.0
    dense['m_SampleArray'] = []
    const['data'] = []
    stream['data'] = words
    stream['curveCount'] = count
    if 'discreteCurveCount' in stream:
        stream['discreteCurveCount'] = 0
    tree['m_MuscleClipSize'] = base_size + 8 * count + 4 * len(words)
    for key in ('m_RotationCurves', 'm_CompressedRotationCurves', 'm_EulerCurves',
                'm_PositionCurves', 'm_ScaleCurves', 'm_FloatCurves', 'm_PPtrCurves',
                'm_Events'):
        if key in tree:
            tree[key] = []
    tree['m_Name'] = name
    tree['m_Legacy'] = False
    tree['m_Compressed'] = False
    tree['m_UseHighQualityCurve'] = True
    tree['m_WrapMode'] = 0
    tree['m_SampleRate'] = sample_rate
    tree['m_HasGenericRootTransform'] = False
    tree['m_HasMotionFloatCurves'] = False
    tree['m_ClipBindingConstant'] = {'genericBindings': bindings,
                                     'pptrCurveMapping': []}
    return tree


def _activation_playable_tree(template, clip_pid, name):
    tree = _fresh_activation_template(template, name)
    tree['m_Clip'] = _ref(clip_pid)
    tree['m_Position'] = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    tree['m_EulerAngles'] = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    tree['m_Rotation'] = {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0}
    tree['m_Loop'] = 0
    tree['m_RemoveStartOffset'] = 0
    tree['m_ApplyFootIK'] = 0
    return tree


def _activation_track_tree(template, clip_entry_template, playable_pid,
                           track_pid, duration, name):
    tree = _fresh_activation_template(template, name)
    entry = _scrub_pptrs(deepcopy(clip_entry_template))
    entry.update({
        'm_Version': int(entry.get('m_Version', 1) or 1),
        'm_Start': 0.0, 'm_ClipIn': 0.0, 'm_Duration': duration,
        'm_TimeScale': 1.0, 'm_Asset': _ref(playable_pid),
        'm_ParentTrack': _ref(track_pid),
        'm_EaseInDuration': 0.0, 'm_EaseOutDuration': 0.0,
        'm_BlendInDuration': 0.0, 'm_BlendOutDuration': 0.0,
        'm_BlendInCurveMode': 0, 'm_BlendOutCurveMode': 0,
        'm_ExposedParameterNames': [], 'm_AnimationCurves': _ref(0),
        'm_Recordable': 0, 'm_PostExtrapolationMode': 0,
        'm_PreExtrapolationMode': 0, 'm_PostExtrapolationTime': 0.0,
        'm_PreExtrapolationTime': 0.0, 'm_DisplayName': name,
    })
    tree['m_Parent'] = _ref(0)
    tree['m_Children'] = []
    tree['m_Clips'] = [entry]
    tree['m_Markers'] = {'m_Objects': []}
    for key in ('m_Curves', 'm_AnimClip', 'm_InfiniteClip', 'm_AvatarMask'):
        if key in tree:
            tree[key] = _ref(0)
    for key in ('m_Locked', 'm_Muted', 'm_ApplyAvatarMask', 'm_ApplyOffsets',
                'm_InfiniteClipPreExtrapolation', 'm_InfiniteClipPostExtrapolation'):
        if key in tree:
            tree[key] = 0
    for key in ('m_Position', 'm_EulerAngles'):
        if key in tree:
            tree[key] = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    for key, default in (('m_InfiniteClipOffsetPosition', {'x': 0.0, 'y': 0.0, 'z': 0.0}),
                         ('m_InfiniteClipOffsetEulerAngles', {'x': 0.0, 'y': 0.0, 'z': 0.0})):
        if key in tree:
            tree[key] = deepcopy(default)
    for key in ('m_OpenClipOffsetRotation', 'm_Rotation'):
        if key in tree:
            tree[key] = {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0}
    return tree


def pivot(s, model):
    """Locate the target appearance's unique [Transform]DefaultEffectPivot transform."""
    app = s.apps[model][0]
    root = local(app['m_GameObject'])
    hits = []
    seen = set()

    def visit(go, depth):
        if go in seen or depth > 64 or len(seen) > 8192:
            return
        seen.add(go)
        node = _tree(s, go)
        name = node.get('m_Name', '')
        tf = _transform_of(s, go)
        if name == PIVOT_NAME:
            hits.append(tf)
        for child in _tree(s, tf).get('m_Children', []) or []:
            child_tf = local(child)
            go_ref = _tree(s, child_tf).get('m_GameObject') or {}
            need(not go_ref.get('m_FileID') and go_ref.get('m_PathID') in s.objects, '目标外观层级无效')
            visit(go_ref['m_PathID'], depth + 1)

    visit(root, 0)
    need(len(hits) == 1, '目标外观特效挂点不唯一')
    return hits[0]


_BUILTIN_EXTERNAL_PATHS = {
    'library/unity default resources',
    'resources/unity_builtin_extra',
}


def _external_token(path):
    """Stable token for a SerializedFile external entry.

    Archive CAB dependencies keep their case-folded CAB name.  Unity's two
    process-wide builtin archives have no CAB, but a MOD bundle can reference
    them (for example a Shader's m_Dependencies); those get a builtin: token
    so the target bundle can append the same external entry.
    """
    if not isinstance(path, str):
        return None
    from addressable_materials import _cab
    cab = _cab(path)
    if cab:
        return cab
    norm = path.replace('\\', '/').strip('/').casefold()
    if norm in _BUILTIN_EXTERNAL_PATHS:
        return 'builtin:' + norm
    return None


def _external_token_from_desc(desc):
    if not isinstance(desc, dict):
        return None
    return _external_token(desc.get('path'))


def _file_externals(af):
    return [_external_token(getattr(entry, 'path', None)) for entry in af.externals]


def bundle_externals(s):
    """CAB / builtin token (case-folded) per 1-based external file index."""
    return _file_externals(s.env.assets[0])


def external_map(donor, target, pids, *, missing=None):
    """Map every non-local reference of the closure by CAB name.

    CABs present in the target use its external table directly.  When
    ``missing`` is given, absent CABs are reported to it for local inlining;
    otherwise they are rejected immediately.
    """
    used = set()
    for pid in pids:
        for fid, ref in _walk_refs(_tree(donor, pid)):
            if fid:
                used.add(fid)
    source, dest = bundle_externals(donor), bundle_externals(target)
    mapping = {}
    for fid in sorted(used):
        need(isinstance(fid, int) and 1 <= fid <= len(source) and source[fid - 1], '来源外部依赖表无效')
        cab = source[fid - 1]
        hits = [i + 1 for i, name in enumerate(dest) if name == cab]
        if hits:
            mapping[fid] = hits[0]
        elif missing is not None:
            missing(fid, cab)
        else:
            need(False, '来源外部依赖无法映射到目标包（' + cab + '）')
    return mapping


_EXTERNAL_PATHS_CACHE = {}
_EXTERNAL_CAB_CACHE = {}


def _external_bundle_paths():
    from resource_catalog import bundle_files, resolve_roots
    roots = resolve_roots()
    resource_root = roots.get('resource_root')
    game_dir = roots.get('game_dir')
    key = (str(resource_root or ''), str(game_dir or ''))
    cached = _EXTERNAL_PATHS_CACHE.get(key)
    if cached is not None:
        return key, cached
    paths = []
    if resource_root:
        paths.extend(bundle_files(resource_root))
    if game_dir:
        game_dir = Path(game_dir)
        paths.extend(bundle_files(game_dir))
        streaming = game_dir / 'LimbusCompany_Data' / 'StreamingAssets' / 'aa'
        if streaming.is_dir():
            paths.extend(sorted(streaming.rglob('*.bundle')))
        else:
            paths.extend(sorted(game_dir.glob('**/*.bundle')))
    seen = set()
    unique = []
    for path in paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(path)
    _EXTERNAL_PATHS_CACHE[key] = unique
    return key, unique


def _locate_external_cab(cab):
    """Find the unique local UnityFS bundle for an external CAB name."""
    from addressable_materials import _cab_files
    key, paths = _external_bundle_paths()
    cache_key = (key, cab)
    if cache_key not in _EXTERNAL_CAB_CACHE:
        _EXTERNAL_CAB_CACHE[cache_key] = _cab_files(paths, {cab}).get(cab)
    return _EXTERNAL_CAB_CACHE[cache_key]


def _inline_source(cab, target, cache):
    """Load one external CAB bundle for selective closure inlining."""
    if cab in cache:
        return cache[cab]
    path = _locate_external_cab(cab)
    if path is None:
        raise ValueError('来源外部依赖无法映射到目标包（' + cab + '）')
    raw = path.read_bytes()
    import coin_demo as cd
    import resource_catalog
    reader = cd.ps.unity()
    resource_catalog._ensure_unity_config(reader)
    env = reader.load(raw)
    if len(env.assets) == 1:
        af = env.assets[0]
    else:
        hits = [a for a in env.assets
                if (getattr(a, 'name', '') or '').casefold() == cab]
        need(len(hits) == 1, '外部资源包结构不唯一（' + cab + '）')
        af = hits[0]
    source = SimpleNamespace(
        objects=af.objects, trees={}, env=env, path=path,
        digest=hashlib.sha256(raw).hexdigest(), script_root=target.path.parents[2])
    state = SimpleNamespace(
        cab=cab, path=path, env=env, af=af, objects=af.objects, source=source,
        externals=_file_externals(af), external_descs=_external_descriptors(af),
        remap={}, inline={}, pids=set(),
        tree_cache={}, text_cache={})
    cache[cab] = state
    return state


def _plan_external_inline(donor, target, pids, ext_cache, append_external=None):
    """Map existing external CABs and collect select external objects to inline.

    Returns ``(remap, inline_map)`` for ``donor``.  ``inline_map`` maps a
    donor ``(m_FileID, m_PathID)`` reference to an external ``(cab, pid)``
    token; each loaded external bundle records its own remap/inline tables and
    reachable object set in ``ext_cache``.
    """
    pids = list(pids)
    target_externals = bundle_externals(target)
    target_index = {}
    for index, cab in enumerate(target_externals, 1):
        if cab is not None:
            target_index.setdefault(cab, index)
    pending = {}

    def get_ext(cab):
        state = _inline_source(cab, target, ext_cache)
        return state

    def append_builtin(descriptors, fid, token):
        need(append_external is not None,
             '来源外部依赖无法映射到目标包（' + token + '）')
        need(1 <= fid <= len(descriptors), '来源外部依赖表无效')
        return append_external(descriptors[fid - 1], token)

    main_missing = {}
    remap = external_map(
        donor, target, pids,
        missing=lambda fid, cab: main_missing.setdefault(fid, cab))
    main_descriptors = _external_descriptors(donor.env.assets[0])
    for fid, cab in list(main_missing.items()):
        if isinstance(cab, str) and cab.startswith('builtin:'):
            remap[fid] = append_builtin(main_descriptors, fid, cab)
            del main_missing[fid]
    inline_map = {}
    for fid, cab in main_missing.items():
        ext = get_ext(cab)
        refs = set()
        for pid in pids:
            for ref_fid, ref_pid in _walk_refs(_tree(donor, pid)):
                if ref_fid == fid and ref_pid:
                    refs.add(ref_pid)
        for ref_pid in sorted(refs):
            if ref_pid not in ext.objects:
                raise ValueError('外部资源包缺少引用的对象（' + cab + '）')
            inline_map[(fid, ref_pid)] = (cab, ref_pid)
            pending.setdefault(cab, set()).add(ref_pid)

    while pending:
        cab, requested = pending.popitem()
        ext = get_ext(cab)
        queue = [pid for pid in requested if pid not in ext.pids]
        while queue:
            pid = queue.pop()
            if pid in ext.pids:
                continue
            if pid not in ext.objects:
                raise ValueError('外部资源包缺少引用的对象（' + cab + '）')
            obj = ext.objects[pid]
            if obj.type.name not in INLINE_ALLOWED:
                raise ValueError('外部资源依赖包含不支持的对象类型（' + obj.type.name + '）')
            ext.pids.add(pid)
            tree = _tree(ext.source, pid, ext.tree_cache)
            ext.source.trees[pid] = tree
            for ref_fid, ref_pid in _walk_refs(tree):
                if not ref_pid:
                    continue
                if not ref_fid:
                    if ref_pid not in ext.objects:
                        raise ValueError('外部资源引用不在资源包内（' + cab + '）')
                    if ref_pid not in ext.pids:
                        queue.append(ref_pid)
                    continue
                need(isinstance(ref_fid, int) and 1 <= ref_fid <= len(ext.externals)
                     and ext.externals[ref_fid - 1], '来源外部依赖表无效')
                child_cab = ext.externals[ref_fid - 1]
                if child_cab in target_index:
                    ext.remap[ref_fid] = target_index[child_cab]
                    continue
                if isinstance(child_cab, str) and child_cab.startswith('builtin:'):
                    ext.remap[ref_fid] = append_builtin(ext.external_descs, ref_fid, child_cab)
                    continue
                child = get_ext(child_cab)
                if ref_pid not in child.objects:
                    raise ValueError('外部资源包缺少引用的对象（' + child_cab + '）')
                ext.inline[(ref_fid, ref_pid)] = (child_cab, ref_pid)
                if ref_pid not in child.pids:
                    pending.setdefault(child_cab, set()).add(ref_pid)
    return remap, inline_map


def _script_key(assembly, namespace, name):
    assembly = assembly or ''
    namespace = namespace or ''
    name = name or ''
    if not name:
        return None
    if assembly.lower().endswith('.dll'):
        assembly = assembly[:-4]
    return (assembly, namespace, name)


_GAME_TYPE_CACHE = {}


def _game_type_exists(key):
    """Check a script class (assembly, namespace, class) in IL2CPP metadata.

    A donor MOD bundle may embed its own MonoScript object for a Unity package
    class (for example Unity.Timeline's AudioPlayableAsset) that the target
    bundle's script dependency CAB does not happen to include.  Such a class
    is real only when it appears in the game's global-metadata.dat string
    table; arbitrary custom MOD classes must still be rejected.
    """
    if not isinstance(key, tuple) or len(key) != 3:
        return False
    cached = _GAME_TYPE_CACHE.get(key)
    if cached is not None:
        return cached
    assembly, namespace, name = key
    result = False
    try:
        if (isinstance(assembly, str) and isinstance(namespace, str)
                and isinstance(name, str) and name):
            from resource_catalog import resolve_roots
            game_dir = resolve_roots().get('game_dir')
            if game_dir:
                path = (Path(game_dir) / 'LimbusCompany_Data' / 'il2cpp_data'
                        / 'Metadata' / 'global-metadata.dat')
                if path.is_file():
                    needles = [b'\0' + name.encode('utf-8') + b'\0']
                    if namespace:
                        needles.append(b'\0' + namespace.encode('utf-8') + b'\0')
                    if assembly:
                        needles.append(b'\0' + assembly.encode('utf-8') + b'\0')
                        needles.append(b'\0' + assembly.encode('utf-8') + b'.dll\0')
                    import mmap
                    with path.open('rb') as fp:
                        with mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ) as data:
                            def present(needle):
                                return data.find(needle) >= 0
                            result = present(needles[0])
                            if result and namespace:
                                result = present(needles[1])
                            if result and assembly:
                                result = present(needles[2]) or present(needles[3])
    except Exception:
        result = False
    _GAME_TYPE_CACHE[key] = result
    return result


def _inline_script_class(obj):
    """Resolve a MonoScript object embedded in the same bundle (MOD donors)."""
    if obj is None or obj.type.name != 'MonoScript':
        return None
    try:
        info = obj.read()
        assembly = getattr(info, 'm_AssemblyName', '') or ''
        namespace = getattr(info, 'm_Namespace', '') or ''
        name = getattr(info, 'm_ClassName', '') or ''
    except Exception:
        try:
            tree = obj.read_typetree()
            assembly = tree.get('m_AssemblyName', '') or ''
            namespace = tree.get('m_Namespace', '') or ''
            name = tree.get('m_ClassName', '') or ''
        except Exception:
            return None
    return _script_key(assembly, namespace, name)


def script_class(s, obj, strict=False):
    """Resolved (assembly, namespace, class) of a bundle MonoBehaviour."""
    cache = getattr(s, '_fx_script_cache', None)
    if cache is None:
        cache = s._fx_script_cache = {}
    pid = obj.path_id
    if pid in cache:
        key = cache[pid]
        if key is None and strict:
            raise ValueError('来源脚本类无法解析')
        return key
    key = None
    if obj.type.name == 'MonoBehaviour':
        ref = (_tree(s, pid).get('m_Script') or {})
        if ref.get('m_PathID'):
            if not ref.get('m_FileID'):
                key = _inline_script_class(s.objects.get(ref['m_PathID']))
            if key is None:
                if not hasattr(s, '_scripts'):
                    import coin_demo as cd
                    root = getattr(s, 'script_root', None) or s.path.parents[2]
                    s._scripts = cd.ps.script_types.shared(root)
                got = s._scripts.resolve(SimpleNamespace(assetsfile=obj.assets_file, **ref))
                if got.get('status') == 'resolved':
                    key = _script_key(got.get('assembly'), got.get('namespace'), got.get('class'))
    cache[pid] = key
    if key is None and strict:
        raise ValueError('来源脚本类无法解析')
    return key


def target_script_refs(s):
    """Target references for every script class available in its script dependencies."""
    cached = getattr(s, '_fx_target_script_refs', None)
    if cached is not None:
        return cached
    out = {}
    # Keep the exact references already used by target objects.
    for pid, obj in s.objects.items():
        if obj.type.name != 'MonoBehaviour':
            continue
        ref = _tree(s, pid).get('m_Script') or {}
        if not ref.get('m_PathID'):
            continue
        key = script_class(s, obj)
        if key and key not in out:
            out[key] = dict(ref)
    # Target bundles share external MonoScript bundles; a class unused by this
    # bundle is still available when its class/pathID lives in that dependency.
    if not hasattr(s, '_scripts'):
        import coin_demo as cd
        root = getattr(s, 'script_root', None) or s.path.parents[2]
        s._scripts = cd.ps.script_types.shared(root)
    s._scripts.resolve(None)
    from addressable_materials import _cab
    for index, entry in enumerate(s.env.assets[0].externals, 1):
        cab = getattr(entry, 'name', None)
        if not isinstance(cab, str) or not cab:
            path = getattr(entry, 'path', None)
            cab = _cab(path) if isinstance(path, str) else None
        if not isinstance(cab, str) or not cab:
            continue
        candidates = s._scripts.cabs.get(cab.lower(), [])
        if len(candidates) != 1:
            continue
        objects = candidates[0][1]
        for path_id, row in objects.items():
            key = _script_key(row.get('assembly'), row.get('namespace'), row.get('class'))
            if not key or key in out:
                continue
            try:
                pid = int(path_id)
            except (TypeError, ValueError):
                continue
            out[key] = {'m_FileID': index, 'm_PathID': pid}
    s._fx_target_script_refs = out
    return out


def _donor_script_map(donor, target, closure_pids, inline_cb=None):
    """Map donor-local MonoScript PathIDs onto the target's script references."""
    refs = target_script_refs(target)
    script_map = {}
    for pid in sorted(closure_pids):
        obj = donor.objects[pid]
        if obj.type.name != 'MonoBehaviour':
            continue
        ref = _tree(donor, pid).get('m_Script') or {}
        if not ref.get('m_PathID') or ref.get('m_FileID'):
            continue
        script_pid = ref['m_PathID']
        script_obj = donor.objects.get(script_pid)
        if script_obj is None or script_obj.type.name != 'MonoScript':
            continue
        key = _inline_script_class(script_obj)
        need(key is not None, '来源脚本类无法解析')
        target_ref = refs.get(key)
        if target_ref is None and inline_cb is not None:
            target_ref = inline_cb(script_obj, key)
        need(target_ref is not None, '来源脚本类在目标包缺失')
        script_map[script_pid] = target_ref
    return script_map


def target_classes(s):
    """Every script class available in target objects or their script dependencies."""
    cached = getattr(s, '_fx_classes', None)
    if cached is not None:
        return cached
    out = set(target_script_refs(s))
    s._fx_classes = out
    return out


def texture_blob(s, pid, read=None):
    """Raw texture bytes: inline image data or the exact in-bundle .resS range."""
    obj = s.objects[pid]
    need(obj.type.name == 'Texture2D', '贴图类型不符')
    tree = read(pid) if read else _tree(s, pid)
    data = tree.get('image data')
    if data:
        need(len(data) <= 32 * 1024 ** 2, '来源贴图数据超出限制')
        return bytes(data)
    stream = tree.get('m_StreamData') or {}
    path = stream.get('path')
    need(isinstance(path, str) and
         re.fullmatch(r'archive:/CAB-[0-9a-fA-F]{32}/CAB-[0-9a-fA-F]{32}[.]resS', path),
         '来源贴图流路径异常')
    leaf = path.rsplit('/', 1)[1]
    reader = obj.assets_file.parent.files.get(leaf)
    offset, size = stream.get('offset'), stream.get('size')
    need(reader is not None and type(offset) is int and offset >= 0 and type(size) is int
         and 0 < size <= 32 * 1024 ** 2 and offset + size <= reader.Length, '来源贴图流数据不完整')
    previous = reader.Position
    try:
        reader.Position = offset
        blob = reader.read_bytes(size)
    finally:
        reader.Position = previous
    need(len(blob) == size, '来源贴图流数据不完整')
    need(len(blob) == tree.get('m_CompleteImageSize', len(blob)), '来源贴图数据长度异常')
    return blob


def texture_key(s, pid):
    cache = getattr(s, '_fx_texkeys', None)
    if cache is None:
        cache = s._fx_texkeys = {}
    if pid not in cache:
        tree = _tree(s, pid)
        blob = texture_blob(s, pid)
        header = b'%d|%d|%d|%d|' % (tree['m_Width'], tree['m_Height'],
                                    tree['m_TextureFormat'], tree['m_TextureDimension'])
        cache[pid] = hashlib.sha256(header + blob).hexdigest()
    return cache[pid]


def _ref_key(s, fid, pid, stack=()):
    if fid:
        return 'x:%d:%d' % (fid, pid)
    if not pid:
        return '0'
    obj = s.objects.get(pid)
    if obj is None:
        return 'missing:%d' % pid
    kind = obj.type.name
    if kind == 'Texture2D':
        return 'T:' + texture_key(s, pid)
    if kind == 'SpriteAtlas':
        return 'A:' + _hash_atlas(s, pid)
    if kind == 'Sprite':
        if pid in stack:
            return 'cycle:' + kind
        return 'S:' + _hash_tree(s, _tree(s, pid), stack + (pid,))
    if kind in ('Shader', 'Mesh'):
        return 'R:' + kind + ':' + _sha(obj.get_raw_data())
    return 'O:' + kind + ':' + _sha(obj.get_raw_data())


def _hash_tree(s, node, stack=()):
    def norm(value):
        if isinstance(value, dict):
            if len(value) == 2 and 'm_FileID' in value and 'm_PathID' in value:
                return _ref_key(s, value['m_FileID'], value['m_PathID'], stack)
            return {k: norm(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [norm(v) for v in value]
        return value
    return _sha(json.dumps(norm(node), sort_keys=True, ensure_ascii=False, default=str).encode())


def _hash_atlas(s, pid):
    tree = _tree(s, pid)

    def norm(value):
        if isinstance(value, dict):
            if len(value) == 2 and 'm_FileID' in value and 'm_PathID' in value:
                return _ref_key(s, value['m_FileID'], value['m_PathID'])
            return {k: norm(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [norm(v) for v in value]
        return value
    payload = dict(name=tree.get('m_Name'), names=tree.get('m_PackedSpriteNamesToIndex'),
                   tag=tree.get('m_Tag'), variant=tree.get('m_IsVariant'),
                   render=norm(tree.get('m_RenderDataMap')))
    return _sha(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode())


def content_key(s, pid):
    """Cycle-free content identity of a reusable object."""
    cache = getattr(s, '_fx_keys', None)
    if cache is None:
        cache = s._fx_keys = {}
    if pid not in cache:
        obj = s.objects.get(pid)
        need(obj is not None, '引用不在本地资源包内')
        kind = obj.type.name
        if kind == 'Texture2D':
            key = 'T:' + texture_key(s, pid)
        elif kind == 'Sprite':
            key = 'S:' + _hash_tree(s, _tree(s, pid), (pid,))
        elif kind == 'SpriteAtlas':
            key = 'A:' + _hash_atlas(s, pid)
        elif kind == 'Material':
            key = 'M:' + _hash_tree(s, _tree(s, pid))
        elif kind in ('Shader', 'Mesh'):
            key = 'R:' + kind + ':' + _sha(obj.get_raw_data())
        else:
            key = 'O:' + kind + ':' + _sha(obj.get_raw_data())
        cache[pid] = key
    return cache[pid]


def target_index(s):
    """Reusable stock objects of the target bundle keyed by content."""
    cached = getattr(s, '_fx_index', None)
    if cached is not None:
        return cached
    index = {kind: {} for kind in ('Texture2D', 'Sprite', 'Material', 'Shader', 'Mesh', 'AnimatorController')}
    for pid, obj in s.objects.items():
        kind = obj.type.name
        if kind not in index:
            continue
        try:
            if kind == 'Texture2D':
                index[kind].setdefault(texture_key(s, pid), pid)
            elif kind == 'Sprite':
                index[kind].setdefault(content_key(s, pid), pid)
            elif kind == 'Material':
                index[kind].setdefault((_tree(s, pid).get('m_Name'), content_key(s, pid)), pid)
            elif kind == 'AnimatorController':
                index[kind].setdefault((_tree(s, pid).get('m_Name') or '', _sha(obj.get_raw_data())), pid)
            else:
                index[kind].setdefault((_tree(s, pid).get('m_Name'), _sha(obj.get_raw_data())), pid)
        except (ValueError, KeyError, TypeError, IndexError):
            continue
    s._fx_index = index
    return index


def _reuse_key(donor, pid):
    obj = donor.objects[pid]
    kind = obj.type.name
    if kind == 'Texture2D':
        return texture_key(donor, pid)
    if kind == 'Sprite':
        return content_key(donor, pid)
    if kind == 'Material':
        return (_tree(donor, pid).get('m_Name'), content_key(donor, pid))
    if kind in ('Shader', 'Mesh'):
        return (_tree(donor, pid).get('m_Name'), _sha(obj.get_raw_data()))
    if kind == 'AnimatorController':
        return (_tree(donor, pid).get('m_Name') or '', _sha(obj.get_raw_data()))
    return None


def _reuse_for(donor, index, pids):
    reuse = {}
    for pid in sorted(pids):
        kind = donor.objects[pid].type.name
        if kind not in index:
            continue
        key = _reuse_key(donor, pid)
        hit = index[kind].get(key) if key is not None else None
        if hit is not None:
            reuse[pid] = hit
    return reuse


def _reuse_map(donor, s, pids):
    return _reuse_for(donor, target_index(s), pids)


def _rewrite(node, mapping, remap, father=None, scripts=None, inline=None):
    """Rewrite every PPtr of a typetree copy to the target PathIDs."""
    if isinstance(node, dict):
        if len(node) == 2 and 'm_FileID' in node and 'm_PathID' in node:
            fid, pid = node['m_FileID'], node['m_PathID']
            if not fid and scripts and pid in scripts:
                return dict(scripts[pid])
            if fid:
                if inline and (fid, pid) in inline:
                    return {'m_FileID': 0, 'm_PathID': inline[(fid, pid)]}
                need(fid in remap, '来源外部依赖无法映射')
                return {'m_FileID': remap[fid], 'm_PathID': pid}
            if not pid:
                return {'m_FileID': 0, 'm_PathID': 0}
            need(pid in mapping, '来源引用不在闭包内')
            return {'m_FileID': 0, 'm_PathID': mapping[pid]}
        out = {}
        for key, value in node.items():
            if key == 'm_Father' and father is not None:
                out[key] = dict(father)
            else:
                out[key] = _rewrite(value, mapping, remap, father, scripts, inline)
        return out
    if isinstance(node, (list, tuple)):
        return [_rewrite(value, mapping, remap, father, scripts, inline) for value in node]
    return node


def _tracks(s, timeline, muted=None):
    seen, out = set(), []
    todo = [local(x) for x in _tree(s, timeline).get('m_Tracks', [])]
    while todo:
        pid = todo.pop()
        if pid in seen:
            continue
        need(pid in s.objects, '来源轨道引用无效')
        seen.add(pid)
        out.append(pid)
        tree = _tree(s, pid)
        children = [local(x) for x in tree.get('m_Children', []) or []]
        if muted is not None and (pid in muted or tree.get('m_Muted')):
            muted.add(pid)
            muted.update(children)
        todo.extend(children)
    return out


def _body_animator(s, app):
    if app.get('_anim') == _ref(0):
        ids = [p for p in _components(s, local(app['m_GameObject']))
               if p in s.objects and s.objects[p].type.name == 'Animator']
        need(len(ids) == 1, '未找到唯一角色动画组件')
        return ids[0]
    pid = local(app.get('_anim'))
    need(pid in s.objects and s.objects[pid].type.name == 'Animator', '角色动画组件无效')
    return pid


def _check_fx_animator(objects, read, track, animator, allowed, why):
    """Require a unique local Animator and unambiguous relative curve paths."""
    import zlib
    go = local(read(animator)['m_GameObject'])
    need(go in allowed and objects[go].type.name == 'GameObject', why)
    comps = [local(c['component']) for c in read(go)['m_Component']]
    need(all(p in allowed for p in comps), why)
    need([p for p in comps if objects[p].type.name == 'Animator'] == [animator], why)
    transforms = [p for p in comps if objects[p].type.name in ('Transform', 'RectTransform')]
    need(len(transforms) == 1 and local(read(transforms[0])['m_GameObject']) == go, why)
    paths = Counter()
    todo = [(transforms[0], '')]
    seen = set()
    while todo:
        tf, path = todo.pop()
        need(tf not in seen and len(seen) < MAX_OBJECTS, why)
        seen.add(tf)
        paths[zlib.crc32(path.encode())] += 1
        for ref in read(tf).get('m_Children', []):
            child = local(ref)
            need(child in allowed and local(read(child)['m_Father']) == tf, why)
            child_go = local(read(child)['m_GameObject'])
            need(child_go in allowed, why)
            name = read(child_go)['m_Name']
            need(name and '/' not in name, why)
            todo.append((child, f'{path}/{name}' if path else name))
    clips = [track.get('m_InfiniteClip')]
    for clip in track.get('m_Clips', []):
        playable = local(clip['m_Asset'])
        need(playable in allowed, why)
        clips.append(read(playable)['m_Clip'])
    need(any(_ref_pid(ref) for ref in clips), why)
    for ref in clips:
        if _ref_pid(ref):
            pid = local(ref)
            need(pid in allowed and objects[pid].type.name == 'AnimationClip', why)
            for curve in read(pid)['m_ClipBindingConstant']['genericBindings']:
                need(paths[curve['path']] == 1, why)


def _bind_target(s, model, donor, donor_model, target_director, track, value, fx_animators=None):
    """Keep body bindings on the target and local FX animation on its own subtree."""
    need(isinstance(value, dict) and not value.get('m_FileID'), '来源轨道绑定不属于来源包')
    pid = value.get('m_PathID', 0)
    if not pid:
        return _ref(0)
    app = s.apps[model][0]
    t_anim, t_go = _body_animator(s, app), local(app['m_GameObject'])
    d_app = donor.apps[donor_model][0]
    d_anim, d_go = _body_animator(donor, d_app), local(d_app['m_GameObject'])
    if pid == d_anim:
        return _ref(t_anim)
    if pid == d_go:
        return _ref(t_go)
    need(pid in donor.objects, '来源轨道绑定对象缺失')
    if fx_animators and pid in fx_animators:
        need(script_class(donor, donor.objects[track], strict=True) == ANIMATION_TRACK,
             '来源特效动画组件与轨道类型不符')
        return _ref(fx_animators[pid])
    if donor.objects[pid].type.name == 'MonoBehaviour' and pid in _components(donor, d_go):
        cls = script_class(donor, donor.objects[pid], strict=True)
        matches = [comp for comp in _components(s, t_go)
                   if s.objects[comp].type.name == 'MonoBehaviour' and script_class(s, s.objects[comp]) == cls]
        need(len(matches) <= 1, '目标轨道绑定组件不唯一')
        if matches:
            return _ref(matches[0])
        role = script_class(donor, donor.objects[track], strict=True)
        app_comps = set(_components(s, t_go))
        candidates = set()
        for row in target_director.get('m_SceneBindings', []):
            key, val = row['key'], row['value']
            if key.get('m_FileID') or not key.get('m_PathID') or key['m_PathID'] not in s.objects:
                continue
            other = s.objects[key['m_PathID']]
            if other.type.name != 'MonoBehaviour' or script_class(s, other) != role:
                continue
            v = val.get('m_PathID', 0)
            if not val.get('m_FileID') and v in app_comps and s.objects[v].type.name == 'MonoBehaviour':
                candidates.add(v)
        need(len(candidates) <= 1, '目标同类轨道绑定不唯一')
        if candidates:
            return _ref(candidates.pop())
    need(False, '来源轨道绑定点无法映射')


def _mod_donor(wrap, owner, target):
    """Adapt an imported MOD appearance wrapper to the donor interface."""
    donor_model = owner.removeprefix('story_')
    root_pid = local(wrap.app['m_GameObject'])
    app_pid = None
    root_obj = wrap.objects.get(root_pid)
    if root_obj is not None:
        try:
            root_tree = wrap.read(root_pid)
        except Exception:
            root_tree = None
        if isinstance(root_tree, dict):
            for row in root_tree.get('m_Component', []) or []:
                ref = row.get('component') or {}
                if ref.get('m_FileID'):
                    continue
                pid = local(ref)
                obj = wrap.objects.get(pid)
                if obj is not None and obj.type.name == 'MonoBehaviour':
                    tree = wrap.read(pid)
                    if isinstance(tree, dict) and 'motionList' in tree:
                        app_pid = pid
                        break
    if app_pid is None:
        for pid, obj in wrap.objects.items():
            if obj.type.name != 'MonoBehaviour':
                continue
            try:
                tree = wrap.read(pid)
            except Exception:
                continue
            if isinstance(tree, dict) and 'motionList' in tree:
                app_pid = pid
                break
    need(app_pid is not None, 'MOD 外观动作表归属不明')
    donor = SimpleNamespace(
        apps={donor_model: [wrap.app]}, objects=wrap.objects,
        trees={app_pid: wrap.app}, env=wrap.env, path=wrap.path,
        digest=wrap.digest, script_root=target.path.parents[2],
        fx_app_pids={donor_model: app_pid})
    return donor, donor_model


def _donor_source(store, selection, retire, target):
    import coin_actions as a
    import coin_transfer as transfer
    owner, stage = selection['identity'], selection['stage']
    key = (owner, stage)
    cache = getattr(target, 'fx_sources', None)
    if cache is None:
        cache = target.fx_sources = {}
    entry = cache.get(key)
    if entry is None:
        need(owner not in transfer.TRACKS,
             '跨外观连同特效暂不支持分轨别名来源，请单独选择对应分轨动作')
        if transfer.is_mod(owner):
            need(stage == 1, 'MOD 外观仅支持形态 1')
            wrap = transfer.imported(store, owner)
            donor, donor_model = _mod_donor(wrap, owner, target)
            entry = cache[key] = (donor, donor_model, wrap)
        elif transfer.external(owner):
            need(stage == 1, '内置剧情外观仅支持形态 1')
            wrap = transfer.imported(store, owner)
        else:
            phases = a.index()['phases'].get(owner)
            need(phases and 1 <= stage <= len(phases), '来源外观或形态不存在')
            other, variant = phases[stage - 1]
            wrap = transfer.stock(transfer.donor(store, other, retire), other)
        if not transfer.is_mod(owner):
            donor = getattr(wrap, 'source', None)
            need(donor is not None and hasattr(donor, 'trees'), '只有本地外观包可作为连同特效的来源')
            donor_model = next((name for name, rows in donor.apps.items()
                                if rows and rows[0] is wrap.app), None)
            if donor_model is None:
                donor_model = next((name for name, rows in donor.apps.items()
                                    if rows and rows[0] == wrap.app), None)
            need(donor_model, '来源外观模型不唯一')
            entry = cache[key] = (donor, donor_model, wrap)
    donor, donor_model, wrap = entry
    transfer.validate(wrap)
    return donor, donor_model


def _choice_ok(choice, donor_model=None, donor_slot=None):
    import coin_actions as a
    import coin_transfer as transfer
    if type(choice) is not str:
        return False
    fields = choice.split('|')
    if len(fields) != 3 or not re.fullmatch(r'[1-9][0-9]?', fields[1]):
        return False
    ident, stage, slot = fields[0], int(fields[1]), fields[2]
    if not transfer.valid(slot) or ident in transfer.TRACKS:
        return False
    if donor_slot is not None and slot != donor_slot:
        return False
    if transfer.external(ident):
        if stage != 1:
            return False
        if donor_model is not None and \
                ident.removeprefix('story_') != donor_model.removeprefix('story_'):
            return False
        return True
    phases = a.index()['phases'].get(ident)
    if not phases or not 1 <= stage <= len(phases):
        return False
    model, form = phases[stage - 1]
    if slot not in a.source_options(ident, stage):
        return False
    if donor_model is not None and \
            model.removeprefix('story_') != donor_model.removeprefix('story_'):
        return False
    return True


def _choice_token(donor_model, donor_slot, choice=None):
    """Canonical choice token stored in the director marker and read back."""
    import coin_actions as a
    import coin_transfer as transfer
    if choice is None:
        key = 'story_' + donor_model
        if transfer.is_mod(key):
            choice = key + '|1|' + donor_slot
        elif transfer.external(key) and key not in transfer.TRACKS:
            choice = key + '|1|' + donor_slot
        else:
            target = donor_model.removeprefix('story_')
            hits = [f'{ident}|{n}|{donor_slot}'
                    for ident, phases in a.index()['phases'].items()
                    for n, (model, form) in enumerate(phases, 1)
                    if model.removeprefix('story_') == target]
            if len(hits) == 1:
                choice = hits[0]
    need(choice is not None and _choice_ok(choice, donor_model, donor_slot),
         '该来源形态或动作不支持跨外观连同特效')
    return choice


def _model_facing(s, model):
    """Animator-relative body path, X parity and ancestor paths for a model."""
    cache = getattr(s, '_fx_facing', None)
    if cache is None:
        cache = s._fx_facing = {}
    if model not in cache:
        from types import SimpleNamespace
        from sprite_facing import body_rig
        app = s.apps[model][0]
        app = dict(app, _anim=_ref(_body_animator(s, app)))
        cache[model] = body_rig(SimpleNamespace(
            app=app, objects=s.objects, tree=lambda pid: _tree(s, pid)))
    return cache[model]


def _mirror_x_transform(tree):
    """Apply a horizontal mirror to a root Transform (M * L, parents unchanged)."""
    pos = tree.get('m_LocalPosition')
    if isinstance(pos, dict) and 'x' in pos:
        tree['m_LocalPosition'] = dict(pos, x=-pos['x'])
    scale = tree.get('m_LocalScale')
    if isinstance(scale, dict) and 'x' in scale:
        tree['m_LocalScale'] = dict(scale, x=-scale['x'])
    rot = tree.get('m_LocalRotation')
    if isinstance(rot, dict):
        tree['m_LocalRotation'] = dict(rot, y=-rot.get('y', 0.0), z=-rot.get('z', 0.0))
    euler = tree.get('m_LocalEulerAnglesHint')
    if isinstance(euler, dict):
        tree['m_LocalEulerAnglesHint'] = dict(
            euler, y=-euler.get('y', 0.0), z=-euler.get('z', 0.0))
    return tree


def _walk_clip_refs(tree, overwritten):
    """Walk an AnimationClip tree while skipping replaced body sprite indices."""
    def walk(node):
        if isinstance(node, dict):
            if len(node) == 2 and 'm_FileID' in node and 'm_PathID' in node:
                yield node['m_FileID'], node['m_PathID']
                return
            for key, value in node.items():
                if key == 'pptrCurveMapping' and isinstance(value, list):
                    for index, item in enumerate(value):
                        if index not in overwritten:
                            yield from walk(item)
                else:
                    yield from walk(value)
        elif isinstance(node, (list, tuple)):
            for value in node:
                yield from walk(value)
    yield from walk(tree)


def _required_script_refs(s, new_type):
    stock_sf = s.env.assets[0]
    stock_types = list(stock_sf.types)
    state = getattr(s, '_fx_new_type_state', None)
    defs = list(state.get('defs') or ()) if state else []
    script_types = _script_type_pairs(stock_sf)
    if state and state.get('script_types'):
        script_types = script_types + list(state['script_types'])
    refs = set()
    for tid in set(new_type.values()):
        if tid < len(stock_types):
            st = stock_types[tid]
            if st.class_id != 114:
                continue
            sidx = st.script_type_index
        else:
            desc = defs[tid - len(stock_types)]
            if desc['class_id'] != 114:
                continue
            sidx = desc['script_type_index']
        need(0 <= sidx < len(script_types), '克隆脚本类型索引越界')
        fid, spid = script_types[sidx]
        if spid:
            refs.add((int(fid), int(spid)))
    return refs


def _missing_preload_scripts(s, app, required_scripts):
    if not required_scripts:
        return []
    indices = [o for o in s.objects.values() if o.type.name == 'AssetBundle']
    need(len(indices) == 1, '无法确定外观依赖目录')
    ab = indices[0].read_typetree()
    matches = [x for _, x in ab['m_Container'] if x['asset'] == app['m_GameObject']]
    need(matches and len({(x['preloadIndex'], x['preloadSize']) for x in matches}) == 1,
         '外观模型没有唯一的预加载入口')
    start, count = matches[0]['preloadIndex'], matches[0]['preloadSize']
    table = ab['m_PreloadTable']
    need(0 <= start and 0 < count <= len(table) - start, '预加载范围不符')
    present = {(p['m_FileID'], p['m_PathID']) for p in table[start:start + count]}
    return sorted(required_scripts - present)


def clone_many(s, model, jobs, *, picks=None, emit_preload=True):
    """Clone one or more donor timelines + effects into one target appearance.

    ``jobs`` items carry dest/donor/donor_model/donor_slot/choice.  ``picks``
    optionally merges same-appearance +fx timeline swaps into the same app
    record.  Shared donor objects and reusable resources are deduplicated
    across jobs; one app, director and pivot record covers the whole batch.
    """
    jobs = list(jobs)
    need(jobs, '没有可克隆的跨外观特效来源')
    need(len(s.apps.get(model, ())) == 1, '动作表不唯一')
    app = s.apps[model][0]
    app_pid, = [k for k, value in s.trees.items() if value is app]
    app_obj = s.objects[app_pid]
    target_director_obj, target_director = _director(s, app)
    target_pivot = pivot(s, model)
    pivot_obj = s.objects[target_pivot]
    pivot_tree = deepcopy(_tree(s, target_pivot))
    stock_pivot_tree = deepcopy(pivot_tree)
    _, target_facing, _ = _model_facing(s, model)
    target_scale = s._rig_scale(model)
    target_pivot_scale = _transform_chain_scale(s, target_pivot)

    new_app = deepcopy(app)
    new_dir = deepcopy(target_director)
    exposed = new_dir['m_ExposedReferences']['m_References']
    sample = exposed[0] if exposed else None
    bindings = new_dir['m_SceneBindings']
    old_names = {str(entry[0] if not isinstance(entry, dict) else entry.get('first'))
                 for entry in target_director.get('m_ExposedReferences', {}).get('m_References', [])}
    need(not any(name.startswith(MARKER) or name.startswith(INLINE_MARKER)
                 for name in old_names), '导演表暴露名冲突')
    binding_by_key = {row['key']['m_PathID']: row['value']
                      for row in target_director.get('m_SceneBindings', [])
                      if not row['key'].get('m_FileID')}
    exposed_target = {}
    marker_target = {}
    pivot_children = list(pivot_tree.get('m_Children') or [])
    pivot_tree['m_Children'] = pivot_children
    seen_children = {local(ref) for ref in pivot_children}

    used = set(s.objects) | set(getattr(s, 'imports', {}))
    new_raw = {}
    new_digest = {}
    new_type = {}
    new_canon = {}
    all_sources = {}
    batch_by_donor = {}
    batch_index = {kind: dict(rows) for kind, rows in target_index(s).items()}
    mirror_cache = {}
    ext_cache = {}
    inline_pid_map = {}
    inline_new_pids = set()
    inline_type_name = {}
    inline_sources = {}
    inline_visiting = set()
    inline_script_refs = {}
    fx_wrappers = {}
    fx_wrapper_pids = set()

    def _wrapper_pid(seed, role):
        salt = 0
        while True:
            digest = hashlib.sha256(
                (f'{seed}|{role}|{salt}').encode('utf-8')).digest()
            pid = int.from_bytes(digest[:8], 'little') & 0x7fffffffffffffff
            if pid and pid not in used and pid not in fx_wrapper_pids:
                fx_wrapper_pids.add(pid)
                used.add(pid)
                return pid
            salt += 1

    def ensure_fx_wrapper_chain(donor, donor_model, chain, ratio, mirror):
        parent_key = None
        for depth in range(1, len(chain) + 1):
            key = (donor.digest, donor_model, chain[:depth])
            wrapper = fx_wrappers.get(key)
            if wrapper is None:
                go_pid, tf_pid = chain[depth - 1]
                go_obj, tf_obj = donor.objects[go_pid], donor.objects[tf_pid]
                need(go_obj.type.name == 'GameObject'
                     and tf_obj.type.name in ('Transform', 'RectTransform'),
                     '来源特效分组无效')
                go_tree = deepcopy(_tree(donor, go_pid))
                tf_tree = deepcopy(_tree(donor, tf_pid))
                comps = [c for c in (go_tree.get('m_Component') or [])
                         if local(c.get('component')) == tf_pid]
                need(len(comps) == 1 and len(go_tree.get('m_Component') or []) == 1,
                     '来源特效分组组件无法克隆')
                seed = (f'{s.family}|{model}|{donor.digest}|{donor_model}|'
                        + ','.join(f'{g}:{t}' for g, t in chain[:depth]))
                go_new = _wrapper_pid(seed, 'go')
                tf_new = _wrapper_pid(seed, 'tf')
                go_type = _target_type_id(go_obj, target_director_obj, donor, s)
                tf_type = _target_type_id(tf_obj, target_director_obj, donor, s)
                wrapper = {
                    'key': key, 'go': go_new, 'tf': tf_new,
                    'donor': donor, 'donor_go': go_pid, 'donor_tf': tf_pid,
                    'go_obj': go_obj, 'tf_obj': tf_obj,
                    'go_tree': go_tree, 'tf_tree': tf_tree,
                    'go_type': go_type, 'tf_type': tf_type,
                    'parent': parent_key, 'children': set(),
                    'top': parent_key is None,
                    'ratio': ratio if parent_key is None else None,
                    'mirror': mirror if parent_key is None else False,
                }
                fx_wrappers[key] = wrapper
                if parent_key is not None:
                    fx_wrappers[parent_key]['children'].add(tf_new)
            elif depth == 1:
                need(wrapper['ratio'] == ratio and wrapper['mirror'] == mirror,
                     '特效分组缩放设置冲突')
            parent_key = key
        return parent_key

    def append_external(descriptor, token):
        """Append a shared Unity builtin external entry to the target bundle metadata."""
        state = getattr(s, '_fx_new_type_state', None)
        if state is None:
            state = {'af': target_director_obj.assets_file, 'defs': [],
                     'slots': {}, 'script_types': [], 'externals': []}
            s._fx_new_type_state = state
        else:
            need(state['af'] is target_director_obj.assets_file, '目标序列化文件已变化')
        extras = state.setdefault('externals', [])
        for idx, token_now in enumerate(bundle_externals(s), 1):
            if token_now == token:
                return idx
        for idx, existing in enumerate(extras):
            if _external_token_from_desc(existing) == token:
                return len(s.env.assets[0].externals) + idx + 1
        extras.append(deepcopy(descriptor))
        return len(s.env.assets[0].externals) + len(extras)

    def ensure_inline_script(donor, script_obj, key):
        """Clone a donor-embedded MonoScript when the target script bundle lacks it."""
        cached = inline_script_refs.get(key)
        if cached is not None:
            return cached
        need(script_obj is not None and script_obj.type.name == 'MonoScript',
             '来源脚本类无法解析')
        need(_game_type_exists(key), '来源脚本类在目标包缺失')
        script_pid = script_obj.path_id
        tree = _tree(donor, script_pid)
        raw = copy(script_obj).save_typetree(deepcopy(tree))
        need(raw == script_obj.get_raw_data(), '来源对象不能无损往返')
        type_id = _target_type_id(script_obj, target_director_obj, donor, s)
        digest = hashlib.sha256(type_id.to_bytes(4, 'little') + raw).digest()
        new_pid = int.from_bytes(digest[:8], 'little') & 0x7fffffffffffffff
        need(new_pid, '资源编号无效')
        content = hashlib.sha256(raw).digest()
        if new_pid in new_canon:
            need(new_canon[new_pid] == content, '资源编号冲突')
        else:
            need(new_pid not in used, '资源编号冲突')
            used.add(new_pid)
            new_canon[new_pid] = content
        if new_pid not in new_raw:
            need(0 < len(raw) < 16 * 1024 ** 2, '单条克隆资源超出加载限制')
            new_raw[new_pid] = raw
            new_digest[new_pid] = digest
            new_type[new_pid] = type_id
            all_sources[new_pid] = script_pid
        ref = {'m_FileID': 0, 'm_PathID': new_pid}
        inline_script_refs[key] = ref
        return ref

    def add_synthetic(type_id, raw, source_pid):
        digest = hashlib.sha256(type_id.to_bytes(4, 'little') + raw).digest()
        new_pid = int.from_bytes(digest[:8], 'little') & 0x7fffffffffffffff
        need(new_pid, '资源编号无效')
        content = hashlib.sha256(raw).digest()
        if new_pid in new_canon:
            need(new_canon[new_pid] == content, '资源编号冲突')
        else:
            need(new_pid not in used, '资源编号冲突')
            used.add(new_pid)
            new_canon[new_pid] = content
        if new_pid not in new_raw:
            need(0 < len(raw) < 16 * 1024 ** 2, '单条克隆资源超出加载限制')
            new_raw[new_pid] = raw
            new_digest[new_pid] = digest
            new_type[new_pid] = type_id
            all_sources[new_pid] = source_pid
        return new_pid

    def clone_inline_object(cab, pid):
        token = (cab, pid)
        if token in inline_pid_map:
            return inline_pid_map[token]
        need(token not in inline_visiting, '外部资源依赖存在循环引用')
        need(cab in ext_cache, '外部资源尚未定位')
        ext = ext_cache[cab]
        obj = ext.objects[pid]
        tree = _tree(ext.source, pid, ext.tree_cache)
        ext.source.trees[pid] = tree
        need(copy(obj).save_typetree(deepcopy(tree)) == obj.get_raw_data(),
             '来源对象不能无损往返')
        if obj.type.name == 'Texture2D' and ((tree.get('m_StreamData') or {}).get('size')
                                             or not tree.get('image data')):
            blob = texture_blob(ext.source, pid,
                                lambda k: _tree(ext.source, k, ext.tree_cache))
            tree = deepcopy(tree)
            tree['image data'] = blob
            tree['m_StreamData'] = dict(offset=0, size=0, path='')
            need(len(blob) == tree.get('m_CompleteImageSize', len(blob)),
                 '来源贴图数据长度异常')
            ext.tree_cache[pid] = tree
            ext.source.trees[pid] = tree
        inline_visiting.add(token)
        try:
            local = {}
            ext_refs = []
            for ref_fid, ref_pid in _walk_refs(tree):
                if not ref_pid:
                    continue
                if not ref_fid:
                    need(ref_pid in ext.objects,
                         '外部资源引用不在资源包内（' + cab + '）')
                    local[ref_pid] = clone_inline_object(cab, ref_pid)
                else:
                    ext_refs.append((ref_fid, ref_pid))
            inline = {}
            for ref_fid, ref_pid in ext_refs:
                if (ref_fid, ref_pid) in ext.inline:
                    child_cab, child_pid = ext.inline[(ref_fid, ref_pid)]
                    inline[(ref_fid, ref_pid)] = clone_inline_object(child_cab, child_pid)
                else:
                    need(ref_fid in ext.remap, '来源外部依赖无法映射')
            final_tree = _rewrite(tree, local, ext.remap, inline=inline)
            target_type = _target_type_id(obj, target_director_obj, ext.source, s)
            raw = copy(obj).save_typetree(final_tree)
            need(0 < len(raw) < 16 * 1024 ** 2 and obj.type_id >= 0,
                 '单条克隆资源超出加载限制')
            new_pid = _deterministic_pid(target_type, raw)
            need(new_pid, '资源编号无效')
            content = hashlib.sha256(raw).digest()
            if new_pid in new_canon:
                need(new_canon[new_pid] == content, '资源编号冲突')
            else:
                need(new_pid not in used, '资源编号冲突')
                used.add(new_pid)
                new_canon[new_pid] = content
            if new_pid not in new_raw:
                new_raw[new_pid] = raw
                new_digest[new_pid] = hashlib.sha256(
                    target_type.to_bytes(4, 'little') + raw).digest()
                new_type[new_pid] = target_type
            inline_sources.setdefault(new_pid, (cab, pid))
            inline_type_name.setdefault(new_pid, obj.type.name)
            inline_pid_map[token] = new_pid
            inline_new_pids.add(new_pid)
            return new_pid
        finally:
            inline_visiting.remove(token)

    job_reports = []
    swapped = {}
    app_dests = set(picks or {})
    for job in jobs:
        dest = job['dest']
        donor = job['donor']
        donor_model = job['donor_model']
        donor_slot = job['donor_slot']
        need(dest not in swapped and dest not in app_dests, '目标动作位置重复')
        need(len(donor.apps.get(donor_model, ())) == 1, '来源动作表不唯一')
        t_tid = tl.donor_of(s, model, dest)
        need(t_tid in s.refs and s.trees.get(t_tid, {}).get('m_Name'), '目标动作时间轴无效')
        d_tid = tl.donor_of(donor, donor_model, donor_slot)
        d_name = _tree(donor, d_tid).get('m_Name')
        need(d_name, '来源时间轴缺少名称')
        need(not (donor_model == model or (donor.digest == s.digest and d_tid == t_tid)), '来源与目标相同')
        choice = _choice_token(donor_model, donor_slot, job.get('choice'))

        timeline_pids, names = closure(donor, d_tid)
        name_cache = getattr(donor, '_fx_closure_names', None)
        if name_cache is None:
            name_cache = donor._fx_closure_names = {}
        if d_tid in name_cache:
            names = set(name_cache[d_tid])
        else:
            name_cache[d_tid] = frozenset(names)
        marker_name = MARKER + choice
        need(old_names.isdisjoint(names) and marker_name not in old_names
             and marker_name not in names, '导演表暴露名冲突')
        donor_director_obj, donor_director = _director(donor, donor.apps[donor_model][0])
        fx_pids, roots, extra_roots, transit_gos = _fx_closure(
            donor, donor_director, names, timeline_pids, with_extras=True)
        transit_body = None
        if transit_gos and donor_model in getattr(donor, 'fx_app_pids', {}):
            transit_body = _tree(s, local(app['sprenderer_charactermotion']))
        closure_pids = timeline_pids | fx_pids
        need(len(closure_pids) <= MAX_OBJECTS, '闭包对象数量超出上限')
        control_info = _donor_control_info(donor, d_tid, names, roots)
        control_tracks = set(control_info['tracks'])
        # Unity Timeline AudioTracks reference AudioClips whose payload lives
        # in the donor bundle's .resS stream.  carra2 can only replace an
        # existing bundle resource, not append a new audio stream, so a MOD
        # donor's embedded audio (plus AudioPlayableAsset, a Unity.Timeline
        # MonoScript class absent from many target script bundles) cannot be
        # carried self-contained.  Drop those tracks instead of failing the
        # whole visual clone; body/effect/camera/FMOD tracks are unaffected.
        audio_tracks = set()
        for pid in closure_pids:
            obj = donor.objects[pid]
            if obj.type.name != 'MonoBehaviour':
                continue
            try:
                if script_class(donor, obj) == ('Unity.Timeline', 'UnityEngine.Timeline', 'AudioTrack'):
                    audio_tracks.add(pid)
            except ValueError:
                continue
        pruned_audio = len(audio_tracks)
        pruned_control = len(control_tracks)
        prune_tracks = audio_tracks | (control_tracks & set(closure_pids))
        if prune_tracks:
            patch = dict(getattr(donor, '_fx_tree_patch', {}) or {})
            for pid in sorted(closure_pids):
                obj = donor.objects[pid]
                if pid in prune_tracks or obj.type.name != 'MonoBehaviour':
                    continue
                tree = _tree(donor, pid)
                if not isinstance(tree, dict):
                    continue
                out = None
                for field in ('m_Tracks', 'm_Children'):
                    rows = tree.get(field)
                    if not isinstance(rows, list):
                        continue
                    kept_rows = [row for row in rows
                                 if not (isinstance(row, dict) and not row.get('m_FileID')
                                         and row.get('m_PathID') in prune_tracks)]
                    if len(kept_rows) != len(rows):
                        if out is None:
                            out = deepcopy(tree)
                        out[field] = kept_rows
                if out is not None:
                    patch[pid] = out
            donor._fx_tree_patch = patch
            original = set(closure_pids)
            seeds = {d_tid}
            for name in names:
                seeds.update((roots[name][0], roots[name][1], roots[name][2]))
            for ego, etf in extra_roots:
                seeds.update((ego, etf))
            kept = set()
            todo = list(seeds)
            while todo:
                pid = todo.pop()
                if pid in kept or pid not in original:
                    continue
                kept.add(pid)
                for fid, ref_pid in _walk_refs(_tree(donor, pid), skip=('m_Father', 'm_Script')):
                    if ref_pid and not fid and ref_pid in original and ref_pid not in kept:
                        todo.append(ref_pid)
            need(d_tid in kept and all(roots[n][0] in kept and roots[n][2] in kept
                                       for n in roots)
                 and all(g in kept and t in kept for g, t in extra_roots),
                 '来源时间轴轨道裁剪后引用不完整')
            closure_pids = kept
            extra_roots = [(g, t) for g, t in extra_roots if g in kept and t in kept]
        exposed_needed = set()
        for pid in closure_pids:
            if donor.objects[pid].type.name == 'MonoBehaviour':
                _exposed_names(_tree(donor, pid), exposed_needed)
        classes = {script_class(donor, donor.objects[pid], strict=True)
                   for pid in closure_pids if donor.objects[pid].type.name == 'MonoBehaviour'}
        script_map = _donor_script_map(
            donor, s, closure_pids,
            inline_cb=lambda script_obj, key, d=donor: ensure_inline_script(d, script_obj, key))
        allowed_classes = target_classes(s) | set(inline_script_refs)
        need(not (classes - allowed_classes), '来源脚本类在目标包缺失')
        donor_body, donor_facing, donor_paths = _model_facing(donor, donor_model)
        from sprite_facing import (body_mapping_indices, body_rig_scale, body_scale_ratio,
                                   body_sprite_indices, mirror_sprite, scale_sprite)
        donor_prefab = SimpleNamespace(
            app=donor.apps[donor_model][0], objects=donor.objects,
            tree=lambda pid: _tree(donor, pid))
        scale_x, scale_y = body_scale_ratio(body_rig_scale(donor_prefab), target_scale)
        scale_body = scale_x != 1 or scale_y != 1
        mirror_body = donor_facing != target_facing
        try:
            donor_pivot = pivot(donor, donor_model)
            donor_pivot_scale = _transform_chain_scale(donor, donor_pivot)
            fx_ratio = tuple(abs(a / b) for a, b in zip(donor_pivot_scale, target_pivot_scale))
            need(all(math.isfinite(r) and 0.01 < r < 100 for r in fx_ratio),
                 '特效缩放比例超出范围')
            if all(abs(r - 1.0) <= 1e-4 for r in fx_ratio):
                fx_ratio = (1.0, 1.0, 1.0)
        except ValueError:
            fx_ratio = (1.0, 1.0, 1.0)
        clip_mirror = {}
        body_sprites = set()
        if mirror_body or scale_body:
            for cpid in sorted(closure_pids):
                if donor.objects[cpid].type.name != 'AnimationClip':
                    continue
                ctree = _tree(donor, cpid)
                clip_bindings = (ctree.get('m_ClipBindingConstant') or {}).get(
                    'genericBindings', [])
                if not any(b.get('typeID') == 212 and b.get('path') == donor_body
                           and b.get('isPPtrCurve') for b in clip_bindings):
                    continue
                overrides = {}
                indices = (body_mapping_indices(ctree, donor_body, donor_paths)
                           if mirror_body else body_sprite_indices(ctree, donor_body))
                for idx in indices:
                    mapping = ctree['m_ClipBindingConstant']['pptrCurveMapping']
                    need(0 <= idx < len(mapping), '精灵曲线映射越界')
                    ref = mapping[idx]
                    need(isinstance(ref, dict) and not ref.get('m_FileID')
                         and ref.get('m_PathID') in donor.objects
                         and donor.objects[ref['m_PathID']].type.name == 'Sprite',
                         '主体动画引用无法镜像的精灵')
                    sprite_pid = ref['m_PathID']
                    body_sprites.add(sprite_pid)
                    if not mirror_body:
                        continue
                    mkey = (donor.digest, sprite_pid)
                    hit = mirror_cache.get(mkey)
                    if hit is None:
                        sprite_tree, texture_obj, texture_tree = mirror_sprite(
                            donor_prefab, donor.objects[sprite_pid])
                        if scale_body:
                            scale_sprite(sprite_tree, scale_x, scale_y)
                        tex_type = _target_type_id(texture_obj, target_director_obj, donor, s)
                        tex_raw = copy(texture_obj).save_typetree(texture_tree)
                        tex_pid = add_synthetic(tex_type, tex_raw, texture_obj.path_id)
                        sprite_tree['m_RD']['texture'] = _ref(tex_pid)
                        sprite_type = _target_type_id(
                            donor.objects[sprite_pid], target_director_obj, donor, s)
                        sprite_raw = copy(donor.objects[sprite_pid]).save_typetree(sprite_tree)
                        hit = mirror_cache[mkey] = add_synthetic(
                            sprite_type, sprite_raw, sprite_pid)
                    overrides[idx] = hit
                if overrides:
                    clip_mirror[cpid] = overrides
        dropped_pids = set()
        if clip_mirror:
            original = set(closure_pids)
            seeds = {d_tid}
            for name in roots:
                seeds.update((roots[name][0], roots[name][1], roots[name][2]))
            for ego, etf in extra_roots:
                seeds.update((ego, etf))
            kept = set()
            todo = list(seeds)
            while todo:
                pid = todo.pop()
                if pid in kept or pid not in original:
                    continue
                kept.add(pid)
                tree = _tree(donor, pid)
                walker = (_walk_clip_refs(tree, clip_mirror[pid])
                          if pid in clip_mirror else _walk_refs(tree))
                for fid, ref_pid in walker:
                    if ref_pid and not fid and ref_pid in original and ref_pid not in kept:
                        todo.append(ref_pid)
            need(d_tid in kept and all(roots[n][0] in kept for n in roots)
                 and all(g in kept and t in kept for g, t in extra_roots),
                 '主体动画镜像后引用不完整')
            dropped_pids = original - kept
            closure_pids = kept
            extra_roots = [(g, t) for g, t in extra_roots if g in kept and t in kept]

        # Target bundles cannot receive object types absent from their
        # SerializedFile type table.  Optional components (for example
        # SkinnedMeshRenderer on an effect trail, or a MOD collider) are
        # removed from their owning GameObject; core/animated objects still
        # fail below instead of being silently dropped.
        unsupported = {}
        for pid in sorted(closure_pids):
            obj = donor.objects[pid]
            if obj.type.name in ALLOWED or obj.type.name == 'MonoBehaviour':
                continue
            owners = []
            for go in closure_pids:
                if donor.objects[go].type.name != 'GameObject':
                    continue
                comps = _tree(donor, go).get('m_Component', []) or []
                if any(local(c['component']) == pid for c in comps):
                    owners.append(go)
            if len(owners) == 1:
                unsupported[pid] = owners[0]
        if unsupported:
            patch = dict(getattr(donor, '_fx_tree_patch', {}) or {})
            for go in set(unsupported.values()):
                tree = deepcopy(_tree(donor, go))
                tree['m_Component'] = [
                    c for c in (tree.get('m_Component') or [])
                    if unsupported.get(local(c['component'])) != go]
                patch[go] = tree
            donor._fx_tree_patch = patch
            original = set(closure_pids)
            seeds = {d_tid}
            for name in roots:
                seeds.update((roots[name][0], roots[name][1], roots[name][2]))
            for ego, etf in extra_roots:
                seeds.update((ego, etf))
            kept = set()
            todo = list(seeds)
            while todo:
                pid = todo.pop()
                if pid in kept or pid not in original:
                    continue
                kept.add(pid)
                tree = _tree(donor, pid)
                for fid, ref_pid in _walk_refs(tree, skip=('m_Father', 'm_Script')):
                    if ref_pid and not fid and ref_pid in original and ref_pid not in kept:
                        todo.append(ref_pid)
            need(d_tid in kept and all(
                roots[n][0] in kept and roots[n][2] in kept for n in roots)
                and all(g in kept and t in kept for g, t in extra_roots),
                '不支持的对象类型无法安全裁剪')
            dropped_pids |= original - kept
            closure_pids = kept
            extra_roots = [(g, t) for g, t in extra_roots if g in kept and t in kept]
        root_tfs = {roots[name][2] for name in roots}
        extra_tfs = {tf for _, tf in extra_roots}
        root_parent = {}
        root_wrapper = {}
        for name in roots:
            chain = roots[name][3] if len(roots[name]) > 3 else ()
            if chain:
                wkey = ensure_fx_wrapper_chain(
                    donor, donor_model, chain, fx_ratio, mirror_body)
                root_parent[roots[name][2]] = fx_wrappers[wkey]['tf']
                root_wrapper[name] = wkey
            else:
                root_parent[roots[name][2]] = target_pivot
        for _, etf in extra_roots:
            root_parent[etf] = target_pivot
        wrapped_root_tfs = {roots[name][2] for name in root_wrapper}
        direct_top_tfs = (root_tfs - wrapped_root_tfs) | extra_tfs
        top_tfs = root_tfs | extra_tfs
        reuse = {}
        for pid in closure_pids:
            key = (donor.digest, pid, pid in top_tfs)
            if key in batch_by_donor:
                reuse[pid] = batch_by_donor[key]
        for pid, hit in _reuse_for(donor, batch_index, closure_pids).items():
            if pid not in reuse:
                reuse[pid] = hit
        if scale_body and not mirror_body:
            # Body sprites are resized for the target rig; never reuse the stock-sized copy.
            for pid in body_sprites:
                reuse.pop(pid, None)
        needed_pids = [pid for pid in closure_pids if pid not in reuse]
        remap, inline_map = _plan_external_inline(
            donor, s, needed_pids, ext_cache, append_external=append_external)
        inline_placeholder = {
            key: _inline_virtual_pid(token[0], token[1])
            for key, token in inline_map.items()}
        inline_final = {}
        inline_before = len(inline_pid_map)
        for key, token in inline_map.items():
            inline_final[key] = clone_inline_object(token[0], token[1])
        need(len(closure_pids) + (len(inline_pid_map) - inline_before) <= MAX_OBJECTS,
             '闭包对象数量超出上限')
        canon_map = dict(reuse)
        canon_map.update({pid: pid for pid in closure_pids if pid not in reuse})
        canon_map.update({pid: 0 for pid in dropped_pids})
        final_map = dict(reuse)
        final_map.update({pid: 0 for pid in dropped_pids})
        activation = None
        if control_info['intervals']:
            duration = _f32(float(_tree(donor, d_tid).get('m_FixedDuration') or 0.0))
            need(duration > 0 and math.isfinite(duration), '来源时间轴时长无效')
            by_crc = {}
            for exposed_name, start, end in control_info['intervals']:
                root = roots.get(exposed_name)
                need(root is not None and len(root) > 4, '来源 ControlTrack 暴露引用无法解析')
                crc = zlib.crc32(root[4].encode('utf-8')) & 0xffffffff
                by_crc.setdefault(crc, []).append((start, end))
            curves = sorted(by_crc.items())
            need(curves, '来源 ControlTrack 缺少有效激活区间')
            detail, index = map(int, dest.split('/'))
            seed = (f'{s.family}|{model}|{donor.digest}|{donor_model}|{donor_slot}|'
                    f'{dest}|activate')

            def activation_pid(role):
                salt = 0
                while True:
                    digest = hashlib.sha256(
                        f'{seed}|{role}|{salt}'.encode('utf-8')).digest()
                    value = int.from_bytes(digest[:8], 'little') & 0x7fffffffffffffff
                    if value and value not in used and value not in new_raw \
                            and value not in new_canon:
                        used.add(value)
                        return value
                    salt += 1

            clip_pid = activation_pid('clip')
            playable_pid = activation_pid('playable')
            track_pid = activation_pid('track')
            act_name = f'MOS_ControlActivate_{detail}_{index}'
            src_track, src_playable, src_clip = _donor_activation_sources(
                donor, d_tid, closure_pids)
            clip_src_obj = donor.objects[src_clip]
            clip_tree = _activation_clip_tree(
                _tree(donor, src_clip), curves, duration, act_name)
            clip_raw = copy(clip_src_obj).save_typetree(clip_tree)
            need(0 < len(clip_raw) < 16 * 1024 ** 2, '克隆激活片段超出加载限制')
            clip_tid = _target_type_id(clip_src_obj, target_director_obj, donor, s)
            stock_track_obj, stock_track_tree, stock_playable_obj, \
                stock_playable_tree, clip_entry_tmpl = _stock_activation_templates(s, model)
            playable_tree = _activation_playable_tree(
                stock_playable_tree, clip_pid, act_name)
            playable_raw = copy(stock_playable_obj).save_typetree(playable_tree)
            track_tree = _activation_track_tree(
                stock_track_tree, clip_entry_tmpl, playable_pid, track_pid,
                duration, act_name)
            track_raw = copy(stock_track_obj).save_typetree(track_tree)
            need(0 < len(playable_raw) < 16 * 1024 ** 2 and
                 0 < len(track_raw) < 16 * 1024 ** 2,
                 '克隆激活轨道超出加载限制')
            playable_tid = _target_type_id(stock_playable_obj, target_director_obj, donor, s)
            track_tid = _target_type_id(stock_track_obj, target_director_obj, donor, s)
            for new_pid, tid, raw, source_pid in (
                    (clip_pid, clip_tid, clip_raw, src_clip),
                    (playable_pid, playable_tid, playable_raw, src_playable),
                    (track_pid, track_tid, track_raw, src_track)):
                need(new_pid not in new_raw and new_pid not in new_canon, '资源编号冲突')
                new_raw[new_pid] = raw
                new_type[new_pid] = tid
                new_digest[new_pid] = hashlib.sha256(
                    tid.to_bytes(4, 'little') + raw).digest()
                new_canon[new_pid] = hashlib.sha256(raw).digest()
                all_sources[new_pid] = source_pid
            activation = dict(clip=clip_pid, playable=playable_pid, track=track_pid,
                              curves=len(curves), duration=duration)
        target_anim = _body_animator(s, app)
        new_ids = {}
        target_types = {}
        text_cache = {}
        for pid in sorted(closure_pids):
            if pid in reuse:
                continue
            obj = donor.objects[pid]
            target_types[pid] = _target_type_id(
                obj, target_director_obj, donor, s, inline_script_refs=inline_script_refs)
            tree = _tree(donor, pid, text_cache)
            patch = getattr(donor, '_fx_tree_patch', None) or {}
            check_tree = obj.read_typetree() if pid in patch else tree
            need(copy(obj).save_typetree(deepcopy(check_tree)) == obj.get_raw_data(),
                 '来源对象不能无损往返')
            if (transit_body and obj.type.name in ('MeshRenderer', 'SpriteRenderer', 'ParticleSystemRenderer')
                    and _ref_pid(tree['m_GameObject']) in transit_gos
                    and tree['m_SortingLayerID'] == tree['m_SortingLayer'] == 0
                    and tree['m_SortingOrder'] < 0):
                # Keep negative background orders relative to the target body, like stock BGBurn.
                tree = text_cache[pid] = dict(tree, m_SortingLayerID=transit_body['m_SortingLayerID'],
                                              m_SortingLayer=transit_body['m_SortingLayer'])
            if pid in control_info['particles']:
                # shortcut: activation starts simulation, use native Control for seeking or retiming.
                tree = text_cache[pid] = dict(tree, playOnAwake=True)
            if obj.type.name == 'Texture2D' and ((tree.get('m_StreamData') or {}).get('size')
                                                 or not tree.get('image data')):
                blob = texture_blob(donor, pid, lambda k: _tree(donor, k, text_cache))
                tree = deepcopy(tree)
                tree['image data'] = blob
                tree['m_StreamData'] = dict(offset=0, size=0, path='')
                need(len(blob) == tree.get('m_CompleteImageSize', len(blob)), '来源贴图数据长度异常')
                text_cache[pid] = tree
            father = _ref(root_parent[pid]) if pid in root_parent else None
            canon = _rewrite(tree, canon_map, remap, father=father, scripts=script_map,
                             inline=inline_placeholder)
            if pid == d_tid and activation is not None:
                canon['m_Tracks'] = list(canon.get('m_Tracks') or []) + [
                    _ref(activation['track'])]
            if pid in clip_mirror:
                mapping = canon['m_ClipBindingConstant']['pptrCurveMapping']
                for idx, sprite_pid in clip_mirror[pid].items():
                    mapping[idx] = _ref(sprite_pid)
            if scale_body and not mirror_body and pid in body_sprites:
                scale_sprite(canon, scale_x, scale_y)
            if pid in direct_top_tfs:
                _scale_effect_transform(canon, fx_ratio, mirror_body)
            c_raw = copy(obj).save_typetree(canon)
            target_type_id = target_types[pid]
            new_pid = int.from_bytes(hashlib.sha256(
                target_type_id.to_bytes(4, 'little') + c_raw).digest()[:8], 'little') & 0x7fffffffffffffff
            need(new_pid, '资源编号无效')
            if new_pid in new_canon:
                need(new_canon[new_pid] == hashlib.sha256(c_raw).digest(), '资源编号冲突')
                new_ids[pid] = new_pid
                final_map[pid] = new_pid
                continue
            need(new_pid not in used, '资源编号冲突')
            used.add(new_pid)
            new_ids[pid] = new_pid
            new_canon[new_pid] = hashlib.sha256(c_raw).digest()
            final_map[pid] = new_pid
        for pid, new_pid in new_ids.items():
            if new_pid in new_raw:
                continue
            obj = donor.objects[pid]
            tree = _tree(donor, pid, text_cache)
            father = _ref(root_parent[pid]) if pid in root_parent else None
            final_tree = _rewrite(tree, final_map, remap, father=father, scripts=script_map,
                                  inline=inline_final)
            if pid == d_tid and activation is not None:
                final_tree['m_Tracks'] = list(final_tree.get('m_Tracks') or []) + [
                    _ref(activation['track'])]
            if pid in clip_mirror:
                mapping = final_tree['m_ClipBindingConstant']['pptrCurveMapping']
                for idx, sprite_pid in clip_mirror[pid].items():
                    mapping[idx] = _ref(sprite_pid)
            if scale_body and not mirror_body and pid in body_sprites:
                scale_sprite(final_tree, scale_x, scale_y)
            if pid in direct_top_tfs:
                _scale_effect_transform(final_tree, fx_ratio, mirror_body)
            raw = copy(obj).save_typetree(final_tree)
            need(0 < len(raw) < 16 * 1024 ** 2 and obj.type_id >= 0, '单条克隆资源超出加载限制')
            new_raw[new_pid] = raw
            new_digest[new_pid] = hashlib.sha256(
                target_types[pid].to_bytes(4, 'little') + raw).digest()
            new_type[new_pid] = target_types[pid]
        need(final_map.get(d_tid) in new_raw, '来源时间轴不在克隆结果内')
        for name, wkey in root_wrapper.items():
            root_pid = final_map[roots[name][2]]
            need(root_pid and (root_pid in new_raw or root_pid in final_map.values()),
                 '克隆特效根不在新增记录内')
            fx_wrappers[wkey]['children'].add(root_pid)
        for pid in closure_pids:
            batch_by_donor[(donor.digest, pid, pid in top_tfs)] = final_map[pid]
            if scale_body and not mirror_body and pid in body_sprites:
                continue
            key = _reuse_key(donor, pid)
            if key is not None:
                batch_index.setdefault(donor.objects[pid].type.name, {}).setdefault(key, final_map[pid])
        for pid, new_pid in new_ids.items():
            if new_pid in new_raw:
                all_sources[new_pid] = pid

        for name in sorted(exposed_needed):
            need(name in roots, '来源暴露引用无对应特效根')
            obj_pid = final_map[roots[name][0]]
            need(name not in old_names, '导演表暴露名冲突')
            if name in exposed_target:
                need(exposed_target[name] == obj_pid, '导演表暴露名冲突')
                continue
            value = _ref(obj_pid)
            if isinstance(sample, dict) and 'first' in sample:
                exposed.append({'first': name, 'second': value})
            else:
                exposed.append((name, value))
            exposed_target[name] = obj_pid
        marker_pid = final_map[d_tid]
        if marker_name in marker_target:
            need(marker_target[marker_name] == marker_pid, '导演表暴露名冲突')
        else:
            need(marker_name not in old_names and marker_name not in exposed_target, '导演表暴露名冲突')
            if isinstance(sample, dict) and 'first' in sample:
                exposed.append({'first': marker_name, 'second': _ref(marker_pid)})
            else:
                exposed.append((marker_name, _ref(marker_pid)))
            marker_target[marker_name] = marker_pid

        donor_bindings = {}
        fx_animators = {p: final_map[p] for p in fx_pids if p in final_map
                        and donor.objects[p].type.name == 'Animator' and final_map[p] in new_raw}
        selected_tracks = set(_tracks(donor, d_tid))
        for row in donor_director.get('m_SceneBindings', []):
            key = row['key']
            need(not key.get('m_FileID'), '来源轨道绑定不属于来源包')
            if key['m_PathID'] in selected_tracks:
                need(key['m_PathID'] not in donor_bindings, '来源轨道绑定不唯一')
                donor_bindings[key['m_PathID']] = row['value']
        for track in sorted(selected_tracks):
            value = donor_bindings.get(track)
            if value is None:
                continue
            mapped = _bind_target(s, model, donor, donor_model, target_director, track, value, fx_animators)
            mapped_pid = mapped.get('m_PathID', 0)
            if mapped_pid in new_raw:
                pid = local(value)
                need(fx_animators.get(pid) == mapped_pid, '来源轨道绑定指向非法克隆体')
                _check_fx_animator(donor.objects, lambda p: _tree(donor, p), _tree(donor, track),
                                   pid, closure_pids, '来源特效动画层级或曲线路径不唯一')
            elif mapped_pid:
                need(mapped_pid in s.objects and mapped_pid not in new_raw, '来源轨道绑定指向克隆体')
            new_track_pid = final_map[track]
            if new_track_pid in binding_by_key:
                prior = binding_by_key[new_track_pid]
                need(not prior.get('m_FileID') and prior.get('m_PathID', 0) == mapped_pid,
                     '目标导演表已存在同名轨道绑定')
                continue
            binding_by_key[new_track_pid] = mapped
            bindings.append({'key': _ref(new_track_pid), 'value': mapped})
        if activation is not None:
            need(activation['track'] not in binding_by_key,
                 '目标导演表已存在激活轨道绑定')
            binding_by_key[activation['track']] = _ref(target_anim)
            bindings.append({'key': _ref(activation['track']),
                             'value': _ref(target_anim)})

        for name in sorted(names):
            root_pid = final_map[roots[name][2]]
            need(root_pid in new_raw, '克隆特效根不在新增记录内')
            wkey = root_wrapper.get(name)
            top_pid = fx_wrappers[wkey]['tf'] if wkey else root_pid
            if top_pid in seen_children:
                continue
            pivot_children.append(_ref(top_pid))
            seen_children.add(top_pid)
        for _, etf in extra_roots:
            top_pid = final_map[etf]
            need(top_pid in new_raw, '克隆特效场景不在新增记录内')
            if top_pid in seen_children:
                continue
            pivot_children.append(_ref(top_pid))
            seen_children.add(top_pid)

        detail, index = map(int, dest.split('/'))
        rows = [row for row in new_app['motionList'] if row['_motiondetail'] == detail]
        need(len(rows) == 1 and index < len(rows[0]['timelineAssets']), '目标动作位置无效')
        need(local(rows[0]['timelineAssets'][index]) == t_tid, '目标动作时间轴已变化')
        rows[0]['timelineAssets'][index] = _ref(final_map[d_tid])
        swapped[dest] = final_map[d_tid]
        job_reports.append(dict(
            dest=dest, donor=donor_model, donorSlot=donor_slot, timeline=d_name,
            closure=len(closure_pids), reused=len(reuse),
            reusedByType=dict(Counter(donor.objects[p].type.name for p in reuse)),
            clonedByType=dict(Counter(donor.objects[p].type.name
                                      for p in closure_pids if p not in reuse)),
            exposed=len(exposed_needed),
            tracks=len(_tracks(donor, d_tid)) + (1 if activation is not None else 0),
            prunedAudioTracks=pruned_audio,
            prunedControlTracks=pruned_control,
            activationClip=(activation['clip'] if activation is not None else 0),
            activationTrack=(activation['track'] if activation is not None else 0),
            choice=choice, timelinePid=final_map[d_tid]))

    for dest, src in (picks or {}).items():
        need(dest not in swapped, '目标动作位置重复')
        d, i = map(int, dest.split('/'))
        rows = [row for row in new_app['motionList'] if row['_motiondetail'] == d]
        need(len(rows) == 1 and i < len(rows[0]['timelineAssets']), '目标动作位置无效')
        tid = tl.donor_of(s, model, src)
        need(tid in s.refs and s.trees.get(tid, {}).get('m_Name'), '来源时间轴无效')
        need(local(rows[0]['timelineAssets'][i]) != tid, '来源与目标相同')
        rows[0]['timelineAssets'][i] = _ref(tid)

    for wrapper in (fx_wrappers[k] for k in sorted(fx_wrappers)):
        need(wrapper['children'], '克隆特效分组缺少子节点')
        go_tree = deepcopy(wrapper['go_tree'])
        tf_tree = deepcopy(wrapper['tf_tree'])
        comps = [c for c in (go_tree.get('m_Component') or [])
                 if local(c.get('component')) == wrapper['donor_tf']]
        need(len(comps) == 1, '来源特效分组组件无效')
        comp = deepcopy(comps[0])
        comp['component'] = _ref(wrapper['tf'])
        go_tree['m_Component'] = [comp]
        tf_tree['m_GameObject'] = _ref(wrapper['go'])
        parent_tf = (fx_wrappers[wrapper['parent']]['tf']
                     if wrapper['parent'] is not None else target_pivot)
        tf_tree['m_Father'] = _ref(parent_tf)
        tf_tree['m_Children'] = [_ref(pid) for pid in sorted(wrapper['children'])]
        if wrapper['top']:
            _scale_effect_transform(tf_tree, wrapper['ratio'], wrapper['mirror'])
        go_raw = copy(wrapper['go_obj']).save_typetree(go_tree)
        tf_raw = copy(wrapper['tf_obj']).save_typetree(tf_tree)
        for pid, raw, tid, src_pid in (
                (wrapper['go'], go_raw, wrapper['go_type'], wrapper['donor_go']),
                (wrapper['tf'], tf_raw, wrapper['tf_type'], wrapper['donor_tf'])):
            need(pid not in new_raw and pid not in new_canon, '资源编号冲突')
            new_raw[pid] = raw
            new_type[pid] = tid
            new_digest[pid] = hashlib.sha256(
                tid.to_bytes(4, 'little') + raw).digest()
            new_canon[pid] = hashlib.sha256(raw).digest()
            all_sources[pid] = src_pid

    if inline_new_pids:
        inline_marker = INLINE_MARKER + ','.join(str(pid) for pid in sorted(inline_new_pids))
        need(inline_marker not in old_names and inline_marker not in exposed_target,
             '导演表暴露名冲突')
        inline_ref = _ref(min(inline_new_pids))
        if isinstance(sample, dict) and 'first' in sample:
            exposed.append({'first': inline_marker, 'second': inline_ref})
        else:
            exposed.append((inline_marker, inline_ref))
        exposed_target[inline_marker] = min(inline_new_pids)

    need(app_obj.save_typetree(app) == app_obj.get_raw_data(), '动作表不能无损往返')
    need(target_director_obj.get_raw_data() == target_director_obj.save_typetree(target_director),
         '导演表不能无损往返')
    need(pivot_obj.get_raw_data() == pivot_obj.save_typetree(stock_pivot_tree),
         '目标特效挂点不能无损往返')
    if not hasattr(s, 'imports'):
        s.imports = {}
    for new_pid, digest in new_digest.items():
        need(s.imports.get(new_pid, digest) == digest, '资源编号冲突')
        s.imports[new_pid] = digest
    required_scripts = _required_script_refs(s, new_type)
    missing_scripts = _missing_preload_scripts(s, app, required_scripts)
    if missing_scripts:
        root_pid = local(app['m_GameObject'])
        if not hasattr(s, 'extra_scripts'):
            s.extra_scripts = {}
        s.extra_scripts.setdefault(root_pid, set()).update(missing_scripts)
    preload_records = list(s.preload()) if (emit_preload and missing_scripts) else []
    state = getattr(s, '_fx_new_type_state', None)
    new_defs = len(state['defs']) if state and state.get('defs') else 0
    extra_ext = len(state.get('externals') or ()) if state else 0
    need(len(new_raw) + 3 + len(preload_records) + (1 if (new_defs or extra_ext) else 0) <= b.MAX_RECORDS,
         '动作对象数量超出上限，请减少片段')
    records = [(f'{s.family}/{app_pid}.{app_obj.type_id}', app_obj.save_typetree(new_app))]
    records.append((f'{s.family}/{target_director_obj.path_id}.{target_director_obj.type_id}',
                    target_director_obj.save_typetree(new_dir)))
    records.append((f'{s.family}/{pivot_obj.path_id}.{pivot_obj.type_id}',
                    pivot_obj.save_typetree(pivot_tree)))
    for new_pid in sorted(new_raw):
        records.append((f'{s.family}/{new_pid}.{new_type[new_pid]}', new_raw[new_pid]))
    records.extend(preload_records)
    if new_defs or extra_ext:
        meta = _type_meta_for(s)
        need(meta is not None, '目标类型表生成失败')
        records.append((f'{s.family}/{TYPE_META_NAME}', _encode_type_meta(meta)))

    report = dict(
        model=model, jobs=job_reports,
        dest=job_reports[0]['dest'], donor=job_reports[0]['donor'],
        donorSlot=job_reports[0]['donorSlot'],
        timeline=' / '.join(j['timeline'] for j in job_reports),
        closure=sum(j['closure'] for j in job_reports),
        reused=sum(j['reused'] for j in job_reports),
        cloned=len(new_raw), records=len(records), newTypes=new_defs,
        extraExternals=extra_ext, preloadedScripts=len(missing_scripts),
        prunedAudioTracks=sum(j.get('prunedAudioTracks', 0) for j in job_reports),
        prunedControlTracks=sum(j.get('prunedControlTracks', 0) for j in job_reports),
        bytes=sum(len(data) for _, data in records),
        reusedByType=dict(sum((Counter(j['reusedByType']) for j in job_reports), Counter())),
        clonedByType=dict(sum((Counter(j['clonedByType']) for j in job_reports), Counter())),
        inline=len(inline_new_pids),
        inlineBytes=sum(len(new_raw[pid]) for pid in inline_new_pids if pid in new_raw),
        inlineByType=dict(Counter(inline_type_name[pid] for pid in inline_new_pids)),
        inlinePids=sorted(inline_new_pids),
        inlineSources={pid: inline_sources[pid] for pid in inline_new_pids
                       if pid in inline_sources},
        newPids=sorted(new_raw), sources=all_sources,
        exposed=sum(j['exposed'] for j in job_reports),
        tracks=sum(j['tracks'] for j in job_reports))
    return records, report


def clone(s, model, dest, donor, donor_model, donor_slot, choice=None):
    """Clone one donor coin timeline + effects into ``s`` for target coin ``dest``."""
    records, report = clone_many(s, model, [dict(
        dest=dest, donor=donor, donor_model=donor_model,
        donor_slot=donor_slot, choice=choice)])
    job = report['jobs'][0]
    report = dict(report)
    report.update(dest=job['dest'], donor=job['donor'], donorSlot=job['donorSlot'],
                  timeline=job['timeline'], closure=job['closure'], reused=job['reused'],
                  reusedByType=job['reusedByType'], clonedByType=job['clonedByType'],
                  exposed=job['exposed'], tracks=job['tracks'])
    return records, report


def _transform_of_actual(actual, go, why):
    node = actual[go].read_typetree()
    ids = [local(c['component']) for c in node.get('m_Component', [])]
    hit = []
    for pid in ids:
        need(pid in actual, why)
        if actual[pid].type.name in ('Transform', 'RectTransform'):
            hit.append(pid)
    need(len(hit) == 1, why)
    tf = hit[0]
    ref = actual[tf].read_typetree().get('m_GameObject') or {}
    need(not ref.get('m_FileID') and ref.get('m_PathID') == go, why)
    return tf


def _pairs(entries):
    for entry in entries:
        if isinstance(entry, dict):
            yield str(entry.get('first')), entry.get('second') or {}
        else:
            yield str(entry[0]), entry[1] or {}


def _actual_script_class(s, obj, tree, objects=None):
    ref = tree.get('m_Script') or {}
    if not ref.get('m_PathID'):
        return None
    if not ref.get('m_FileID'):
        script_obj = None
        if objects is not None:
            script_obj = objects.get(ref['m_PathID'])
        if script_obj is None:
            script_obj = getattr(obj.assets_file, 'objects', {}).get(ref['m_PathID'])
        return _inline_script_class(script_obj)
    if not hasattr(s, '_scripts'):
        import coin_demo as cd
        s._scripts = cd.ps.script_types.shared(s.path.parents[2])
    from types import SimpleNamespace
    got = s._scripts.resolve(SimpleNamespace(assetsfile=obj.assets_file, **ref))
    if got.get('status') != 'resolved':
        return None
    return (got.get('assembly'), got.get('namespace'), got.get('class'))


def verify(s, actual, expected, types, why, *, type_meta=None):
    """Validate a delivered bundle state produced by clone().

    Only the declared timeline swap, the two director lists and the
    content-hashed added objects may differ from stock.  Appended target
    types declared by ``__carra2_types.json`` may be reordered by the
    launcher patcher; objects are matched by their serialized type signature.
    """
    stock = s.objects
    added = set(actual) - set(stock)
    need(added and set(actual) == set(stock) | added and added <= set(expected) <= set(actual), why)
    stock_sf = s.env.assets[0]
    stock_len = len(stock_sf.types)
    if type_meta is None:
        state = getattr(s, '_fx_new_type_state', None)
        if state and state.get('defs'):
            type_meta = _type_meta_for(s)
    meta_info = validate_type_meta(type_meta, s, why) if type_meta is not None else None
    actual_sf = next(iter(actual.values())).assets_file
    actual_types = list(actual_sf.types)
    need(len(actual_types) >= stock_len, why)
    for index in range(stock_len):
        need(_serialized_type_signature(actual_types[index]) ==
             _serialized_type_signature(stock_sf.types[index]), why)
    if meta_info is None:
        need(len(actual_types) == stock_len, why)
    else:
        need(_script_type_pairs(actual_sf) == meta_info['script_types'], why)
        need(_external_descriptors(actual_sf) == meta_info['externals'], why)
        new_indices = list(range(stock_len, meta_info['type_count']))
        need(len(actual_types) - stock_len == len(new_indices), why)
        seen_new = set()
        for index in range(stock_len, len(actual_types)):
            serialized_type = actual_types[index]
            signature = _serialized_type_signature(serialized_type)
            shape = _type_shape(serialized_type.node)
            hits = [declared for declared in new_indices
                    if meta_info['signatures'][declared] == signature
                    and meta_info['shapes'][declared] == shape]
            need(len(hits) == 1 and hits[0] not in seen_new, why)
            seen_new.add(hits[0])
        need(seen_new == set(new_indices), why)

    def check_object_type(obj, type_id):
        need(isinstance(type_id, int) and not isinstance(type_id, bool) and type_id >= 0, why)
        if type_id < stock_len:
            need(obj.type_id == type_id and 0 <= obj.type_id < len(actual_types), why)
            need(_serialized_type_signature(actual_types[obj.type_id]) ==
                 _serialized_type_signature(stock_sf.types[type_id]), why)
        else:
            need(meta_info is not None and type_id < meta_info['type_count'], why)
            need(isinstance(obj.type_id, int) and stock_len <= obj.type_id < len(actual_types), why)
            actual_type = actual_types[obj.type_id]
            need(_serialized_type_signature(actual_type) == meta_info['signatures'][type_id], why)
            need(_type_shape(actual_type.node) == meta_info['shapes'][type_id], why)

    for value in types.values():
        need(isinstance(value, int) and not isinstance(value, bool) and value >= 0, why)
        limit = stock_len if meta_info is None else meta_info['type_count']
        need(value < limit, why)
    for k, obj in actual.items():
        if k in expected:
            check_object_type(obj, types[k])
            need(_sha(obj.get_raw_data()) == expected[k], why)
        if k in stock:
            old = stock[k]
            need(old.type_id == obj.type_id and
                 (obj.get_raw_data() != old.get_raw_data()) == (k in expected), why)
    externals = ([_external_token_from_desc(item) for item in meta_info['externals']]
                 if meta_info is not None else bundle_externals(s))
    local_scripts = {}
    for pid, obj in actual.items():
        if obj.type.name == 'MonoScript':
            key = _inline_script_class(obj)
            need(key is not None, why)
            local_scripts[pid] = key
    allowed_classes = target_classes(s) | set(local_scripts.values())
    for k in added:
        obj = actual[k]
        check_object_type(obj, types[k])
        need(_sha(obj.get_raw_data()) == expected[k], why)
        need(obj.type.name in ALLOWED, why)
        tree = obj.read_typetree()
        for fid, ref in _walk_refs(tree):
            if fid:
                need(isinstance(fid, int) and 1 <= fid <= len(externals) and externals[fid - 1], why)
            else:
                need(ref == 0 or ref in actual, why)
        if obj.type.name == 'MonoBehaviour':
            key = _actual_script_class(s, obj, tree, objects=actual)
            need(key is not None and key in allowed_classes, why)
            script = tree.get('m_Script') or {}
            if not script.get('m_FileID') and script.get('m_PathID'):
                need(local_scripts.get(script['m_PathID']) == key, why)
            if types[k] >= stock_len:
                desc = meta_info['entry']['types'][types[k]]
                row = meta_info['script_types'][desc['script_type_index']]
                need([script.get('m_FileID'), script.get('m_PathID')] == row, why)

    changed = set(expected) & set(stock)
    apps = [k for k in changed if k in s.trees and 'motionList' in actual[k].read_typetree()]
    need(len(apps) == 1, why)
    app_pid = apps[0]
    stock_app = s.trees[app_pid]
    app = actual[app_pid].read_typetree()
    need({k: v for k, v in app.items() if k != 'motionList'} ==
         {k: v for k, v in stock_app.items() if k != 'motionList'}, why)
    need(len(app['motionList']) == len(stock_app['motionList']), why)
    swapped = {}
    cross_swapped = {}
    stock_swapped = {}
    for old_row, new_row in zip(stock_app['motionList'], app['motionList']):
        need(len(new_row['timelineAssets']) == len(old_row['timelineAssets']) and
             {k: v for k, v in new_row.items() if k != 'timelineAssets'} ==
             {k: v for k, v in old_row.items() if k != 'timelineAssets'}, why)
        for i, (left, right) in enumerate(zip(old_row['timelineAssets'], new_row['timelineAssets'])):
            if left != right:
                need(not right['m_FileID'] and right.get('m_PathID'), why)
                key = f"{old_row['_motiondetail']}/{i}"
                need(key not in swapped, why)
                tid = right['m_PathID']
                if tid in added:
                    cross_swapped[key] = tid
                else:
                    need(tid in stock and stock[tid].type.name == 'MonoBehaviour' and
                         'm_Tracks' in actual[tid].read_typetree(), why)
                    stock_swapped[key] = tid
                swapped[key] = tid
    need(cross_swapped, why)
    for tid in set(cross_swapped.values()):
        need(actual[tid].type.name == 'MonoBehaviour' and 'm_Tracks' in actual[tid].read_typetree(), why)
    go_ref = app['m_GameObject']
    need(not go_ref.get('m_FileID') and go_ref.get('m_PathID') in actual, why)
    model = actual[go_ref['m_PathID']].read_typetree().get('m_Name')
    need(model in s.apps and len(s.apps[model]) == 1, why)

    dirs = [k for k in changed if actual[k].type.name == 'PlayableDirector']
    need(len(dirs) == 1, why)
    dir_pid = dirs[0]
    pivot_pid = pivot(s, model)
    need(pivot_pid in stock and stock[pivot_pid].type.name in ('Transform', 'RectTransform'), why)
    fx_changed = {app_pid, dir_pid, pivot_pid}
    need(fx_changed <= changed, why)
    stock_dir = stock[dir_pid].read_typetree()
    new_dir = actual[dir_pid].read_typetree()
    need(stock_dir.get('m_GameObject') == app.get('m_GameObject'), why)
    need({k: v for k, v in new_dir.items() if k not in ('m_ExposedReferences', 'm_SceneBindings')} ==
         {k: v for k, v in stock_dir.items() if k not in ('m_ExposedReferences', 'm_SceneBindings')}, why)
    stock_pivot = stock[pivot_pid].read_typetree()
    new_pivot = actual[pivot_pid].read_typetree()
    need({k: v for k, v in new_pivot.items() if k != 'm_Children'} ==
         {k: v for k, v in stock_pivot.items() if k != 'm_Children'}, why)
    stock_children = stock_pivot.get('m_Children') or []
    pivot_children = new_pivot.get('m_Children') or []
    need(pivot_children[:len(stock_children)] == stock_children, why)
    extra_children = pivot_children[len(stock_children):]
    need(all(not ref.get('m_FileID') and ref.get('m_PathID') in added for ref in extra_children), why)
    extra_child_pids = [ref['m_PathID'] for ref in extra_children]
    need(len(extra_child_pids) == len(set(extra_child_pids)), why)
    need(not (set(extra_child_pids) & {local(ref) for ref in stock_children}), why)

    old_exp = stock_dir['m_ExposedReferences']['m_References']
    new_exp = new_dir['m_ExposedReferences']['m_References']
    need(new_exp[:len(old_exp)] == old_exp and len(new_exp) > len(old_exp), why)
    old_names = {name for name, _ in _pairs(old_exp)}
    need(not any(str(name).startswith(MARKER) or str(name).startswith(INLINE_MARKER)
                 for name in old_names), why)
    named = {}
    markers = []
    inline_markers = []
    for name, ref in _pairs(new_exp[len(old_exp):]):
        need(name not in old_names and name not in named, why)
        if name.startswith(INLINE_MARKER):
            inline_markers.append((name, ref))
            continue
        if name.startswith(MARKER):
            markers.append((name, ref))
            continue
        need(not ref.get('m_FileID') and ref.get('m_PathID') in added, why)
        named[name] = ref['m_PathID']
    need(len({name for name, _ in _pairs(new_exp)}) == len(new_exp), why)
    timeline_pids = set(cross_swapped.values())
    marker_by_timeline = {}
    for marker_name, marker_ref in markers:
        need(not marker_ref.get('m_FileID') and marker_ref.get('m_PathID') in timeline_pids, why)
        pid = marker_ref['m_PathID']
        need(pid not in marker_by_timeline, why)
        choice = marker_name[len(MARKER):]
        need(_choice_ok(choice), why)
        marker_by_timeline[pid] = choice
    need(set(marker_by_timeline) == timeline_pids, why)
    need(len(inline_markers) <= 1, why)
    inline_pids = set()
    if inline_markers:
        inline_name, inline_ref = inline_markers[0]
        payload = inline_name[len(INLINE_MARKER):]
        need(re.fullmatch(r'[1-9][0-9]*(?:,[1-9][0-9]*)*', payload), why)
        ordered = [int(value) for value in payload.split(',')]
        need(ordered == sorted(set(ordered)), why)
        inline_pids = set(ordered)
        need(inline_pids <= added, why)
        need(not inline_ref.get('m_FileID')
             and inline_ref.get('m_PathID') == min(inline_pids), why)
        for pid in inline_pids:
            tree = actual[pid].read_typetree()
            need(actual[pid].type.name in INLINE_ALLOWED, why)
            need(pid == _deterministic_pid(types[pid], actual[pid].get_raw_data()), why)
            for fid, ref in _walk_refs(tree):
                if fid:
                    continue
                need(ref == 0 or ref in inline_pids, why)
            if actual[pid].type.name == 'Texture2D':
                stream = tree.get('m_StreamData') or {}
                need(not stream.get('path') and not stream.get('size'), why)
                blob = tree.get('image data')
                need(blob and len(blob) == tree.get('m_CompleteImageSize', len(blob)), why)

    old_bind = stock_dir['m_SceneBindings']
    new_bind = new_dir['m_SceneBindings']
    need(new_bind[:len(old_bind)] == old_bind, why)
    bind_keys = {}
    target_anim = _body_animator(s, app)
    need(target_anim in stock, why)
    for row in new_bind[len(old_bind):]:
        key, val = row['key'], row['value']
        need(not key.get('m_FileID') and key.get('m_PathID') in added and key['m_PathID'] not in bind_keys, why)
        need(not val.get('m_FileID') and (val.get('m_PathID', 0) == 0 or val['m_PathID'] in stock
                                         or val['m_PathID'] in added), why)
        bind_keys[key['m_PathID']] = val.get('m_PathID', 0)

    tracks = set()
    todo = []
    for tid in timeline_pids:
        todo.extend(local(x) for x in actual[tid].read_typetree().get('m_Tracks', []))
    while todo:
        pid = todo.pop()
        if pid in tracks:
            continue
        need(pid in added, why)
        tracks.add(pid)
        todo.extend(local(x) for x in actual[pid].read_typetree().get('m_Children', []) or [])
    need(set(bind_keys) <= tracks, why)
    bound_fx = set()
    for tid in tracks:
        tree = actual[tid].read_typetree()
        key = _actual_script_class(s, actual[tid], tree, actual)
        pid = bind_keys.get(tid, 0)
        if pid in added:
            need(key == ANIMATION_TRACK and actual[pid].type.name == 'Animator', why)
            _check_fx_animator(actual, lambda p: actual[p].read_typetree(), tree, pid, added, why)
            bound_fx.add(pid)
        elif key == ANIMATION_TRACK:
            need(pid in (target_anim, 0), why)

    cloned_names = set()
    for k in added:
        if actual[k].type.name == 'MonoBehaviour':
            _exposed_names(actual[k].read_typetree(), cloned_names)
    need(cloned_names == set(named), why)

    added_tfs = {k for k in added
                 if actual[k].type.name in ('Transform', 'RectTransform')}
    added_children = {}
    for tf in added_tfs:
        tree = actual[tf].read_typetree()
        go_ref = tree.get('m_GameObject') or {}
        need(not go_ref.get('m_FileID') and go_ref.get('m_PathID') in added
             and actual[go_ref['m_PathID']].type.name == 'GameObject', why)
        go_tree = actual[go_ref['m_PathID']].read_typetree()
        comps = [_ref_pid(c['component']) for c in (go_tree.get('m_Component') or [])]
        need(comps.count(tf) == 1, why)
        father = tree.get('m_Father') or {}
        father_pid = _ref_pid(father)
        need(not father.get('m_FileID') and (father_pid == pivot_pid or father_pid in added_tfs), why)
        children = [_ref_pid(c) for c in (tree.get('m_Children') or [])]
        need(len(children) == len(set(children)), why)
        added_children[tf] = set(children)
    need(set(extra_child_pids) ==
         {tf for tf in added_tfs
          if _ref_pid(actual[tf].read_typetree().get('m_Father') or {}) == pivot_pid}, why)
    for tf in added_tfs:
        father_pid = _ref_pid(actual[tf].read_typetree().get('m_Father') or {})
        if father_pid == pivot_pid:
            need(tf in extra_child_pids, why)
        else:
            need(tf in added_children.get(father_pid, set()), why)
        for child in added_children[tf]:
            if child in added_tfs:
                need(_ref_pid(actual[child].read_typetree().get('m_Father') or {}) == tf, why)
    named_top_tfs = set()
    for ref_pid in set(named.values()) | bound_fx:
        obj = actual[ref_pid]
        if obj.type.name == 'GameObject':
            go = ref_pid
        else:
            ref = obj.read_typetree().get('m_GameObject') or {}
            need(not ref.get('m_FileID') and ref.get('m_PathID') in added, why)
            go = ref['m_PathID']
        need(actual[go].type.name == 'GameObject', why)
        tf = _transform_of_actual(actual, go, why)
        need(tf in added_tfs, why)
        cur = tf
        for _ in range(64):
            father_pid = _ref_pid(actual[cur].read_typetree().get('m_Father') or {})
            if father_pid == pivot_pid:
                named_top_tfs.add(cur)
                break
            need(father_pid in added_tfs, why)
            cur = father_pid
        else:
            need(False, why)
    need(named_top_tfs <= set(extra_child_pids), why)

    # Mixed deliveries may also carry coin_transfer body-only edits. Identify
    # the fx-record reachable set, then validate every other record separately.
    fx_added = set()
    todo = list(timeline_pids | set(named.values()) | set(extra_child_pids))
    while todo:
        pid = todo.pop()
        if pid in fx_added or pid not in added:
            continue
        fx_added.add(pid)
        for fid, ref in _walk_refs(actual[pid].read_typetree()):
            if not fid and ref and ref in added and ref not in fx_added:
                todo.append(ref)
    extra_added = added - fx_added
    need(inline_pids <= fx_added, why)

    # Every cloned MonoBehaviour's MonoScript must be present in the target
    # appearance prefab's AssetBundle preload slice so Unity resolves it before
    # deserializing MonoBehaviours during LoadAsset / Instantiate.
    required_scripts = set()
    for pid in fx_added:
        if actual[pid].type.name != 'MonoBehaviour':
            continue
        script = actual[pid].read_typetree().get('m_Script') or {}
        spid = int(script.get('m_PathID', 0) or 0)
        if spid:
            required_scripts.add((int(script.get('m_FileID', 0) or 0), spid))
    ab_pids = [k for k, o in stock.items() if o.type.name == 'AssetBundle']
    need(len(ab_pids) == 1, why)
    ab_pid = ab_pids[0]
    stock_ab = stock[ab_pid].read_typetree()
    actual_ab = actual[ab_pid].read_typetree()
    need({k: v for k, v in actual_ab.items() if k not in ('m_PreloadTable', 'm_Container')} ==
         {k: v for k, v in stock_ab.items() if k not in ('m_PreloadTable', 'm_Container')}, why)
    stock_table = stock_ab['m_PreloadTable']
    actual_table = actual_ab['m_PreloadTable']
    need(len(actual_ab['m_Container']) == len(stock_ab['m_Container'])
         and actual_table[:len(stock_table)] == stock_table, why)
    stock_matches = [(idx, k, row) for idx, (k, row) in enumerate(stock_ab['m_Container'])
                     if row['asset'] == app['m_GameObject']]
    need(stock_matches and len({(row['preloadIndex'], row['preloadSize'])
                                for _, _, row in stock_matches}) == 1, why)
    prefab_keys = {k for _, k, _ in stock_matches}
    primary_idx, _, stock_row = stock_matches[0]
    s_start, s_count = stock_row['preloadIndex'], stock_row['preloadSize']
    need(0 <= s_start and 0 < s_count <= len(stock_table) - s_start, why)
    stock_slice = stock_table[s_start:s_start + s_count]
    stock_present = {(p['m_FileID'], p['m_PathID']) for p in stock_slice}
    missing_scripts = sorted(required_scripts - stock_present)
    sibling_indices = {idx for idx, (k, row) in enumerate(stock_ab['m_Container'])
                       if k in prefab_keys and (row['preloadIndex'], row['preloadSize']) == (s_start, s_count)}
    a_key, actual_row = actual_ab['m_Container'][primary_idx]
    need(a_key in prefab_keys and actual_row['asset'] == app['m_GameObject'], why)
    a_start, a_count = actual_row['preloadIndex'], actual_row['preloadSize']
    need(0 <= a_start and 0 < a_count <= len(actual_table) - a_start, why)
    actual_slice = actual_table[a_start:a_start + a_count]
    for idx in sibling_indices:
        sk, srow = stock_ab['m_Container'][idx]
        ak, arow = actual_ab['m_Container'][idx]
        need(ak == sk and arow['asset'] == srow['asset']
             and (arow['preloadIndex'], arow['preloadSize']) == (a_start, a_count), why)
    need(required_scripts <= {(p['m_FileID'], p['m_PathID']) for p in actual_slice}, why)
    expected_head = [{'m_FileID': fid, 'm_PathID': spid} for fid, spid in missing_scripts]
    if missing_scripts:
        need(ab_pid in changed and a_start >= len(stock_table)
             and actual_slice[:len(expected_head)] == expected_head
             and actual_slice[len(expected_head):len(expected_head) + s_count] == stock_slice, why)
    if ab_pid in changed and not extra_added:
        need(bool(missing_scripts), why)
        for idx, (old_item, new_item) in enumerate(zip(stock_ab['m_Container'], actual_ab['m_Container'])):
            if idx not in sibling_indices:
                need(new_item == old_item, why)
        need(a_start == len(stock_table) and a_count == len(expected_head) + s_count
             and actual_table[len(stock_table):] == expected_head + stock_slice, why)
        fx_changed.add(ab_pid)

    body_changed = changed - fx_changed
    if extra_added or body_changed:
        need(extra_added, why)
        extra_expected = {k: v for k, v in expected.items()
                          if k not in fx_changed and k not in fx_added}
        need(set(extra_expected) == body_changed | extra_added, why)
        body_actual = {}
        for pid, obj in actual.items():
            if pid in stock:
                body_actual[pid] = stock[pid] if pid in fx_changed else obj
            elif pid in extra_added:
                body_actual[pid] = obj
        import coin_transfer as transfer
        transfer.verify(s, body_actual, extra_expected, types, why)

    timeline_names = {}
    for tid in timeline_pids:
        name = actual[tid].read_typetree().get('m_Name', '')
        need(name, why)
        timeline_names[tid] = name
    s.applied[app_pid] = app
    if not hasattr(s, 'fx_clones'):
        s.fx_clones = {}
    s.fx_clones[model] = dict(app=app_pid, swaps={
        slot: dict(timeline=tid, choice=marker_by_timeline[tid],
                   timeline_name=timeline_names[tid])
        for slot, tid in cross_swapped.items()})
    return True
