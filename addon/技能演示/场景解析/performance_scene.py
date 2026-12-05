"""Build a rehearsal from the locally installed appearance's Unity timelines."""
import hashlib
from itertools import islice, product
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import tempfile
from uuid import UUID

import effect_timelines
import import_packages
import mos_data
import performance_timeline_extract as native_timeline_extract
import resource_catalog
from resource_tools import unity
import performance_scripts as script_types
from sprite_gallery import thumb_dir
from performance_sprites import decode_single_sprite_sequence, decode_sprite_layers

MAX_VARIANTS = 64


def _regular_file(path, max_size=None):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
            or path.resolve() != path or (max_size is not None and info.st_size > max_size)):
        raise ValueError('外来外观文件无效：' + path.name)
    return path


def locate_imported(appearance, data_root=None, addon=None):
    """Resolve a registered appearance to a verified private bundle and exact asset."""
    if not isinstance(appearance, str):
        return None
    identity = appearance if appearance.startswith('story_') else 'story_' + appearance
    if not import_packages.valid_identity(identity) or identity == import_packages.BUILTIN:
        return None
    data_root = Path(data_root or mos_data.data_dir(create=False)).resolve()
    addon = Path(addon or Path(__file__).resolve().parents[2]).resolve()
    index = import_packages.read_index(data_root)
    package = next((p for p in index['packages'] if identity in p['identities']), None)
    if (not package or identity in package.get('missing_identities', [])
            or import_packages.read_library(addon) != index.get('library')):
        raise ValueError('此外来外观尚未在当前插件安装中登记')
    locator = import_packages.locator_path(data_root, identity)
    try:
        config = _regular_file(locator.with_suffix('.cfg'), 16_384).read_text(encoding='ascii').splitlines()
        if not mos_data.imported_config_shape(config):
            raise ValueError('外来外观配置无效')
        dependency, asset, filename = config[1:4]
        for value, pattern in (
            (dependency, r'SD_(?:Personality|Enemy|Abnormality)/[\w./-]+\.prefab'),
            (asset, r'(?i:assets)/[a-zA-Z0-9_ ./-]+\.prefab'),
            (filename, r'[0-9a-f]{64}\.bundle'),
        ):
            if not re.fullmatch(pattern, value, re.ASCII) or set(value.split('/')) & {'', '.', '..'}:
                raise ValueError('外来外观配置包含无效的资源标识')
        relative = import_packages.relative_model_path(package, filename)
        if _regular_file(locator, 4096).read_text(encoding='utf8').strip() != relative:
            raise ValueError('外观模型定位与导入包登记不一致')
        path = addon / PurePosixPath(relative)
        marker = _regular_file(path.parent / import_packages.MARKER, 8192)
        if json.loads(marker.read_bytes()).get('id') != package['id']:
            raise ValueError('外来外观目录与导入包登记不一致')
        _regular_file(path)
        from skin_import import digest
        checksum = filename[:-len('.bundle')]
        if digest(path) != checksum:
            raise ValueError('外来外观模型内容与登记摘要不一致')
    except (OSError, UnicodeError, AttributeError) as exc:
        raise ValueError('外来外观配置或模型缺失') from exc
    return dict(identity=identity, path=path, asset=asset, dependency=dependency, sha256=checksum,
                bundle=f'imported:{identity}:{checksum}', package=package)


def _locate_builtin(appearance, data_root, addon):
    if appearance not in (import_packages.BUILTIN, 'BRolandBaseAppearance'):
        return None
    data_root = Path(data_root or mos_data.data_dir(create=False)).resolve()
    addon = Path(addon or Path(__file__).resolve().parents[2]).resolve()
    identity = import_packages.BUILTIN
    index = import_packages.read_index(data_root)
    package = next((row for row in index['packages'] if identity in row['identities']), None)
    try:
        if package:
            if (identity in package.get('missing_identities', [])
                    or import_packages.read_library(addon) != index.get('library')):
                return None
            relative = import_packages.relative_model_path(package, 'BRoland.bundle')
            locator = _regular_file(import_packages.locator_path(data_root, identity), 4096)
            path = addon / PurePosixPath(relative)
            marker = _regular_file(path.parent / import_packages.MARKER, 8192)
            if (locator.read_text(encoding='utf8').strip() != relative
                    or json.loads(marker.read_bytes()).get('id') != package['id']):
                return None
        else:
            path = addon / 'Assets/Roland/BRoland.bundle'
        _regular_file(path)
    except (OSError, ValueError, AttributeError):
        return None
    from skin_import import digest
    checksum = digest(path)
    return dict(identity=identity, path=path, asset='Roland/BRolandBase.prefab', dependency=None,
                sha256=checksum, bundle=f'imported:{identity}:{checksum}')


def _number(value, default=None):
    return value if type(value) in (int, float) and math.isfinite(value) else default


def _source(bundle, obj):
    return dict(obj, bundle=bundle) if obj else None


def _issue(track, label, reason, part=None):
    return dict(track=track, label=label, reason=reason, part=part)


def _numbered_groups(tracks):
    return {tuple(t['track_path']): t['name'] for t in tracks
            if len(t['track_path']) == 1 and (t.get('script') or {}).get('class') == 'GroupTrack'
            and re.fullmatch(r'[0-9]+', t.get('name') or '')}


def active_tracks(tracks, choice):
    groups = _numbered_groups(tracks)
    inactive = {p for p, label in groups.items() if label != choice}
    inactive.update(tuple(t['track_path']) for t in tracks if t.get('muted'))
    return [t for t in tracks
            if not any(tuple(t['track_path'][:i]) in inactive
                       for i in range(1, len(t['track_path']) + 1))]


def part_duration(part, events):
    ends = [e['local_time'] for e in events if e.get('end') and e['local_time'] > 0]
    if ends:
        return min(ends), 'end-marker'
    fixed = _number(part.get('fixed_duration'))
    if part.get('duration_mode') == 1 and fixed and fixed > 0:
        return fixed, 'fixed-duration'
    last = max((e['local_time'] + e['duration'] for e in events), default=0)
    return last, 'track-end' if last else 'unresolved'


