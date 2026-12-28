"""Identify battle dialogue materials without treating detection as playback support."""
from collections import defaultdict
from dataclasses import dataclass, field
import json
from pathlib import PurePosixPath
import re
from unicodedata import normalize
from zipfile import BadZipFile, ZipFile


AUDIO_EXTENSIONS = frozenset(('.wav', '.ogg', '.mp3', '.flac', '.opus', '.m4a'))
_MAX_JSON = 16 * 1024**2
_OWNER = r'[1-9][0-9]{2,7}'
_BATTLE = re.compile(r'battle[A-Za-z0-9_-]{0,185}', re.I)
_FRAMEPACK_BATTLE = re.compile(r'battle[a-z0-9]*(?:_[a-z][a-z0-9]*)*_(%s)(?:_[0-9]+)*(?:-[0-9]+)?' % _OWNER, re.I)
_VOICE = re.compile(r'(?:[a-z]{2,3}(?:[-_][a-z]{2,4})?_)?voice_[\w-]+\.json', re.I)
_BUBBLE = re.compile(r'(?:[a-z]{2,3}(?:[-_][a-z]{2,4})?_)?battlespeechbubbledlg(?:[-_][\w-]+)?\.json', re.I)
_BATTLE_DIRS = {'battlespeechbubbletext', 'battlespeechbubbledlg'}
_STORY_DIRS = {'story', 'stories', 'storydlg', 'storydialogue', 'storytext', 'cutscenes', 'cutscene'}
_EFFECT_DIRS = {'sfx', 'bgm', 'music', 'effects'}
_SCOPE_DIRS = {'custom_sounds', 'custom_limbus_locale', 'motion_appearances', 'custom_appearance'}
_DIALOGUE_COMMAND = re.compile(r'battledialogline\(\s*(Self|id[0-9]+)\s*,([^()]+)\)', re.I)
_SOUND_COMMAND = re.compile(r'playcustomsound\(\s*([^(),]+?)\s*\)', re.I)
_NAMED_BATTLE_SOUND = re.compile(
    r'^(.*?)(?:battle(?:voice)?|combat(?:voice)?|voice[_ -]?battle)[_ -]*[0-9]+$', re.I)


@dataclass(frozen=True)
class Evidence:
    kind: str
    state: str
    scope: tuple
    owner: str = ''
    label: str = ''
    bank: str = ''
    scope_exact: bool = False


@dataclass(frozen=True)
class CommandPair:
    """Static evidence of a co-authored line and clip, without a native event ID."""
    scope: tuple
    owner: str
    category: str
    row_id: str
    timing: str
    text: str
    audio: PurePosixPath


@dataclass
class Scan:
    evidence: set = field(default_factory=set)
    aliases: dict = field(default_factory=lambda: defaultdict(set))
    skill_owners: dict = field(default_factory=lambda: defaultdict(set))
    sounds: dict = field(default_factory=lambda: defaultdict(set))
    unreadable: bool = False
    origin: object = None
    wave_stamp: tuple = None
    wave_digest: bytes = None
    declared_waves: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(set)))
    caption_only: dict = field(default_factory=lambda: defaultdict(dict))
    blocked_waves: set = field(default_factory=set)
    bank_folders: set = field(default_factory=set)
    references: dict = field(default_factory=lambda: defaultdict(dict))
    command_pairs: set = field(default_factory=set)


def _path(value):
    path = PurePosixPath(str(value).replace('\\', '/').casefold())
    if not path.is_absolute() and '..' not in path.parts and ':' not in str(path):
        return path
    return None


def _scope(path):
    return next((path.parts[:i] for i, name in enumerate(path.parts) if name in _SCOPE_DIRS),
                path.parent.parts)


def _key(value):
    return ''.join(c for c in normalize('NFKC', str(value)).casefold() if c.isalnum())


def _owner(value):
    return str(value) if re.fullmatch(_OWNER, str(value)) else ''


# A speaker is the first standalone number. Later numeric segments can be
# three-digit reactions, nested takes or even IDs of other characters.
_EVENT_PARTS = re.compile(
    r'(?:[a-z][a-z0-9]*(?:-[0-9]+)*_)+(%s)(?:_[a-z0-9]+(?:-[0-9]+)*)*' % _OWNER,
    re.ASCII | re.I)


def _event_owner(event):
    match = _EVENT_PARTS.fullmatch(event)
    return match[1] if match else ''


