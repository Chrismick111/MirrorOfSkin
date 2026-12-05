"""Apply cosmetic Timeline clip edits to a private battle model."""
from collections import defaultdict
from math import isfinite

from performance_model import UnsupportedPerformance


_TRACKS = {
    'effect': {'EffectActivateTimelineTrack'},
    'sound': {'FMODCustomTrack', 'FMODCustomTrack_Loop', 'FMODEventTrack'},
    'voice': {'FMODCustomTrack', 'FMODCustomTrack_Voice', 'FMODEventTrack'},
}
_SOURCE_KEYS = ('bundle', 'cab', 'path_id', 'track_id', 'track_file_id', 'track_class',
                'clip_index', 'asset_id', 'asset_file_id')
_EPSILON = 1e-7


def _same_source(first, second):
    return all(first.get(key) == second.get(key) for key in _SOURCE_KEYS)


def track_usages(skills):
    uses = defaultdict(list)
    for skill in skills:
        for part in skill['parts']:
            cabinet = (part.get('source') or {}).get('cab')
            for track_id in set(part.get('trackIds', ())):
                uses[cabinet, track_id].append((skill, part))
    return uses


def _selection(skills, edit, source):
    selected = [skill for skill in skills if skill['id'] == edit.get('skill')]
    if len(selected) != 1:
        raise UnsupportedPerformance('当前游戏版本中找不到唯一的已编辑技能分支')
    matches = [event for event in selected[0]['events'] if _same_source(event['source'], source)]
    if len(matches) != 1:
        raise UnsupportedPerformance('无法唯一定位已编辑的演出事件')
    event = matches[0]
    if event['track'] != edit.get('track') or event['label'] != edit.get('label') or not event['available']:
        raise UnsupportedPerformance('演出事件在当前游戏版本中不一致')
    usages = track_usages(skills).get((source['cab'], source['track_id']), ())
    if not usages:
        raise UnsupportedPerformance('当前游戏版本未找到演出事件的轨道')
    owner = selected[0].get('originSkill', selected[0]['id'])
    if edit.get('scope', 'skill') == 'skill' and any(skill.get('originSkill', skill['id']) != owner for skill, _ in usages):
        raise UnsupportedPerformance('该事件轨道由其他技能或分支共用，请选择外观范围')
    parts = [part for skill, part in usages
             if skill is selected[0] and part['index'] == event['part']]
    if len(parts) != 1:
        raise UnsupportedPerformance('无法唯一定位演出事件所在分段')
    return event, usages, parts[0]


def timing_changes(skills, edits):
    changes = []
    for edit in edits:
        if edit.get('color') and not edit.get('disabled'):
            # Earlier editors saved both time fields even for a color-only edit.
            # An authored clip can legitimately outlast its segment's end marker.
            event, _, _ = _selection(skills, edit, edit['source'])
            if all(key not in edit or (type(edit[key]) in (int, float)
                       and abs(edit[key] - event[key]) <= _EPSILON) for key in ('time', 'duration')):
                continue
        changes.append({key: value for key, value in edit.items() if key != 'color'})
    return changes


def _local_ref(ref):
    if isinstance(ref, dict) and ref.get('m_FileID') == 0:
        return ref.get('m_PathID')
    return None


def _object(objects, path_id):
    obj = objects.get(path_id)
    if obj is None or obj.type.name != 'MonoBehaviour':
        raise UnsupportedPerformance('演出事件引用的本地对象缺失或类型不符')
    return obj


def _belongs(objects, timeline, track_id):
    pending = list(timeline.read_typetree().get('m_Tracks', []))
    visited = set()
    while pending:
        path_id = _local_ref(pending.pop())
        if path_id == track_id:
            return True
        if path_id in objects and path_id not in visited:
            visited.add(path_id)
            pending.extend(_object(objects, path_id).read_typetree().get('m_Children', []))
    return False