def presentation_clock(parts, events, final_length):
    """Map rehearsal time to the unmodified source used by editing and gameplay.

    A 30 Hz reference capture holds the last evaluated sample for two frames at
    the coin transition. This is a presentation convention, not gameplay delay.
    """
    sections = []
    position = 0.
    for part in parts:
        length = part['duration']
        section = dict(part=part['index'], start=position, sourceStart=part['time'])
        gates = [e['local_time'] for e in events if e.get('nextMotion') and e.get('available')
                 and e['part'] == part['index'] and 0 < e['local_time'] <= length]
        if gates and part is not parts[-1]:
            active = math.ceil(min(gates)*30)
            section['freezeAt'] = part['time'] + (active-1)/30
            section['sourceStop'] = part['time'] + min(gates)
            position += (active+2)/30
        else:
            if part is parts[-1]:
                length = max(length, final_length)
            section['sourceStop'] = part['time']+length
            position += length
        section['end'] = position
        sections.append(section)
    return dict(duration=position, sourceEnd=sections[-1]['sourceStop'] if sections else 0, sections=sections)


def _finite_effect_end(event, emitters):
    """Only count particles with a bounded last birth and a known death time."""
    result = 0.
    for emitter in emitters:
        lifetime = emitter.get('lifetime')
        scale = _number(event.get('time_scale'), 1)
        if emitter.get('looping') or not lifetime or scale <= 0:
            continue
        duration = emitter.get('duration', 0)
        births = [b['time'] for b in emitter.get('bursts', ())
                  if b['time'] < duration and max(b['count']) > 0]
        rate = emitter.get('rate', 0)
        if rate > 0 and duration*rate >= 1:
            births.append(math.floor(duration*rate)/rate)
        if births:
            stop = (emitter.get('delay',0)+max(births)+max(lifetime)-_number(event.get('clip_in'),0))/scale
            result = max(result, event['local_time']+min(event['duration'],stop))
    return result


def project_frames(frames, play, part_duration, *, loop=False, clip_bounds=None):
    """Project sampled sprite intervals through Unity Timeline's clip time map."""
    start = play['start']
    stop = min(start + play['duration'], part_duration)
    # A Director may keep evaluating this clip after its authored interval.
    # Continue advances clip time. Hold freezes the sample at the playable end.
    extended_stop = stop
    post = play.get('post_time', 0.)
    if play.get('post_mode') in (1, 4):
        extended_stop = part_duration if post is None else min(part_duration, stop + max(0., post))
    if play.get('post_mode') == 4:
        stop = extended_stop
    clip_in, scale = play['clip_in'], play['time_scale']
    if not frames or scale <= 0 or stop <= start:
        return []
    shift = 0.
    length = (clip_bounds[1] - clip_bounds[0]) if loop and clip_bounds else 0.
    if length > 0:
        shift = math.floor((clip_in - clip_bounds[0]) / length) * length
        if (stop - start) * scale / length > 20000:
            raise ValueError('动画循环帧数过多')
    projected = []
    while True:
        for frame in frames:
            native = frame['start'] + shift
            frame_start = max(start, start + (native - clip_in) / scale)
            frame_end = min(stop, start + (native + frame['duration'] - clip_in) / scale)
            if not loop and clip_bounds and frame is frames[-1] and math.isclose(
                    native + frame['duration'], clip_bounds[1], abs_tol=1e-6):
                frame_end = stop
            if frame_end - frame_start > 1e-7:
                projected.append(dict(frame, time=frame_start, duration=frame_end-frame_start))
        if length <= 0 or start + (clip_bounds[0] + shift + length - clip_in) / scale >= stop:
            if projected and play.get('pre_mode') == 1 and math.isclose(projected[0]['time'], start, abs_tol=1e-7):
                pre = play.get('pre_time', 0.)
                lead = max(0., start) if pre is None else max(0., min(start, pre))
                projected[0]['time'] -= lead
                projected[0]['duration'] += lead
            if extended_stop > stop and projected and math.isclose(
                    projected[-1]['time'] + projected[-1]['duration'], stop, abs_tol=1e-6):
                projected[-1]['duration'] = extended_stop - projected[-1]['time']
            return projected
        shift += length
        if len(projected) > 20000:
            raise ValueError('动画循环帧数过多')


def _kind(track, label, fields, marker):
    name = label.lower()
    script = (track.get('script') or {}).get('class', '').lower()
    if marker:
        if 'give damage' in name or {'ratios', 'sturnInfo'} <= fields.keys():
            return 'hit'
        if 'camera' in name:
            return 'camera'
        if 'move' in name:
            return 'movement'
        if re.search(r'(end|hit) (cheaker|checker)', name):
            return 'segment'
    if 'fmod' in script or 'audio' in script or 'sound' in script:
        voice = 'voice' in script or bool(re.search(r'(^|[/_])battle_', fields.get('eventName') or label, re.I))
        return 'voice' if voice else 'sound'
    if 'effect' in script:
        return 'effect'
    if 'cam' in script or track.get('name') == 'CamActor':
        return 'camera'
    return 'action' if script == 'animationtrack' else 'other'