def _voice_form_owner(path):
    """A form filename can veto a different speaker, never grant an audio binding."""
    if subtitle_file(path) == 'voice':
        match = re.search(r'_(%s)[A-Za-z]$' % _OWNER, PurePosixPath(path).stem)
        if match:
            return match[1]
    return ''


def subtitle_file(path):
    """Identify supported locale documents even when they carry a language prefix."""
    path = _path(path)
    if path is None or path.suffix != '.json' or _STORY_DIRS.intersection(path.parts[:-1]):
        return None
    if _VOICE.fullmatch(path.name):
        return 'voice'
    if _BUBBLE.fullmatch(path.name) or _BATTLE_DIRS.intersection(path.parts[:-1]):
        return 'bubble'
    return None


def subtitle_owner(path):
    if subtitle_file(path) == 'voice':
        return _owner(PurePosixPath(path).stem.rsplit('_', 1)[-1])
    return ''


def battle_dialogue(data, path):
    """Yield valid battle event, owner, text triples from a game locale document."""
    rows = data.get('dataList') if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return
    owner = subtitle_owner(path)
    form = _voice_form_owner(path)
    for row in rows:
        if not isinstance(row, dict):
            continue
        event = row.get('id')
        line = row.get('dlg')
        if not isinstance(event, str) or not _BATTLE.fullmatch(event) or not isinstance(line, str):
            continue
        event_owner = _event_owner(event)
        if form and event_owner != form:
            continue
        if not event_owner:
            ids = {part for part in event.split('_') if part == owner or re.fullmatch('[1-9][0-9]{4}', part)}
            if len(ids) == 1:
                event_owner = next(iter(ids))
            elif ids:
                continue
        line = _battle_line(line)
        if line and not (owner and event_owner and owner != event_owner):
            yield event, owner or event_owner, line


def _battle_line(line):
    if not isinstance(line, str):
        return ''
    line = ' '.join(re.sub(r'[\x00-\x1f\x7f]', ' ', line).split())
    if (not any(0xD800 <= ord(char) <= 0xDFFF for char in line)
            and len(line.encode('utf8')) <= 4095):
        return line
    return ''


def _framepack_owner(event):
    if not _BATTLE.fullmatch(event):
        return ''
    match = _FRAMEPACK_BATTLE.fullmatch(event)
    if match:
        return match[1]
    # Extend only battle families that the native dialogue reader accepts.
    if event.lower().startswith(('battle_', 'battleentry_')):
        return _event_owner(event)
    return ''


def _reference(scan, scope, owner, event, text, priority):
    """Store at most one winning line or a conflict per scoped battle event."""
    if not owner or not isinstance(event, str) or _framepack_owner(event) != owner:
        return
    line = _battle_line(text)
    if not line:
        return
    bucket = scan.references[scope, owner]
    key = event.casefold()
    previous = bucket.get(key)
    if previous is None or priority > previous[0]:
        bucket[key] = (priority, line)
    elif priority == previous[0] and previous[1] != line:
        bucket[key] = (priority, '')


def _locale_references(scan, scope, path, data, declared=None):
    kind = subtitle_file(path)
    if not kind or _EFFECT_DIRS.intersection(path.parts[:-1]):
        return
    owner_hint = subtitle_owner(str(path)) or _voice_form_owner(str(path))
    if declared is None:
        path = path.relative_to(PurePosixPath(*scope, 'custom_limbus_locale'))
    chinese = {'zh', 'cn', 'zh-cn', 'zh-hans', 'chs', 'schinese'}
    local = any(p.replace('_','-') in chinese for p in path.parts[:-1])
    local |= bool(re.match(r'^(?:zh(?:[-_](?:cn|hans))?|cn|chs)_(?:voice_|battlespeechbubbledlg)',path.name))
    priority = (3 if local else 1) + (kind == 'bubble')
    rows = data.get('dataList')
    pairs = ((r.get('id'), r) for r in rows if isinstance(r, dict)) if isinstance(rows, list) else data.items()
    for event, row in pairs:
        if not isinstance(event, str) or not isinstance(row, dict) or row.get('id') != event:
            continue
        owner = _framepack_owner(event)
        if not owner or (declared and declared != owner) or (owner_hint and owner_hint != owner):
            continue
        _reference(scan, scope, owner, event, row.get('dlg'), priority)
        # Publishing captions without a voice is opt-in. Ordinary subtitles
        # remain references and must never silently take over a battle event.
        if (kind == 'bubble' and local and data.get('mosBattleCaptions') is True
                and owner == _owner(data.get('personalityId'))):
            pairs = scan.caption_only[scope, owner]
            key, text = event.casefold(), _battle_line(row.get('dlg'))
            if pairs.setdefault(key, text) != text:
                pairs[key] = ''


