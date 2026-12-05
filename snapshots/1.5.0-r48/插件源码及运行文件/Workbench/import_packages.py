"""Names and durable ownership records for files under a plug-in's import folder."""
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import stat
import tempfile
from uuid import uuid4


DIRECTORY = 'imported-appearance'
LEGACY_DIRECTORIES = ('导入外观', '外来外观')
MARKER = '.mos-package.json'
LIBRARY_MARKER = '.mos-library.json'
BUILTIN = 'story_BRolandBaseAppearance'
_IDENTITY = re.compile(r'story_(WBImp_[0-9a-f]{24})\Z')
_MEDIADATA = re.compile(r'[0-9a-f]{64}\.bundle\Z')
_INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_DEVICES = {'CON', 'PRN', 'AUX', 'NUL', *(f'{kind}{i}' for kind in ('COM', 'LPT') for i in '123456789¹²³')}


def _safe_name(name):
    return (isinstance(name, str) and 0 < len(name) <= 70 and name not in ('.', '..')
            and not _INVALID_NAME.search(name) and name.rstrip(' .') == name
            and name.split('.', 1)[0].upper() not in _DEVICES
            and PureWindowsPath(name).name == name)


def _package_name(source):
    name = _INVALID_NAME.sub('_', Path(source).stem).strip().rstrip('.')
    if name.split('.', 1)[0].upper() in _DEVICES:
        name = '_' + name
    name = name[:55].rstrip(' .') or '未命名压缩包'
    return name if re.search(r'[\u3400-\u9fff]', name) else '外观包-' + name


