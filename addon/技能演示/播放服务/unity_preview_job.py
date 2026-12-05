"""Prepare a local-only scene for the Unity preview worker."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import tempfile


SCHEMA = 1
MAX_BUNDLES = 128
MAX_FRAMES = 20000
MAX_DURATION = 180
_PNG = re.compile(r'performance-[a-f0-9]{32}\.png\Z')


def _number(value, default=None):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
        return value
    return default


def _path(root, name):
    if not isinstance(name, str) or '\\' in name or ':' in name or name.startswith('/'):
        return None
    parts = name.split('/')
    if any(part in ('', '.', '..') for part in parts):
        return None
    result = root.joinpath(*parts).resolve()
    return result if root in result.parents and result.is_file() else None


def _ref(ref):
    if not isinstance(ref, dict) or ref.get('m_FileID') != 0:
        return None
    return ref.get('m_PathID')


def _transform(obj):
    if obj.type.name in ('Transform', 'RectTransform'):
        return obj
    objects = obj.assets_file.objects
    data = obj.read_typetree()
    if obj.type.name != 'GameObject':
        go = objects.get(_ref(data.get('m_GameObject')))
        if go is None or go.type.name != 'GameObject':
            return None
        data = go.read_typetree()
    transforms = [objects.get(_ref(item.get('component'))) for item in data.get('m_Component', ())]
    matches = [item for item in transforms if item and item.type.name in ('Transform', 'RectTransform')]
    return matches[0] if len(matches) == 1 else None


def _identity(obj):
    return obj.assets_file.name.casefold(), obj.path_id


def _published_parent(env, obj):
    """Resolve an exposed pointer to one loadable GameObject and a child path."""
    addresses = defaultdict(set)
    for address, pointer in env.container.items():
        if pointer.type.name == 'GameObject':
            addresses[_identity(pointer.deref())].add(address)
    current = _transform(obj)
    if current is None:
        return None
    objects = current.assets_file.objects
    child, seen = [], set()
    while current.path_id not in seen and len(child) <= 64:
        seen.add(current.path_id)
        data = current.read_typetree()
        go = objects.get(_ref(data.get('m_GameObject')))
        candidates = addresses.get(_identity(go), ()) if go else ()
        if candidates:
            if len(candidates) != 1:
                return None
            return next(iter(candidates)), list(reversed(child))
        parent = objects.get(_ref(data.get('m_Father')))
        if parent is None or parent.type.name not in ('Transform', 'RectTransform'):
            return None
        siblings = [_ref(ref) for ref in parent.read_typetree().get('m_Children', ())]
        if siblings.count(current.path_id) != 1:
            return None
        child.append(siblings.index(current.path_id))
        current = parent
    return None


def _character_center(animator):
    """Resolve the authored appearance center relative to the appearance root."""
    from performance_fx import _basis

    node = _transform(animator)
    if node is None:
        return None
    objects = node.assets_file.objects
    roots = set()
    while node and node.path_id not in roots:
        roots.add(node.path_id)
        data = node.read_typetree()
        owner = objects.get(_ref(data.get('m_GameObject')))
        if not owner:
            return None
        for component in owner.read_typetree().get('m_Component', ()):
            script = objects.get(_ref(component.get('component')))
            if not script or script.type.name != 'MonoBehaviour':
                continue
            info = script.read_typetree().get('charInfo')
            if not isinstance(info, dict):
                continue
            center = objects.get(_ref(info.get('transform_CenterPoint')))
            chain, seen = [], set()
            while center and center.path_id != node.path_id and center.path_id not in seen:
                seen.add(center.path_id)
                row = center.read_typetree()
                chain.append(row)
                center = objects.get(_ref(row.get('m_Father')))
            if center and center.path_id == node.path_id:
                basis = None
                for row in reversed(chain):
                    basis = _basis(row, basis)
                return [basis[i][3] for i in range(3)] if basis else [0., 0., 0.]
            fallback = info.get('default_CenterPoint') or {}
            if len(fallback) == 3:
                return [_number(fallback.get(axis), 0.) for axis in 'xyz']
        node = objects.get(_ref(data.get('m_Father')))
    return None


class _Assets:
    def __init__(self, resource_root, imported):
        from resource_tools import unity
        from resource_catalog import _ensure_unity_config
        from performance_fx import EffectMaterials

        self.root = Path(resource_root).resolve()
        self.imported = imported or {}
        self.reader = unity()
        _ensure_unity_config(self.reader)
        self.materials = EffectMaterials(self.root, self.reader)
        self.cache = lru_cache(maxsize=4)(lambda path: self.reader.load(str(path)))
        self.exposed = lru_cache(maxsize=8)(self._exposed)
        self.center_for = lru_cache(maxsize=8)(self._center_for)
        self.local_cabinets = None

    def origin(self, bundle):
        if self.imported and bundle == self.imported.get('bundle'):
            path = Path(self.imported['path']).resolve()
            return path if path.is_file() else None
        return _path(self.root, bundle)

    def cabinet(self, name):
        name = name.casefold()
        if self.local_cabinets is None:
            from performance_fx import _bundle_names
            from resource_catalog import fingerprint

            self.local_cabinets = defaultdict(set)
            if self.imported.get('path'):
                directory = Path(self.imported['path']).resolve().parent
                for path in sorted(directory.glob('*.bundle')):
                    if path.is_symlink():
                        continue
                    try:
                        for cab in _bundle_names(path, tuple(fingerprint(path))):
                            self.local_cabinets[cab].add(path)
                    except OSError:
                        continue
        local = self.local_cabinets.get(name)
        if local:
            return next(iter(local)) if len(local) == 1 else None
        self.materials.prepare([name])
        return self.materials.sources.get(name)

    def _exposed(self, path):
        candidates = defaultdict(set)
        env = self.cache(path)
        for file in env.assets:
            for obj in file.objects.values():
                if obj.type.name != 'PlayableDirector':
                    continue
                table = getattr(obj.read(), 'm_ExposedReferences', None)
                for name, value in getattr(table, 'm_References', ()) or ():
                    if value and value.m_PathID and not value.m_FileID:
                        candidates[str(name)].add((file.name.casefold(), value.m_PathID))
        return {name: next(iter(items)) for name, items in candidates.items() if len(items) == 1}

    def effect(self, event):
        target = (event.get('effectReference') or {}).get('target') or {}
        source = event.get('source') or {}
        path = self.origin(source.get('bundle'))
        if target.get('cab') and target.get('path_id'):
            cab, pid = target['cab'].casefold(), int(target['path_id'])
        else:
            name = _exposed_name(event)
            address = self.exposed(path).get(name) if path and name else None
            if address is None:
                default = ((event.get('parameters') or {}).get('exposedReference') or {}).get('defaultValue') or {}
                if source.get('asset_file_id') == 0 and source.get('cab') and default.get('file_id') == 0:
                    pid = int(default.get('path_id') or 0)
                    if pid:
                        address = source['cab'].casefold(), pid
            if address is None:
                return None
            cab, pid = address

        def locate(candidate):
            if candidate is None:
                return None
            env = self.cache(candidate)
            for file in env.assets:
                if file.name.casefold() == cab and (obj := file.objects.get(pid)) is not None:
                    return env, obj
            return None

        found = locate(path)
        if found is None:
            path = self.cabinet(cab)
            found = locate(path)
        if found is None:
            return None
        env, obj = found
        published = _published_parent(env, obj)
        if not published:
            return None
        fields = obj.read_typetree() if obj.type.name == 'MonoBehaviour' else {}
        control = {name: fields[name] for name in ('_effectPositionType', '_isCharacterCenterPoint',
                   '_isPosUpdate', '_followYPos', 'disabletime', 'isNotDisable', '_isNotDisable') if name in fields}
        return path, *published, control

    def _center_for(self, bundle, cab, path_id):
        try:
            path = self.origin(bundle)
            if not path or not cab or not path_id:
                return None
            for file in self.cache(path).assets:
                if file.name.casefold() == cab.casefold() and (animator := file.objects.get(int(path_id))):
                    return _character_center(animator)
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError, KeyError, NotImplementedError):
            return None

    def character_center(self, frame):
        binding = frame.get('binding') or {}
        return self.center_for(frame.get('bundle'), binding.get('cab'), binding.get('path_id'))

    def dependencies(self, paths):
        """Expand named serialized dependencies, recording unavailable or ambiguous CABs."""
        pending, seen, ordered, missing = list(paths), set(), [], set()

        def visit(path):
            if path in seen:
                return
            seen.add(path)
            if len(seen) > MAX_BUNDLES:
                missing.add('dependency limit exceeded')
                return
            try:
                env = self.cache(path)
                local = {file.name.casefold() for file in env.assets}
                external = {item.name.casefold() for file in env.assets for item in file.externals
                            if item.name.casefold().startswith('cab-')} - local
            except (OSError, ValueError, RuntimeError, AttributeError) as error:
                missing.add(path.name + ': ' + str(error))
                return
            for name in sorted(external):
                child = self.cabinet(name)
                if child is None:
                    missing.add(name)
                else:
                    visit(child)
            ordered.append(path)

        for path in pending:
            visit(path)
        return ordered, sorted(missing)


def _exposed_name(event):
    reference = (event.get('parameters') or {}).get('exposedReference') or {}
    value = reference.get('exposedName') or (event.get('effectReference') or {}).get('name')
    return str(value) if value else ''


def _window(row, duration):
    start = _number(row.get('time'))
    length = _number(row.get('duration'))
    if start is None or length is None or length <= 0:
        return None
    left, right = max(0, start), min(duration, start + length)
    return (left, right) if left < right else None


def _keys(samples, subject, duration):
    """Use the caller's stage samples without synthesizing animation curves."""
    output = {}
    fields = ('x', 'y', 'size') if subject == 'camera' else ('x', 'y', 'z', 'scaleX', 'scaleY', 'rotation')
    defaults = {'z': 0, 'scaleX': 1, 'scaleY': 1, 'rotation': 0}
    for row in samples:
        time, position = _number(row.get('time')), row.get(subject)
        if time is None or not 0 <= time <= duration or not isinstance(position, dict):
            continue
        resolved = {key: _number(position.get(key), defaults.get(key)) for key in fields}
        if None not in resolved.values() and (subject != 'camera' or resolved['size'] > 0):
            output[time] = dict(time=time, **resolved)
    return [output[time] for time in sorted(output)]