def _remember_wave(scan, path, owner, event, ref, items):
    # Only an author's explicit speaker + event + relative file constitutes a mapping.
    scope = _scope(path)
    if (path.parts[len(scope)] != 'custom_sounds' or _framepack_owner(event) != owner
            or _SCOPE_DIRS.intersection(path.parts[len(scope)+1:-1])
            or (_STORY_DIRS | _EFFECT_DIRS).intersection(path.parts[:-1])):
        return
    key = event.casefold()
    bucket = scan.declared_waves[scope, owner]
    if (ref is None or ref.suffix != '.wav' or _scope(ref) != scope or ref not in items
            or set(ref.parts[len(scope)+1:-1]).intersection(_SCOPE_DIRS)):
        bucket[key].add(None)
    else:
        bucket[key].add(ref)


def _wave_stamp(path):
    st = path.stat()
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _wave_digest(archive):
    """Hash the open archive, not a reopened path or a timestamp."""
    import hashlib
    stream = archive.fp
    position = stream.tell()
    digest = hashlib.sha256()
    try:
        stream.seek(0)
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    finally:
        stream.seek(position)
    return digest.digest()


def _bound_looks(root):
    from framepack_dialogue import plain_file
    banks = root/'Assets/ImportedVoices/bindings.tsv'
    bound = set()
    try:
        if banks.exists() or banks.is_symlink():
            if not plain_file(banks) or banks.stat().st_size > _MAX_JSON:
                return
            bound = {line.partition('\t')[0] for line in banks.read_text('ascii').splitlines()}
    except (OSError, UnicodeError):
        return
    return bound


def declared_publication(record, data, audio, root, path, old, locator, location, model):
    """With the save lock held, keep a pre-existing exact mapping when a bank takes priority."""
    from framepack_dialogue import parse_manifest, read_manifest, plain_file, content_hash
    held = record.get('_held_waves')
    if not held:
        bound = _bound_looks(root)
        if bound is not None and record['look'] not in bound:
            return data, audio
        held = data, audio
    entry = record['entry']
    cfg = locator.with_suffix('.cfg')
    bundle = path.parent/model
    if (not old or old.get('private_declaration') != entry['private_declaration']
            or not plain_file(path) or not plain_file(locator) or locator.read_bytes() != location
            or not plain_file(cfg) or cfg.read_bytes().splitlines()[3:4] != [model.encode('ascii')]
            or not plain_file(bundle) or content_hash(bundle) != bundle.stem):
        return b'', {}
    # Never carry a previous author's row through a changed or absent declaration.
    prior = {(s, k, wav) for s, k, wav, _ in read_manifest(path) if wav}
    rows, files = [], {}
    for s, k, wav, _ in parse_manifest(held[0]):
        if (s, k, wav) in prior:
            rows.append(f'{s}\t{k}\t{wav}\t\n')
            files[wav] = held[1][wav]
    return ''.join(rows).encode('ascii'), files


