"""Own only the subprocess trees spawned by this MOS interpreter."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid


if os.name == 'nt':
    class _BasicLimits(ctypes.Structure):
        _fields_ = [('user_time', ctypes.c_longlong), ('job_time', ctypes.c_longlong),
                    ('flags', wintypes.DWORD), ('min_ws', ctypes.c_size_t), ('max_ws', ctypes.c_size_t),
                    ('active', wintypes.DWORD), ('affinity', ctypes.c_size_t),
                    ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]


    class _ExtendedLimits(ctypes.Structure):
        _fields_ = [('basic', _BasicLimits), ('io', ctypes.c_ulonglong * 6),
                    ('memory', ctypes.c_size_t * 4)]


    class _ThreadEntry(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('usage', wintypes.DWORD), ('id', wintypes.DWORD),
                    ('owner', wintypes.DWORD), ('priority', wintypes.LONG),
                    ('delta', wintypes.LONG), ('flags', wintypes.DWORD)]


    _kernel = ctypes.WinDLL('kernel32', use_last_error=True)

    def _bind(name, result, *args):
        function = getattr(_kernel, name)
        function.restype = result
        function.argtypes = args
        return function

    _handle = wintypes.HANDLE
    _dword = wintypes.DWORD
    _bool = wintypes.BOOL
    _filetime = ctypes.POINTER(wintypes.FILETIME)
    _create_job = _bind('CreateJobObjectW', _handle, wintypes.LPVOID, wintypes.LPCWSTR)
    _set_job = _bind('SetInformationJobObject', _bool, _handle, ctypes.c_int, wintypes.LPVOID, _dword)
    _assign_job = _bind('AssignProcessToJobObject', _bool, _handle, _handle)
    _terminate_job = _bind('TerminateJobObject', _bool, _handle, wintypes.UINT)
    _close = _bind('CloseHandle', _bool, _handle)
    _thread_snapshot = _bind('CreateToolhelp32Snapshot', _handle, _dword, _dword)
    _first_thread = _bind('Thread32First', _bool, _handle, ctypes.POINTER(_ThreadEntry))
    _next_thread = _bind('Thread32Next', _bool, _handle, ctypes.POINTER(_ThreadEntry))
    _open_thread = _bind('OpenThread', _handle, _dword, _bool, _dword)
    _thread_process = _bind('GetProcessIdOfThread', _dword, _handle)
    _resume_thread = _bind('ResumeThread', _dword, _handle)
    _image_name = _bind('QueryFullProcessImageNameW', _bool, _handle, _dword,
                        wintypes.LPWSTR, ctypes.POINTER(_dword))
    _process_times = _bind('GetProcessTimes', _bool, _handle, _filetime, _filetime, _filetime, _filetime)


    def _job():
        job = _create_job(None, None)  # No inherit flag, and no other process can reopen an unnamed job.
        if not job:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = _ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _set_job(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            error = ctypes.WinError(ctypes.get_last_error())
            _close(job)
            raise error
        return job


    def _resume(pid):
        # Popen closes the initial thread handle. CREATE_SUSPENDED leaves one
        # thread and prevents the child from starting any other work meanwhile.
        snapshot = _thread_snapshot(0x4, 0)  # TH32CS_SNAPTHREAD
        if not snapshot or snapshot == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        entry = _ThreadEntry()
        entry.size = ctypes.sizeof(entry)
        try:
            found = _first_thread(snapshot, ctypes.byref(entry))
            while found:
                if entry.owner == pid:
                    thread = _open_thread(0x802, False, entry.id)  # SUSPEND_RESUME | QUERY_LIMITED_INFORMATION
                    if not thread:
                        raise ctypes.WinError(ctypes.get_last_error())
                    try:
                        if _thread_process(thread) != pid:
                            raise RuntimeError('受管子进程的启动线程身份已变化')
                        if _resume_thread(thread) != 1:
                            raise RuntimeError('无法恢复受管子进程的启动线程')
                        return
                    finally:
                        _close(thread)
                entry.size = ctypes.sizeof(entry)
                found = _next_thread(snapshot, ctypes.byref(entry))
            raise RuntimeError('未找到受管子进程的启动线程')
        finally:
            _close(snapshot)


    def _identity(process):
        path = ctypes.create_unicode_buffer(32768)
        size = _dword(len(path))
        created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
        handle = int(process._handle)
        if not _image_name(handle, 0, path, ctypes.byref(size)) or not _process_times(
                handle, *(ctypes.byref(value) for value in (created, exited, kernel, user))):
            raise ctypes.WinError(ctypes.get_last_error())
        timestamp = (created.dwHighDateTime << 32) | created.dwLowDateTime
        return path.value, timestamp


class PythonProcessManager:
    """Track each process through its original kernel handle, never by a PID file."""

    def __init__(self, data_dir=None):
        self._lock = threading.Lock()
        self._closed = False
        self._children = {}
        self._session_id = uuid.uuid4().hex
        self._log = Path(data_dir) / 'python_process_lifecycle.log' if data_dir is not None else None

    def _event(self, event, record, process, reason=None):
        if self._log is None:
            return
        details = dict(record, pid=process.pid, parent_pid=os.getpid(), session_id=self._session_id,
                       exit_code=process.returncode, reason=reason)
        elapsed = round(time.monotonic() - details.pop('started'), 3)
        row = dict(timestamp=time.strftime('%Y-%m-%d %H:%M:%S'), level='info', source='MOS 进程管理',
                   event=event, message=dict(details, elapsed_seconds=elapsed))
        try:
            with self._log.open('a', encoding='utf-8') as log:
                log.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')
        except OSError:
            pass

    def spawn(self, args, *, role='ONE_SHOT', task_id=None, **kwargs):
        with self._lock:
            if self._closed:
                raise RuntimeError('工作台正在退出')
            if task_id is not None and any(record['task_id'] == task_id and process.poll() is None
                                           for process, (_, record) in self._children.items()):
                raise RuntimeError('此后台任务正在执行')
            process = None
            job = _job() if os.name == 'nt' else None
            started = time.monotonic()
            try:
                if job:
                    kwargs['creationflags'] = kwargs.get('creationflags', 0) | 0x4  # CREATE_SUSPENDED
                process = subprocess.Popen(args, **kwargs)
                executable, created = _identity(process) if job else (str(args[0]), None)
                entry = dict(executable=executable, created_filetime=created, role=role,
                             process_group_id=uuid.uuid4().hex if job else None,
                             working_directory=str(kwargs.get('cwd') or os.getcwd()),
                             task_id=task_id, started=started)
                self._event('PROCESS_CREATED', entry, process)
                if job:
                    if not _assign_job(job, int(process._handle)):
                        # A restrictive host job may deny nesting. The child is still suspended.
                        raise ctypes.WinError(ctypes.get_last_error())
                    self._event('PROCESS_ASSIGNED_TO_JOB', entry, process)
                    _resume(process.pid)
                self._children[process] = (job, entry)
                self._event('PROCESS_STARTED', entry, process)
                return process
            except BaseException:
                if job:
                    _close(job)
                if process:
                    process.kill()
                    process.communicate()
                raise

    def healthy(self, process):
        with self._lock:
            child = self._children.get(process)
            if child and process.poll() is None:
                self._event('PROCESS_HEALTHY', child[1], process)

    def cancel(self, process, reason='cancelled'):
        with self._lock:
            child = self._children.get(process)
            if child is None:
                return
            job, record = child
            if 'timeout' in reason.casefold() or '超时' in reason:
                self._event('PROCESS_TIMEOUT', record, process, reason)
            self._event('PROCESS_STOP_REQUESTED', record, process, reason)
            if job:
                if not _terminate_job(job, 1):
                    # KILL_ON_JOB_CLOSE remains a fallback for this exact tree.
                    _close(job)
                    self._children[process] = (None, record)
            elif process.poll() is None:
                process.kill()
            self._event('PROCESS_TERMINATED', record, process, reason)

    def release(self, process):
        with self._lock:
            if process.poll() is None:
                raise RuntimeError('子进程退出后才能释放记录')
            child = self._children.pop(process, None)
            if child:
                job, record = child
                if job:
                    _close(job)
                if process.returncode == 0 and record['role'] != 'LONG_RUNNING_SERVICE':
                    self._event('PROCESS_TASK_COMPLETED', record, process)
                self._event('PROCESS_EXITED', record, process)

    def close(self):
        with self._lock:
            self._closed = True
            children = list(self._children)
        for process in children:
            self.cancel(process, reason='manager shutdown')
        for process in children:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                with self._lock:
                    job, record = self._children.pop(process, (None, None))
                    if job:
                        _close(job)
                    if record:
                        self._event('PROCESS_CLEANUP_FAILED', record, process, '进程仍未退出')
            else:
                self.release(process)
