"""Adapt portable performance projects to the local workbench HTTP transport."""
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import parse_qs, urlsplit


MAX_ASSET_BYTES = 32 * 1024 * 1024
MAX_REQUEST = MAX_ASSET_BYTES * 4 // 3 + 2 * 1024 * 1024


def selection(route):
    query = parse_qs(urlsplit(route).query, keep_blank_values=True, max_num_fields=4)
    if set(query) - {'appearance', 'skill'} or any(len(v) != 1 for v in query.values()):
        raise ValueError('演出选择参数无效')
    appearance = query.get('appearance', [''])[0]
    skill = query.get('skill', [None])[0]
    if not appearance or len(appearance) > 256 or (skill is not None and len(skill) > 256):
        raise ValueError('请选择有效的外观与技能')
    return appearance, skill


def asset_paths(project):
    from performance_package import asset_paths as validated_paths
    return validated_paths(project)


def export_request(body, addon=None, data_root=None):
    from performance_package import dependency_for, export_package
    if not isinstance(body, dict) or not isinstance(body.get('project'), dict):
        raise ValueError('缺少可以导出的演出方案')
    project = dict(body['project'])
    project['name'] = body.get('name') or project.get('name') or project.get('appearance')
    project['author'] = body.get('author') or project.get('author') or ''
    if addon is not None:
        required = dependency_for(addon, project.get('appearance'), root=data_root)
        if required:
            dependencies = project.get('dependencies', [])
            project['dependencies'] = [dep for dep in dependencies if dep['id'] != required['id']] + [required]
    assets = body.get('assets', {})
    if not isinstance(assets, dict):
        raise ValueError('演出素材列表无效')
    total = 0
    with TemporaryDirectory(prefix='mos-export-') as temp:
        root = Path(temp)
        for name in asset_paths(project):
            content = assets.get(name)
            if not isinstance(content, str):
                raise ValueError('演出缺少素材 ' + name)
            try:
                data = base64.b64decode(content, validate=True)
            except (ValueError, binascii.Error):
                raise ValueError('无法解码演出素材 ' + name) from None
            total += len(data)
            if total > MAX_ASSET_BYTES:
                raise ValueError('演出素材超过工作台单次导出上限 32 MiB')
            file = root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        output = root / 'performance.zip'
        export_package(output, project, root)
        return output.read_bytes()


def read_project(addon, appearance, root=None):
    from performance_package import load_installed
    saved = load_installed(addon, appearance, root=root)
    if saved is None:
        return {'project': None, 'assets': {}}
    return _project_assets(*saved)


def _project_assets(project, root):
    from performance_package import asset_file
    assets = {}
    size = 0
    for name in asset_paths(project):
        file = asset_file(root, name).resolve()
        if root.resolve() not in file.parents:
            raise ValueError('演出素材路径超出了外观目录')
        size += file.stat().st_size
        if size > MAX_ASSET_BYTES:
            raise ValueError('演出素材超过工作台单次载入上限 32 MiB')
        assets[name] = base64.b64encode(file.read_bytes()).decode('ascii')
    return {'project': project, 'assets': assets}


def _draft_path(data_root, appearance):
    if not isinstance(appearance, str) or not appearance or len(appearance) > 256:
        raise ValueError('草稿缺少外观标识')
    return Path(data_root) / 'performance-drafts' / (hashlib.sha256(appearance.encode()).hexdigest() + '.zip')


def read_draft(data_root, appearance):
    from file_lock import FileLock
    from performance_package import _read_zip
    path = _draft_path(data_root, appearance)
    if not path.is_file():
        return {'project': None, 'assets': {}, 'revision': ''}
    with FileLock(path.with_suffix('.lock')), TemporaryDirectory(prefix='mos-open-draft-') as temp:
        manifest = _read_zip(path, Path(temp))
        if manifest is None:
            raise ValueError('草稿损坏，无法打开')
        return dict(_project_assets(manifest['plan'], Path(temp)), revision=hashlib.sha256(path.read_bytes()).hexdigest())


def save_draft(data_root, body):
    from file_lock import FileLock
    path = _draft_path(data_root, body.get('key'))
    data = export_request(body)
    path.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(path.with_suffix('.lock')):
        revision = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ''
        if body.get('revision') != revision:
            raise ValueError('另一个窗口已保存这个草稿，请重新读取后再保存')
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_bytes(data)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return {'revision': hashlib.sha256(data).hexdigest()}


def base_appearance(store, requested):
    from performance_package import load_installed
    if not isinstance(requested, str) or not requested or len(requested) > 256:
        raise ValueError('请选择外观')
    saved = load_installed(store.addon_root, requested, root=store.root)
    return saved[0]['appearance'] if saved else requested


def scene_for(store, appearance, skill):
    import performance_scene
    import resource_catalog
    roots = dict(resource_catalog.resolve_roots(), performance_cache=cache_root(store))
    base = base_appearance(store, appearance)
    profiles = Path(__file__).with_name('chapter_nine_profiles.json')
    rows = json.loads(profiles.read_bytes()) if profiles.is_file() else []
    resource = base.removeprefix('story_').casefold()
    preview_stages = [stage for row in rows for stage in row['stages']
                      if stage['identity_id'].removeprefix('story_').casefold() == resource]
    scene = performance_scene.load(base, roots=roots, skill_id=skill,
                                   data_root=store.root, addon=store.addon_root, chapter_stages=preview_stages)
    table = Path(__file__).with_name('第九章动作映射.json')
    if table.is_file():
        lookup = scene.get('appearance', base).removeprefix('story_').casefold()
        scene['chapterSkillMapping'] = json.loads(table.read_bytes()).get(lookup, [])
    if rows:
        key = scene.get('appearance', base).removeprefix('story_').casefold()
        for row in rows:
            stages = row['stages']
            if key.split('_', 1)[0] != row['identity'] and key not in {
                    stage['identity_id'].removeprefix('story_').casefold() for stage in stages}:
                continue
            forms = []
            for stage in stages:
                identity = stage['identity_id']
                same_prefab = sum(other['identity_id'] == identity for other in stages) > 1
                clips = stage.get('previewClips', {})
                skills = [f"{detail}:chapter-{stage['priority']}"
                          for purpose, detail in (('idle', 0), ('damage', 4)) if purpose in clips]
                unavailable = ('此阶段共用外观模型，尚未验证独立演出绑定，无法预览。'
                               if same_prefab and not skills and stage['form'] else '')
                forms.append(dict(appearance=identity, form=stage['form'], stages=[stage],
                                  key=identity + ('#' + str(stage['form']) if stage['form'] else ''),
                                  previewSkill=skills[0] if skills else None, skillIds=skills,
                                  unavailable=unavailable,
                                  label=f"{row['enemy']} · 阶段 {stage['priority'] + 1}"
                                        + ('（预览不可用）' if unavailable else '')))
            scene['chapterForms'] = forms
            break
    return scene


def cache_root(store):
    return store.root / '技能演示缓存'