def _track(keys):
    times = [row['time'] for row in keys]

    def between(start, end):
        if not times:
            return []
        first = max(0, bisect_left(times, start) - 1)
        last = min(len(times), bisect_right(times, end) + 1)
        return keys[first:last]

    return between


def _birth_pose(track, time, fallback):
    keys = track(time,time)
    if not keys:
        return fallback
    a, b = keys[0], keys[-1]
    weight = max(0, min(1, (time-a['time'])/(b['time']-a['time']))) if b['time'] > a['time'] else 0
    exact = next((k for k in keys if k['time'] == time), None)
    if exact:
        return {k:v for k,v in exact.items() if k != 'time'}
    pose = {k:a[k]+(b[k]-a[k])*weight for k in ('x','y','z','scaleX','scaleY')}
    if a['scaleX']*b['scaleX'] < 0:
        pose['scaleX'] = math.copysign(abs(a['scaleX']) + (abs(b['scaleX'])-abs(a['scaleX']))*weight,
                                      a['scaleX'])
    pose['rotation'] = a['rotation'] + ((b['rotation']-a['rotation']+180)%360-180)*weight
    return pose


def _effect_pose(control, start, end, actor, actor_track, enemy, target_track, center):
    # CharacterAttackEffectV2.EFFECT_POSITION_TYPE: CHARACTER=1, ENEMY=2, ZERO=3.
    kind = control.get('_effectPositionType')
    if kind == 3:
        return dict(actor, x=0, y=0, z=0), []
    if kind not in (1, 2):
        return actor, actor_track(start, end)
    pose, track = (enemy, target_track) if kind == 2 else (actor, actor_track)
    born = _birth_pose(track, start, pose)
    offset = center or (0., 0., 0.)
    if not control.get('_isCharacterCenterPoint'):
        offset = (0., 0., 0.)
    initial = dict(born, x=born['x'] + offset[0], y=born['y'] + offset[1], z=born['z'] + offset[2])
    keys = [dict(row, x=row['x'] + offset[0],
                 y=row['y'] + offset[1] if control.get('_followYPos') else initial['y'],
                 z=row['z'] + offset[2])
            for row in track(start, end)] if control.get('_isPosUpdate') else []
    return initial, keys


