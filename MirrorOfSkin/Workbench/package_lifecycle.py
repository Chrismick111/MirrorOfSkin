"""Synchronize folder removals with the catalog at launcher start and workbench focus."""
from file_lock import FileLock
from import_packages import DIRECTORY
from imported_package_uninstall import refresh_packages


def synchronize(root, addon):
    location = addon / DIRECTORY
    try:
        result = refresh_packages(root, addon, lock_factory=FileLock)
    except (OSError, ValueError, TimeoutError) as exc:
        result = {'removed': [], 'blocked': [{'directory': DIRECTORY, 'error': str(exc)}]}
    return dict(result, location=str(location))


# Local model backups use the existing package index and workbench save lock.
# No client-specified filesystem paths. Only complete, registered WBMOD packs.
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import import_packages as packages

_BACKUPS = 'ModelBackups'
_HEX = re.compile(r'[0-9a-f]{64}')


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _regular(path):
    _check(packages._regular_file(path) and path.resolve() == path, '资料文件或路径无效')
    return path


def _fingerprint(path):
    digest = hashlib.sha256()
    with _regular(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _model_plan(root, pkg, catalog, deleted):
    from mos_data import imported_config_shape
    models = set()
    proof = [pkg['id']]
    for identity in sorted(pkg['identities']):
        _check(identity in catalog and identity not in deleted and identity != packages.BUILTIN,
               '目录与外观登记不一致')
        locator = packages.locator_path(root, identity)
        cfg = locator.with_suffix('.cfg')
        raw = _regular(cfg).read_bytes()
        lines = raw.decode('ascii').splitlines()
        _check(imported_config_shape(lines) and re.fullmatch(r'[0-9a-f]{64}\.bundle', lines[3]),
               '模型配置无效')
        name = lines[3]
        _check(_regular(locator).read_bytes() == packages.relative_model_path(pkg, name).encode('utf8'),
               '模型定位与登记不一致')
        timing = locator.parent / (locator.stem + '-' + name[:-7] + '.sst')
        with _regular(timing).open('rb') as stream:
            _check(stream.read(4) == b'SST1', '动作时序文件无效')
        proof.append([identity, hashlib.sha256(raw).hexdigest(), _fingerprint(timing)])
        models.add(name)
    _check(models, '空外观包')
    return hashlib.sha256(packages.encode_index(proof)).hexdigest(), models


def _required_files(folder, pkg, models):
    from skill_ui import icon_names
    from framepack_dialogue import audio_names
    _check(packages._marked_package(folder, pkg['id']), '外观包标识不一致')
    files = set(models) | {packages.MARKER}
    for identity in pkg['identities']:
        for suffix, media in (('.skill-ui.tsv', icon_names), ('.voice.tsv', audio_names)):
            side = folder / (identity[6:] + suffix)
            if os.path.lexists(side):
                files.add(side.name)
                files.update(media(_regular(side)))
    return files


def _model_files(folder, pkg, models):
    files = _required_files(folder, pkg, models)
    hashes = {}
    for name in sorted(files):
        path = folder / name
        _check(path.parent == folder, '资料文件名无效')
        digest = _fingerprint(path)
        if path.suffix in ('.bundle', '.png', '.wav'):
            _check(path.stem == digest, '模型、图标或语音摘要不符')
        hashes[name] = digest
    return hashes


def _verify_folder(folder, pkg, models, expected):
    _check(packages._plain_directory(folder), '未找到备份目录')
    hashes = _model_files(folder, pkg, models)
    _check({p.name for p in folder.iterdir()} == set(hashes), '目录中还有其他文件，已保留原状')
    _check(hashlib.sha256(packages.encode_index(hashes)).hexdigest() == expected, '备份内容发生变化')
    return hashes


def _copy_models(source, target, hashes):
    for name, digest in hashes.items():
        with _regular(source / name).open('rb') as src, (target / name).open('xb') as dst:
            shutil.copyfileobj(src, dst)
        _check(_fingerprint(target / name) == digest, '复制期间文件发生变化')


def _save_models(repo, folder, pkg, revision, models):
    hashes = _model_files(folder, pkg, models)
    key = hashlib.sha256(packages.encode_index(hashes)).hexdigest()
    archive = repo / key
    if os.path.lexists(archive):
        _verify_folder(archive, pkg, models, key)
    else:
        with tempfile.TemporaryDirectory(dir=repo) as temp:
            stage = Path(temp) / 'files'
            stage.mkdir()
            _copy_models(folder, stage, hashes)
            _check(_model_files(folder, pkg, models) == hashes, '复制期间外观包发生变化')
            os.rename(stage, archive)
    pointer = repo / (revision + '.json')
    if os.path.lexists(pointer):
        _regular(pointer)
    record = {'schema':1, 'content':key}
    if (repo.parent/'DialogueHistory/Overrides').exists():
        from faust_dialogue import backup_captions
        saved = backup_captions(repo.parent,archive,pkg)
        if saved:
            record['captions'] = saved
            record['caption_sha256'] = hashlib.sha256(packages.encode_index(saved)).hexdigest()
    if (repo.parent/'SkillNames/Imported').exists():
        from mod_skill_names import backup_names
        names = backup_names(repo.parent,archive,pkg)
        if names:
            record['skill_names'] = names
            record['skill_sha256'] = hashlib.sha256(packages.encode_index(names)).hexdigest()
    packages._replace_migration_file(pointer,packages.encode_index(record))


def _backup_source(repo, pkg, revision, models):
    pointer = repo / (revision + '.json')
    _check(pointer.is_file(), '没有与当前模型和时序匹配的备份')
    entry = json.loads(_regular(pointer).read_bytes())
    _check(isinstance(entry, dict) and entry.get('schema') == 1 and
           isinstance(entry.get('content'), str) and _HEX.fullmatch(entry['content']), '备份索引无效')
    key = entry['content']
    archive = repo / key
    hashes = _verify_folder(archive, pkg, models, key)
    return entry, archive, hashes


def _publish_asset(source, target):
    if os.name == 'nt':
        os.rename(source, target)  # Must fail if another writer created target.
    else:
        os.link(source, target)


def _repair_assets(root, addon, repo, folder, pkg, revision, models, index, entries, deleted):
    """Only refill content addresses still in use. Never roll back the current manifests."""
    required = _required_files(folder, pkg, models)
    missing = {n for n in required if not os.path.lexists(folder / n)}
    if not missing:
        return {}
    _check(all(re.fullmatch(r'[0-9a-f]{64}\.(?:bundle|wav|png)', n) for n in missing),
           '资料清单缺失，请核对原包')
    _, archive, hashes = _backup_source(repo, pkg, revision, models)
    _check(all(hashes.get(n) == Path(n).stem for n in missing), '备份未包含当前引用的全部缺件')
    wanted = {n: hashes[n] for n in sorted(missing)}
    tomb = root / 'imported-skin-deletions.json'
    def validate():
        _check(not any(p != folder and packages._marked_package(p, pkg['id']) for p in folder.parent.iterdir()),
               '发现同一包的其他目录，请先刷新工作台')
        _check(packages.read_library(addon) == index['library'] and packages.read_index(root) == index,
               '外观库或登记已变化，请刷新后重试')
        current = json.loads(_regular(tomb).read_bytes()) if os.path.lexists(tomb) else []
        _check(current == deleted and _model_plan(root, pkg, entries, current) == (revision, models)
               and _required_files(folder, pkg, models) == required, '当前外观引用已变化，请重新核对')
    with tempfile.TemporaryDirectory(dir=addon) as temp:
        stage = Path(temp)
        _copy_models(archive, stage, wanted)
        validate()
        attempted = []
        try:
            for name in wanted:
                source, target = stage / name, folder / name
                # Journal first. A move can succeed before the caller observes an error.
                attempted.append((target, source.stat()))
                _publish_asset(source, target)
            _model_files(folder, pkg, models)
            validate()
        except BaseException as exc:
            unresolved = []
            for path, file_id in reversed(attempted):
                if os.name == 'nt' and os.path.lexists(stage / path.name):
                    continue  # Rename failed. An existing destination isn't ours.
                if not os.path.lexists(path):
                    continue
                try:
                    if (packages._marked_package(folder, pkg['id']) and
                            os.path.samestat(file_id, _regular(path).stat()) and
                            _fingerprint(path) == wanted[path.name]):
                        path.unlink()
                    else:
                        unresolved.append(path.name)
                except (ValueError, OSError):
                    unresolved.append(path.name)
            if unresolved:
                raise ValueError('补回期间文件发生变化，已保留，请核对 ' + '、'.join(unresolved)) from exc
            raise
    return wanted


def _restore_models(root, addon, repo, folder, pkg, revision, models, index, entries):
    entry, archive, hashes = _backup_source(repo, pkg, revision, models)
    key = entry['content']
    _check(not any(p != folder and packages._marked_package(p, pkg['id']) for p in folder.parent.iterdir()),
           '发现同一包的其他目录，请先刷新工作台')
    with tempfile.TemporaryDirectory(dir=addon) as temp:
        stage = Path(temp) / 'files'
        stage.mkdir()
        _copy_models(archive, stage, hashes)
        _verify_folder(stage, pkg, models, key)
        if (root/'DialogueHistory/Overrides').exists():
            from faust_dialogue import overlay_restored
            saved = entry.get('captions',{})
            if 'captions' in entry or 'caption_sha256' in entry:
                _check(isinstance(saved,dict) and entry.get('caption_sha256')==
                       hashlib.sha256(packages.encode_index(saved)).hexdigest(), '备份台词索引无效')
            key = overlay_restored(root,stage,pkg,entries,hashes,saved)
            _verify_folder(stage, pkg, models, key)
        name_updates = {}
        if (root/'SkillNames/Imported').exists() or 'skill_names' in entry or 'skill_sha256' in entry:
            from mod_skill_names import restored, publish_stage
            names = entry.get('skill_names',{})
            if 'skill_names' in entry or 'skill_sha256' in entry:
                _check(isinstance(names,dict) and entry.get('skill_sha256')==
                       hashlib.sha256(packages.encode_index(names)).hexdigest(),'模组技能备份索引无效')
            key,name_updates = restored(root,stage,pkg,entries,hashes,names)
            _verify_folder(stage,pkg,models,key)
        _check(packages.read_library(addon) == index['library'], '外观库已切换')
        if os.path.lexists(folder):
            # An interrupted publish may have installed the overlaid copy before index commit.
            _verify_folder(folder, pkg, models, key)
            _check(not name_updates,'恢复记录与个人技能名不匹配，请重新核对')
        elif name_updates:
            publish_stage(stage,folder,name_updates,root=root)
        else:
            os.rename(stage, folder)
    _check(packages.read_index(root) == index and packages.read_library(addon) == index['library'],
           '外观登记已变化，请刷新后重试')
    restored = dict(pkg)
    restored.pop('missing_identities')
    updated = dict(index, packages=[restored if p is pkg else p for p in index['packages']])
    packages.write_index(root, updated)
    index.update(updated)


def model_backup(root, addon, operation, lock):
    """A reinstall can lose package folders while the external catalog remains intact."""
    _check(operation in ('save', 'restore'), '未知的外观备份操作')
    root, addon = Path(root).resolve(), Path(addon).resolve()
    report = dict(operation=operation, packages=0, models=0, pending=0, repaired=0, bundles=0, voices=0, icons=0, skipped=[], failed=[])
    try:
        with lock:
            directory = packages.managed_root(addon)
            index = packages.read_index(root)
            _check(not index.get('creating_library') and index.get('library') and
                   packages.read_library(addon) == index['library'], '外观库已切换，请刷新工作台')
            catalog = json.loads(_regular(root / 'Assets/runtime/all_sinners_pools.json').read_bytes())
            entries = {row['identity_id']:row for group in catalog.values() for row in group['entries']}
            identities = set(entries)
            tomb = root / 'imported-skin-deletions.json'
            deleted = json.loads(_regular(tomb).read_bytes()) if os.path.lexists(tomb) else []
            _check(isinstance(deleted, list) and all(isinstance(i, str) for i in deleted), '删除记录无效')
            repo = root / _BACKUPS
            if operation == 'save':
                repo.mkdir(exist_ok=True)
            _check(packages._plain_directory(repo), '没有可用的本机备份目录')
            for pkg in list(index['packages']):
                pending = set(pkg.get('missing_identities', []))
                if pending and (operation == 'save' or pending != set(pkg['identities'])):
                    report['skipped'].append(pkg['directory'])
                    continue
                try:
                    revision, models = _model_plan(root, pkg, identities, deleted)
                    folder = directory / pkg['directory']
                    if operation == 'save':
                        _save_models(repo, folder, pkg, revision, models)
                    elif not pending:
                        restored = _repair_assets(root, addon, repo, folder, pkg, revision, models, index, entries, deleted)
                        if restored:
                            report['repaired'] += 1
                            report['packages'] += 1
                            for suffix, key in (('.bundle','bundles'), ('.wav','voices'), ('.png','icons')):
                                report[key] += sum(name.endswith(suffix) for name in restored)
                        continue
                    else:
                        _restore_models(root, addon, repo, folder, pkg, revision, models, index, entries)
                    report['packages'] += 1
                    report['models'] += len(pkg['identities'])
                except (OSError, ValueError, KeyError, TypeError) as error:
                    reason = '文件不存在或无法读写' if isinstance(error, OSError) else str(error)
                    report['failed'].append(pkg['directory'] + '：' + reason)
            report['pending'] = sum(len(p.get('missing_identities', [])) for p in index['packages'])
    except (OSError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError('无法读写外观库，请检查目录、磁盘空间和工作台占用情况') from exc
    if operation == 'restore' and report['packages']:
        from voice_binding import refresh_saved_bindings
        try:
            refresh_saved_bindings(root)
        except (OSError, ValueError, TypeError, KeyError, TimeoutError):
            report['failed'].append('模型已恢复，语音绑定未刷新，请重新打开工作台')
    return report