def _track_events(track, bundle, part, ordinal):
    events = []
    for i, (native, marker) in enumerate([(c, False) for c in track.get('clips', [])]
                                          + [(m, True) for m in track.get('markers', [])]):
        asset = native if marker else native['asset']
        fields = asset.get('fields') or {}
        label = native.get('name') or track.get('name') or '未命名'
        time = _number(fields.get('m_Time') if marker else native.get('start'))
        duration = 0 if marker else _number(native.get('duration'))
        kind = _kind(track, label, fields, marker)
        if kind == 'other' and (native.get('animation_clip') or {}).get('type') == 'AnimationClip':
            kind = 'action'
        source = dict(part['source'] or {}, track_id=(track.get('ref') or {}).get('path_id'),
                      track_file_id=(track.get('ref') or {}).get('file_id'),
                      track_class=(track.get('script') or {}).get('class'),
                      clip_index=None if marker else i,
                      clip=_source(bundle, native.get('animation_clip')),
                      asset_id=(asset.get('ref') or {}).get('path_id'),
                      asset_file_id=(asset.get('ref') or {}).get('file_id'))
        row = dict(id=f"{part['index']}:{ordinal}:{i}", label=label, track=kind, part=part['index'],
                   local_time=time, duration=duration, source=source, binding=track.get('binding'),
                   available=asset.get('status') == 'resolved' and time is not None and duration is not None)
        if marker:
            row['end'] = bool(re.search(r'End (Cheaker|Checker)', label, re.I))
            gate = fields.get('hitCheakerInfo')
            if isinstance(gate, dict):
                row['nextMotion'] = (gate.get('isCanNextMotion') == 1 and
                                     gate.get('isNextMotionCoinDelay') == 0 and gate.get('nextEffectSpeed') == 1)
        else:
            row.update(clip_in=native.get('clip_in'), time_scale=native.get('time_scale'), loop=fields.get('m_Loop'),
                       pre_mode=native.get('pre_mode', 0), pre_time=native.get('pre_time', 0.),
                       post_mode=native.get('post_mode', 0), post_time=native.get('post_time', 0.))
        if kind in ('voice', 'sound'):
            row['audioEvent'] = fields.get('eventName') or label
            reference = (fields.get('EventReference') or {}).get('Guid') or {}
            words = [reference.get(f'Data{n}') for n in range(1, 5)]
            if all(type(word) is int for word in words) and any(words):
                row['audioGuidWords'] = words
                row['audioGuid'] = str(UUID(bytes_le=struct.pack('<4I', *(word & 0xffffffff for word in words))))
        if kind in ('effect', 'camera', 'movement', 'hit'):
            row['parameters'] = {k: v for k, v in fields.items() if k not in ('m_Script', 'm_GameObject')}
        if kind == 'effect' and native.get('exposed_effect'):
            row['effectReference'] = native['exposed_effect']
        events.append(row)
    if track.get('infinite_clip'):
        source = dict(part['source'] or {}, track_id=(track.get('ref') or {}).get('path_id'),
                      clip=_source(bundle, track['infinite_clip']), asset_id=None)
        kind = 'action' if track['infinite_clip'].get('type') == 'AnimationClip' else _kind(track, '', {}, False)
        events.append(dict(id=f"{part['index']}:{ordinal}:infinite", label=track.get('name') or '动作',
                           track=kind, part=part['index'], local_time=0, duration=0,
                           clip_in=0, time_scale=1, infinite=True, available=True, source=source,
                           binding=track.get('binding')))
    return events


def _motion_label(detail, parts):
    for part in parts:
        label = part.get('name') or ''
        match = (re.search(r'(?:^|_)(S[0-9]+)(?=_Timeline)', label, re.I)
                 or re.fullmatch(r'(S[1-9][0-9]*)(?:_[1-9][0-9]*)?', label, re.I))
        if match:
            return match.group(1).upper()
    return {3: '防御', 4: '受击', 5: '回避', 17: '拼点', 37: '拼点胜利'}.get(detail, f'动作 {detail}')


def _independent_targets(parts):
    """A timeline list named after distinct personality IDs exposes target presets."""
    names = [re.search(r'_Timeline_(1[0-9]{4})$', p.get('name') or '', re.I) for p in parts]
    return [m.group(1) for m in names] if len(names) > 1 and all(names) and len({m.group(1) for m in names}) == len(names) else []


def _skills(motion, bundle):
    detail, parts = motion['detail'], motion['parts']
    if not parts:
        return
    label = _motion_label(detail, parts)
    targets = _independent_targets(parts)
    sequences = [([part], f':part={part["index"]}', [
        dict(kind='target-preset', value=target, label=f'目标人格线索 {target}，实战触发条件待确认')
    ]) for part, target in zip(parts, targets)] if targets else [(parts, '', [])]
    names = [part.get('name') or '' for part in parts]
    if (not targets and len(parts) > 1 and all(re.fullmatch(r'S[1-9][0-9]*', name, re.I) for name in names)
            and len({name.casefold() for name in names}) == len(parts)):
        # Bare, distinct skill identifiers denote individually usable fragments.
        # Keep the original whole-slot preview and existing project identifier.
        label = f'{names[0]}–{names[-1]} 整组'
        sequences.extend(([part], f':part={part["index"]}', [
            dict(kind='named-part', value=name, label=f'第 {part["index"] + 1} 段，实战触发条件待确认')
        ]) for part, name in zip(parts, names))
    for sequence, suffix, base_conditions in sequences:
        options = [sorted(set(_numbered_groups(p.get('tracks', [])).values()), key=int) or [None]
                   for p in sequence]
        truncated = math.prod(map(len, options)) > MAX_VARIANTS
        for choices in islice(product(*options), MAX_VARIANTS):
            variant = suffix
            conditions = list(base_conditions)
            for p, choice in zip(sequence, choices):
                if choice is not None:
                    index = p['index'] + 1
                    variant += f':{index}={choice}'
                    conditions.append(dict(kind='track-group', part=p['index'], value=choice,
                                           label=f'第 {index} 段轨道组 {choice}，实战触发条件待确认'))
            display_label = (_motion_label(detail, sequence) if base_conditions
                             and base_conditions[0]['kind'] == 'named-part' else label)
            skill = _assemble(detail, display_label, variant, conditions, sequence, choices, bundle)
            if truncated:
                skill['missing'].append(_issue('segment', label, f'仅列出前 {MAX_VARIANTS} 种轨道组组合'))
            yield skill


def add_coin_sequences(skills, evidence):
    """Keep native edit identities, expose only routes backed by skill records."""
    by_detail = {}
    for detail, ident, _, order in evidence:
        if order:
            by_detail.setdefault(detail, {}).setdefault(tuple(order), set()).add(ident)
    added = []
    seen = set()
    for skill in skills:
        if skill.get('previewEvent') or any(c['kind'] in ('target-preset', 'named-part') for c in skill['conditions']):
            continue
        parts = {p['index'] + 1: p for p in skill['parts']}
        for order, ids in sorted(by_detail.get(skill['detail'], {}).items()):
            if not all(value in parts for value in order):
                continue
            if order == tuple(parts):
                skill['coinSkillIds'] = sorted(ids)
                continue
            selected = [parts[value] for value in order]
            signature = (skill['detail'], tuple((p['source'].get('bundle'), p['source'].get('cab'),
                          p['source'].get('path_id'), tuple(p['trackIds'])) for p in selected if p.get('source')))
            if len(signature[1]) != len(selected) or signature in seen:
                continue
            # Choices omitted from this route cannot change this rehearsal.
            seen.add(signature)
            route = '-'.join(map(str, order))
            route_key = route if len(route) <= 64 else hashlib.sha256(route.encode()).hexdigest()[:24]
            projected, events, start = [], [], 0.
            for index, part in enumerate(selected):
                projected.append(dict(part, index=index, sourceIndex=part['index'], time=start))
                for event in skill['events']:
                    if event['part'] == part['index']:
                        events.append(dict(event, id=f"{index}@{event['id']}", part=index,
                                           time=start + event['local_time']))
                start += part['duration']
            conditions = [c for c in skill['conditions'] if 'part' not in c or c['part']+1 in order]
            added.append(dict(skill, id=skill['id']+':coins='+route_key, originSkill=skill['id'],
                              label=f"{skill['label'].split(' / ')[0]} / 逐币 {route}" +
                                    ''.join(' / '+c['label'].split('，')[0] for c in conditions),
                              conditions=conditions, coinSkillIds=sorted(ids), parts=projected,
                              events=events, duration=start, frames=[]))
    return sorted(added+skills, key=lambda s:(bool(s.get('previewEvent')), not bool(s.get('coinSkillIds')), s['detail'], s['id']))