def _sprite(frame, thumb_dir, duration, pose, order, keys):
    window = _window(frame, duration)
    name = frame.get('thumb')
    if window is None or not isinstance(name, str) or not _PNG.fullmatch(name):
        return None
    image = _path(thumb_dir, name)
    if image is None or not 24 <= image.stat().st_size <= 32 * 1024**2:
        return None
    with image.open('rb') as stream:
        if stream.read(8) != b'\x89PNG\r\n\x1a\n':
            return None
    pivot, size = frame.get('pivot'), frame.get('size')
    ppu = _number(frame.get('pixelsPerUnit'))
    if not isinstance(pivot, (list, tuple)) or len(pivot) != 2 or not ppu or ppu < 0:
        return None
    if not all(_number(point) is not None for point in pivot):
        return None
    normalized = list(pivot)
    for axis in range(2):
        if abs(normalized[axis]) > 1 and size and _number(size[axis], 0) > 0:
            normalized[axis] /= size[axis]
    sx, sy = 1., 1.
    scale = frame.get('rendererScale')
    if isinstance(scale, (tuple, list)) and len(scale) == 2:
        sx, sy = (_number(value, 1.) for value in scale)
    sprite_pose = dict(pose, scaleX=pose['scaleX']*sx, scaleY=pose['scaleY']*sy)
    result = dict(start=window[0], end=window[1], png=str(image), pivotX=normalized[0],
                  pivotY=normalized[1], ppu=ppu, order=order, **sprite_pose)
    if segment := keys(*window):
        result['keys'] = [dict(row, scaleX=row['scaleX']*sx, scaleY=row['scaleY']*sy) for row in segment]
    return result


