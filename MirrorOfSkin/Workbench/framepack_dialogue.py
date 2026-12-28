"""Read and publish battle dialogue from a declared Mod Spec v2 skin."""
from collections import defaultdict
import hashlib
import json
from pathlib import PurePosixPath
import re
import stat
import struct
from zipfile import BadZipFile

from appearance_dialogue import _BATTLE_DIRS, _battle_line, _framepack_owner, _path, subtitle_file
from framepack_manifest import _unique_keys
from import_packages import DIRECTORY, _plain_directory, _safe_name


MAX_WAV = 16 * 1024**2
MAX_MANIFEST = 2 * 1024**2
MAX_LOCALE = 16 * 1024**2
WAV_NAME = re.compile(r'[0-9a-f]{64}\.wav')
LOOK = re.compile(r'WBImp_[0-9a-f]{24}')
MANIFEST_NAME = re.compile(LOOK.pattern + r'\.voice\.tsv')
BUNDLE_NAME = re.compile(r'[0-9a-f]{64}\.bundle')
_READ_ERRORS = (BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError, RecursionError)


def _valid_wav(data, *, require_signal=False, scan=False):
    """Discovery accepts only audio that can actually be staged. Installed files stay strict."""
    return _checked_wav(data, require_signal=require_signal, normalize=scan) is not None