def _assemble(detail, label, variant, conditions, sequence, choices, bundle):
    display = ' / '.join([label] + [c['label'].split('，')[0] for c in conditions])
    skill = dict(id=str(detail) + variant, label=display, detail=detail, variant=variant,
                 duration=0, parts=[], events=[], frames=[], framesState='idle', missing=[], conditions=conditions)
    part_start = 0.
    for native, choice in zip(sequence, choices):
        index = native['index']
        name = native.get('name') or f'片段 {index + 1}'
        part = dict(index=index, label=name, time=part_start, timeGroup=choice,
                    source=_source(bundle, native.get('source')))
        tracks = active_tracks(native.get('tracks', []), choice)
        part['trackIds'] = [t['ref']['path_id'] for t in tracks if t.get('ref', {}).get('path_id') is not None]
        events = [event for n, track in enumerate(tracks)
                  for event in _track_events(track, bundle, part, n)]
        timed = [e for e in events if e['local_time'] is not None and e['duration'] is not None]
        duration, source = part_duration(native, timed)
        part.update(duration=duration, timingSource=source, fixedDuration=native.get('fixed_duration'))
        skill['parts'].append(part)
        if native.get('status') != 'resolved' or not duration:
            skill['missing'].append(_issue('segment', name, native.get('error') or '片段边界未解析', index))
        if any(t.get('status') == 'unresolved' for t in tracks):
            skill['missing'].append(_issue('other', name, '存在未解析的 Unity 轨道', index))
        for event in events:
            if not event['available']:
                skill['missing'].append(_issue(event['track'], event['label'], '素材或时间无法解析', index))
            if event['local_time'] is not None and event['duration'] is not None:
                event['time'] = part_start + event['local_time']
                if event.get('infinite'):
                    event['duration'] = duration
                event['outsideSegment'] = event['local_time'] > duration
                skill['events'].append(event)
        part_start += duration
    skill['events'].sort(key=lambda event: event['time'])
    skill['duration'] = part_start
    return skill


def _renderer_scales(animator, paths):
    """Resolve SpriteRenderer curves relative to this animator, including its ancestors."""
    import zlib
    from private_server_art import _components
    objects = animator.assets_file.objects
    root = animator.read().m_GameObject.deref()
    transform, = _components(objects, root, 'Transform')
    def tree(obj):
        return obj.read_typetree()
    def scaled(node, inherited):
        # A rotated parent can mix local axes; leave those bindings to an actual renderer.
        rotation = node['m_LocalRotation']
        if any(abs(rotation[k]) > 1e-5 for k in 'xyz'):
            return None
        axes = node['m_LocalScale']
        return tuple(inherited[i] * axes[k] for i,k in enumerate('xy'))
    ancestors, seen = [], set()
    parent = tree(transform)['m_Father']
    while parent['m_PathID']:
        if parent['m_FileID'] or parent['m_PathID'] in seen:
            return {}
        seen.add(parent['m_PathID'])
        node = tree(objects[parent['m_PathID']]); ancestors.append(node); parent=node['m_Father']
    inherited = (1,1)
    for node in reversed(ancestors):
        inherited = scaled(node, inherited)
        if inherited is None:
            return {}
    matches = {}
    pending = [(transform, '', inherited)]
    while pending:
        current, path, basis = pending.pop()
        if current.path_id in seen:
            continue
        seen.add(current.path_id)
        node = tree(current)
        scale = scaled(node, basis)
        if scale is None:
            continue
        code = zlib.crc32(path.encode('utf8'))
        if code in paths:
            go = objects[node['m_GameObject']['m_PathID']]
            if next(_components(objects, go, 'SpriteRenderer'), None) is not None:
                matches[code] = list(scale) if code not in matches else None
        for child in node['m_Children']:
            if child['m_FileID'] or child['m_PathID'] not in objects:
                continue
            tr = objects[child['m_PathID']]
            go = objects[tree(tr)['m_GameObject']['m_PathID']]
            name = tree(go)['m_Name']
            pending.append((tr, path+'/'+name if path else name, scale))
    return matches


def _bind_renderer_scales(frames, bundles):
    groups = {}
    for frame in frames:
        ref = frame.get('binding') or {}
        if ref.get('type') == 'Animator' and frame.get('layerPath') is not None:
            groups.setdefault((frame['bundle'],ref['cab'],ref['path_id']), []).append(frame)
    for (bundle,cab,pid), rows in groups.items():
        try:
            scales = _renderer_scales(bundles[bundle][(cab,pid)], {f['layerPath'] for f in rows})
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, RuntimeError):
            continue
        for frame in rows:
            scale = scales.get(frame['layerPath'])
            if scale and all(math.isfinite(v) and v != 0 for v in scale):
                frame['rendererScale'] = scale


