"""Run one local skin import at a time, with a status snapshot for the workbench."""

from os.path import normcase, normpath
from pathlib import Path
from threading import Event, Lock, Thread
from uuid import uuid4
from zipfile import BadZipFile


class _ImportStopped(BaseException):
    """Unwind temporary resources even through importer fallback handlers."""


def _paths(raw):
    if not isinstance(raw, list) or len(raw) > 128:
        raise ValueError('一次最多选择 128 个文件')
    if any(not isinstance(path, str) or not Path(path).is_absolute() for path in raw):
        raise ValueError('请选择本地文件')
    unique = {}
    for path in raw:
        unique.setdefault(normcase(normpath(path)), Path(path))
    return list(unique.values())


def _state(stage='idle', job_id=None, message=''):
    return dict(stage=stage, jobId=job_id, message=message, percent=0, done=0,
                total=0, filename='', rows=[], errors=[], files=[], preview=[], cancelled=False)


def _copy(state):
    return dict(state, rows=list(state['rows']), errors=list(state['errors']),
                files=[file.copy() for file in state['files']], preview=list(state['preview']))


def _stamp(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _preview(path):
    result = {'filename': path.name, 'members': [], 'memberCount': None, 'error': ''}
    stamp = None
    try:
        stamp = _stamp(path)
        if path.suffix.casefold() == '.zip':
            from mod_archive import zip_members
            members = zip_members(path)
            if not members:
                raise ValueError('压缩包内没有文件')
            result.update(members=[name[:360] for name in members[:20]], memberCount=len(members))
        if _stamp(path) != stamp:
            raise ValueError('文件在检查时发生变化，请重新选择')
    except (BadZipFile, OSError, ValueError) as error:
        result['error'] = '无法读取 ZIP 文件' if isinstance(error, BadZipFile) else str(error)
    return result, stamp


class ImportJobs:
    def __init__(self, pick, importer):
        self._pick = pick
        self._import = importer
        self._lock = Lock()
        self._stopping = Event()
        self._thread = None
        self._state = _state()
        self._pending_paths = None

    def state(self):
        with self._lock:
            return _copy(self._state)

    def start(self, paths=None, *, importer=None, preview=False):
        return self._submit(paths, background=True, importer=importer, preview=preview)

    def run(self, paths=None, *, importer=None):
        state = self._submit(paths, background=False, importer=importer)
        return {'rows': state['rows'], 'errors': state['errors']}

    def stop(self):
        with self._lock:
            self._stopping.set()

    def join(self):
        with self._lock:
            thread = self._thread
        if thread is not None:
            thread.join()

    def _submit(self, paths, *, background, importer, preview=False):
        if importer is not None and not callable(importer):
            raise ValueError('导入处理器无效')
        paths = _paths(paths) if paths is not None else None
        with self._lock:
            if self._stopping.is_set():
                raise ValueError('工作台正在退出')
            if self._state['stage'] in ('picking', 'checking', 'review', 'importing'):
                if background:
                    return _copy(self._state)
                raise ValueError('已有本地外观导入正在进行')
            stage = 'picking' if paths is None else 'checking' if preview else 'importing'
            message = '请选择要导入的模组文件' if paths is None else '正在准备导入'
            job = self._state = _state(stage, uuid4().hex, message)
            if background:
                self._thread = Thread(target=self._run, args=(job, paths, False, importer, preview),
                                      name='local-skin-import')
                self._thread.start()
                return _copy(job)
        return self._run(job, paths, True, importer)

    def confirm(self, job_id, accepted):
        with self._lock:
            job = self._state
            if self._stopping.is_set() or job['stage'] != 'review' or job['jobId'] != job_id:
                raise ValueError('文件清单已失效，请重新选择')
            paths = self._pending_paths
            self._pending_paths = None
            if not accepted:
                job.update(stage='done', cancelled=True, message='已取消导入')
            else:
                job.update(stage='importing', message='正在准备导入')
                self._thread = Thread(target=self._run, args=(job, paths, False),
                                      kwargs={'expected': paths}, name='local-skin-import')
                self._thread.start()
            return _copy(job)

    def _run(self, job, paths, synchronous, importer=None, preview=False, expected=None):
        def update(**fields):
            with self._lock:
                job.update(fields)
                return _copy(job)

        in_commit = False

        def check_cancelled(*, committing=False):
            nonlocal in_commit
            if self._stopping.is_set() and not in_commit:
                raise _ImportStopped()
            in_commit = in_commit or committing

        rows, errors, files = [], list(job['errors']), []
        try:
            check_cancelled()
            if paths is None:
                paths = _paths(self._pick())
            if not paths:
                return update(stage='done', cancelled=True, message='已取消文件选择')
            if preview:
                update(stage='checking', message='正在检查压缩包目录', total=len(paths))
                checks = []
                valid_paths = {}
                for path in paths:
                    check_cancelled()
                    check, stamp = _preview(path)
                    checks.append(check)
                    if not check['error']:
                        valid_paths[path] = stamp
                with self._lock:
                    if self._stopping.is_set():
                        raise _ImportStopped()
                    self._pending_paths = valid_paths or None
                    job.update(stage='review' if valid_paths else 'error', preview=checks,
                               errors=[f"{item['filename']}：{item['error']}" for item in checks if item['error']])
                    return _copy(job)
            total = len(paths)
            for index, path in enumerate(paths):
                in_commit = False
                check_cancelled()
                base = index * 100 // total
                update(stage='importing', message='正在准备导入', filename=path.name,
                       done=index, total=total, percent=base)

                def report(percent, message):
                    check_cancelled()
                    update(percent=max(job['percent'], min(99, (index * 100 + percent) // total)),
                           message=message)

                start = len(rows)
                message = ''
                try:
                    if expected is not None and _stamp(path) != expected[path]:
                        raise ValueError('文件在预览后发生变化，请重新选择')
                    imported = list((importer or self._import)(
                        path, progress=report, check_cancelled=check_cancelled))
                except Exception as error:
                    message = str(error) or type(error).__name__
                    errors.append(path.name + '：' + message)
                else:
                    rows.extend(imported)
                files.append(dict(filename=path.name, rowStart=start, rowCount=len(rows) - start,
                                  error=message))
                update(done=index + 1, filename='', rows=list(rows), errors=list(errors), files=list(files),
                       percent=min(99, (index + 1) * 100 // total))
            failed = bool(errors and not rows)
            return update(stage='error' if failed else 'done', percent=100, filename='',
                          message='导入失败' if failed else '导入完成')
        except _ImportStopped:
            return update(stage='done', cancelled=True, message='工作台已关闭导入任务')
        except Exception as error:
            state = update(stage='error', errors=[str(error)], message=str(error))
            if synchronous:
                raise
            return state