def _stage_declared(scan, matches, stage, root, companion):
    """Only explicit primary archive declarations may supply per-look audio."""
    import hashlib
    import tempfile
    from pathlib import Path
    from framepack_dialogue import MAX_WAV, _checked_wav
    if not (scan.declared_waves or scan.caption_only) or scan.origin is None or scan.wave_stamp is None:
        return
    bound = _bound_looks(root)
    eligible, text_only = [], []
    for group, records in matches.items():
        if len(records) != 1 or group[0] in scan.blocked_waves:
            continue
        record, = records
        if 'framepack_dialogue' in record or record.get('builtin'):
            continue
        hold = (companion or bound is None or record.get('look') in bound
                or any(p[:len(group[0])] == group[0] for p in scan.bank_folders)
                or (record.get('policy') or {}).get('voice') is not None)
        events = scan.declared_waves.get(group)
        if not events:
            if hold or scan.unreadable or group not in scan.caption_only:
                continue
            refs = scan.references.get(group, {})
            captions = scan.caption_only[group]
            if len(captions) > 2048:
                raise ValueError('单个外观气泡超过 2048 条')
            rows = [f'{group[1]}\t{k}\t\t{v}\n' for k,v in sorted(captions.items())
                    if v and refs.get(k, (None, ''))[1] == v]
            if rows:
                from framepack_dialogue import MAX_MANIFEST
                payload = ''.join(rows).encode('utf8')
                if len(payload) > MAX_MANIFEST:
                    raise ValueError('外观气泡映射超过 2 MiB')
                text_only.append((record, payload))
            continue
        if len(events) > 2048:
            raise ValueError('单个外观声明的独立录音事件超过 2048 条，请检查语音清单')
        eligible.append((record, group[1], events, hold))
    if not eligible and not text_only:
        return
    if scan.wave_stamp != _wave_stamp(scan.origin):
        raise ValueError('导入期间压缩包已更改，请重新选择原包')
    directory = Path(tempfile.mkdtemp(prefix='declared-voices-', dir=stage))
    with ZipFile(scan.origin) as z:
        if _wave_digest(z) != scan.wave_digest:
            raise ValueError('导入期间语音来源发生变化，请重新选择原包')
        for record, payload in text_only:
            record['framepack_dialogue'] = (payload, {})
        files = {}
        for info in z.infolist():
            name = _path(info.filename)
            if name and not info.is_dir() and name.suffix == '.wav':
                files[name] = info if name not in files else None
        checked = {}
        remaining = 256 * 1024**2

        def clip(ref):
            nonlocal remaining
            if ref in checked:
                return checked[ref]
            checked[ref] = None
            info = files.get(ref)
            if info is None or not 44 <= info.file_size <= MAX_WAV:
                return None
            remaining -= info.file_size
            if remaining < 0:
                raise ValueError('本次导入声明的独立录音超过 256 MiB，请分包导入')
            try:
                data = _checked_wav(z.read(info), require_signal=True, normalize=True)
            except (OSError, BadZipFile, RuntimeError, NotImplementedError, ValueError):
                return None
            if data is not None:
                filename = hashlib.sha256(data).hexdigest()+'.wav'
                dest = directory/filename
                if not dest.exists():
                    dest.write_bytes(data)
                checked[ref] = filename
            return checked[ref]

        for record, owner, events, hold in eligible:
            rows, audio = [], {}
            for key, refs in sorted(events.items()):
                if None in refs:
                    continue
                names = {clip(ref) for ref in refs}
                if len(names) == 1 and None not in names:
                    filename, = names
                    rows.append(f'{owner}\t{key}\t{filename}\t\n')
                    audio[filename] = directory/filename
            if rows:
                record['_author_waves'] = True
                record['_held_waves' if hold else 'framepack_dialogue'] = (''.join(rows).encode('ascii'), audio)
    if scan.wave_stamp != _wave_stamp(scan.origin):
        raise ValueError('导入期间压缩包已更改，请重新选择原包')


def assign_references(scan, records, archive, source, *, stage=None, data_root=None, companion=False):
    """Only bind to a unique author declaration in the primary model archive."""
    from pathlib import Path
    if getattr(scan, 'origin', None) != Path(archive).resolve():
        return
    matches = defaultdict(list)
    for record in records:
        entry = record.get('entry', {})
        decl = entry.get('private_declaration') or {}
        root = _path(decl['root']) if isinstance(decl.get('root'), str) else None
        owner = _owner(decl.get('personality'))
        if owner and root is not None and decl.get('source') == source.casefold():
            matches[root.parts, owner].append(record)
    for scope, entries in matches.items():
        if len(entries) != 1:
            continue
        values = scan.references.get(scope, {})
        lines = {key: text for key, (_, text) in sorted(values.items()) if text}
        if lines and len(lines) <= 2048 and len(json.dumps(lines, ensure_ascii=False).encode()) <= 512*1024:
            entries[0]['entry']['dialogue_references'] = lines
    if stage is not None and data_root is not None:
        _stage_declared(scan, matches, stage, data_root, companion)