def _actor_trail(event, frames, part):
    """Project an authored OnSDTrail control from the current body's sprites."""
    info = ((event.get('parameters') or {}).get('template') or {}).get('info') or {}
    if not info.get('isOnTrail'):
        return []
    step, keep = _number(info.get('addTime')), _number(info.get('keepTime'))
    color = info.get('trailColor')
    if not isinstance(color, dict):
        return []
    rgba = [_number(color.get(channel)) for channel in 'rgba']
    if not step or step <= 0 or not keep or keep <= 0 or any(value is None for value in rgba):
        return []
    scale, clip_in = _number(event.get('time_scale'), 1), _number(event.get('clip_in'), 0)
    start = event['time']
    stop = min(start + event['duration'], part['time'] + part['duration'])
    if scale <= 0 or stop <= start:
        return []
    def is_body(frame):
        layer = frame.get('appearanceLayer') or {}
        return frame.get('actor') or layer.get('role') == 'part'

    actor = sorted((f for f in frames if f['part'] == event['part'] and is_body(f)),
                   key=lambda f: f['time'])
    result, active, cursor = [], [], 0
    hold = keep * scale
    duration = clip_in + (stop-start)*scale + hold
    for sample in range(min(20000, math.ceil((stop-start)/step))):
        time = start + step * sample
        while cursor < len(actor) and actor[cursor]['time'] <= time:
            active.append(actor[cursor])
            cursor += 1
        active = [f for f in active if f.get('duration') is None or time < f['time'] + f['duration']]
        visible = {(f.get('event'), f.get('layerPath', f.get('layer', 0))): f for f in active}
        for layer, frame in enumerate(sorted(visible.values(), key=lambda f: (f.get('appearanceLayer') or {}).get('order', -1))):
            if frame.get('blank') or not frame.get('thumb') or frame.get('available') is False:
                continue
            ppu = _number(frame.get('pixelsPerUnit'))
            if not ppu or ppu <= 0:
                continue
            size, pivot = frame['size'], frame['pivot']
            pivot = [v / extent if abs(v)>1 and extent>0 else v for v, extent in zip(pivot, size)]
            scale_x, scale_y = frame.get('rendererScale', [1,1])
            width, height = [axis * abs(scale) / ppu for axis,scale in zip(size,(scale_x,scale_y))]
            x, y = [.5 - axis for axis in pivot]
            result.append(dict(name='角色残影', path_id=f"{event['id']}:trail:{sample}:{layer}", texture=frame['thumb'],
                               trail=dict(birth=step*sample, keep=keep, size=size, pivot=pivot, ppu=ppu, order=layer,
                                          rendererScale=frame.get('rendererScale',[1,1])),
                               delay=clip_in + (time-start)*scale, duration=duration, lifetime=[hold, hold],
                               speed=[0, 0], direction=[0, 0], angle=0, rotation=[0, 0], size=[width, width],
                               sizeY=[height, height], position=[width*x, (-1 if scale_y<0 else 1)*height*y], scale=[1, 1],
                               rate=0, bursts=[dict(time=0, count=[1, 1])], color=rgba, blend='alpha',
                               sortingOrder=-1, maxParticles=1, behindActor=True,
                               lifeColorRamp=dict(rgb=[[0, 1, 1, 1]], alpha=[[0, 1], [1, 0]], mode='linear'),
                               limitations=['按原始姿势、颜色与停留时长绘制残影，透明度线性衰减']))
    return result


def sprite_render_layout(sprite):
    atlas = None
    if sprite.m_SpriteAtlas:
        atlas = sprite.m_SpriteAtlas.deref_parse_as_object()
    elif sprite.m_AtlasTags:
        matches = [obj for obj in sprite.assets_file.objects.values()
                   if obj.type.name == 'SpriteAtlas' and obj.peek_name() == sprite.m_AtlasTags[0]]
        if len(matches) > 1:
            raise ValueError('无法唯一确定帧所在图集')
        if matches:
            atlas = matches[0].read()
    if atlas is None:
        return sprite.m_RD
    layouts = [layout for key, layout in atlas.m_RenderDataMap if key == sprite.m_RenderDataKey]
    if len(layouts) != 1:
        raise ValueError('图集缺少唯一的帧布局')
    return layouts[0]


def sprite_canvas(sprite):
    """Place the decoded pixels in Unity's logical sprite rect without resampling."""
    from PIL import Image
    size = round(sprite.m_Rect.width), round(sprite.m_Rect.height)
    if min(size) < 1 or max(size) > 8192 or size[0] * size[1] > 16_777_216:
        raise ValueError('帧画布尺寸超过预览范围')
    image = sprite.image
    if image.size == size:
        return image
    layout = sprite_render_layout(sprite)
    rect = layout.textureRect
    # PIL rounds each atlas edge independently when cropping fractional rects.
    crop_size = (round(rect.x + rect.width) - round(rect.x),
                 round(rect.y + rect.height) - round(rect.y))
    if (layout.settingsRaw & 1) and ((layout.settingsRaw >> 2) & 15) == 4:
        crop_size = crop_size[::-1]
    offset = None
    # Tight-packing can reconstruct pixels from the mesh's UV triangles.
    # Those pixels start at the mesh bounds relative to the original pivot.
    if (layout.settingsRaw & 2) == 0 and getattr(sprite, 'object_reader', None):
        from UnityPy.helpers.MeshHelper import MeshHandler
        mesh = MeshHandler(sprite.m_RD, sprite.object_reader.version)
        mesh.process()
        if mesh.m_Vertices:
            ppu = sprite.m_PixelsToUnits
            xmin, ymin = (min(v[i] for v in mesh.m_Vertices) for i in (0, 1))
            xmax, ymax = (max(v[i] for v in mesh.m_Vertices) for i in (0, 1))
            if image.size == (round((xmax - xmin) * ppu), round((ymax - ymin) * ppu)):
                offset = (round(sprite.m_Pivot.x * size[0] + xmin * ppu),
                          round(sprite.m_Pivot.y * size[1] + ymin * ppu))
    if offset is None and crop_size == image.size:
        padding = layout.textureRectOffset
        offset = round(padding.x), round(padding.y)
    if offset is None or not (0 <= offset[0] <= size[0] - image.width
                              and 0 <= offset[1] <= size[1] - image.height):
        raise ValueError('无法从图集或网格确认裁边帧在原画布的位置')
    canvas = Image.new('RGBA', size)
    canvas.paste(image.convert('RGBA'), (offset[0], size[1] - offset[1] - image.height))
    return canvas


def _sprite_frame(obj, row, bundle, folder):
    if not row['path_id']:
        return dict(row, bundle=bundle, name='空白', blank=True, available=True, key=None, thumb=None)
    from UnityPy.classes import PPtr
    sprite = PPtr(m_FileID=row['file_id'], m_PathID=row['path_id'], assetsfile=obj.assets_file).deref()
    if sprite.type.name != 'Sprite':
        raise ValueError('动画指针没有指向 Sprite')
    cab, path_id = sprite.assets_file.name, str(sprite.path_id)
    key = f'{cab}:{path_id}'
    data = sprite.read()
    pivot, rect = data.m_Pivot, data.m_Rect
    # Keep the original dimensions, pivot and crop for authoring.
    filename = 'performance-' + hashlib.sha256(f'canvas-v2:{bundle}:{key}'.encode()).hexdigest()[:32] + '.png'
    target = folder / filename
    if not target.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=folder, suffix='.tmp', delete=False) as temp:
                temporary = Path(temp.name)
                sprite_canvas(data).save(temp, format='PNG')
            temporary.replace(target)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
    return dict(row, key=key, path_id=path_id, cab=cab, bundle=bundle, thumb=filename, thumbnail=filename,
                available=True, blank=False, name=data.m_Name, size=[rect.width, rect.height], pivot=[pivot.x, pivot.y],
                rect=[rect.x, rect.y, rect.width, rect.height], pixelsPerUnit=data.m_PixelsToUnits)


