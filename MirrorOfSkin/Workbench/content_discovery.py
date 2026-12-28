"""Project loose resources onto existing MOS readers. Never unpack or execute a member."""
from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath as P
import re
import shutil
import stat
from zipfile import ZipFile

from custom_asset_manifest import (MAX_BUNDLE, MAX_MODELS, MAX_MANIFEST, UNITY_BUNDLE_MAGIC,
                                   _SCRIPT_SUFFIXES, read_manifest, relative_path, is_manifest)
from model_workspace import model_tempdir

_DIRS = {'custom_bundles', 'custom_appearance', 'custom_limbus_data', 'custom_limbus_locale',
         'custom_sounds', 'custom_sprites', 'custom_motions', 'motion_appearances'}
_SKIP = ('backup', 'uninstall', 'original', '备份', '还原', '卸载')
_AUDIO = {'.wav', '.ogg', '.mp3', '.flac', '.opus', '.m4a'}
_PNG = b'\x89PNG\r\n\x1a\n'


def can_probe(path, size):
    return 0 < size <= MAX_BUNDLE and path.suffix.casefold() not in _SCRIPT_SUFFIXES


def extra_resource(path, size, head):
    ext = path.suffix.casefold()
    return (head.startswith((UNITY_BUNDLE_MAGIC, _PNG)) or ext in _AUDIO
            or (ext in {'.json', '.atlas', '.skel'} and size <= MAX_MANIFEST)
            or (size <= MAX_MANIFEST and head.lstrip(b'\xef\xbb\xbf \r\n\t').startswith((b'{', b'['))))


def _kind(data):
    if isinstance(data, dict):
        for row in data.get('overrides', []) if isinstance(data.get('overrides'), list) else ():
            if isinstance(row, dict) and str(row.get('label')).casefold() in ('sd_personality', 'sd_enemy'):
                return 'model'
        if isinstance(data.get('sounds'), list) and any(
                isinstance(r, dict) and str(r.get('soundType')).casefold() == 'voice'
                and isinstance(r.get('file'), str) for r in data['sounds']):
            return 'sound'
        data = data.get('list', data.get('dataList', data))
    if isinstance(data, dict):
        data = list(data.values())
    if not isinstance(data, list):
        return None
    kinds = set()
    for r in data:
        if not isinstance(r, dict):
            continue
        if 'personalityID' in r and 'battlePassiveList' in r:
            kinds.add('personality-passive')
        elif 'id' not in r:
            continue
        elif isinstance(r.get('appearance'), str):
            if 'characterId' in r or 'attributeList' in r:
                kinds.add('personality')
            elif 'skillIdList' in r or 'skillList' in r:
                kinds.add('enemy')
        elif isinstance(r.get('skillData'), list):
            kinds.add('skill')
        elif 'buffClass' in r or 'buffType' in r:
            kinds.add('buff')
        elif 'requireIDList' in r and ('attributeResonanceCondition' in r or 'attributeStockCondition' in r):
            kinds.add('passive')
        elif isinstance(r.get('levelList'), list) and any(
                isinstance(x, dict) and 'name' in x for x in r['levelList']):
            kinds.add('skillList')
        elif 'title' in r and ('oneLineTitle' in r or 'acquisitionMethod' in r or 'name' in r):
            kinds.add('personalityList')
    return kinds.pop() if len(kinds) == 1 else None


def _language(path, data):
    for part in reversed(path.parts[:-1]):
        if part in ('cn','zh','zh-cn','zh-hans','zhs','zh-tw','zh-hant','en','en-us','en-gb',
                    'jp','ja','ja-jp','kr','ko','ko-kr'):
            return part
    # Only used as a fallback sort key when language directories are absent.
    s = json.dumps(data, ensure_ascii=False)
    for pattern, lang in [(r'[\u3040-\u30ff]', 'ja'), (r'[\uac00-\ud7af]', 'ko'),
                          (r'[\u4e00-\u9fff]', 'cn')]:
        if re.search(pattern, s):
            return lang
    return 'en'


def _key(path):
    return str(path).replace('\\', '/').casefold()


def _scope(path):
    return next((P(*path.parts[:i]) for i, p in enumerate(path.parts[:-1]) if p in _DIRS), None)


def _bindings(raw, destination):
    # Apply the very same path, label, duplicate and suffix rules as ordinary CAL packs.
    buf = BytesIO()
    with ZipFile(buf, 'w') as v:
        v.writestr(str(destination), raw)
    with ZipFile(buf) as v:
        return read_manifest(v)