def _scan_framepack(archive, skin, scan):
    voice_dir = _path(skin.voice_dir) if skin.voice_dir else None
    locale_dir = _path(skin.locale_exclusive_dir) if skin.locale_exclusive_dir else None
    scope = _path(skin.package_root).parts
    owner = skin.personality
    from framepack_manifest import _unique_keys
    lines = defaultdict(set)
    for name, info in skin.members.items():
        path = PurePosixPath(name)
        if (voice_dir is not None and path.is_relative_to(voice_dir) and path.suffix == '.wav'
                and _framepack_owner(path.stem) == owner):
            try:
                valid = _audio_valid(archive, info, path)
            except (BadZipFile, OSError, RuntimeError, NotImplementedError):
                valid = False
            scan.evidence.add(Evidence('voice', 'found' if valid else 'unknown', scope, owner, scope_exact=True))
        if (locale_dir is None or not path.is_relative_to(locale_dir)
                or not subtitle_file(path)):
            continue
        try:
            data = json.loads(archive.read(info), object_pairs_hook=_unique_keys) if info.file_size <= _MAX_JSON else None
        except (BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError, RecursionError):
            data = None
        if not isinstance(data, dict):
            scan.evidence.add(Evidence('bubble', 'unknown', scope, owner, scope_exact=True))
            continue
        _locale_references(scan, scope, path.relative_to(locale_dir), data, owner)
        if (not _BATTLE_DIRS.intersection(path.relative_to(locale_dir).parts[:-1])
                or subtitle_file(path) != 'bubble'):
            continue
        rows = data.get('dataList')
        entries = ((row.get('id'), row) for row in rows if isinstance(row, dict)) if isinstance(rows, list) else data.items()
        for event, row in entries:
            if (isinstance(event, str) and isinstance(row, dict) and row.get('id') == event
                    and _framepack_owner(event) == owner):
                line = _battle_line(row.get('dlg'))
                if line:
                    lines[event.casefold()].add(line)
    if lines:
        state = 'found' if any(len(choices) == 1 for choices in lines.values()) else 'unknown'
        scan.evidence.add(Evidence('bubble', state, scope, owner, scope_exact=True))


def _audio_valid(archive, info, path):
    if info.file_size < 12:
        return False
    if path.suffix == '.wav':
        from framepack_dialogue import MAX_WAV, _valid_wav
        if info.file_size > MAX_WAV:
            return False
        return _valid_wav(archive.read(info), require_signal=True, scan=True)
    with archive.open(info) as stream:
        head = stream.read(64)
    return (head.startswith((b'OggS', b'fLaC', b'ID3'))
            or (path.suffix == '.mp3' and head[0] == 255 and head[1] & 224 == 224)
            or (path.suffix == '.m4a' and head[4:8] == b'ftyp'))


def _root_aliases(scan, path, data):
    if not data or 'custom_limbus_data' not in path.parts:
        return
    index = path.parts.index('custom_limbus_data')
    if path.parts[index + 1:index + 2] != ('personality',):
        return
    rows = data.get('list')
    if not isinstance(rows, list):
        return
    for row in rows:
        if not isinstance(row, dict):
            continue
        owner = _owner(row.get('id'))
        appearance = row.get('appearance', '')
        if owner and isinstance(appearance, str):
            parts = re.sub(r'^!(?:motions|custom)_', '', appearance, flags=re.I).split('_')
            aliases = {_key(path.stem), _key(parts[0])} - {''}
            scope = path.parts[:index]
            scan.aliases[scope, owner].update(aliases)
            ids = set()
            for key in ('attributeList', 'skillIdList', 'defenseSkillIDList'):
                values = row.get(key)
                if isinstance(values, list):
                    ids.update(str(x.get('skillId') if isinstance(x, dict) else x) for x in values)
            for skill in ids:
                if skill.isascii() and skill.isdecimal():
                    scan.skill_owners[scope, skill].add(owner)


def _sound_reference(base, value):
    path = _path(value) if isinstance(value, str) else None
    if path is not None and path.suffix in AUDIO_EXTENSIONS:
        candidate = base / path
        if not _EFFECT_DIRS.intersection(path.parts[:-1]) and not _STORY_DIRS.intersection(path.parts[:-1]):
            return candidate
    return None


def _add_audio(archive, items, scan, path, ref, *, owner='', label='', exact=False):
    if ref is None or ref not in items:
        return False
    try:
        valid = _audio_valid(archive, items[ref], ref)
    except (OSError, BadZipFile, RuntimeError, NotImplementedError):
        valid = False
    scan.evidence.add(Evidence('voice', 'found' if valid else 'unknown', _scope(path), owner, label, scope_exact=exact))
    return valid