def _sprites(obj, bundle, folder):
    tree = obj.read_typetree()
    bindings = tree['m_ClipBindingConstant']['genericBindings']
    if not any(binding.get('isPPtrCurve') and binding.get('typeID') == 212 for binding in bindings):
        return [], False, None
    try:
        layers = [dict(path=bindings[0]['path'], frames=decode_single_sprite_sequence(tree))]
    except ValueError:
        layers = decode_sprite_layers(tree, allow_other_bindings=True)
    muscle = tree['m_MuscleClip']
    loop = bool((tree.get('m_AnimationClipSettings') or {}).get('m_LoopTime', muscle.get('m_LoopTime')))
    bounds = (muscle['m_StartTime'], muscle['m_StopTime'])
    return [dict(path=layer['path'], frames=[_sprite_frame(obj, row, bundle, folder) for row in layer['frames']])
            for layer in layers], loop, bounds


def _practice_sprite(frame, folder):
    from PIL import Image, ImageEnhance, ImageOps

    image_key = hashlib.sha256(('practice-target-1:' + frame['thumb']).encode()).hexdigest()[:32]
    destination = folder / ('performance-' + image_key + '.png')
    if not destination.is_file():
        with Image.open(folder / frame['thumb']) as image:
            rgba = ImageOps.mirror(image.convert('RGBA'))
            dark = ImageEnhance.Brightness(rgba).enhance(.24)
        with tempfile.NamedTemporaryFile(dir=folder, suffix='.tmp', delete=False) as fp:
            scratch = Path(fp.name)
        try:
            dark.save(scratch, 'PNG')
            scratch.replace(destination)
        finally:
            scratch.unlink(missing_ok=True)
    return dict(thumb=destination.name, sourceKey=frame.get('key'), size=frame['size'],
        pivot=[1 - frame['pivot'][0], frame['pivot'][1]], pixelsPerUnit=frame['pixelsPerUnit'])


def _practice_reactions(events, damaged, end):
    # Keep a single-pose reaction visible during the author's multi-hit interval.
    hits = {}
    for event in events:
        if event['track'] != 'hit' or not event.get('available') or event.get('outsideSegment'):
            continue
        info = (event.get('parameters') or {}).get('info') or {}
        if not info.get('isNonDamageMotion'):
            span = _number(info.get('multiHitDuration'), 0) if _number(info.get('multiHit'), 1) > 1 else 0
            hits[event['time']] = max(span, hits.get(event['time'], 0))
    times = sorted(hits)
    frames = []
    for index, hit in enumerate(times):
        stop = min(end, times[index + 1]) if index + 1 < len(times) else end
        for ordinal, frame in enumerate(damaged):
            start = hit + frame['start']
            release = start + frame['duration']
            if ordinal == len(damaged) - 1:
                release = max(release, hit + hits[hit])
            duration = min(stop, release) - start
            if duration > 0:
                frames.append(dict(frame, time=start, duration=duration))
    return frames


def _standing_target(skill, bundles, folder):
    """Resolve the actor's own animator and primary standing state for a practice target."""
    body = next((f for f in skill['frames'] if f.get('actor') and f.get('thumb')), None)
    if not body:
        return
    binding = body.get('binding') or {}
    objects = bundles.get(body.get('bundle'), {})
    animator = objects.get((binding.get('cab'), binding.get('path_id')))
    if animator is None:
        return
    try:
        controller = animator.read().m_Controller.deref()
        tree = controller.read_typetree()
        names = dict(tree['m_TOS'])
        controller_data = tree['m_Controller']
        primary = controller_data['m_LayerArray'][0]['data']['m_StateMachineIndex']
        states = controller_data['m_StateMachineArray'][primary]['data']['m_StateConstantArray']
        roles = {}
        for row in states:
            state = row['data']
            name = names.get(state['m_NameID'], '').casefold()
            if name in ('idle', 'default', 'damaged'):
                roles.setdefault(name, set()).update(node['data']['m_ClipID']
                    for blend in state['m_BlendTreeConstantArray'] for node in blend['data']['m_NodeArray'])
        def pose_frames(clips):
            if not clips or len(clips) != 1:
                return []
            index = next(iter(clips))
            if not 0 <= index < len(tree['m_AnimationClips']):
                return []
            ref = tree['m_AnimationClips'][index]
            clip = objects.get((controller.assets_file.name, str(ref['m_PathID'])))
            if ref['m_FileID'] != 0 or clip is None:
                return []
            layers, _, bounds = _sprites(clip, body['bundle'], folder)
            layer = next((row for row in layers if row['path'] == body.get('layerPath')), None)
            if not layer:
                return []
            return [dict(_practice_sprite(f, folder), rendererScale=body.get('rendererScale',[1,1]), start=f['start'] - bounds[0],
                         duration=f['duration']) for f in layer['frames'] if f.get('thumb')]

        idle = pose_frames(roles.get('idle'))
        if not idle and roles.get('default') != roles.get('idle'):
            idle = pose_frames(roles.get('default'))
        if not idle:
            return
        skill['practiceTarget'] = idle[0]
        if any(event['track'] == 'hit' for event in skill['events']):
            damaged = pose_frames(roles.get('damaged'))
            reactions = _practice_reactions(skill['events'], damaged,
                (skill.get('presentationClock') or {}).get('sourceEnd', skill['duration']))
            if reactions:
                skill['practiceReactions'] = reactions
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError, NotImplementedError):
        return