def _checked_wav(data, *, require_signal, normalize):
    """Return publishable bytes, or None. Preserve samples and all unrelated RIFF chunks."""
    if (not 44 <= len(data) <= MAX_WAV or data[:4] != b'RIFF' or data[8:12] != b'WAVE'
            or int.from_bytes(data[4:8], 'little') != len(data) - 8):
        return None
    offset, alignment, sample_size = 12, 0, 0
    extended = None
    pad = False
    while offset + 8 <= len(data):
        kind, size = struct.unpack_from('<4sI', data, offset)
        offset += 8
        if offset + size > len(data):
            return None
        if kind == b'fmt ':
            if size < 16 or alignment:
                return None
            encoding, channels, rate, byte_rate, alignment, bits = struct.unpack_from('<HHIIHH', data, offset)
            if encoding == 0xfffe:
                # Only losslessly representable full-width PCM / float and standard speaker order.
                if not normalize or size != 40:
                    return None
                extra, valid, mask, encoding = struct.unpack_from('<HHII', data, offset + 16)
                if (extra != 22 or valid != bits or mask not in (0, 4 if channels == 1 else 3)
                        or data[offset+28:offset+40] != bytes.fromhex('00001000800000aa00389b71')):
                    return None
                extended = offset
            valid_format = (encoding == 1 and bits in (8, 16, 24, 32)) or (encoding == 3 and bits == 32)
            if (not valid_format or channels not in (1, 2) or not 8000 <= rate <= 192000
                    or alignment != channels * (bits // 8) or byte_rate != alignment * rate):
                return None
        elif kind == b'data':
            if sample_size or not size or not alignment or size % alignment:
                return None
            sample_size = size
            sample_start = offset
            if normalize and size & 1 and offset + size == len(data):
                pad = True
                offset += size
                break
        offset += size + (size & 1)
    if offset != len(data) or not sample_size:
        return None
    if require_signal:
        if encoding == 3:
            import math
            samples = memoryview(data)[sample_start:sample_start+sample_size].cast('f')
            if not all(map(math.isfinite, samples)) or not any(samples):
                return None
        else:
            zero = 128 if bits == 8 else 0
            if data.count(zero, sample_start, sample_start + sample_size) == sample_size:
                return None
    if not extended and not pad:
        return data
    out = bytearray(data)
    if extended:
        out[extended-4:extended+40] = struct.pack('<IH', 16, encoding) + data[extended+2:extended+16]
    if pad:
        out.append(0)
    struct.pack_into('<I', out, 4, len(out) - 8)
    return bytes(out)


def _subtitle_rows(data):
    if isinstance(data, dict):
        rows = data.get('dataList')
        if isinstance(rows, list):
            yield from ((row.get('id'), row) for row in rows if isinstance(row, dict))
        else:
            yield from data.items()


def collect(archive, skin, stage):
    """Stage valid PCM by content hash and serialize only the declared skin's events."""
    voice = _path(skin.voice_dir) if skin.voice_dir else None
    locale = _path(skin.locale_exclusive_dir) if skin.locale_exclusive_dir else None
    owner = skin.personality
    audio, event_audio = {}, defaultdict(set)
    lines = defaultdict(set)
    for name, info in skin.members.items():
        path = PurePosixPath(name)
        if (voice is not None and path.is_relative_to(voice) and path.suffix == '.wav'
                and _framepack_owner(path.stem) == owner and 0 < info.file_size <= MAX_WAV):
            try:
                data = archive.read(info)
            except _READ_ERRORS:
                continue
            data = _checked_wav(data, require_signal=True, normalize=True)
            if data is not None:
                filename = hashlib.sha256(data).hexdigest() + '.wav'
                event_audio[path.stem].add(filename)
                if filename not in audio:
                    audio[filename] = stage / filename
                    if not audio[filename].exists():
                        audio[filename].write_bytes(data)
        if (locale is None or not path.is_relative_to(locale)
                or not _BATTLE_DIRS.intersection(path.relative_to(locale).parts[:-1])
                or subtitle_file(path) != 'bubble' or not 0 < info.file_size <= MAX_LOCALE):
            continue
        try:
            data = json.loads(archive.read(info), object_pairs_hook=_unique_keys)
        except _READ_ERRORS:
            continue
        for event, row in _subtitle_rows(data):
            if (isinstance(event, str) and isinstance(row, dict) and row.get('id') == event
                    and _framepack_owner(event) == owner):
                line = _battle_line(row.get('dlg'))
                if line:
                    lines[event.casefold()].add(line)
    rows = []
    used_audio = {}
    for event in sorted(event_audio.keys() | lines.keys()):
        filenames, texts = event_audio[event], lines[event]
        filename = next(iter(filenames)) if len(filenames) == 1 else ''
        text = next(iter(texts)) if len(texts) == 1 else ''
        if filename or text:
            rows.append(f'{owner}\t{event}\t{filename}\t{text}\n')
            if filename:
                used_audio[filename] = audio[filename]
    manifest = ''.join(rows).encode('utf8')
    if len(manifest) > MAX_MANIFEST:
        raise ValueError('Mod Spec v2 战斗语音和气泡映射过大：' + skin.label)
    return manifest, used_audio


def plain_file(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISREG(info.st_mode) and not (
        getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def read_manifest(path):
    """Read the package-local protocol without following links or guessing ownership."""
    if not plain_file(path) or path.stat().st_size > MAX_MANIFEST:
        raise ValueError('无效的外观语音映射：' + str(path))
    return parse_manifest(path.read_bytes(), path)


def parse_manifest(raw, path='导入台词'):
    if len(raw) > MAX_MANIFEST:
        raise ValueError('外观台词总量超过 2 MB')
    rows = []
    keys = set()
    for row in raw.decode('utf8').replace('\r\n','\n').split('\n'):
        if not row:
            continue
        owner, event, filename, line = row.split('\t')
        if (not owner or owner != _framepack_owner(event) or event != event.casefold() or event in keys
                or (rows and owner != rows[0][0]) or (filename and not WAV_NAME.fullmatch(filename))
                or (line and _battle_line(line) != line) or not (filename or line)):
            raise ValueError('无效的外观语音映射：' + str(path))
        keys.add(event)
        rows.append((owner, event, filename, line))
    return rows


def audio_names(path):
    return {filename for _, _, filename, _ in read_manifest(path) if filename}


def content_hash(path):
    checksum = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024**2), b''):
            checksum.update(block)
    return checksum.hexdigest()


def obsolete_audio(folder, candidates, *, excluding=()):
    """Find audio that no remaining sidecar in this package refers to."""
    candidates = set(candidates)
    if not candidates:
        return set()
    try:
        for path in folder.glob('*.voice.tsv'):
            if path not in excluding and MANIFEST_NAME.fullmatch(path.name):
                candidates.difference_update(audio_names(path))
        return {folder / name for name in candidates
                if WAV_NAME.fullmatch(name) and plain_file(folder / name)
                and content_hash(folder / name) == name[:-4]}
    except (OSError, ValueError):
        return set()


def supported(addon):
    manifest = json.loads((addon / 'compatibility.json').read_bytes())
    if manifest.get('framepack_dialogue') != 1 or manifest.get('import_package_folders') != 1:
        return False
    dll = 'SinnersNative-v64.dll'
    expected = manifest.get('package_files', {}).get(dll)
    return (manifest.get('dll', dll) == dll and bool(expected) and plain_file(addon / dll)
            and content_hash(addon / dll) == expected)


def _usable_wav(path, *, require_signal=False):
    try:
        if not plain_file(path) or not 44 <= path.stat().st_size <= MAX_WAV:
            return False
        data = path.read_bytes()
        return hashlib.sha256(data).hexdigest() == path.stem and _valid_wav(data, require_signal=require_signal)
    except OSError:
        return False


def installed_states(root, addon):
    """Report connections only for installed resources and a compatible core."""
    try:
        imported = addon / DIRECTORY
        if not _plain_directory(imported) or not supported(addon):
            return {}
        assets = root / 'Assets/ImportedSkins'
        if assets.resolve() != assets.absolute():
            return {}
    except (OSError, ValueError, AttributeError):
        return {}
    statuses = {}
    for loc in assets.glob('WBImp_*.loc'):
        if not LOOK.fullmatch(loc.stem):
            continue
        try:
            if not plain_file(loc):
                continue
            parts = loc.read_text(encoding='utf8').split('/')
            if (len(parts) != 3 or parts[0] != DIRECTORY or not _safe_name(parts[1])
                    or not BUNDLE_NAME.fullmatch(parts[2])):
                continue
            folder = imported / parts[1]
            if not _plain_directory(folder) or not plain_file(folder / parts[2]):
                continue
            rows = read_manifest(folder / (loc.stem + '.voice.tsv'))
            status = {}
            if any(filename and _usable_wav(folder / filename, require_signal=True) for _, _, filename, _ in rows):
                status['voice'] = 'connected'
            if any(line for _, _, _, line in rows):
                status['bubble'] = 'connected'
            if status:
                statuses['story_' + loc.stem] = status
        except (OSError, ValueError):
            continue
    return statuses