def _audio_manifest(archive, items, scan, path, data, mapped):
    rows = data.get('lines')
    manifest_owner = _owner(data.get('personalityId'))
    if manifest_owner and isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                continue
            ref = _sound_reference(path.parent, row.get('file'))
            if ref is not None:
                mapped.add(ref)
            event = row.get('voiceId')
            if not isinstance(event, str) or not _BATTLE.fullmatch(event):
                continue
            owner = _event_owner(event)
            if owner and owner != manifest_owner:
                continue
            if row.get('file'):
                _remember_wave(scan, path, manifest_owner, event, ref, items)
            _add_audio(archive, items, scan, path, ref, owner=manifest_owner, exact=True)
            if isinstance(row.get('text'), str) and row['text'].strip():
                scope = _scope(path)
                if path.parts[len(scope)] == 'custom_sounds' and not (_STORY_DIRS | _EFFECT_DIRS).intersection(path.parts[:-1]):
                    _reference(scan, scope, manifest_owner, event, row['text'], 0)
                scan.evidence.add(Evidence('bubble', 'text_only', scope, manifest_owner, scope_exact=True))
    if path.name != 'audio.json' or not isinstance(data.get('sounds'), list):
        return
    for row in data['sounds']:
        if not isinstance(row, dict) or str(row.get('soundType')).casefold() != 'voice':
            continue
        ref = _sound_reference(path.parent, row.get('file'))
        name = row.get('name')
        if ref is not None and isinstance(name, str):
            scan.sounds[_scope(path), name.casefold()].add(ref)
            role = _NAMED_BATTLE_SOUND.fullmatch(name)
            if role:
                _add_audio(archive, items, scan, path, ref, label=_key(role[1]))


def _rows(data):
    rows = data.get('list')
    if isinstance(rows, list):
        yield from (row for row in rows if isinstance(row, dict))


def _passive_owners(scan, declarations):
    owners = defaultdict(set)
    for scope, data in declarations:
        for row in _rows(data):
            owner = _owner(row.get('personalityID'))
            battle = row.get('battlePassiveList')
            if (scope, owner) not in scan.aliases or not isinstance(battle, list):
                continue
            for level in battle:
                if not isinstance(level, dict) or not isinstance(level.get('passiveIDList'), list):
                    continue
                for value in level['passiveIDList']:
                    row_id = str(value)
                    if row_id.isascii() and row_id.isdecimal():
                        owners[scope, row_id].add(owner)
    return owners


def _script_strings(row, category):
    if category == 'passive':
        values = row.get('requireIDList')
        if isinstance(values, list):
            yield from (value for value in values if isinstance(value, str))
        return
    pending = [row]
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(node)
        elif isinstance(node, dict):
            script = node.get('scriptName')
            if isinstance(script, str):
                yield script
            pending.extend(node.values())


def _script_actions(script):
    """Split top-level Modular commands, keeping delimiters within arguments."""
    if not script.casefold().startswith('modular/timing:'):
        return ()
    parts = []
    start = len('Modular/TIMING:')
    depth = 0
    for i in range(start, len(script)):
        char = script[i]
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth < 0:
                return ()
        elif not depth and char in '/:':
            parts.append(script[start:i].strip())
            start = i + 1
    if depth:
        return ()
    parts.append(script[start:].strip())
    return parts if parts[0] else ()


def _command_dialogue(archive, items, scan, scope, category, row_id, row, owners):
    aliases = {uid: names for (root, uid), names in scan.aliases.items() if root == scope}
    for script in _script_strings(row, category):
        parts = _script_actions(script)
        if not parts:
            continue
        timing, *actions = parts
        lines = [match.groups() for action in actions if (match := _DIALOGUE_COMMAND.fullmatch(action))]
        sounds = [match[1] for action in actions if (match := _SOUND_COMMAND.fullmatch(action))]
        spoken = []
        for speaker, text in lines:
            targets = owners if speaker.casefold() == 'self' else {_owner(speaker[2:])} & aliases.keys()
            line = _battle_line(text)
            if len(targets) == 1 and line.strip('_ '):
                uid = next(iter(targets))
                spoken.append((uid, line))
                scan.evidence.add(Evidence('bubble', 'found', scope, uid, scope_exact=True))
        speakers = {uid for uid, _ in spoken}
        for name in sounds:
            refs = scan.sounds.get((scope, name.casefold()), ())
            if len(refs) != 1:
                continue
            ref, = refs
            role = _NAMED_BATTLE_SOUND.fullmatch(name)
            named = {uid for uid, names in aliases.items() if role and _key(role[1]) in names}
            # A voice with independent naming evidence can belong to an ally, but
            # ambiguous explicit targets must not fall back to the skill author.
            candidates = named or (speakers if lines else owners)
            if len(candidates) != 1:
                continue
            owner, = candidates
            valid = _add_audio(archive, items, scan, ref, ref, owner=owner, exact=True)
            if valid and len(lines) == len(spoken) == len(sounds) == 1 and spoken[0][0] == owner:
                scan.command_pairs.add(CommandPair(scope, owner, category, row_id, timing, spoken[0][1], ref))