def _frames(skill, bundles, folder, materials):
    from performance_fx import components

    cache = {}
    effects = {}
    parts = {p['index']: p for p in skill['parts']}
    final = skill['parts'][-1] if skill['parts'] else None
    tail = final['duration'] if final else 0
    # Resolve effects first, so authored animation extrapolation can cover a
    # verified final effect without introducing any new animation samples.
    for event in sorted(skill['events'], key=lambda row: row['track'] == 'action'):
        if not event['available'] or event['outsideSegment']:
            continue
        kind, index, label = event['track'], event['part'], event['label']
        if kind in ('camera', 'movement'):
            skill['missing'].append(_issue(kind, label, '镜头和位移按已读取参数近似预览', index))
        elif kind in ('voice', 'sound') and not event.get('audioGuid'):
            skill['missing'].append(_issue(kind, label, '声音事件缺少可解析的音频引用', index))
        if kind == 'effect':
            if event['source'].get('track_class') == 'OnSDTrailEffectsTrack':
                continue
            target = (event.get('effectReference') or {}).get('target')
            try:
                bundle = event['source']['bundle']
                ref = target['cab'], target['path_id']
                key = (bundle, *ref)
                if key not in effects:
                    obj = bundles[bundle][ref]
                    effects[key] = components(obj.assets_file, obj, materials)
                event['effect'] = effects[key]
                emitters = event['effect'].get('emitters', [])
                if final and index == final['index']:
                    tail = max(tail, _finite_effect_end(event,emitters))
                if emitters:
                    reason = f'预览 {len(emitters)} 个纹理粒子发射器，材质与空间效果近似'
                else:
                    reason = '此特效没有可合成的纹理粒子，保留原始组件与素材供检查'
            except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
                reason = ('原始时间线没有绑定特效对象' if not target else '未能完整读取特效绑定或材质')
            skill['missing'].append(_issue(kind, label, reason, index))
        clip = event['source'].get('clip')
        if kind != 'action':
            continue
        part = parts[index]
        try:
            if not clip:
                raise ValueError('未解析动作对象引用')
            key = clip['bundle'], clip['cab'], clip['path_id']
            if key not in cache:
                obj = bundles[key[0]].get(key[1:])
                if obj is None:
                    raise ValueError('资源包外部的动作尚未定位')
                cache[key] = _sprites(obj, key[0], folder)
            layers, loop, bounds = cache[key]
            if not layers:
                raise ValueError('动作包含非 Sprite 曲线，预览尚未合成')
            if event.get('infinite'):
                event['duration'] = part['duration']
            if event.get('loop') in (1, 2):
                loop = event['loop'] == 1
            play = dict(start=event['local_time'], duration=event['duration'],
                        pre_mode=event.get('pre_mode', 0), pre_time=event.get('pre_time', 0.),
                        post_mode=event.get('post_mode', 0), post_time=event.get('post_time', 0.),
                        clip_in=_number(event['clip_in'], 0), time_scale=_number(event['time_scale'], 1))
            for number, layer in enumerate(layers):
                for frame in project_frames(layer['frames'], play, tail if part is final else part['duration'],
                                            loop=loop, clip_bounds=bounds):
                    binding = event.get('binding') or {}
                    if 'actorLayerPath' in binding:
                        binding = dict(binding, actor=layer['path'] == binding['actorLayerPath'])
                    appearance_layer = binding.get('appearanceLayers', {}).get(str(layer['path']))
                    if appearance_layer:
                        frame['appearanceLayer'] = appearance_layer
                    frame.update(time=part['time'] + frame['time'], layer=number, layerPath=layer['path'],
                                 part=index, event=event['id'], actor=not appearance_layer and binding.get('actor', False), binding=binding)
                    skill['frames'].append(frame)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as exc:
            skill['missing'].append(_issue(kind, label, str(exc), index))
    skill['frames'].sort(key=lambda frame: (frame['time'], frame['part'], frame['layer']))
    _bind_renderer_scales(skill['frames'], bundles)
    for event in skill['events']:
        if (event['available'] and not event['outsideSegment']
                and event['source'].get('track_class') == 'OnSDTrailEffectsTrack'):
            emitters = _actor_trail(event, skill['frames'], parts[event['part']])
            if emitters:
                event['effect'] = dict(name=event['label'], emitters=emitters, composited=False)
            elif (((event.get('parameters') or {}).get('template') or {}).get('info') or {}).get('isOnTrail'):
                skill['missing'].append(_issue('effect', event['label'], '没有可用的角色残影帧或时间参数', event['part']))
    skill['framesState'] = 'partial' if skill['frames'] else 'unavailable'
    skill['presentationClock'] = presentation_clock(skill['parts'], skill['events'], tail)


def _body_clip_preview(clip, binding, bundle, objects, detail, label, variant, event):
    if clip.type.name != 'AnimationClip':
        return None
    motion = clip.read_typetree()
    if not any(row.get('typeID') == 212 and row.get('isPPtrCurve') and row['path'] == binding['actorLayerPath']
               for row in motion['m_ClipBindingConstant']['genericBindings']):
        return None
    bounds = motion['m_MuscleClip']
    duration = bounds['m_StopTime'] - bounds['m_StartTime']
    if not 0 < duration <= 60:
        return None
    source = dict(cab=clip.assets_file.name, path_id=str(clip.path_id), type='AnimationClip')
    if (source['cab'], source['path_id']) not in objects:
        return None
    name = clip.peek_name()
    part = dict(index=0, name=name, source=source, status='resolved', tracks=[
        dict(track_path=[0], name=name, binding=dict(binding, actor=True), clips=[
            dict(name=name, start=0., duration=duration, clip_in=bounds['m_StartTime'], time_scale=1.,
                 animation_clip=source, asset={'status': 'resolved'})
        ])
    ])
    skill = _assemble(detail, label, variant, [], [part], [None], bundle)
    skill['previewEvent'] = event
    return skill


def _chapter_body_previews(owner, bundle, objects, stages):
    binding = owner.get('body_binding')
    if not binding:
        return
    for stage in stages:
        for purpose, ref in stage.get('previewClips', {}).items():
            detail = 4 if purpose == 'damage' else 0
            label = ('受击' if purpose == 'damage' else '待机') + f" · 阶段 {stage['priority'] + 1}"
            clip = objects.get((ref['cab'], ref['id']))
            if clip is None or clip.peek_name() != ref['name']:
                continue
            view = _body_clip_preview(clip, binding, bundle, objects, detail, label,
                                      f":chapter-{stage['priority']}", 'chapter-body')
            if view:
                yield view