def _plain_directory(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISDIR(info.st_mode) and not (
        getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _regular_file(path):
    info = path.lstat()
    return stat.S_ISREG(info.st_mode) and not (
        getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _migration_id(path):
    if not _regular_file(path):
        raise ValueError('标识不是普通文件')
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict) or not _valid_uuid(value.get('id')):
        raise ValueError('标识格式无效')
    return value['id']


def _tree_digest(root):
    def members(folder):
        for child in sorted(folder.iterdir(), key=lambda item: item.name):
            relative = child.relative_to(root).as_posix()
            if _plain_directory(child):
                yield relative + '/', ''
                yield from members(child)
            elif _regular_file(child):
                digest = hashlib.sha256()
                with child.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        digest.update(chunk)
                yield relative, digest.hexdigest()
            else:
                raise ValueError(f'不支持的资源文件或目录：{relative}')
    return hashlib.sha256(encode_index(list(members(root)))).hexdigest()


def _replace_migration_file(path, value):
    if path.exists() and path.read_bytes() == value:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(value)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def _migration_directory(path):
    path.mkdir(exist_ok=True)
    if not _plain_directory(path):
        raise ValueError(f'迁移目录不是普通文件夹：{path.name}')
    return path


def migrate_legacy(addon, *roots):
    """Reconcile indexed packages, copying before publishing new locators.

    The caller holds the workbench save lock. Older files remain usable until
    the replacement exists and their locators are updated. A retry recognizes
    the same marker and content, including after an interrupted index write.
    """
    addon = Path(addon)
    if not roots:
        return []
    data = Path(roots[0])
    dest = addon / DIRECTORY
    candidates = [addon / name for name in (DIRECTORY, *LEGACY_DIRECTORIES)]
    if not any(os.path.lexists(path) for path in candidates[1:]):
        return []
    blocked, library, folders, occupied = [], {}, {}, {}
    index = read_index(data)
    indexed = {item['id']: item for item in index['packages']}
    reserved = {item['directory'].casefold(): item['id'] for item in index['packages']}

    def issue(name, description):
        blocked.append({'directory': name, 'error': description})

    for base in candidates:
        if not os.path.lexists(base):
            continue
        if not _plain_directory(base):
            issue(base.name, '导入目录为链接或不可读取，已跳过')
            continue
        marker = base / LIBRARY_MARKER
        try:
            library[base] = _migration_id(marker) if os.path.lexists(marker) else None
        except (OSError, ValueError) as exc:
            issue(base.name, f'外观库标识无效：{exc}')
            continue
        for folder in sorted(base.iterdir(), key=lambda path: path.name.casefold()):
            if folder == marker:
                continue
            if base == dest:
                occupied[folder.name.casefold()] = folder
            try:
                if not _plain_directory(folder) or not _safe_name(folder.name):
                    raise ValueError('不是可安全迁移的包目录')
                owner = _migration_id(folder / MARKER)
                if owner not in indexed:
                    raise ValueError('此包标识不在当前索引，无法核实归属')
                folders.setdefault(owner, []).append(folder)
            except (ValueError, OSError) as exc:
                issue(folder.name, str(exc))

    if os.path.lexists(dest) and dest not in library:
        return blocked
    current = index.get('library')
    target_library = library.get(dest)
    known = {item for item in (current, target_library) if item}
    if not known:
        known = set(value for value in library.values() if value)
        if len(known) > 1:
            issue(DIRECTORY, '多个外观库标识，当前索引无法核实归属')
            return blocked

    def locators(package):
        for identity in package['identities']:
            for root in dict.fromkeys((data, addon, *map(Path, roots))):
                path = locator_path(root, identity)
                if os.path.lexists(path):
                    if path.parent.resolve() != path.parent.absolute() or not _regular_file(path):
                        raise ValueError(f'{path.name} 不是可迁移的定位文件')
                    text = path.read_text(encoding='utf8')
                    parts = text.strip().split('/')
                    if (len(parts) != 3 or parts[0] not in (DIRECTORY, *LEGACY_DIRECTORIES)
                            or not _safe_name(parts[1])
                            or not re.fullmatch(r'[0-9a-f]{64}\.bundle|BRoland\.bundle', parts[2])):
                        raise ValueError(f'{path.name} 定位内容无效')
                    yield path, text, addon / parts[0] / parts[1] / parts[2]

    # A marker-only old root may contain the index's library ID while all
    # active packages already live below the newer UUID. Accept the UUID
    # change only when package markers and current locators prove every
    # indexed package belongs to the destination.
    if current and target_library and target_library != current:
        try:
            if current not in {library.get(base) for base in candidates[1:]} or not all(
                    any(folder.parent == dest for folder in folders.get(owner, ()))
                    and all(model.parent in folders.get(owner, ()) and model.parent.parent == dest
                            and _regular_file(model) for _, _, model in locators(package))
                    and (package.get('source_kind') == 'performance' or
                         all(locator_path(data, identity).exists() or locator_path(addon, identity).exists()
                             for identity in package['identities']))
                    for owner, package in indexed.items()):
                raise ValueError('不同外观库的索引与定位文件无法逐包对应')
        except (OSError, ValueError) as exc:
            issue(DIRECTORY, str(exc))
            return blocked
    if not target_library:
        target_library = current or next(iter(known), None)

    moves, updates, names = [], {}, {}
    for owner, directories in folders.items():
        package = indexed[owner]
        current_folders = [folder for folder in directories if folder.parent == dest]
        previous_folders = [folder for folder in directories if folder.parent != dest and
                            library[folder.parent] in known | {None}]
        for folder in directories:
            if folder.parent != dest and folder not in previous_folders:
                issue(folder.name, '外观库 UUID 不同，已在原位置保留')
        if not previous_folders:
            continue
        try:
            if len(current_folders) > 1:
                raise ValueError('当前目录下有重复包标识')
            original = current_folders[0] if current_folders else previous_folders[0]
            digest = _tree_digest(original)
            equal = []
            for folder in previous_folders:
                if folder == original or _tree_digest(folder) == digest:
                    equal.append(folder)
                else:
                    issue(folder.name, '相同包标识对应不同内容，已在原位置保留')
            refs = list(locators(package))
            for path, _, model in refs:
                if model.parent not in (*current_folders, *equal) or not _regular_file(model):
                    raise ValueError(f'{path.name} 指向不同内容或其他包，保留当前绑定')
            requested = original.name
            if original.parent != dest and not re.search(r'[\u3400-\u9fff]', requested):
                requested = '外观包-' + requested[:54].rstrip(' .')
            def reserved_for_other(name):
                return reserved.get(name.casefold(), owner) != owner
            if original.parent != dest and (requested.casefold() in occupied or reserved_for_other(requested)):
                requested = requested[:59].rstrip(' .') + '-' + owner[:10]
            final = original if original.parent == dest else dest / requested
            if (original.parent != dest and requested.casefold() in occupied) or reserved_for_other(requested):
                raise ValueError('稳定迁移目录名已被其他包使用')
            if not _safe_name(requested):
                raise ValueError('迁移目标名称无效')
            occupied[requested.casefold()] = final
            names[owner] = requested
            for path, old, model in refs:
                value = f'{DIRECTORY}/{requested}/{model.name}'
                if old != value:
                    updates[path] = (old, value)
            moves.extend((folder, final, digest) for folder in equal)
        except (OSError, ValueError) as exc:
            issue(package['directory'], str(exc))

    # Preflight every source before copying, moving, or rewriting anything.
    empty_roots = [source for source in candidates[1:] if source in library and
                   all(child.name == LIBRARY_MARKER or any(child == folder for folder, _, _ in moves)
                       for child in source.iterdir())]
    revised = {**index, 'packages': [{**package, 'directory': names.get(package['id'], package['directory'])}
                                    for package in index['packages']]}
    if target_library:
        revised['library'] = target_library
    if not moves and not empty_roots and not updates and revised == index:
        return blocked

    backup = _migration_directory(addon / '导入外观迁移备份')
    snapshot = {'index': index, 'libraries': {base.name: owner for base, owner in library.items()},
                'locators': [{'area': 'addon' if addon in path.parents else 'data',
                              'file': path.name, 'before': old, 'after': new}
                             for path, (old, new) in updates.items()],
                'packages': [{'source': f'{folder.parent.name}/{folder.name}',
                              'destination': final.name, 'sha256': digest} for folder, final, digest in moves]}
    content = encode_index(snapshot)
    record = hashlib.sha256(content).hexdigest()
    _replace_migration_file(backup / f'{record}.json', content)
    _migration_directory(dest)
    for folder, final, digest in moves:
        if os.path.lexists(final):
            if not _plain_directory(final) or _tree_digest(final) != digest:
                raise ValueError(f'{final.name} 在迁移时发生变化')
            continue
        stage = backup / ('复制中-' + digest)
        if os.path.lexists(stage):
            if not _plain_directory(stage):
                raise ValueError('迁移暂存目录不是普通文件夹')
            _tree_digest(stage)
        shutil.copytree(folder, stage, symlinks=True, dirs_exist_ok=True)
        if _tree_digest(stage) != digest:
            raise ValueError(f'{folder.name} 复制校验失败')
        stage.rename(final)
    if target_library:
        marker = dest / LIBRARY_MARKER
        if not os.path.lexists(marker):
            _write_marker(marker, target_library)
    for path, (old, value) in updates.items():
        if path.read_text(encoding='utf8') != old:
            raise ValueError(f'{path.name} 在迁移时发生变化')
        _replace_migration_file(path, value.encode('utf8'))
    if revised != index:
        write_index(data, revised)
    for folder, final, digest in moves:
        if _tree_digest(folder) != digest:
            raise ValueError(f'{folder.name} 在备份前已变更')
        archived = backup / f'{folder.parent.name}-{digest}'
        if not archived.exists():
            folder.rename(archived)
        else:
            # A previously restored copy is left intact, even if equivalent.
            issue(folder.name, '此版本已有备份，恢复的源目录已保留')
    for source in empty_roots:
        if all(child.name == LIBRARY_MARKER for child in source.iterdir()):
            archived = backup / f'{source.name}-{record}'
            if not os.path.lexists(archived):
                source.rename(archived)
    return blocked


def builtin_available(root, addon=None):
    """内置罗兰是否已导入：只看运行数据里的定位文件，完全由外部导入流程决定。"""
    for base in (root, addon):
        if not base:
            continue
        if (Path(base) / 'Assets/ImportedSkins/BRolandBaseAppearance.loc').is_file():
            return True
    return False


def managed_root(addon, *, create=False):
    addon = Path(addon).resolve(strict=True)
    path = addon / DIRECTORY
    if create:
        path.mkdir(exist_ok=True)
    if not _plain_directory(path):
        raise ValueError('外来外观目录不存在或不是普通文件夹')
    return path


def index_path(root):
    return Path(root) / 'Assets/ImportedSkins/import-packages.json'


def locator_path(root, identity):
    if identity == BUILTIN:
        return index_path(root).parent / 'BRolandBaseAppearance.loc'
    match = _IDENTITY.fullmatch(identity)
    if not match:
        raise ValueError('导入外观编号无效')
    return index_path(root).parent / (match[1] + '.loc')


def read_index(root):
    path = index_path(root)
    try:
        if path.is_symlink() or path.parent.resolve() != path.parent.absolute():
            raise ValueError('导入包索引路径无效')
        index = json.loads(path.read_bytes())
    except FileNotFoundError:
        return {'schema': 1, 'packages': []}
    if not isinstance(index, dict) or index.get('schema') != 1 or not isinstance(index.get('packages'), list):
        raise ValueError('导入包索引格式无效')
    if (index.get('library') is not None and not _valid_uuid(index['library'])) or (
        index['packages'] and not _valid_uuid(index.get('library'))
    ):
        raise ValueError('导入包库编号格式无效')
    history = index.get('library_history', {})
    if (not isinstance(history, dict) or not all(_valid_uuid(value) for value in history)
            or any(not isinstance(ids, list) or not all(valid_identity(value) for value in ids)
                   or len(ids) != len(set(ids)) for ids in history.values())
            or not isinstance(index.get('creating_library', False), bool)):
        raise ValueError('导入包库编号格式无效')
    seen, names, identities = set(), set(), set()
    for item in index['packages']:
        if (not isinstance(item, dict) or not isinstance(item.get('source'), str)
                or not isinstance(item.get('identities'), list) or not _safe_name(item.get('directory'))
                or not _valid_uuid(item.get('id'))
                or item['id'] in seen or item['directory'].casefold() in names):
            raise ValueError('导入包索引格式无效')
        for identity in item['identities']:
            if not valid_identity(identity) or identity in identities:
                raise ValueError('导入包外观编号重复或无效')
            identities.add(identity)
        missing = item.get('missing_identities', [])
        if (not isinstance(missing, list) or not all(valid_identity(value) for value in missing)
                or len(missing) != len(set(missing)) or set(missing) - set(item['identities'])):
            raise ValueError('导入包待恢复外观编号无效')
        if item.get('source_kind') not in (None, 'mod', 'performance'):
            raise ValueError('导入包来源类型无效')
        for key, limit in (('source_name', 100), ('source_version', 64)):
            value = item.get(key)
            if value is not None and (not isinstance(value, str) or len(value) > limit):
                raise ValueError('导入包来源信息无效')
        seen.add(item['id'])
        names.add(item['directory'].casefold())
    return index


def valid_identity(identity):
    return isinstance(identity, str) and (identity == BUILTIN or bool(_IDENTITY.fullmatch(identity)))


def _valid_uuid(value):
    return isinstance(value, str) and bool(re.fullmatch(r'[0-9a-f]{32}', value))


def read_library(addon):
    """Check that the installed directory belongs to the current import library."""
    path = Path(addon).resolve(strict=True) / DIRECTORY
    if not _plain_directory(path):
        return None
    marker = path / LIBRARY_MARKER
    if marker.is_symlink():
        raise ValueError('外观库目录标识不是普通文件')
    try:
        value = json.loads(marker.read_bytes())
    except FileNotFoundError:
        return None
    if not isinstance(value, dict) or not _valid_uuid(value.get('id')):
        raise ValueError('外观库目录标识格式无效')
    return value['id']


def ensure_library(root, addon, *, migrate=True):
    """Resume a recorded library, or rebuild an empty one while retaining package metadata."""
    if migrate:
        migrate_legacy(addon, root)
    index = read_index(root)
    observed = read_library(addon)
    current = index.get('library')
    if observed is not None and current == observed:
        if index.pop('creating_library', False):
            write_index(root, index)
        return observed

    history = index.get('library_history', {})
    parent = managed_root(addon, create=True)
    known_library = observed is not None and (current is None or observed in history)
    if not known_library:
        marker = parent / LIBRARY_MARKER if observed is not None else None
        if any(child != marker for child in parent.iterdir()):
            # 索引里没有任何包时，切换插件目录或清空 MOS_data 后可以安全接管
            # 磁盘上已有的外观库；有包时仍保持严格校验，避免误认领别人的素材。
            if index['packages'] or observed is None:
                raise ValueError('当前安装目录与外观库索引不匹配，请确认原外来外观文件夹还在')

    if observed is not None or not index.get('creating_library'):
        library = observed or uuid4().hex
        if current and not index.get('creating_library'):
            known = set(history.get(current, []))
            history[current] = sorted(
                identity for package in index['packages'] for identity in package['identities']
                if identity in known or identity not in package.get('missing_identities', [])
            )
        index['library'] = library
        if history:
            index['library_history'] = history
        for package in index['packages']:
            if package['identities']:
                package['missing_identities'] = sorted(package['identities'])
        if observed is None:
            index['creating_library'] = True
        else:
            index.pop('creating_library', None)
        # Persist protection before writing a new marker. An interrupted
        # rebuild resumes with the same library identifier on the next call.
        write_index(root, index)
    if observed is None:
        if any(parent.iterdir()):
            raise ValueError('外来外观目录在检查期间发生变化')
        _write_marker(parent / LIBRARY_MARKER, index['library'])
        index.pop('creating_library')
        write_index(root, index)
    return index['library']


def _write_marker(path, owner):
    # Stage beside the managed folder so a crash leaves the recovery root empty
    # and the next attempt can safely resume. Never replace an observed marker.
    fd, staging = tempfile.mkstemp(dir=path.parent.parent, prefix='.mos-marker-')
    try:
        with os.fdopen(fd, 'wb') as marker:
            marker.write(encode_index({'id': owner}))
        if os.name == 'nt':
            os.rename(staging, path)  # Windows rename refuses to replace an existing file.
        else:
            os.link(staging, path)
    finally:
        Path(staging).unlink(missing_ok=True)


def _marked_package(folder, package_id):
    if not _safe_name(folder.name) or not _plain_directory(folder):
        return False
    path = folder / MARKER
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or (
            getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            return False
        value = json.loads(path.read_bytes())
    except FileNotFoundError:
        return False
    return isinstance(value, dict) and value.get('id') == package_id


def encode_index(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def write_index(root, index):
    path = index_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, staging = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            output.write(encode_index(index))
        os.replace(staging, path)
    finally:
        Path(staging).unlink(missing_ok=True)


def prepare_package(root, addon, source, identities, *, source_kind=None, source_name=None,
                    source_version=None):
    """Reserve a folder. The caller holds the data save lock and commits the index.

    A package imported from a launcher mod is keyed by the mod id, so a newer
    release adopts the folder and identities of an earlier import even when that
    import came from a plain archive such as ``roland.7z``.
    """
    library = ensure_library(root, addon)
    directory = managed_root(addon)
    index = read_index(root)
    index['library'] = library
    identities = set(identities)
    matches = [item for item in index['packages']
               if item['source'].casefold() == source.casefold() and identities.intersection(item['identities'])]
    owners = [item for item in index['packages'] if identities.intersection(item['identities'])]
    if len(owners) > 1:
        raise ValueError('压缩包中的外观分属多个已导入包，请在工作台中先确认对应外观')
    if not matches and owners and source_kind == 'mod':
        matches = owners
    if len(matches) > 1:
        raise ValueError('压缩包同时匹配多个已导入包，请在工作台中先确认对应外观')
    if any(item not in matches and identities.intersection(item['identities']) for item in index['packages']):
        raise ValueError('压缩包中的外观已归属其他包，请使用已登记的压缩包名称更新')
    created = False
    if matches:
        package = matches[0]
        folder = directory / package['directory']
        if not _marked_package(folder, package['id']):
            if set(package['identities']) != set(package.get('missing_identities', [])):
                raise ValueError('已导入包目录已移动或无法访问，请先刷新工作台')
            previous = [child for child in directory.iterdir() if _marked_package(child, package['id'])]
            if len(previous) > 1:
                raise ValueError('已导入包目录标识重复')
            folder = previous[0] if previous else None
            if folder is not None:
                if any(item is not package and item['directory'].casefold() == folder.name.casefold()
                       for item in index['packages']):
                    raise ValueError('已导入包目录与另一个登记目录重名')
                package['directory'] = folder.name
    else:
        folder = None
        package = {'id': uuid4().hex, 'source': source, 'identities': []}
        index['packages'].append(package)
    if source_kind in ('mod', 'performance'):
        package['source'] = source
        package['source_kind'] = source_kind
        package['source_name'] = source_name or package.get('source_name') or source
        package['source_version'] = source_version or ''
    else:
        for key in ('source_kind', 'source_name', 'source_version'):
            package.pop(key, None)
    if folder is None:
        base = package.get('directory', _package_name(source))
        reserved = {p.name.casefold() for p in directory.iterdir()}
        reserved.update(item['directory'].casefold() for item in index['packages'] if item is not package)
        name, sequence = base, 2
        while name.casefold() in reserved:
            suffix = f' ({sequence})'
            name = base[:70 - len(suffix)].rstrip(' .') + suffix
            sequence += 1
        folder = directory / name
        folder.mkdir()
        package['directory'] = name
        try:
            _write_marker(folder / MARKER, package['id'])
        except OSError:
            try:
                folder.rmdir()
            except OSError:
                pass
            raise
        created = True
    package['identities'] = sorted(set(package['identities']) | identities)
    missing = set(package.pop('missing_identities', [])) - identities
    if missing:
        package['missing_identities'] = sorted(missing)
    return package, folder, encode_index(index), created


def discard_failed_package(folder, package_id, generated):
    """Roll back only files created by this attempt in its own new folder."""
    marker = folder / MARKER
    try:
        if not _plain_directory(folder) or marker.is_symlink():
            return
        if json.loads(marker.read_bytes()).get('id') != package_id:
            return
    except (OSError, ValueError, AttributeError):
        return
    for path in (*generated, marker):
        try:
            if path.parent == folder and not path.is_symlink():
                path.unlink(missing_ok=True)
        except OSError:
            continue
    try:
        folder.rmdir()
    except OSError:
        pass


def relative_model_path(package, filename):
    if not _safe_name(package['directory']) or (filename != 'BRoland.bundle' and not _MEDIADATA.fullmatch(filename)):
        raise ValueError('导入模型路径无效')
    return f"{DIRECTORY}/{package['directory']}/{filename}"


def clean_replaced_models(assets, previous, digest):
    """Reclaim previously located, verified models after a successful update."""
    if not previous:
        return
    references = set()
    try:
        for locator in assets.glob('*.loc'):
            if locator.is_symlink():
                return
            references.add(locator.read_text(encoding='utf-8').strip().casefold())
    except (OSError, UnicodeError):
        return
    for path, relative, checksum in previous:
        if relative.casefold() in references:
            continue
        try:
            if (_plain_directory(path.parent.parent) and _plain_directory(path.parent)
                    and not path.is_symlink() and path.is_file() and digest(path) == checksum):
                path.unlink()
        except OSError:
            # Unity or another reader may temporarily still hold the old model.
            continue


def share_model(path, filename):
    """Find a potential hard link source, never through a directory link."""
    for folder in path.parent.parent.iterdir():
        if folder == path.parent or not _plain_directory(folder):
            continue
        source = folder / filename
        if source.is_file() and not source.is_symlink():
            yield source