def _scan_bank(archive, info, path, scan):
    from shutil import copyfileobj
    from pathlib import Path
    from bank_evidence import _read_bank, _ERRORS, probe_targets
    from model_workspace import model_tempdir

    original = PurePosixPath(info.filename.replace('\\', '/')).name
    if (not 12 <= info.file_size <= 1024**3 or not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.assets)?\.bank', original, re.I)
            or path.name.startswith('master.')):
        return
    with archive.open(info) as stream:
        header = stream.read(12)
        if (header[:4], header[8:]) != (b'RIFF', b'FEV '):
            return
        with model_tempdir(prefix='mos-dialogue-bank-') as folder:
            bank = Path(folder) / original
            with bank.open('wb') as out:
                out.write(header)
                copyfileobj(stream, out, 1024*1024)
            try:
                events, audio, clips = _read_bank(bank, times=True)
            except _ERRORS:
                return
            battle = {_event_owner(name.decode('ascii', errors='ignore')) for name in clips
                      if _BATTLE.fullmatch(name.decode('ascii', errors='ignore'))}
            owners = (battle - {''}) & probe_targets(bank.parent, [bank.name])
            for owner in owners:
                scan.evidence.add(Evidence('voice', 'found', _scope(path), owner, bank=path.name))
            if battle and not owners:
                scan.evidence.add(Evidence('voice', 'unassigned', _scope(path), bank=path.name))
            elif not battle and events:
                # An explicitly declared bank can carry audio in its companion asset bank.
                scan.evidence.add(Evidence('voice', 'unknown', _scope(path), bank=path.name))


def scan_archive(zip_path):
    """Build a reusable index from a normalized archive."""
    from pathlib import Path
    from framepack_manifest import _unique_keys
    scan = Scan(origin=Path(zip_path).resolve() if isinstance(zip_path, (str, Path)) else None)
    if scan.origin is not None:
        try:
            scan.wave_stamp = _wave_stamp(scan.origin)
        except OSError:
            scan.unreadable = True
            return scan
    mapped = set()
    passive_declarations = []
    dialogue_rows = defaultdict(list)
    try:
        with ZipFile(zip_path) as archive:
            from framepack_manifest import read_framepacks

            framepacks = read_framepacks(archive)
            framepack_members = {name for skin in framepacks for name in skin.members}
            for skin in framepacks:
                _scan_framepack(archive, skin, scan)
            grouped = defaultdict(list)
            for info in archive.infolist():
                path = _path(info.filename)
                if path is not None and str(path) not in framepack_members and not info.is_dir():
                    grouped[path].append(info)
            if scan.wave_stamp and any(p.suffix == '.json' and 'custom_sounds' in p.parts for p in grouped):
                scan.wave_digest = _wave_digest(archive)
            for path, infos in grouped.items():
                if path.suffix == '.bank':
                    scan.bank_folders.add(path.parent.parts)
                if len(infos) > 1 and path.suffix == '.json' and 'custom_sounds' in path.parts:
                    scan.blocked_waves.add(_scope(path))
            items = {path: infos[0] for path, infos in grouped.items() if len(infos) == 1}
            scan.unreadable = any(len(infos) > 1 and (subtitle_file(path) or path.suffix in AUDIO_EXTENSIONS)
                                  for path, infos in grouped.items())
            for path, info in items.items():
                if path.suffix != '.json':
                    continue
                subtitle = subtitle_file(path)
                sound = 'custom_sounds' in path.parts[:-1]
                scope = path.parts[:path.parts.index('custom_limbus_data')] if 'custom_limbus_data' in path.parts else ()
                category = path.parts[len(scope)+1:-1] if path.parts[len(scope)] == 'custom_limbus_data' else ()
                category = category[0] if category else ''
                if not (subtitle or sound or category in ('personality', 'personality-passive', 'skill', 'passive')):
                    continue
                try:
                    data = json.loads(archive.read(info), object_pairs_hook=_unique_keys) if info.file_size <= _MAX_JSON else None
                except (BadZipFile, ValueError, OSError, RuntimeError, NotImplementedError, RecursionError):
                    data = None
                if not isinstance(data, dict):
                    if subtitle:
                        scan.evidence.add(Evidence('bubble', 'unknown', _scope(path), subtitle_owner(str(path))))
                    continue
                if subtitle:
                    scope = _scope(path)
                    if path.parts[len(scope)] == 'custom_limbus_locale':
                        _locale_references(scan, scope, path, data)
                    for _, owner, _ in battle_dialogue(data, str(path)):
                        scan.evidence.add(Evidence('bubble', 'found', _scope(path), owner))
                if category == 'personality':
                    _root_aliases(scan, path, data)
                if sound:
                    _audio_manifest(archive, items, scan, path, data, mapped)
                if category == 'personality-passive':
                    passive_declarations.append((scope, data))
                elif category in ('skill', 'passive'):
                    for row in _rows(data):
                        dialogue_rows[scope, category, str(row.get('id'))].append(row)
            if scan.caption_only and scan.wave_stamp and scan.wave_digest is None:
                scan.wave_digest = _wave_digest(archive)
            passive_owners = _passive_owners(scan, passive_declarations)
            for (scope, category, row_id), rows in dialogue_rows.items():
                owners = (scan.skill_owners if category == 'skill' else passive_owners).get((scope, row_id))
                if owners and len(rows) == 1:
                    _command_dialogue(archive, items, scan, scope, category, row_id, rows[0], owners)
            for path, info in items.items():
                if (_STORY_DIRS | _EFFECT_DIRS).intersection(path.parts[:-1]):
                    continue
                if path.suffix == '.bank':
                    _scan_bank(archive, info, path, scan)
                elif path.suffix in AUDIO_EXTENSIONS and 'custom_sounds' in path.parts[:-1] and path not in mapped:
                    event = path.stem
                    match = re.fullmatch(r'(?:voice[_ -]?)?(.*?)battle(?:voice)?[_ -]*[0-9]+', event)
                    owner = _event_owner(event) if _BATTLE.fullmatch(event) else ''
                    voice_dir = 'voice' in path.parts[:-1] or 'voices' in path.parts[:-1]
                    if owner or match and (voice_dir or event.startswith('voice_')):
                        _add_audio(archive, items, scan, path, path, owner=owner,
                                   label=_key(match[1]) if match else '')
                    elif voice_dir and event.startswith('voice_'):
                        try:
                            if _audio_valid(archive, info, path):
                                scan.evidence.add(Evidence('voice', 'unassigned', _scope(path)))
                        except (BadZipFile, RuntimeError, OSError, NotImplementedError):
                            scan.evidence.add(Evidence('voice', 'unknown', _scope(path)))
    except (OSError, BadZipFile, RuntimeError, NotImplementedError):
        scan.unreadable = True
        scan.wave_stamp = None
    return scan


