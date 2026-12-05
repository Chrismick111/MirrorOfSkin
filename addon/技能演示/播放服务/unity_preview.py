"""Own the lifetime and temporary frames of local Unity renders."""
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import uuid

import player_cache

FPS = 60
SHUTDOWN_TIMEOUT = 6


def prepare(store, body):
    import performance_http
    import performance_scene
    import resource_catalog
    import sprite_gallery
    import unity_preview_job

    appearance, skill = body['appearance'], body['skill']
    scene = performance_http.scene_for(store, appearance, skill)
    base = performance_http.base_appearance(store, appearance)
    dependency = performance_scene.locate_imported(base, store.root, store.addon_root)
    return unity_preview_job.build(
        scene, skill, resource_root=resource_catalog.resolve_roots()['resource_root'],
        frame_root=sprite_gallery.thumb_dir(performance_http.cache_root(store)),
        imported_bundle=dependency, samples=body['samples'], target=body['scene']['target'],
        width=960, height=540, fps=FPS)


class Render:
    def __init__(self, directory):
        self.scratch = tempfile.TemporaryDirectory(dir=directory, prefix='render-')
        self.root = Path(self.scratch.name)
        self.frames = self.root / 'frames'
        self.frames.mkdir()
        self.cancel = threading.Event()
        self.state = 'running'
        self.error = ''
        self.warnings = []
        self.completed = self.total = 0
        self.thread = None
        self.process = None

    def path(self, index):
        return self.frames / ('frame-%06d.png' % index)


class Jobs:
    def __init__(self, store):
        self.store = store
        self.lock = threading.RLock()
        self.jobs = {}
        self.closed = False

    def available(self):
        return player_cache.supported(self.store.addon_root)

    def start(self, body):
        if not self.available():
            raise ValueError('当前安装包未包含独立 Unity 播放器')
        if not isinstance(body, dict) or any(not isinstance(body.get(k), str) or not 0 < len(body[k]) <= 256
                                             for k in ('appearance', 'skill')):
            raise ValueError('请选择有效的外观和技能')
        if (body.get('project') or {}).get('edits') or body.get('assets'):
            raise ValueError('当前修改请使用编辑预览')
        scene = body.get('scene') or {}
        if scene.get('target') not in ('none', 'recorded', 'practice') or any(
                scene.get(k) is False for k in ('actor','aux','particles')):
            raise ValueError('当前图层与目标设置请使用编辑预览')
        if (body.get('fps', FPS) != FPS or not isinstance(body.get('samples'), list)
                or not 0 < len(body['samples']) <= 180*FPS+1
                or any(not isinstance(s, dict) for s in body['samples'])):
            raise ValueError('舞台采样无效')
        with self.lock:
            if self.closed or any(j.state == 'running' for j in self.jobs.values()):
                raise ValueError('请等待当前完整渲染结束，或先取消该任务')
            if len(self.jobs) >= 3:
                self.jobs.pop(next(iter(self.jobs))).scratch.cleanup()
            root = Path(self.store.root) / '技能演示缓存/渲染作业'
            root.mkdir(parents=True, exist_ok=True)
            ident = uuid.uuid4().hex
            job = Render(root)
            self.jobs[ident] = job
            job.thread = threading.Thread(target=self._run, args=(job,body), daemon=True)
            job.thread.start()
            return {'job':ident}

    def _run(self, job, body):
        from unity_preview_job import write
        proc = None
        state, message = 'failed', ''
        try:
            player = player_cache.materialize(self.store.addon_root, self.store.root, job.cancel)
            if player is None or job.cancel.is_set():
                return
            spec = prepare(self.store, body)
            if job.cancel.is_set():
                return
            # JsonUtility stores duration as a Unity float before frame counting.
            duration = struct.unpack('f', struct.pack('f', spec['duration']))[0]
            count = max(1, math.ceil(duration*FPS - 1e-5))
            with self.lock:
                job.total = count
            if shutil.disk_usage(job.root).free < count*960*540*4 + 100*1024**2:
                raise ValueError('技能演示缓存所在磁盘的可用空间不足以缓存完整帧序列')
            write(spec, job.root / 'job.json')
            with self.lock:
                if self.closed or job.cancel.is_set():
                    return
                proc = subprocess.Popen([str(player), '-batchmode', '-force-d3d11',
                                         '-logFile', str(job.root / 'unity.log'),
                                         '-previewJob', str(job.root / 'job.json'), '-previewOutput', str(job.frames)],
                                        cwd=str(player.parent), stdin=subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                job.process = proc
            deadline = time.monotonic() + max(180, count*2)
            while proc.poll() is None:
                if job.cancel.wait(.2):
                    return
                if time.monotonic() >= deadline:
                    raise ValueError('完整渲染超时')
            result_path = job.frames / 'result.json'
            result = json.loads(result_path.read_text(encoding='utf-8-sig')) if result_path.is_file() else {}
            if proc.returncode or not result.get('ok'):
                if result.get('errorCode') == 'bundle-load':
                    raise ValueError('独立 Unity 播放器无法读取这个外观的素材包，已返回编辑预览。')
                raise ValueError(result.get('error') or 'Unity 播放器提前退出')
            if result.get('drawableFrames') == 0:
                raise ValueError('完整渲染没有生成可见画面')
            if result.get('frameCount') != count or result.get('fps') != FPS or any(
                    not job.path(i).is_file() for i in range(count)):
                raise ValueError('Unity 帧序列不完整')
            with self.lock:
                job.completed = count
                job.warnings = list(spec.get('diagnostics', ())) + list(result.get('warnings') or ())
            state = 'ready'
        except Exception as exc:
            message = str(exc)
        finally:
            if proc and proc.poll() is None:
                try:
                    proc.kill()
                    proc.wait(timeout=2)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    message = message or str(exc)
            with self.lock:
                job.state = 'cancelled' if job.cancel.is_set() else state
                job.error = message
                if (self.closed or job.state != 'ready') and (not proc or proc.poll() is not None):
                    job.scratch.cleanup()

    def _get(self, ident):
        if not isinstance(ident,str) or ident not in self.jobs:
            raise ValueError('渲染任务不存在或已过期')
        return self.jobs[ident]

    def status(self, ident):
        with self.lock:
            j = self._get(ident)
            while j.state == 'running' and j.completed < j.total and j.path(j.completed).is_file():
                j.completed += 1
            return dict(state=j.state, completed=j.completed, total=j.total, fps=FPS, error=j.error, warnings=j.warnings)

    def frame(self, ident, index):
        with self.lock:
            j = self._get(ident)
            if j.state != 'ready' or not 0 <= index < j.total:
                raise ValueError('该渲染帧不可用')
            return j.path(index).read_bytes()

    def cancel(self, ident):
        with self.lock:
            self._get(ident).cancel.set()
        return {'ok': True}

    def close(self):
        deadline = time.monotonic() + SHUTDOWN_TIMEOUT
        with self.lock:
            self.closed = True
            jobs = list(self.jobs.values())
            for j in jobs:
                j.cancel.set()
        for j in jobs:
            j.thread.join(max(0, deadline - time.monotonic()))
            if not j.thread.is_alive() and (not j.process or j.process.poll() is not None):
                j.scratch.cleanup()