def _animator_damage(owner, bundle, objects):
    """Resolve the same layer-0 Damaged state used by the native receiver."""
    binding = owner.get('body_binding')
    if not binding or any(m['detail'] == 4 and m['parts'] for m in owner['motions']):
        return None
    try:
        animator = objects[binding['cab'], binding['path_id']]
        controller = animator.read().m_Controller.deref()
        tree = controller.read_typetree()
        data = tree['m_Controller']
        layer = data['m_LayerArray'][0]['data']
        states = data['m_StateMachineArray'][layer['m_StateMachineIndex']]['data']['m_StateConstantArray']
        names = dict(tree['m_TOS'])
        damage, = [row['data'] for row in states
                   if any(names.get(row['data'].get(key)) in ('Damaged', 'Base Layer.Damaged')
                          for key in ('m_NameID','m_PathID','m_FullPathID'))]
        indexes = {node['data']['m_ClipID']
                   for blend in damage['m_BlendTreeConstantArray'] for node in blend['data']['m_NodeArray']}
        index, = indexes
        if not isinstance(index, int) or not 0 <= index < len(tree['m_AnimationClips']):
            return None
        from UnityPy.classes import PPtr
        clip = PPtr(**tree['m_AnimationClips'][index], assetsfile=controller.assets_file).deref()
        return _body_clip_preview(clip, binding, bundle, objects, 4, '受击 · Animator', ':animator', 'damage')
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError, NotImplementedError):
        return None


def load(appearance, roots=None, skill_id=None, *, data_root=None, addon=None, decode_frames=True, chapter_stages=()):
    """Read all skills and decode frames for the requested rehearsal branch."""
    roots = roots or resource_catalog.resolve_roots()
    scene = dict(appearance=appearance, skills=[], missing=[], source='installed-game')
    try:
        imported = locate_imported(appearance, data_root, addon) or _locate_builtin(appearance, data_root, addon)
    except ValueError as exc:
        scene['missing'].append(_issue('segment', appearance, str(exc)))
        return scene
    snapshot = effect_timelines.lookup(appearance, roots) if imported is None else {}
    resolved = imported['identity'] if imported else snapshot.get('appearance')
    root = roots.get('resource_root')
    if not root or not resolved:
        scene['missing'].append(_issue('segment', appearance, snapshot.get('notice') or '找不到本机游戏外观'))
        return scene
    scene['appearance'] = resolved
    root = Path(root).resolve()
    if imported:
        scene['source'] = 'installed-import'
        scene['imported'] = {field: imported[field] for field in ('identity', 'asset', 'dependency', 'sha256', 'bundle')}
        paths = {imported['bundle']: imported['path']}
    else:
        relatives, _, _ = effect_timelines._locate_bundles(
            dict(snapshot, records=[]), roots, allow_scan=True)
        paths = {rel: (root / rel).resolve() for rel in relatives}
    if not paths:
        scene['missing'].append(_issue('segment', resolved, '在本机游戏资源中找不到此外观'))
        return scene
    reader = unity()
    resource_catalog._ensure_unity_config(reader)
    scripts = script_types.shared(root)
    bundles = {}
    for relative, local in paths.items():
        try:
            if (not imported and root not in local.parents) or not local.is_file():
                raise ValueError('资源包路径无效')
            env = reader.load(str(local))
            prefab = None
            if imported:
                matches = [obj for addr, obj in env.container.items() if addr.casefold() == imported['asset'].casefold()]
                if len(matches) != 1 or matches[0].deref().type.name != 'GameObject':
                    raise ValueError('外来外观指定的预制体无法唯一定位')
                prefab = matches[0].deref()
            result = native_timeline_extract.extract(str(local), resolved, scripts, env, prefab)
            variants = result['variants']
            if not variants:
                continue
            bundles[relative] = {(obj.assets_file.name, str(obj.path_id)): obj for obj in env.objects}
            for owner in variants:
                for motion in owner['motions']:
                    scene['skills'].extend(_skills(motion, relative))
                scene['skills'].extend(_chapter_body_previews(owner, relative, bundles[relative], chapter_stages))
                damage = _animator_damage(owner, relative, bundles[relative])
                if damage:
                    scene['skills'].append(damage)
        except (OSError, ValueError, RuntimeError) as exc:
            scene['missing'].append(_issue('segment', relative, str(exc)))
    unique = {}
    for skill in scene['skills']:
        key = skill['id']
        if key in unique:
            source = skill['parts'][0]['source'] or {}
            identity = f"{source.get('bundle')}:{source.get('cab')}:{source.get('path_id')}"
            if skill['parts'] == unique[key]['parts']:
                continue
            key += ':' + hashlib.sha256(identity.encode()).hexdigest()[:16]
        skill['id'] = key
        unique[key] = skill
    scene['skills'] = list(unique.values())
    scene['skills'].sort(key=lambda skill: (skill.get('previewEvent') == 'damage', skill['detail'], skill['id']))
    if not scene['skills']:
        scene['missing'].append(_issue('segment', resolved, '外观没有可读取的技能时间线'))
        return scene
    if not decode_frames:
        return scene
    from coin_catalog import order_evidence
    scene['skills'] = add_coin_sequences(scene['skills'], order_evidence(scene, roots, data_root))
    selected = (next((s for s in scene['skills'] if s['id'] == str(skill_id)), None)
                if skill_id is not None else scene['skills'][0])
    if selected:
        from performance_fx import EffectMaterials
        from performance_event_model import track_usages
        uses = track_usages(scene['skills'])
        counts = {key:len({skill.get('originSkill', skill['id']) for skill, _ in owners}) for key, owners in uses.items()}
        for event in selected['events']:
            source = event.get('source') or {}
            if event['track'] == 'effect' and source.get('track_file_id') == 0:
                event['scopeBranchCount'] = counts.get((source.get('cab'), source.get('track_id')), 0)
        folder = thumb_dir(roots.get('performance_cache', roots['index_dir']))
        _frames(selected, bundles, folder, EffectMaterials(root, reader, folder))
        _standing_target(selected, bundles, folder)
        if selected.get('previewEvent') == 'damage':
            idle = (selected.get('practiceTarget') or {}).get('sourceKey')
            body = {frame['key'] for frame in selected['frames'] if frame.get('actor') and frame.get('thumb')}
            if idle and body == {idle}:
                selected['missing'].append(_issue('action', '受击', '主体贴图未变化，未复现该 Animator 状态的完整变形或位移'))
    else:
        scene['missing'].append(_issue('segment', str(skill_id), '技能或变体已不在本机外观中'))
    return scene