def _record_info(record):
    private = record.get('entry', {}).get('private_declaration') or {}
    voice = (record.get('policy') or {}).get('voice') or {}
    # A private appearance's replacement target is a different owner's identity.
    fallback = '' if private else _owner(str(record.get('asset', '')).rpartition('/')[2].split('_')[0])
    owners = {_owner(private.get('personality')), _owner(voice.get('owner')), fallback} - {''}
    path = _path(private.get('root', ''))
    return path.parts if path is not None else (), owners, voice.get('bank', '').casefold()


def for_record(scan, record, records=None):
    """Report evidence for one author appearance by declaration, scope and event owner."""
    records = tuple(records) if records is not None else (record,)
    scope, owners, bank = _record_info(record)
    status = dict.fromkeys(('voice', 'bubble'), 'unknown' if scan.unreadable else 'none')
    priority = {'none': 0, 'unknown': 1, 'unassigned': 2, 'text_only': 3, 'found': 4}
    for item in scan.evidence:
        if (item.scope_exact or scope and item.scope) and item.scope != scope:
            continue
        if item.owner:
            if item.owner not in owners:
                continue
            state = item.state
        elif item.label:
            candidates = set().union(*(names for (root, uid), names in scan.aliases.items()
                                       if root == item.scope and uid in owners))
            candidates.update(_key(record.get(key, '')) for key in ('name', 'legacy_name'))
            declared = {uid for (root, uid), names in scan.aliases.items()
                        if root == item.scope and item.label in names}
            if declared and not declared.intersection(owners):
                continue
            if len(declared) > 1 or item.label not in candidates:
                state = 'unassigned'
            else:
                state = item.state
        elif item.bank and item.bank == bank and item.state == 'unknown':
            state = 'unknown'
        elif item.state == 'found':
            local = [other for other in records if _record_info(other)[0] == item.scope]
            declared = [uid for (root, uid) in scan.aliases if root == item.scope]
            state = ('found' if len(declared) == 1 and declared[0] in owners and local == [record]
                     and not item.bank else 'unassigned')
        else:
            state = item.state
        if priority[state] > priority[status[item.kind]]:
            status[item.kind] = state
    return status