def _published(archive, files, candidates, secondary=None):
    from resource_tools import unity
    from skin_assets import _roots
    found = defaultdict(set)
    total = 0
    for path in sorted(candidates):
        info = files[path]
        total += info.file_size
        if total > MAX_MODELS or len(candidates) > 128:
            raise ValueError('待确认的模型超过读取上限')
        try:
            env = unity().load(archive.read(info))
            actors = _roots(env)
            if secondary is not None and not actors:
                from mod_materials import spine_summary
                if spine_summary(env):
                    secondary.add(path)
            for address, pid, _ in actors:
                found[address.casefold()].add(path)
                found[P(address).stem.casefold()].add(path)
                if len(env.assets) == 1:
                    name = env.assets[0].objects[pid].peek_name()
                    if name:
                        found[name.casefold()].add(path)
            del env
        except (ValueError, KeyError, IndexError, TypeError, EOFError, OSError):
            continue
    return found


def _layout(archive):
    files, docs, roots, bundles, pictures = {}, {}, {}, set(), set()
    sounds = defaultdict(list)
    budget = 64 * 1024**2
    for info in archive.infolist():
        if info.is_dir():
            continue
        original = P(info.filename.replace('\\','/'))
        p = P(_key(original))
        if p in files:
            raise ValueError('压缩包包含重复文件：' + str(original))
        files[p] = info
        if (not can_probe(p, info.file_size) or stat.S_IFMT(info.external_attr >> 16) not in (0,stat.S_IFREG)
                or any(k.startswith(_SKIP) or '.bak' in k for k in p.parts)
                or set(p.parts[:-1]) & {'installation', 'skins', 'archived_bundles', 'sfx', 'bgm', 'music', 'effects'}):
            continue
        if p.suffix in _AUDIO and not set(p.parts[:-1]) & {'story','cutscene','storydlg','stories'}:
            sounds[p.name].append(p)
        root = _scope(p)
        if root is not None:
            roots.setdefault(root, P(*original.parts[:len(root.parts)]))
        if p.suffix in {'.bank', '.carra2'} or info.flag_bits & 1:
            continue
        with archive.open(info) as stream:
            head = stream.read(32)
        if head.startswith(UNITY_BUNDLE_MAGIC):
            bundles.add(p)
        elif head.startswith(_PNG):
            pictures.add(p)
        elif (head.lstrip(b'\xef\xbb\xbf \r\n\t').startswith((b'{', b'['))
              and info.file_size <= min(MAX_MANIFEST, budget)):
            budget -= info.file_size
            try:
                raw = archive.read(info)
                data = json.loads(raw.decode('utf-8-sig'))
            except (ValueError, RecursionError):
                continue
            kind = _kind(data)
            if kind:
                docs[p] = kind, data
    # Never flatten multiple declared mod namespaces into one.
    if len(roots) > 1 or not bundles:
        return {}
    relevant = [p for p,(k,_) in docs.items() if k in ('model','personality','enemy')]
    if not relevant:
        return {}
    if roots:
        scope, root = next(iter(roots.items()))
    else:
        parts = list(relevant[0].parent.parts)
        for p in [*docs, *bundles, *pictures]:
            while parts and tuple(parts) != p.parts[:len(parts)]:
                parts.pop()
        scope = P(*parts)
        root = P(*P(files[relevant[0]].filename.replace('\\','/')).parts[:len(parts)])
    def inside(p):
        return p.is_relative_to(scope)
    docs = {p:v for p,v in docs.items() if inside(p)}
    bundles = {p for p in bundles if inside(p)}
    if not bundles or not docs:
        return {}
    remap, occupied = {}, set(files)

    def move(src, target):
        key = P(_key(target))
        if src == key:
            return
        if key in occupied or src in remap:
            raise ValueError('素材引用存在多个来源，无法唯一配对：' + str(target))
        relative_path(str(target), 2048)
        remap[src] = str(target)
        occupied.add(key)

    models = [p for p,(kind,_) in docs.items() if kind == 'model']
    if not models and not any(k in ('personality','enemy') for k,_ in docs.values()):
        return {}
    if len(models) > 1:
        return {}
    if models:
        manifest, = models
        target = root/'custom_bundles/asset_manifest.json'
        move(manifest, target)
        wanted = _bindings(archive.read(files[manifest]), target)
        published = None
        for key, rows in wanted.items():
            dest = P(key)
            if dest in files:
                if dest not in bundles:
                    raise ValueError('CustomAssetLoader 清单指定的文件不是 UnityFS 模型包：' + key)
                continue
            if published is None:
                published = _published(archive, files, bundles)
            matches = set.intersection(*(published[r.address.casefold()] for r in rows))
            if len(matches) != 1:
                raise ValueError('不能唯一定位清单指定的战斗模型：' + key)
            move(next(iter(matches)), root/P(*dest.parts[len(scope.parts):]))
    elif not any('custom_appearance' in p.parts or 'custom_motions' in p.parts for p in bundles):
        # No asset manifest. Only publish exact actor matches, never UI art or an arbitrary bundle.
        names = set()
        for kind, data in docs.values():
            if kind not in ('personality','enemy'):
                continue
            rows = data.get('list', []) if isinstance(data, dict) else data
            if isinstance(rows, list):
                names.update(P(r['appearance']).stem.casefold().removeprefix('!custom_')
                             for r in rows if isinstance(r,dict) and isinstance(r.get('appearance'), str)
                             and not r['appearance'].casefold().startswith('!motions_'))
        if names:
            secondary = set()
            published = _published(archive, files, bundles, secondary)
            targets = set()
            for name in names:
                if len(published[name]) > 1:
                    raise ValueError('存在多个同名角色模型：' + name)
                targets.update(published[name])
            for p in (targets | secondary if targets else ()):
                move(p, root/'custom_appearance'/(p.name if p.suffix=='.bundle' else p.name+'.bundle'))
        else:
            return {}
    else:
        if not any('custom_appearance' in p.parts for p in bundles):
            return {}

    for p,(kind,data) in docs.items():
        if kind == 'model':
            continue
        if kind == 'sound':
            sound = root/'custom_sounds'
            if _scope(p) is not None and 'custom_sounds' in p.parts and p.name=='audio.json':
                sound = P(files[p].filename.replace('\\','/')).parent
            move(p, sound/'Audio.json')
            for r in data['sounds']:
                if not isinstance(r, dict) or str(r.get('soundType')).casefold() != 'voice':
                    continue
                try:
                    ref = relative_path(r.get('file'), 512)
                except ValueError:
                    continue
                dest = P(_key(sound/ref))
                if dest in occupied or dest.suffix not in _AUDIO:
                    continue
                matches = [q for q in sounds[dest.name] if inside(q)
                           and (_scope(q) is None or 'custom_sounds' in q.parts)]
                if len(matches) == 1:
                    move(matches[0], sound/ref)
        elif kind.endswith('List'):
            if ('custom_limbus_locale' in p.parts and p.parent.name == kind.casefold()
                    and p.suffix=='.json' and len(p.parts)==len(scope.parts)+4):
                continue
            lang = _language(p, data)
            move(p, root/'custom_limbus_locale'/lang/kind/(sha256(str(p).encode()).hexdigest()[:16]+'.json'))
        else:
            directory = root/'custom_limbus_data'/kind
            if _key(p.parent) == _key(directory) and p.suffix == '.json':
                continue
            if _scope(p) is not None and p.parent.name != kind and p.parent.name in (
                    'personality','enemy','enemy-unit','assistant','abnormality-unit','abnormality-part',
                    'skill','passive','buff','personality-passive'):
                continue
            name = p.stem+'.json'
            if P(_key(directory/name)) in occupied:
                name = sha256(str(p).encode()).hexdigest()[:16]+'.json'
            move(p, directory/name)
    # Numeric/iconID names are useful even when the author has no custom_sprites folder.
    icon_refs = defaultdict(set)
    for kind, data in docs.values():
        if kind not in ('personality','enemy','skill','buff'):
            continue
        rows = data.get('list', []) if isinstance(data,dict) else data
        if not isinstance(rows,list):
            continue
        prefix = {'skill':'skill_', 'buff':'bufficon_'}.get(kind,'profile_')
        for row in rows:
            if not isinstance(row,dict):
                continue
            ids = [row.get('id'),row.get('iconId'),row.get('iconID')]
            if kind=='skill' and isinstance(row.get('skillData'),list):
                ids.extend(r.get('iconID') for r in row['skillData'] if isinstance(r,dict))
            for value in ids:
                if type(value) in (int,str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,96}',str(value)):
                    token = str(value).casefold()
                    icon_refs[token].add(prefix+token)
    by_name = defaultdict(list)
    for p in pictures:
        if not inside(p):
            continue
        stem = re.sub(r'(?:\.png)+$', '', p.stem)
        if re.fullmatch(r'(?:profile_|skill_|bufficon_)[\w.-]+', stem):
            by_name[stem].append(p)
        elif len(icon_refs[stem])==1 and _scope(p) is None:
            by_name[next(iter(icon_refs[stem]))].append(p)
    for stem, paths in by_name.items():
        target = root/'custom_sprites'/(stem+'.png')
        if len(paths) == 1 and P(_key(target)) not in occupied:
            move(paths[0], target)
    return remap


@contextmanager
def discovered(source):
    with ZipFile(source) as archive:
        changes = _layout(archive)
        if changes:
            entries = [i for i in archive.infolist() if not i.is_dir()]
            if len(entries) > 8192 or sum(i.file_size for i in entries) > MAX_MODELS:
                raise ValueError('外观素材包超出读取上限')
            with model_tempdir(prefix='workbench-discovery-') as tmp:
                dest = Path(tmp)/Path(source).name
                with ZipFile(dest, 'w') as out:
                    for info in entries:
                        if stat.S_IFMT(info.external_attr >> 16) not in (0,stat.S_IFREG):
                            raise ValueError('外观素材包包含非常规文件')
                        key = P(_key(info.filename))
                        target = changes.get(key, info.filename)
                        with archive.open(info) as src, out.open(target, 'w', force_zip64=True) as dst:
                            shutil.copyfileobj(src, dst, 1024*1024)
                yield dest
                return
    yield source
