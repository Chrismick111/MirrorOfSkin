"""Portable skill performance plans and their managed asset revisions."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import re
import shutil
import stat
from tempfile import TemporaryDirectory, mkstemp
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

import _module_paths
import mos_data
from file_lock import FileLock
from import_progress import progress_range
from import_packages import (_marked_package, _safe_name, discard_failed_package, index_path,
                             locator_path, managed_root, prepare_package, read_index, read_library,
                             relative_model_path)


MANIFEST = 'mos-performance.json'
CATALOG = Path('Assets/runtime/all_sinners_pools.json')
MAX_MANIFEST = 1024 * 1024
MAX_ASSET = 16 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_EDITS = 1024
CAPABILITY = 'skill-performance-1'


def _encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode('utf8')


def _json(data):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError('演出清单含重复字段')
        return result
    def reject_constant(_):
        raise ValueError('演出清单包含无效数值')
    try:
        return json.loads(data, object_pairs_hook=unique, parse_constant=reject_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('演出清单格式无效') from exc


def _label(value, name, limit=512):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(character) < 32 for character in value)):
        raise ValueError('演出方案字段无效：' + name)
    return value


def _relative(value):
    if (not isinstance(value, str) or len(value) > 160 or len(value.split('/')) > 6
            or not all(_safe_name(part) for part in value.split('/'))
            or value == MANIFEST):
        raise ValueError('演出素材相对路径无效')
    return value


def _hex(value, length):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{' + str(length) + '}', value)


def _range(value, minimum, maximum):
    return type(value) in (int, float) and minimum <= value <= maximum


def _validate_plan(plan):
    if not isinstance(plan, dict) or type(plan.get('schema')) is not int or plan['schema'] != 1:
        raise ValueError('演出方案版本不受支持')
    appearance = _label(plan.get('appearance'), 'appearance', 256)
    skill = _label(plan.get('skill'), 'skill')
    edits = plan.get('edits')
    if not isinstance(edits, list) or len(edits) > MAX_EDITS:
        raise ValueError('演出编辑记录无效')
    dependencies = plan.get('dependencies', [])
    if not isinstance(dependencies, list) or len(dependencies) > 32:
        raise ValueError('演出依赖声明无效')
    for dependency in dependencies:
        if not isinstance(dependency, dict) or set(dependency) != {'id', 'version'}:
            raise ValueError('演出依赖声明无效')
        _label(dependency['id'], 'dependency.id', 128)
        _label(dependency['version'], 'dependency.version', 64)
    if len({item['id'].casefold() for item in dependencies}) != len(dependencies):
        raise ValueError('演出依赖重复')
    author = _label(plan['author'], 'author', 100) if plan.get('author') else ''
    name = _label(plan['name'], 'name', 100) if plan.get('name') else ''
    version = _label(plan.get('version', '1'), 'version', 64)
    package_id = plan.get('id', sha256(_encode([appearance, skill, author, name])).hexdigest()[:32])
    if not _hex(package_id, 32):
        raise ValueError('演出包编号无效')
    files = set()
    sources = set()
    for edit in edits:
        if not isinstance(edit, dict):
            raise ValueError('演出编辑记录无效')
        edit_skill = _label(edit.get('skill', skill), 'edit.skill')
        if edit.get('kind') in ('frame', 'atlas'):
            source = _label(edit.get('source'), 'edit.source', 2048)
            scope = edit.get('scope')
            atlas = edit['kind'] == 'atlas'
            if scope not in (('appearance',) if atlas else ('skill', 'appearance')):
                raise ValueError('演出帧替换作用域无效')
            key = (edit['kind'], source, scope, edit_skill if scope == 'skill' else '')
            if key in sources:
                raise ValueError('演出帧替换重复')
            sources.add(key)
            path = _relative(edit.get('asset'))
            if Path(path).suffix.lower() != '.png':
                raise ValueError('替换素材必须为 PNG')
            files.add(path)
        elif edit.get('kind') == 'event':
            index = edit.get('index')
            if type(index) is not int or index < 0:
                raise ValueError('演出事件索引无效')
            _label(edit.get('track'), 'edit.track')
            if edit.get('scope', 'skill') not in ('skill', 'appearance'):
                raise ValueError('演出事件编辑作用域无效')
            if 'disabled' in edit and type(edit['disabled']) is not bool:
                raise ValueError('演出事件启用状态无效')
            if 'source' in edit and not isinstance(edit['source'], dict):
                raise ValueError('演出事件来源无效')
            if edit.get('label'):
                _label(edit['label'], 'edit.label')
            for key in ('time', 'duration'):
                value = edit.get(key)
                if value is not None and not _range(value, 0, 3600):
                    raise ValueError('演出事件时序无效')
            color = edit.get('color')
            if color and (not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?', color)):
                raise ValueError('演出事件颜色无效')
        elif edit.get('kind') == 'segment':
            part = edit.get('part')
            source = edit.get('source')
            if (type(part) is not int or not 0 <= part <= 1024 or not isinstance(source, dict)
                    or not isinstance(source.get('path_id'), str)
                    or not re.fullmatch(r'-?[0-9]{1,20}', source['path_id'])):
                raise ValueError('演出分段来源无效')
            _label(source.get('cab'), 'segment.source.cab', 160)
            key = ('segment', edit_skill, part)
            if key in sources:
                raise ValueError('演出分段编辑重复')
            sources.add(key)
            start, end = edit.get('start'), edit.get('end')
            if (not _range(start, 0, 3600) or not _range(end, 0, 3600) or end <= start
                    or not _range(edit.get('speed'), .1, 8) or not _range(edit.get('hold'), 0, 60)):
                raise ValueError('演出分段的区间、速度或定格无效')
        else:
            raise ValueError('演出编辑类型不受支持')
    if len(files) != len({path.casefold() for path in files}):
        raise ValueError('演出素材名称重复')
    return dict(plan, id=package_id, version=version), files


def asset_paths(plan):
    return _validate_plan(plan)[1]


def _manifest(data):
    if len(data) > MAX_MANIFEST:
        raise ValueError('演出清单超出大小限制')
    manifest = _json(data)
    if (not isinstance(manifest, dict) or type(manifest.get('schema')) is not int
            or manifest['schema'] != 1 or manifest.get('capability') != CAPABILITY):
        raise ValueError('演出包版本不受支持')
    plan, paths = _validate_plan(manifest.get('plan'))
    rows = manifest.get('assets')
    if not isinstance(rows, dict) or set(rows) != paths:
        raise ValueError('演出素材清单与编辑记录不一致')
    total = 0
    for record in rows.values():
        if (not isinstance(record, dict) or type(record.get('size')) is not int
                or not 0 < record['size'] <= MAX_ASSET or not _hex(record.get('sha256'), 64)):
            raise ValueError('演出素材摘要或大小无效')
        total += record['size']
    if total > MAX_TOTAL:
        raise ValueError('演出素材总大小超出限制')
    return dict(manifest, plan=plan)


def _plain(path):
    info = path.lstat()
    return stat.S_ISREG(info.st_mode) and not (
        getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _validate_png(data):
    from PIL import Image

    try:
        with Image.open(BytesIO(data), formats=('PNG',)) as image:
            if not 0 < image.width <= 4096 or not 0 < image.height <= 4096:
                raise ValueError('演出素材图片尺寸无效')
            image.verify()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError('演出素材 PNG 无法读取') from exc


def asset_file(root, relative):
    """Translate stored directories while keeping portable asset identifiers."""
    if not root.name.startswith('演出修订-'):
        return root / relative
    parts = relative.split('/')
    return root.joinpath(*(('素材-' + part) for part in parts[:-1]), parts[-1])


def _asset(root, relative, metadata=None):
    path = asset_file(root, relative)
    if (path.resolve() != path or not _plain(path) or not 0 < path.stat().st_size <= MAX_ASSET):
        raise ValueError('演出素材无效：' + relative)
    data = path.read_bytes()
    actual = {'size': len(data), 'sha256': sha256(data).hexdigest()}
    if metadata is not None and actual != metadata:
        raise ValueError('演出素材校验失败：' + relative)
    _validate_png(data)
    return data, actual


def export_package(destination, plan, asset_root):
    """Export an atomic, portable ZIP containing only referenced author assets."""
    destination, asset_root = Path(destination), Path(asset_root).resolve()
    plan, paths = _validate_plan(plan)
    descriptor, temp = mkstemp(dir=destination.parent, prefix='.mos-performance-', suffix='.zip')
    os.close(descriptor)
    temp = Path(temp)
    try:
        assets = {}
        total = 0
        with ZipFile(temp, 'w', compression=ZIP_DEFLATED) as archive:
            for relative in sorted(paths):
                data, assets[relative] = _asset(asset_root, relative)
                total += len(data)
                if total > MAX_TOTAL:
                    raise ValueError('演出素材总大小超出限制')
                archive.writestr('assets/' + relative, data)
            manifest = _encode({'schema': 1, 'capability': CAPABILITY, 'plan': plan, 'assets': assets})
            if len(manifest) > MAX_MANIFEST:
                raise ValueError('演出清单超出大小限制')
            archive.writestr(MANIFEST, manifest)
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)
    return destination


def _read_zip(archive, asset_root):
    """Return a validated manifest, or None if the ZIP is another format."""
    try:
        container = ZipFile(archive)
    except BadZipFile:
        return None
    with container:
        if MANIFEST not in container.NameToInfo:
            return None
        infos = container.infolist()
        found = {info.filename: info for info in infos}
        if (len(infos) != len(found) or len(infos) > MAX_EDITS + 1
                or any(info.filename != info.orig_filename or info.is_dir() or info.flag_bits & 1
                       or stat.S_ISLNK(info.external_attr >> 16) for info in infos)
                or found[MANIFEST].file_size > MAX_MANIFEST):
            raise ValueError('演出 ZIP 文件结构无效')
        try:
            manifest = _manifest(container.read(found[MANIFEST]))
            if set(found) != {MANIFEST, *('assets/' + path for path in manifest['assets'])}:
                raise ValueError('演出 ZIP 文件与清单不一致')
            for relative, record in manifest['assets'].items():
                member = found['assets/' + relative]
                if member.file_size != record['size']:
                    raise ValueError('演出素材大小错误：' + relative)
                data = container.read(member)
                if len(data) != record['size'] or sha256(data).hexdigest() != record['sha256']:
                    raise ValueError('演出素材校验失败：' + relative)
                _validate_png(data)
                target = asset_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        except (BadZipFile, RuntimeError, NotImplementedError) as exc:
            raise ValueError('演出 ZIP 读取失败') from exc
    return manifest


def identity_for(plan):
    return 'story_WBImp_' + sha256(('performance:' + plan['id']).encode('ascii')).hexdigest()[:24]


def package_source(plan):
    return 'performance-' + plan['id'] + '.zip'


def _revision(folder, manifest, *, legacy=True):
    digest = sha256(_encode(manifest)).hexdigest()[:32]
    path = folder / ('演出修订-' + digest)
    old = folder / ('performance-' + digest)
    return old if legacy and not path.exists() and old.is_dir() else path


def _load_manifest(folder):
    pointer = folder / MANIFEST
    if not pointer.exists() and not pointer.is_symlink():
        return None
    if not _plain(pointer) or pointer.stat().st_size > MAX_MANIFEST:
        raise ValueError('已安装的演出清单无效')
    return _manifest(pointer.read_bytes())


def load_installed(addon, identity, *, root=None):
    """Return (plan, local asset root) for an installed performance appearance."""
    addon = Path(addon).resolve()
    root = Path(root) if root is not None else mos_data.data_dir(create=False)
    index = read_index(root)
    for package in index['packages']:
        source = package['source']
        if (identity not in package['identities'] or identity in package.get('missing_identities', [])
                or not re.fullmatch(r'performance-[0-9a-f]{32}\.zip', source)):
            continue
        if read_library(addon) != index.get('library'):
            return None
        folder = managed_root(addon) / package['directory']
        if not _marked_package(folder, package['id']):
            return None
        manifest = _load_manifest(folder)
        if manifest is None or identity_for(manifest['plan']) != identity:
            return None
        revision = _revision(folder, manifest)
        if revision.resolve() != revision or not revision.is_dir():
            return None
        for relative, record in manifest['assets'].items():
            _asset(revision, relative, record)
        return manifest['plan'], revision
    return None


def _verified_versions(root, addon, index, candidates):
    if not candidates or read_library(addon) != index.get('library'):
        return {}
    directory = managed_root(addon)
    versions = {}
    for package in candidates:
        folder = directory / package['directory']
        if not _marked_package(folder, package['id']) or package.get('missing_identities'):
            continue
        if package.get('source_kind') == 'performance':
            if package.get('source_version') and all(
                has_installed_plan(folder, identity) for identity in package['identities']
            ):
                versions[package['id']] = package['source_version']
            continue
        revisions = []
        for identity in sorted(package['identities']):
            locator = locator_path(root, identity)
            if not locator.exists() or not _plain(locator) or locator.stat().st_size > 512:
                break
            relative = locator.read_text(encoding='utf8').rstrip('\r\n')
            filename = relative.rsplit('/', 1)[-1]
            if (not re.fullmatch(r'(?:[0-9a-f]{64}|BRoland)\.bundle', filename)
                    or relative != relative_model_path(package, filename)):
                break
            model = folder / filename
            if not model.exists() or not _plain(model):
                break
            revisions.append((identity, model.stem))
        if revisions and len(revisions) == len(package['identities']):
            versions[package['id']] = package.get('source_version') or sha256(_encode(revisions)).hexdigest()
    return versions


def _source_entries(root, appearance):
    catalog = json.loads((root / CATALOG).read_bytes())
    matches = [(role, entry) for role, group in catalog.items() for entry in group['entries']
               if appearance in (entry.get('identity_id'), entry.get('appearance_name'))]
    if len(matches) != 1:
        raise ValueError('基础外观缺失或匹配不唯一：' + appearance)
    return catalog, *matches[0]


def dependency_for(addon, appearance, *, root=None):
    """Resolve the exact installed dependency for a separately imported base."""
    root = Path(root) if root is not None else mos_data.data_dir(create=False)
    _, _, entry = _source_entries(root, appearance)
    identity = entry['identity_id']
    index = read_index(root)
    candidates = [package for package in index['packages'] if identity in package['identities']]
    versions = _verified_versions(root, addon, index, candidates)
    if not candidates and not identity.startswith('story_WBImp_'):
        return None
    if len(candidates) != 1 or candidates[0]['id'] not in versions:
        raise ValueError('基础外观缺少可确认的安装包版本：' + appearance)
    return {'id': candidates[0]['source'], 'version': versions[candidates[0]['id']]}


def _base(root, addon, plan):
    dependencies = plan.get('dependencies', [])
    catalog, role, entry = _source_entries(root, plan['appearance'])
    index = read_index(root)
    candidates = [package for package in index['packages'] if package['identities']]
    candidates = [package for package in candidates if any(
        dependency['id'].casefold() in {package['source'].casefold(), Path(package['source']).stem.casefold()}
        for dependency in dependencies
    )]
    versions = _verified_versions(root, addon, index, candidates)
    matched = set()
    for dependency in dependencies:
        exact = [package for package in candidates
                 if dependency['id'].casefold() in {package['source'].casefold(),
                                                      Path(package['source']).stem.casefold()}
                 and dependency['version'] == versions.get(package['id'])]
        if len(exact) != 1:
            raise ValueError('缺少或无法唯一匹配演出依赖：' + dependency['id'] + ' ' + dependency['version'])
        matched.update(exact[0]['identities'])
    if entry['identity_id'].startswith('story_WBImp_') and entry['identity_id'] not in matched:
        raise ValueError('演出包未声明外来基础外观的已安装依赖：' + plan['appearance'])
    if entry['identity_id'] == identity_for(plan):
        raise ValueError('演出包不能引用自身作为基础外观')
    return catalog, role, entry


def stage_release(folder, manifest, asset_root, pending, rollback):
    """Write immutable assets before committing the shared package metadata."""
    revision = _revision(folder, manifest, legacy=False)
    if revision.exists() or revision.is_symlink():
        if revision.resolve() != revision or not revision.is_dir():
            raise ValueError('演出素材目录无效')
        for relative, record in manifest['assets'].items():
            _asset(revision, relative, record)
    else:
        revision.mkdir()
        rollback.callback(shutil.rmtree, revision, ignore_errors=True)
        for relative in manifest['assets']:
            destination = asset_file(revision, relative)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(asset_root / relative, destination)
    path = folder / MANIFEST
    encoded = _encode(manifest)
    changed = not path.exists() or not _plain(path) or encoded != path.read_bytes()
    old_manifest = _load_manifest(folder) if changed else None
    pending[path] = encoded
    return changed, old_manifest


def _owned_assets(folder, manifest):
    revision = _revision(folder, manifest)
    assets = [asset_file(revision, path) for path in manifest['assets']]
    if any(path.resolve() != path or ((path.exists() or path.is_symlink()) and not _plain(path)) for path in assets):
        raise ValueError('已安装的演出素材路径无效')
    return assets


def deletion_files(folder, identity):
    manifest = _load_manifest(folder)
    if manifest is None or identity_for(manifest['plan']) != identity:
        return []
    return [folder / MANIFEST, *_owned_assets(folder, manifest)]


def has_installed_plan(folder, identity):
    manifest = _load_manifest(folder)
    if manifest is None or identity_for(manifest['plan']) != identity:
        return False
    revision = _revision(folder, manifest)
    return revision.resolve() == revision and revision.is_dir() and all(
        path.is_file() for path in _owned_assets(folder, manifest))


def clean_revision(folder, manifest):
    if manifest is None:
        return
    try:
        assets = _owned_assets(folder, manifest)
        revision = _revision(folder, manifest)
        directories = {revision}
        for path in assets:
            path.unlink(missing_ok=True)
            directories.update(parent for parent in path.parents if parent.is_relative_to(revision))
        for directory in sorted(directories, key=lambda path: len(path.parts), reverse=True):
            try:
                directory.rmdir()
            except OSError:
                continue
    except (OSError, ValueError):
        return


def import_if_performance(archive, root, addon, *, grouped, name, unity, report, check_cancelled):
    from skin_import import _import_normalized, commit_import_files

    with TemporaryDirectory(prefix='mos-performance-import-') as temporary:
        work = Path(temporary).resolve()
        asset_root = work / 'assets'
        asset_root.mkdir()
        manifest = _read_zip(archive, asset_root)
        if manifest is None:
            return None
        plan = manifest['plan']
        identity = identity_for(plan)
        look = identity.removeprefix('story_')
        _, role, base = _base(root, addon, plan)
        display = name or plan.get('name') or f"{base['name']} · {plan['skill']}"
        warning = '此方案可在工作台中编辑，当前没有可供战斗使用的模型'
        report(20, '正在解析演出方案的基础外观')
        if grouped:
            from performance_model import UnsupportedPerformance, build_record
            try:
                record = build_record(plan, asset_root, look, work, unity, addon=addon, data_root=root,
                                      progress=progress_range(report, 20, 82))
            except UnsupportedPerformance as error:
                warning = str(error)
            else:
                record['entry']['performance_runtime'] = True
                record['entry']['performance_base'] = plan['appearance']
                record['entry']['name'] = display
                record['entry']['sinner'] = role
                rows = _import_normalized(
                    archive, root, unity=unity, package_addon=addon,
                    package_source=package_source(plan), package_version=plan['version'],
                    package_kind='performance', package_name=display[:100],
                    progress=progress_range(report, 82, 99),
                    check_cancelled=check_cancelled, performance=(manifest, asset_root, record))
                report(100, '演出方案和战斗外观已导入')
                return [dict(row, performance_runtime=True, performance_id=plan['id']) for row in rows]

        if check_cancelled is not None:
            check_cancelled(committing=True)
        with FileLock(root / 'workbench-save.lock'), ExitStack() as rollback:
            catalog, role, base = _base(root, addon, plan)
            entry = next((item for group in catalog.values() for item in group['entries']
                          if item['identity_id'] == identity), None)
            if entry is not None and entry.get('performance_runtime'):
                raise ValueError('此演出方案的更新无法生成战斗模型，原安装仍可使用')
            package, folder, index, created = prepare_package(
                root, addon, package_source(plan), [identity], source_kind='performance',
                source_name=display[:100], source_version=plan['version'])
            if created:
                rollback.callback(discard_failed_package, folder, package['id'], ())
            pending = {index_path(root): index}
            changed, previous = stage_release(folder, manifest, asset_root, pending, rollback)
            revised = {'identity_id': identity, 'sinner': base.get('sinner', role),
                       'appearance_name': look, 'name': display,
                       'import_source': package_source(plan), 'performance_runtime': False,
                       'performance_base': plan['appearance'], 'presentation_warning': warning,
                       'enabled': False}
            if plan.get('author'):
                revised['author'] = plan['author']
            status = 'added' if entry is None else 'updated' if changed or entry != revised else 'existing'
            if entry is None:
                catalog[role]['entries'].append(revised)
            else:
                entry.clear()
                entry.update(revised)
            pending[root / CATALOG] = _encode(catalog)
            tombstone = root / 'imported-skin-deletions.json'
            if tombstone.is_file():
                deleted = _json(tombstone.read_bytes())
                if not isinstance(deleted, list):
                    raise ValueError('导入外观删除记录无效')
                pending[tombstone] = _encode([item for item in deleted if item != identity])
            commit_import_files(pending)
            rollback.pop_all()
            clean_revision(folder, previous)
        report(100, '演出方案已导入')
        return [dict(revised, status=status, package_directory=str(folder), performance_id=plan['id'])]
