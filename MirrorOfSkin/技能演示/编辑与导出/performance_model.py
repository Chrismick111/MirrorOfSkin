"""Compile visual edits into a private copy of an installed battle prefab."""
import hashlib
import json
from pathlib import Path


class UnsupportedPerformance(ValueError):
    """A valid editable project uses an asset or operation we cannot compile."""


def scoped_tracks(skills, skill_id):
    selected = next((s for s in skills if s['id'] == skill_id), None)
    if selected is None:
        raise UnsupportedPerformance('当前游戏版本中找不到已编辑的技能分支')

    def track_ids(skill):
        return {int(pid) for part in skill['parts'] for pid in part.get('trackIds', ())}

    tracks = track_ids(selected)
    other = set()
    for skill in skills:
        if skill['detail'] != selected['detail']:
            other.update(track_ids(skill))
    return tracks, tracks & other


def sprite_slots(clip, pid):
    refs = clip.get('m_ClipBindingConstant', {}).get('pptrCurveMapping', [])
    for ref in refs:
        if ref.get('m_FileID') == 0 and ref.get('m_PathID') == pid:
            yield ref
    for curve in clip.get('m_PPtrCurves', []):
        for key in curve.get('curve', []):
            value = key.get('value')
            if isinstance(value, dict) and value.get('m_FileID') == 0 and value.get('m_PathID') == pid:
                yield value


def _local(objects, ref, kind):
    obj = objects.get(ref.get('m_PathID')) if ref and ref.get('m_FileID') == 0 else None
    return obj if obj and obj.type.name == kind else None


def _rewrite_track(objects, track, source_id, replacement_id, ids, shared):
    from frame_pack_model import _copy_object
    from private_server_art import _save

    def rewrite(ref):
        clip = _local(objects, ref, 'AnimationClip')
        if clip is None:
            return False
        tree = clip.read_typetree()
        slots = list(sprite_slots(tree, source_id))
        if not slots:
            return False
        if shared:
            raise UnsupportedPerformance('该动作轨道由其他技能共用，请改用外观范围或选择独立片段')
        for slot in slots:
            slot['m_PathID'] = replacement_id
        ref['m_PathID'] = _copy_object(objects, clip, tree, ids)
        return True

    tree = track.read_typetree()
    changed = rewrite(tree.get('m_InfiniteClip'))
    for item in tree.get('m_Clips', []):
        playable = _local(objects, item.get('m_Asset'), 'MonoBehaviour')
        if playable:
            asset = playable.read_typetree()
            if rewrite(asset.get('m_Clip')):
                item['m_Asset']['m_PathID'] = _copy_object(objects, playable, asset, ids)
                changed = True
    if changed:
        _save(track, tree)
    return changed


def _apply_frames(file, edits, skills, asset_root):
    from PIL import Image
    from frame_pack_model import _copy_object, _frame_template
    from private_server_art import _pose_texture, _quad_sprite, _save

    objects = file.objects
    texture = next((o for o in objects.values() if o.type.name == 'Texture2D'), None)
    if texture is None:
        raise UnsupportedPerformance('该模型使用外置图集，未找到可写入的纹理类型')
    ids = (i for i in range(10**10, 10**10 + 10**7) if i not in objects)
    seen = {}
    for edit in edits:
        key = (edit['scope'], edit.get('skill') if edit['scope'] == 'skill' else '', edit['source'])
        seen[key] = edit
    for edit in sorted(seen.values(), key=lambda e: e['scope'] == 'skill'):
        cab, _, pid = edit['source'].rpartition(':')
        if cab != file.name or not pid.lstrip('-').isdigit():
            raise UnsupportedPerformance('替换帧所在的图集与当前模型资源不同')
        sprite = objects.get(int(pid))
        if sprite is None or sprite.type.name != 'Sprite':
            raise UnsupportedPerformance('游戏资源中找不到原始动作帧')
        size, origin, ppu = _frame_template(sprite)
        if size[0] * size[1] > 8_000_000 or max(size) > 4096:
            raise UnsupportedPerformance('原始帧超出可编译尺寸')
        path = (asset_root / edit['asset']).resolve()
        if asset_root.resolve() not in path.parents:
            raise ValueError('动作帧路径无效')
        with Image.open(path, formats=('PNG',)) as image:
            if image.width * image.height > 8_000_000 or max(image.size) > 4096:
                raise ValueError('替换图像超出可编译尺寸')
            rgba = image.convert('RGBA')
            if rgba.size != size:
                rgba = rgba.resize(size, Image.Resampling.LANCZOS)
        name = sprite.peek_name()
        texture_id = _copy_object(objects, texture, _pose_texture(texture, name, rgba), ids)
        x, y = origin
        bounds = x / ppu, y / ppu, (x + size[0]) / ppu, (y + size[1]) / ppu
        try:
            tree = _quad_sprite(sprite, texture_id, size, ppu, bounds)
        except ValueError as exc:
            raise UnsupportedPerformance(str(exc)) from exc
        if edit['scope'] == 'appearance':
            _save(sprite, tree)
            continue
        replacement = _copy_object(objects, sprite, tree, ids)
        tracks, shared = scoped_tracks(skills, edit['skill'])
        changed = False
        for track_id in tracks:
            track = objects.get(track_id)
            if track is not None:
                changed |= _rewrite_track(objects, track, sprite.path_id, replacement, ids, track_id in shared)
        if not changed:
            raise UnsupportedPerformance('所选技能没有独立可编辑的该帧引用')


