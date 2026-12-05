"""Materialize the bundled Unity player once under the workbench data root."""
import errno
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import tempfile
from uuid import uuid4
from zipfile import ZipFile

from file_lock import FileLock, LockCancelled


PLAYER = 'MirrorPreview.exe'
COMPONENTS = '技能演示/运行组件'
ARCHIVE = 'Unity播放器.zip'
INDEX = 'Unity播放器清单.json'


def _check(cancel):
    if cancel is not None and cancel.is_set():
        raise LockCancelled()


def digest(path, cancel=None):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            _check(cancel)
            result.update(chunk)
    return result.hexdigest()


def supported(addon):
    source = Path(addon) / COMPONENTS
    return (source / INDEX).is_file() and (source / ARCHIVE).is_file()


def _safe(name):
    path = PurePosixPath(name)
    return (str(path) == name and bool(path.parts) and not path.is_absolute()
            and all(part != '..' and not any(c in part for c in '\\:') and
                    not part.endswith((' ', '.')) and not PureWindowsPath(part).is_reserved()
                    for part in path.parts))


def _ready(root, files, identity, cancel):
    try:
        return ((root / 'complete').read_text(encoding='ascii') == identity
                and all(not (root / name).is_symlink() and (root / name).stat().st_size == entry['size']
                        and digest(root / name, cancel) == entry['sha256'] for name, entry in files.items()))
    except (OSError, UnicodeError):
        return False


def _generation(name, identity):
    suffix = name[len(identity) + 1:]
    return (name.startswith(identity + '-') and len(suffix) == 32
            and all(c in '0123456789abcdef' for c in suffix))


def _publish_pointer(pointer, generation):
    if pointer.is_dir():
        # Preserve the occupying directory. Readers can verify the generation directly.
        return
    pending = pointer.with_name(generation.name + '.pointer-' + uuid4().hex)
    try:
        pending.write_text(generation.name, encoding='ascii')
        pending.replace(pointer)
    finally:
        pending.unlink(missing_ok=True)


def materialize(addon, data, cancel):
    try:
        return _materialize(addon, data, cancel)
    except LockCancelled:
        return None


def _materialize(addon, data, cancel):
    _check(cancel)
    source = Path(addon) / COMPONENTS
    index_bytes = (source / INDEX).read_bytes()
    index = json.loads(index_bytes)
    files = index['files']
    if (index.get('schema') != 1 or not isinstance(files, dict) or PLAYER not in files
            or 'UnityPlayer.dll' not in files or not any(name.startswith('MirrorPreview_Data/') for name in files)
            or len({name.casefold() for name in files}) != len(files)
            or any(name.casefold() == 'complete' or not _safe(name) for name in files)):
        raise ValueError('Unity 播放器清单无效')
    identity = hashlib.sha256(index_bytes).hexdigest()
    root = Path(data) / '技能演示缓存/播放器'
    root.mkdir(parents=True, exist_ok=True)
    pointer = root / (identity + '.current')
    with FileLock(root / 'materialize.lock', timeout=60, cancel=cancel):
        try:
            previous = pointer.read_text(encoding='ascii')
        except (OSError, UnicodeError):
            previous = ''
        if _generation(previous, identity):
            candidate = root / previous
            if _ready(candidate, files, identity, cancel):
                return candidate / PLAYER
        if _ready(root / identity, files, identity, cancel):
            return root / identity / PLAYER
        for candidate in sorted(root.glob(identity + '-*')):
            _check(cancel)
            if candidate.name != previous and _generation(candidate.name, identity) and _ready(candidate, files, identity, cancel):
                _publish_pointer(pointer, candidate)
                return candidate / PLAYER
        # Only the process holding this lock can create an incomplete staging tree.
        for stage in root.glob('.unpack-*'):
            if stage.is_dir() and not stage.is_symlink():
                shutil.rmtree(stage)
        required = sum(item['size'] for item in files.values())
        if shutil.disk_usage(root).free < required + 8 * 1024**2:
            raise ValueError('技能演示缓存所在磁盘空间不足，无法释放 Unity 播放器')
        archive = source / ARCHIVE
        if digest(archive, cancel) != index['archive']:
            raise ValueError('Unity 播放器压缩包校验失败')
        temp = Path(tempfile.mkdtemp(prefix='.unpack-', dir=root))
        try:
            with ZipFile(archive) as zipped:
                members = zipped.infolist()
                if len(members) != len(files) or {member.filename for member in members} != files.keys():
                    raise ValueError('Unity 播放器压缩包成员与清单不一致')
                for member in members:
                    _check(cancel)
                    name = member.filename
                    entry = files[name]
                    if member.file_size != entry['size']:
                        raise ValueError('Unity 播放器文件大小校验失败')
                    out = temp / name
                    out.parent.mkdir(parents=True, exist_ok=True)
                    written = hashlib.sha256()
                    with zipped.open(member) as incoming, out.open('xb') as outgoing:
                        for chunk in iter(lambda: incoming.read(1024 * 1024), b''):
                            _check(cancel)
                            outgoing.write(chunk)
                            written.update(chunk)
                    if written.hexdigest() != entry['sha256']:
                        raise ValueError('Unity 播放器文件校验失败')
            _check(cancel)
            (temp / 'complete').write_text(identity, encoding='ascii')
            # The returned path is an immutable generation. Repair publishes a
            # different path, so even a process holding the former one is safe.
            final = root / (identity + '-' + uuid4().hex)
            temp.rename(final)
            _publish_pointer(pointer, final)
        except OSError as exc:
            if exc.errno == errno.ENOSPC or getattr(exc, 'winerror', None) == 112:
                raise ValueError('技能演示缓存所在磁盘空间不足，无法释放 Unity 播放器') from exc
            raise
        finally:
            if temp.exists():
                shutil.rmtree(temp)
    return final / PLAYER
