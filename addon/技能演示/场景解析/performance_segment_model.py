"""Retime a private display track inside the game's original segment boundary."""
from copy import deepcopy
from math import isfinite

from performance_model import UnsupportedPerformance
from performance_event_model import _belongs, _local_ref, _object
from performance_sprites import decode_single_sprite_sequence

EPSILON = 1e-7
_AUDIO_CLASSES = {'FMODCustomTrack', 'FMODCustomTrack_Voice', 'FMODCustomTrack_Loop', 'FMODEventTrack'}
_BLENDS = ('m_BlendInDuration', 'm_BlendOutDuration', 'm_EaseInDuration', 'm_EaseOutDuration')
_EXTRAPOLATION = ('m_PreExtrapolationTime', 'm_PostExtrapolationTime')


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def _near(left, right):
    return _number(left) and _number(right) and abs(left - right) <= EPSILON


def timing_plan(clip, length, speed, hold, *, visual_animation):
    start, duration = clip.get('m_Start'), clip.get('m_Duration')
    if not (_number(start) and start >= 0 and _number(duration) and duration > EPSILON):
        raise UnsupportedPerformance('分段轨道包含无效的片段时间')
    if not visual_animation and not _near(speed, 1):
        raise UnsupportedPerformance('这段含独立运行的粒子或声音，无法准确改变它们的播放速度')
    if start >= length - EPSILON:
        raise UnsupportedPerformance('分段尾部包含未参与原播放的片段')
    playable_duration = min(duration, length - start) if visual_animation else duration
    mapped_start = hold + start / speed
    mapped_duration = playable_duration / speed
    if mapped_start + mapped_duration > length + EPSILON:
        raise UnsupportedPerformance('修改后的演出超过原分段边界')
    return mapped_start, mapped_duration


def animation_clips(clip, length, speed, hold, initial_frames=()):
    """A hold clip never reaches the following Sprite key at its positive rate."""
    start, duration = timing_plan(clip, length, speed, hold, visual_animation=True)
    clip_in, scale = clip.get('m_ClipIn'), clip.get('m_TimeScale')
    if not (_number(clip_in) and clip_in >= 0 and _number(scale) and .001 <= scale * speed <= 1000):
        raise UnsupportedPerformance('动作片段的源入点或播放倍率不可验证')
    motion = deepcopy(clip)
    motion.update(m_Start=start, m_Duration=duration, m_TimeScale=scale * speed)
    for field in (*_BLENDS, *_EXTRAPOLATION):
        value = motion.get(field)
        if _number(value) and value > 0:
            motion[field] = value / speed
    if not hold or not _near(clip['m_Start'], 0):
        return [motion]
    if any(clip.get(field, 0) > EPSILON for field in ('m_BlendInDuration', 'm_EaseInDuration')):
        raise UnsupportedPerformance('分段首帧处于混合过渡中，无法隔离定格')
    frame = next((row for row in initial_frames if row['start'] <= clip_in + EPSILON
                  and clip_in < row['start'] + row['duration'] - EPSILON), None)
    if frame is None:
        raise UnsupportedPerformance('首个动作的入点缺少可验证的 Sprite 帧')
    remaining = frame['start'] + frame['duration'] - clip_in
    fixed_rate = min(scale, remaining / (hold * 2))
    if fixed_rate < .001:
        raise UnsupportedPerformance('定格时长超出动画源首帧的可验证范围')
    initial = deepcopy(clip)
    initial.update(m_Start=0., m_Duration=hold, m_TimeScale=fixed_rate)
    for field in (*_BLENDS, *_EXTRAPOLATION, 'm_PreExtrapolationMode', 'm_PostExtrapolationMode'):
        if field in initial:
            initial[field] = 0
    return [initial, motion]


def _sprite_keys(file, asset):
    ref = _local_ref(asset.read_typetree().get('m_Clip'))
    animation = file.objects.get(ref)
    if animation is None or animation.type.name != 'AnimationClip':
        raise UnsupportedPerformance('动作缺少可独立播放的本地动画')
    tree = animation.read_typetree()
    curve_fields = ('m_Events', 'm_PPtrCurves', 'm_RotationCurves', 'm_CompressedRotationCurves',
                    'm_EulerCurves', 'm_PositionCurves', 'm_ScaleCurves', 'm_FloatCurves')
    if any(tree.get(field) for field in curve_fields):
        raise UnsupportedPerformance('动作包含额外触发事件或未解析的 Sprite 曲线')
    if len(tree.get('m_ClipBindingConstant', {}).get('genericBindings', [])) != 1:
        raise UnsupportedPerformance('动作还包含其他对象的曲线，无法确认只影响显示')
    try:
        return decode_single_sprite_sequence(tree)
    except ValueError as exc:
        raise UnsupportedPerformance('动作含额外曲线，无法确认只影响显示') from exc


def _standalone_clip(clip, asset, track_class, length, speed, hold):
    start, duration = timing_plan(clip, length, speed, hold, visual_animation=False)
    tree = asset.read_typetree()
    if track_class in _AUDIO_CLASSES:
        if track_class == 'FMODCustomTrack_Loop':
            raise UnsupportedPerformance('循环声音缺少独立的自然结束时刻')
        natural = tree.get('EventLength')
    else:
        settings = tree.get('template', {}).get('effectActiveInfo', {})
        natural = settings.get('activeTime')
        if not settings.get('isOnceEffect'):
            raise UnsupportedPerformance('特效依赖运行时停止，无法在原分段内重排')
    if not _number(natural) or natural <= 0 or start + max(natural, duration) > length + EPSILON:
        raise UnsupportedPerformance('粒子或声音缺少能在原分段内结束的时长')
    return [dict(clip, m_Start=start, m_Duration=duration)]