def build_record(project, asset_root, look, work, unity, *, progress=None, addon=None, data_root=None):
    import resource_catalog
    from import_progress import progress_range
    from skin_assets import _catalog_keys, _convert, _dependency, _roots, _Streams
    from skin_motions import analyze_motion
    from stock_coin_import import _locate
    from performance_scene import locate_imported

    if any(edit.get('kind') not in ('frame', 'event', 'atlas', 'segment') for edit in project['edits']):
        raise UnsupportedPerformance('该方案包含尚未接入实战的时序或特效修改')
    if unity is None:
        from resource_tools import unity as load_unity
        unity = load_unity()
    resource_catalog._ensure_unity_config(unity)
    report = progress_range(progress)
    roots = resource_catalog.resolve_roots()
    base = project['appearance']
    appearance = resource_catalog.alias_map(roots['timeline_dir']).get(base, base)
    imported = locate_imported(base, data_root, addon)
    if imported:
        path, address = imported['path'], imported['asset']
        import import_packages
        import mos_data
        locator = import_packages.locator_path(Path(data_root or mos_data.data_dir(create=False)), imported['identity'])
        base_config = locator.with_suffix('.cfg').read_text(encoding='ascii').splitlines()
        if base_config[0] != 'WBMOD1':
            raise UnsupportedPerformance('基础外观使用专有换形或逐币配置，方案已保留供编辑')
    else:
        path, address = _locate({appearance}, unity, progress_range(report, 0, 15))[appearance]
    report(16, '正在读取技能外观与原始动作')
    env = unity.load(str(path))
    matches = [row for row in _roots(env) if row[0] == address]
    if len(matches) != 1 or len(env.assets) != 1:
        raise UnsupportedPerformance('当前游戏资源中找不到唯一的基础外观')
    _, root_id, index_id = matches[0]
    skills = []
    frames = [dict(e, skill=e.get('skill', project['skill'])) for e in project['edits'] if e['kind'] == 'frame']
    events = [dict(e, skill=e.get('skill', project['skill'])) for e in project['edits'] if e['kind'] == 'event']
    atlases = [e for e in project['edits'] if e['kind'] == 'atlas']
    segments = [e for e in project['edits'] if e['kind'] == 'segment']
    if atlases:
        from performance_atlas import apply_atlases
        apply_atlases(env.assets[0], atlases, asset_root, root_id=root_id)
    if segments or events or any(e['scope'] == 'skill' for e in frames):
        import performance_scene
        skills = performance_scene.load(base, roots=roots, skill_id='', data_root=data_root, addon=addon)['skills']
    colors = [e for e in events if e.get('color')]
    if colors:
        from performance_fx import apply_colors
        apply_colors(env.assets[0], skills, colors)
    from performance_event_model import timing_changes
    changes = timing_changes(skills, events) if events else []
    if segments:
        from performance_segment_model import apply_segments
        time_sources = {(e['source'].get('cab'), e['source'].get('path_id'))
                        for e in segments if isinstance(e.get('source'), dict)}
        if any((src.get('cab'), src.get('path_id')) in time_sources
               for src in (e.get('source') or {} for e in changes)):
            raise UnsupportedPerformance('同一分段同时修改整段和独立事件的时序，已保留为可编辑草稿')
        apply_segments(env.assets[0], skills, segments)
    if changes:
        from performance_event_model import apply_events
        apply_events(env.assets[0], skills, changes)
    if frames:
        _apply_frames(env.assets[0], frames, skills, Path(asset_root))
    report(55, '正在生成独立战斗外观')
    revision = hashlib.sha256(json.dumps(project, sort_keys=True).encode())
    for name in sorted({e['asset'] for e in frames + atlases}):
        revision.update(hashlib.sha256((Path(asset_root) / name).read_bytes()).digest())
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1048576), b''):
            revision.update(chunk)
    encoded, layout = _convert(env, revision.hexdigest(), look, address, root_id, index_id, _Streams(unity))
    checked = unity.load(encoded)
    root = checked.assets[0].objects[root_id]
    if root.peek_name() != look:
        raise ValueError('生成的模型未通过外观标识校验')
    label = project.get('name') or appearance
    entry, timing, actions = analyze_motion(checked, root, look, 'Imported/' + look + '.prefab',
                                             label, stock_only=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    output = work / (look + '.bundle')
    output.write_bytes(encoded)
    dependency = imported['dependency'] if imported else _dependency(appearance, address, _catalog_keys())
    if imported:
        layout = base_config[4]
    return dict(look=look, name=label, asset=address, layout=layout, dependency=dependency,
                bundle=output, entry=entry, timing=timing, actions=actions,
                model_voice_evidence=actions.pop('model_voice_evidence', {}))