def _times(edit, event, usages, part, clip):
    if any(usage.get('timingSource') not in ('end-marker', 'fixed-duration') for _, usage in usages):
        raise UnsupportedPerformance('事件所在分段缺少固定结束点')
    if edit.get('disabled', False):
        return None
    start, length = edit.get('time', event['time']), edit.get('duration', event['duration'])
    if (type(start) not in (int, float) or type(length) not in (int, float)
            or not 0 <= start <= 3600 or not 0 < length <= 3600):
        raise UnsupportedPerformance('演出事件需要有效的开始时间和持续时间')
    local_start = start - part['time']
    if local_start < -_EPSILON or any(
        local_start + length > usage['duration'] + _EPSILON for _, usage in usages
    ):
        raise UnsupportedPerformance('演出事件超出原有分段，游戏命中与分段时序未改动')
    for field in ('m_BlendInDuration', 'm_BlendOutDuration', 'm_EaseInDuration', 'm_EaseOutDuration'):
        if clip.get(field, 0) > length + _EPSILON:
            raise UnsupportedPerformance('事件长度短于原始混合时长')
    return max(0., local_start), length


def apply_events(file, skills, edits):
    """Edit resolved effect and FMOD clips without modifying battle markers."""
    from private_server_art import _save

    tracks = {}
    changes = defaultdict(dict)
    for edit in edits:
        source = edit.get('source')
        if (not isinstance(source, dict) or source.get('cab') != file.name
                or source.get('track_file_id') != 0 or source.get('asset_file_id') != 0
                or type(source.get('clip_index')) is not int or source['clip_index'] < 0
                or any(not isinstance(source.get(key), str) or len(source[key]) > 20
                       or not source[key].lstrip('-').isdigit()
                       for key in ('path_id', 'track_id', 'asset_id'))):
            raise UnsupportedPerformance('演出事件没有唯一可写入的本地片段来源')
        track_class = source.get('track_class')
        if not isinstance(track_class, str) or track_class not in _TRACKS.get(edit.get('track'), ()):
            raise UnsupportedPerformance('仅可修改已识别的特效、语音与音效片段')
        if edit.get('color'):
            raise UnsupportedPerformance('该特效片段没有可确认的颜色写入字段')
        if edit.get('scope', 'skill') not in ('skill', 'appearance'):
            raise UnsupportedPerformance('演出事件编辑范围无效')
        event, usages, part = _selection(skills, edit, source)
        timeline_id, track_id, asset_id = (int(source[key]) for key in ('path_id', 'track_id', 'asset_id'))
        timeline = _object(file.objects, timeline_id)
        track = _object(file.objects, track_id)
        _object(file.objects, asset_id)
        if not _belongs(file.objects, timeline, track_id):
            raise UnsupportedPerformance('原始分段不包含该演出轨道')
        if track_id not in tracks:
            tracks[track_id] = track, track.read_typetree()
        clips = tracks[track_id][1].get('m_Clips', [])
        index = source['clip_index']
        if index >= len(clips):
            raise UnsupportedPerformance('原始演出轨道中找不到该片段')
        clip = clips[index]
        if (_local_ref(clip.get('m_Asset')) != asset_id
                or clip.get('m_DisplayName') != event['label']
                or any(type(clip.get(key)) not in (int, float) or not isfinite(clip[key])
                       or abs(clip[key] - event[field]) > _EPSILON
                       for key, field in [('m_Start', 'local_time'), ('m_Duration', 'duration')])):
            raise UnsupportedPerformance('原始片段的素材或时序与编辑来源不匹配')
        changes[track_id][index] = _times(edit, event, usages, part, clip)
    for track_id, edits_by_index in changes.items():
        track, tree = tracks[track_id]
        clips = tree['m_Clips']
        for index in sorted(edits_by_index, reverse=True):
            timing = edits_by_index[index]
            if timing is None:
                del clips[index]
            else:
                clips[index]['m_Start'], clips[index]['m_Duration'] = timing
        _save(track, tree)
