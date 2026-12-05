"""Save the selected full log or sanitized feedback through a local native dialog."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
from threading import Event, Lock, Thread, current_thread
from uuid import uuid4

import _module_paths
import run_log
from python_process_manager import PythonProcessManager


CHUNK = 1024 * 1024
KINDS = ('log', 'feedback')
BUSY = ('choosing', 'writing')
PRIVATE_FIELDS = (r'password|passwd|passphrase|secret|token|api[_ -]?key|authorization|cookie|session[_ -]?id|'
                  r'credentials?|username|email|hostname|(?:access|private)[_ -]?key|密码|令牌|密钥|凭据')
PRIVATE_KEY = re.compile(PRIVATE_FIELDS + r'|(?:absolute|local|install|game|cache|data|addon|home|user)[_ -]?path', re.I)
PRIVATE_ASSIGNMENT = re.compile(
    r'''(?i)(?<![\w.-])([\w.-]{0,64}(?:''' + PRIVATE_FIELDS + r''')[\w.-]{0,64}["']?[ \t]*[:=][ \t]*)'''
    r'''(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|(?:Bearer|Basic)\s+[^\s,;]+|[^\r\n]*)'''
)
PRIVATE_TEXT = re.compile(
    r'''(?i)(?:https?://|file://|[A-Z]:[\\/]|\\\\)[^\r\n"<>|]*|'''
    r'''(?:^|(?<=[\s"'=:(]))/(?:home|Users|mnt|var|private|tmp)/[^\r\n"<>|]*|'''
    r'''\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|'''
    r'''(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])|'''
    r'''\b(?:Bearer|Basic)\s+[^\s"'<>]+|'''
    r'''\b(?:eyJ[\w-]+\.[\w-]+\.[\w-]+|(?:sk-|ghp_|github_pat_)[\w-]{12,})\b'''
)
PRIVATE_BLOCK = re.compile(
    r'-----BEGIN [^\r\n-]*PRIVATE KEY-----.*?(?:-----END [^\r\n-]*PRIVATE KEY-----|\Z)|'
    r'(?:^[A-Za-z0-9+/=]{16,}\r?\n)*^-----END [^\r\n-]*PRIVATE KEY-----', re.S|re.M,
)
REMOVED = '[已隐藏]'


class Cancelled(Exception):
    pass


def _state(job_id='', stage='idle', **values):
    return dict(id=job_id, stage=stage, busy=stage in BUSY, path='', error='', written=0, total=0) | values


def _json_file(path):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}


def _redact(value):
    if isinstance(value, dict):
        return {PRIVATE_TEXT.sub(REMOVED, str(key)): REMOVED if PRIVATE_KEY.search(str(key)) else _redact(item)
                for key, item in value.items()}
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, str):
        text = PRIVATE_ASSIGNMENT.sub(lambda match: match[1] + REMOVED, PRIVATE_BLOCK.sub(REMOVED, value))
        return PRIVATE_TEXT.sub(REMOVED, text)
    return value


def _feedback_events(root):
    source, _, size, _ = run_log.open_source(root, run_log.MAIN)
    if source is None:
        return []
    with source:
        limit = 8 * CHUNK
        if size > limit:
            source.seek(size - limit - 1)
            previous = source.read(1)
        else:
            previous = b'\n'
        tail = source.read(min(size, limit))
        if previous != b'\n':
            # An incomplete first line may start inside a credential value.
            tail = tail.partition(b'\n')[2]
        return PRIVATE_BLOCK.sub(REMOVED, tail.decode('utf-8', 'replace')).splitlines()


def _feedback(store):
    root = Path(store.root)
    addon_root = Path(store.addon_root)
    info = _json_file(root / 'addon_info.json') or _json_file(addon_root / 'addon_info.json')
    data = {
        'version': info.get('version', '未知'),
        'generatedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
        'pools': store.snapshot()['config'],
        'director': store.director_snapshot()['config'],
        'warmup': _json_file(root / 'warmup_status.json'),
        'events': _feedback_events(root),
        'compatibility': _json_file(root / 'compatibility.json') or _json_file(addon_root / 'compatibility.json'),
        'environment': {'platform': platform.system(), 'release': platform.release(),
                        'architecture': platform.machine(), 'python': platform.python_version()},
        'settings': store.settings_snapshot()['config'],
    }
    return json.dumps(_redact(data), ensure_ascii=False, indent=2).encode('utf-8') + b'\n'


def _extension(source):
    return 'txt' if source.startswith('diagnostic_log') or source.endswith('.txt') else 'log'


def _target_snapshot(path):
    if path.is_symlink():
        raise ValueError('保存位置不能是符号链接')
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    if not path.is_file():
        raise ValueError('请选择文件作为保存位置')
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def _validated_target(path, root, existed, source, extension):
    if not path.is_absolute() or path.suffix.lower() != '.' + extension:
        raise ValueError('保存文件位置或扩展名无效')
    if os.name == 'nt' and (':' in path.name or path.name.endswith((' ', '.'))):
        raise ValueError('保存文件名无效')
    if path.resolve().parent == root.resolve() and (
            path.name.lower() in run_log.NAMES or run_log.ARCHIVE.fullmatch(path.name.lower())):
        raise ValueError('请另选保存位置，避免覆盖原始日志')
    before = _target_snapshot(path)
    if existed is not (before is not None):
        raise ValueError('保存目标发生变化，请重新选择')
    if source and before and before[:2] == (source.st_dev, source.st_ino):
        raise ValueError('不能覆盖正在导出的原始日志')
    return before


def _source_anchor(file, size):
    """Recognize truncate-and-regrow while permitting ordinary append and rename."""
    file.seek(0)
    first = file.read(min(size, 8192))
    file.seek(max(0, size - 8192))
    last = file.read(min(size, 8192))
    file.seek(0)
    return hashlib.blake2s(first + last).digest()


class ExportJobs:
    def __init__(self, store, children=None):
        self.store = store
        self.children = children if children is not None else PythonProcessManager(store.root)
        self.lock = Lock()
        self.stopping = Event()
        self.states = {kind: _state() for kind in KINDS}
        self.processes = {}
        self.threads = {}

    def state(self, kind):
        if kind not in KINDS:
            raise ValueError('未知导出类型')
        with self.lock:
            return self.states[kind].copy()

    def start(self, kind, source='', stream=''):
        if kind not in KINDS:
            raise ValueError('未知导出类型')
        if kind == 'log' and (not isinstance(source, str) or not isinstance(stream, str)
                              or len(source) > 256 or len(stream) > 64):
            raise ValueError('日志来源无效')
        with self.lock:
            current = self.states[kind]
            if current['busy'] or self.stopping.is_set():
                return current.copy()
            current = self.states[kind] = _state(uuid4().hex, 'choosing')
            self.threads[kind] = Thread(target=self._run, args=(kind, source or run_log.MAIN, stream),
                                        daemon=True, name='mos-export-' + kind)
            self.threads[kind].start()
            return current.copy()

    def close(self):
        with self.lock:
            self.stopping.set()
            threads = list(self.threads.values())
            for process in self.processes.values():
                if process.poll() is None:
                    try:
                        self.children.cancel(process, reason='工作台关闭，结束保存对话框')
                    except OSError:
                        pass
        for thread in threads:
            if thread is not current_thread():
                thread.join()

    def _update(self, kind, **values):
        with self.lock:
            if 'stage' in values:
                values['busy'] = values['stage'] in BUSY
            self.states[kind].update(values)

    def _check(self):
        if self.stopping.is_set():
            raise Cancelled()

    def _pick(self, kind, stem, extension):
        script = Path(__file__).with_name('save_log.ps1')
        title = '保存当前完整日志' if kind == 'log' else '保存诊断反馈包'
        command = ['powershell.exe', '-NoProfile', '-NonInteractive', '-STA', '-ExecutionPolicy',
                   'RemoteSigned', '-File', str(script), '-Title', title, '-Suggested', stem, '-Extension', extension]
        # Only one foreground picker at a time, even if both jobs were started.
        # The second worker waits without preventing progress polling.
        while True:
            self._check()
            with self.lock:
                self._check()
                if not self.processes:
                    process = self.children.spawn(
                        command, task_id='native-export-dialog-' + kind,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        encoding='utf-8', errors='replace',
                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    self.processes[kind] = process
                    break
            self.stopping.wait(0.05)
        try:
            stdout, _ = process.communicate()
        except BaseException:
            self.children.cancel(process, reason='保存对话框异常')
            process.communicate()
            raise
        finally:
            with self.lock:
                self.processes.pop(kind, None)
                self.children.release(process)
        self._check()
        if process.returncode:
            raise OSError('无法打开 Windows 保存窗口')
        if not stdout.strip():
            raise Cancelled()
        response = json.loads(stdout)
        if not isinstance(response.get('path'), str) or type(response.get('exists')) is not bool:
            raise ValueError('保存窗口没有返回有效路径')
        return Path(response['path']), response['exists']

    def _run(self, kind, source, stream):
        original = None
        try:
            root = Path(self.store.root)
            stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
            if kind == 'log':
                original, _, total, _ = run_log.open_source(root, source, stream)
                if original is None:
                    raise FileNotFoundError('所选日志已丢失或发生轮换，请重新选择')
                if total <= 0:
                    raise ValueError('所选原始日志没有内容')
                before_source = os.fstat(original.fileno())
                anchor = _source_anchor(original, total)
                extension = _extension(source)
                stem = 'MirrorOfSkin-log-' + stamp + '.' + extension
                self._update(kind, total=total)
            else:
                before_source = None
                anchor = None
                stem, extension = 'MirrorOfSkin-feedback-' + stamp + '.json', 'json'
            path, exists = self._pick(kind, stem, extension)
            self._check()
            before = _validated_target(path, root, exists, before_source, extension)
            self._update(kind, stage='writing')
            if kind == 'feedback':
                payload = _feedback(self.store)
                total = len(payload)
                self._update(kind, total=total)
            else:
                payload = None
            self._save(kind, path, before, original, before_source, anchor, payload, total)
            self._update(kind, stage='done', path=str(path), written=total)
        except Cancelled:
            self._update(kind, stage='cancelled')
        except Exception as error:
            if self.stopping.is_set():
                self._update(kind, stage='cancelled')
            else:
                self._update(kind, stage='error', error=str(error) or type(error).__name__)
        finally:
            if original is not None:
                original.close()
            with self.lock:
                if self.threads.get(kind) is current_thread():
                    self.threads.pop(kind)

    def _save(self, kind, path, before, original, old_stat, anchor, payload, total):
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.mos-export-', delete=False) as output:
                temp = Path(output.name)
                written = 0
                while written < total:
                    self._check()
                    count = min(CHUNK, total - written)
                    data = original.read(count) if original else payload[written:written + count]
                    if len(data) != count:
                        raise OSError('原日志已截断，请重新选择')
                    output.write(data)
                    written += len(data)
                    self._update(kind, written=written)
                output.flush()
                os.fsync(output.fileno())
            if temp.stat().st_size != total or total <= 0:
                raise OSError('导出文件的写入大小异常')
            if original:
                current = os.fstat(original.fileno())
                if (current.st_size < total or current.st_size == total and current.st_mtime_ns != old_stat.st_mtime_ns
                        or _source_anchor(original, total) != anchor):
                    raise OSError('原日志在导出期间已修改，请重新选择')
            self._check()
            if _target_snapshot(path) != before:
                raise OSError('保存目标已更改，请重新选择')
            if before is not None:
                os.replace(temp, path)
            elif os.name == 'nt':
                os.rename(temp, path)  # On Windows, never replace an unconfirmed destination.
            else:
                os.link(temp, path)
            if path.stat().st_size != total:
                raise OSError('保存后的文件大小异常')
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