def build(scene, skill_id, *, resource_root, frame_root, imported_bundle=None, samples=(),
          width=960, height=540, fps=30, target='recorded', layers=None, _assets=None):
    """Build a worker job. Paths are scoped to local bundles and sprite cache."""
    if (type(width) is not int or type(height) is not int or type(fps) is not int or
            not 32 <= width <= 1920 or not 32 <= height <= 1080 or not 1 <= fps <= 60):
        raise ValueError('Unity 预览的窗口尺寸或帧率无效')
    if target not in ('none', 'recorded', 'practice'):
        raise ValueError('Unity 预览无法使用这个目标')
    layers = layers or {}
    show_actor, show_aux = layers.get('actor', True), layers.get('aux', True)
    show_effects = layers.get('effects', layers.get('fx', layers.get('particles', True)))
    skill = next((row for row in scene.get('skills', ()) if str(row.get('id')) == str(skill_id)), None)
    duration = _number((skill.get('presentationClock') or {}).get('sourceEnd', skill.get('duration'))) if skill else None
    if duration is None or not 0 < duration <= MAX_DURATION or not skill.get('frames'):
        raise ValueError('技能缺少可预览的帧或有效时长')
    if len(skill['frames']) > MAX_FRAMES or len(samples) > MAX_FRAMES:
        raise ValueError('Unity 预览资源超出读取上限')

    assets = _assets or _Assets(resource_root, imported_bundle)
    thumb_dir = Path(frame_root).resolve()
    samples = tuple(samples)
    camera = _keys(samples, 'camera', duration)
    actor_keys = _keys(samples, 'actor', duration)
    target_keys = _keys(samples, 'target', duration)
    actor_track = _track(actor_keys)
    target_track = _track(target_keys)
    stage_height = 12
    horizontal = stage_height * width / height
    actor = dict(x=-.16 * horizontal if target != 'none' else 0, y=-2, z=0, scaleX=1, scaleY=1)
    enemy = dict(x=.185 * horizontal, y=-2, z=0, scaleX=1, scaleY=1)
    for fixed, keys in ((actor, actor_keys), (enemy, target_keys)):
        if keys:
            fixed.update((key, keys[0][key]) for key in ('x', 'y', 'z', 'scaleX', 'scaleY'))
    diagnostics = [] if camera and actor_keys else ['没有完整舞台轨迹，未提供的位移或镜头将使用固定位置']
    sprites, effects, sources, paths = [], [], {}, {}
    parts = {p['index']:p for p in skill.get('parts', ())}
    effect_ends = {section['part']:section['sourceStop'] for section in
                   (skill.get('presentationClock') or {}).get('sections', ())}
    practice = skill.get('practiceTarget') if target == 'practice' else None
    use_recorded = target == 'recorded' or target == 'practice' and not practice
    if practice:
        at = 0.
        poses = []
        for reaction in skill.get('practiceReactions', ()):
            if reaction['time'] > at:
                poses.append(dict(practice, time=at, duration=reaction['time'] - at))
            poses.append(reaction)
            at = reaction['time'] + reaction['duration']
        if duration > at:
            poses.append(dict(practice, time=at, duration=duration - at))
        for pose in poses:
            item = _sprite(pose, thumb_dir, duration, enemy, -1, target_track)
            if item:
                sprites.append(item)
    for frame in skill['frames']:
        if frame.get('blank'):
            continue
        is_actor = bool(frame.get('actor') or frame.get('appearanceLayer'))
        if is_actor and not show_actor or not is_actor and (not use_recorded or not show_aux):
            continue
        pose, keys = (actor, actor_track) if is_actor else (enemy, target_track)
        item = None if frame.get('available') is False else _sprite(
            frame, thumb_dir, duration, pose, (100 if is_actor else 0) + int(frame.get('layer', 0)), keys)
        if item is None:
            diagnostics.append('不可读取的预览帧：' + str(frame.get('key', frame.get('name', ''))))
            continue
        sprites.append(item)
    if not sprites and show_actor:
        raise ValueError('本地缓存没有可供 Unity 使用的技能图片')

    first_body_order = min((body['order'] for body in sprites), default=0)
    active = {}
    center = {}
    for event in sorted(skill.get('events', ()), key=lambda row: _number(row.get('time'), 0)):
        if (not show_effects or
                event.get('track') != 'effect' or event.get('outsideSegment') or event.get('available') is False):
            continue
        label = str(event.get('label', ''))
        window = _window(event, min(duration,effect_ends.get(event.get('part'),duration)))
        if not window:
            diagnostics.append('未定位有效时间窗的特效：' + label)
            continue
        if (event.get('source') or {}).get('track_class') == 'OnSDTrailEffectsTrack':
            from performance_scene import _actor_trail
            part = parts.get(event.get('part'))
            snapshots = _actor_trail(event, skill['frames'], part) if part else []
            back_order = first_body_order - 1 - max((e['trail']['order'] for e in snapshots), default=0)
            info = (((event.get('parameters') or {}).get('template') or {}).get('info') or {})
            drawn = 0
            for emitter in snapshots:
                trail = emitter['trail']
                birth = event['time'] + trail['birth']
                if not 0 <= birth < duration:
                    continue
                pose = _birth_pose(actor_track, birth, actor)
                frame = dict(time=birth, duration=trail['keep'], thumb=emitter['texture'],
                             size=trail['size'], pivot=trail['pivot'], pixelsPerUnit=trail['ppu'],
                             rendererScale=trail.get('rendererScale'))
                item = _sprite(frame, thumb_dir, duration, pose, back_order+trail['order'], lambda *_: ())
                if item:
                    item.update(trailColor=emitter['color'], trailLifetime=trail['keep'], event=event.get('id'))
                    sprites.append(item)
                    drawn += 1
            if info.get('isOnTrail') and not drawn:
                diagnostics.append('未定位可采样的原始角色残影：' + label)
            continue
        ref = (event.get('effectReference') or {}).get('target') or {}
        key = ((event.get('source') or {}).get('bundle'), ref.get('cab'), ref.get('path_id'), _exposed_name(event))
        try:
            if key not in sources:
                sources[key] = assets.effect(event)
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError, KeyError):
            sources[key] = None
        source = sources[key]
        if not source:
            diagnostics.append('未定位可载入的原始特效预制体：' + label)
            continue
        path, address, child, control = source
        identity = (path, address, tuple(child))
        info = ((event.get('parameters') or {}).get('template') or {}).get('effectActiveInfo') or {}
        start = window[0]
        if previous := active.pop(identity, None):
            previous['end'] = min(previous['end'], start)
        if info.get('isDisable'):
            continue
        speed = _number(event.get('time_scale'), 1) or 1
        local_start = _number(event.get('time'), 0)
        clip_in = max(0, _number(event.get('clip_in'), 0) - min(0, local_start) * speed)
        if info.get('isOnceEffect'):
            # Coin gates stop timeline evaluation. An effect already started as a one-shot has
            # its own authored window and timer, independent of the handoff between parts.
            window = _window(event, duration)
            life = _number(info.get('activeTime'), 0)
            if life <= 0 and not (control.get('isNotDisable') or control.get('_isNotDisable')):
                life = _number(control.get('disabletime'), 0)
            if life > 0:
                window = (start, min(window[1], local_start + life / speed))
            if window[1] <= start:
                continue
        kind = control.get('_effectPositionType')
        if control.get('_isCharacterCenterPoint') and kind not in center:
            body = next((frame for frame in skill['frames'] if
                         bool(frame.get('actor')) == (kind == 1 or bool(practice)) and frame.get('thumb')), {})
            find_center = getattr(assets, 'character_center', lambda _: None)
            offset = find_center(body)
            if offset and kind == 2 and practice:
                offset = (-offset[0], offset[1], offset[2])
            center[kind] = offset
        pose, keys = _effect_pose(control, *window, actor, actor_track, enemy, target_track, center.get(kind))
        paths.setdefault(path, None)
        effect = dict(start=start, end=window[1], bundle=path, asset=address, child=child, label=label,
                      event=event.get('id'), clipIn=clip_in, speed=speed, orderOffset=0, **pose)
        if keys:
            effect['keys'] = keys
        active[identity] = effect
        effects.append(effect)
    bundles, missing = assets.dependencies(paths) if paths else ([], [])
    index = {bundle: i for i, bundle in enumerate(bundles)}
    effects = [dict(effect, bundle=index[effect['bundle']]) for effect in effects
               if effect['bundle'] in index and effect['end'] > effect['start']]
    diagnostics.extend('无法确认的 Unity 外部资源：' + cab for cab in missing)
    events = [{name: event[name] for name in ('id', 'track', 'part', 'label', 'time', 'local_time', 'duration',
                                             'clip_in', 'time_scale', 'parameters', 'source', 'effectReference')
               if name in event} for event in skill.get('events', ())
              if event.get('track') in ('action', 'camera', 'movement', 'effect')]
    return dict(schema=SCHEMA, appearance=scene.get('appearance'), skill=str(skill_id),
                width=width, height=height, fps=fps, duration=duration, orthographicSize=stage_height / 2,
                bundles=[str(path) for path in bundles], sprites=sprites, effects=effects, camera=camera,
                parts=skill.get('parts', ()), events=events, diagnostics=list(dict.fromkeys(diagnostics)))


def write(job, destination):
    """Write only to the caller's scratch job directory, never to shared packages."""
    destination = Path(destination)
    payload = json.dumps(job, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf8')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        temporary.replace(destination)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return sha256(payload).hexdigest()