def _scope(file, skills, edit):
    source = edit.get('source') or {}
    selected = [skill for skill in skills if skill['id'] == edit.get('skill')]
    if len(selected) != 1 or source.get('cab') != file.name:
        raise UnsupportedPerformance('找不到唯一的本地技能分支')
    skill = selected[0]
    matches = [part for part in skill['parts'] if part['index'] == edit.get('part')
               and part.get('source') == source]
    if len(matches) != 1:
        raise UnsupportedPerformance('分段来源与当前游戏版本不一致')
    part = matches[0]
    start, length = part['time'], part['duration']
    if (part.get('timingSource') not in ('end-marker', 'fixed-duration')
            or not _number(length) or length <= EPSILON
            or not _near(edit.get('start'), start) or not _near(edit.get('end'), start + length)):
        raise UnsupportedPerformance('分段缺少可验证的原始结束边界')
    try:
        timeline = _object(file.objects, int(source['path_id']))
    except (KeyError, TypeError, ValueError) as exc:
        raise UnsupportedPerformance('分段缺少精确的时间线对象') from exc
    owner = skill.get('originSkill', skill['id'])
    source_index = part.get('sourceIndex', part['index'])
    if any(p is not part and p.get('sourceIndex', p['index']) == source_index for p in skill['parts']):
        raise UnsupportedPerformance('逐币路线多次使用同一分段，无法只调整其中一次')
    shared = {pid for other in skills for used in other['parts']
              if other.get('originSkill', other['id']) != owner or used.get('sourceIndex', used['index']) != source_index
              for pid in used['trackIds']}
    return skill, part, timeline, shared


def apply_segments(file, skills, edits):
    """Compile supported display retiming without writing any gameplay markers."""
    from private_server_art import _save

    pending = {}
    for edit in edits:
        speed, hold = edit.get('speed'), edit.get('hold')
        if not (_number(speed) and .1 <= speed <= 8 and _number(hold) and 0 <= hold <= 60):
            raise UnsupportedPerformance('分段速度或定格时间无效')
        skill, part, timeline, shared = _scope(file, skills, edit)
        if _near(speed, 1) and _near(hold, 0):
            continue
        events = [e for e in skill['events'] if e['part'] == part['index']]
        tracks = {}
        initial_hold = False
        for event in events:
            if event['track'] not in ('action', 'effect', 'voice', 'sound'):
                continue
            source = event['source']
            track_key = source.get('track_id')
            if (not event['available'] or source.get('track_file_id') != 0 or source.get('asset_file_id') != 0
                    or type(source.get('clip_index')) is not int or source['clip_index'] < 0):
                raise UnsupportedPerformance('分段含无限轨道、外部片段或未解析的素材')
            if track_key in shared or track_key not in part['trackIds']:
                raise UnsupportedPerformance('该显示轨道由其他技能或分支共用')
            track_id = int(track_key)
            if not _belongs(file.objects, timeline, track_id):
                raise UnsupportedPerformance('时间线与所选显示轨道的归属不符')
            if track_id in pending:
                raise UnsupportedPerformance('同一显示轨道包含多项分段时序修改')
            if track_id not in tracks:
                track = _object(file.objects, track_id)
                tracks[track_id] = track, track.read_typetree(), {}
            _, tree, indexed = tracks[track_id]
            index = source['clip_index']
            clips = tree.get('m_Clips', [])
            if index >= len(clips) or index in indexed:
                raise UnsupportedPerformance('显示轨道中的原始片段无法唯一定位')
            clip = clips[index]
            if (clip.get('m_AnimationCurves') or {}).get('m_PathID'):
                raise UnsupportedPerformance('片段含额外的时间曲线，无法单独重排显示')
            asset_id = _local_ref(clip['m_Asset'])
            if (str(asset_id) != source.get('asset_id') or event['label'] != clip.get('m_DisplayName')
                    or not _near(clip.get('m_Start'), event['local_time'])
                    or not _near(clip.get('m_Duration'), event['duration'])):
                raise UnsupportedPerformance('原有显示片段的素材或时序已变化')
            asset = _object(file.objects, asset_id)
            track_class = source.get('track_class')
            if event['track'] == 'action' and track_class == 'AnimationTrack':
                frames = _sprite_keys(file, asset)
                rows = animation_clips(clip, part['duration'], speed, hold, frames)
                initial_hold |= len(rows) > 1
            elif track_class == 'EffectActivateTimelineTrack' or track_class in _AUDIO_CLASSES:
                rows = _standalone_clip(clip, asset, track_class, part['duration'], speed, hold)
            else:
                raise UnsupportedPerformance('分段片段的轨道类型无法确认只影响显示')
            indexed[index] = rows
        if not tracks or (hold and not initial_hold):
            raise UnsupportedPerformance('找不到可独立编译的首帧或显示轨道')
        for track_id, (track, tree, indexed) in tracks.items():
            if indexed.keys() != set(range(len(tree['m_Clips']))):
                raise UnsupportedPerformance('显示轨道有未解析的片段')
            rows = [row for index in range(len(tree['m_Clips'])) for row in indexed[index]]
            if sum(_near(row['m_Start'], 0) for row in rows) > 1:
                raise UnsupportedPerformance('分段起点有多个混合片段，无法确定原首帧')
            tree['m_Clips'] = rows
            pending[track_id] = track, tree
    for track, tree in pending.values():
        _save(track, tree)
    return len(pending)
