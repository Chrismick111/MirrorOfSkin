"""Render a local FMOD event with the game's own offline mixer."""
import ctypes as c
import hashlib
import math
import os
from pathlib import Path
import tempfile
import threading
import uuid
import wave

VERSION = 0x00020200

_render_lock = threading.Lock()

def render(game, event_id, cache_dir, track='sound'):
    with _render_lock:
        return _render(game, event_id, cache_dir, track)

def _render(game, event_id, cache_dir, track):
    game, cache_dir = Path(game), Path(cache_dir)
    data = game / 'LimbusCompany_Data'
    if not data.is_dir() and game.name == 'LimbusCompany_Data':
        data = game
    banks = data / 'StreamingAssets/Assets/Sound/FMODBuilds/Desktop'
    dll = data / 'Plugins/x86_64/fmodstudio.dll'
    if not dll.is_file() or not banks.is_dir():
        raise ValueError('游戏 FMOD 资源不可用')
    if track not in ('voice', 'sound') or not isinstance(event_id, str) or len(event_id) > 256:
        raise ValueError('音频事件无效')
    try:
        guid = uuid.UUID(event_id.strip('{}'))
    except ValueError:
        if not event_id.startswith('event:/'):
            raise ValueError('音频缺少可定位的 FMOD GUID 或事件路径')
        guid = None
    key = hashlib.sha256((str(data.resolve()) + str(dll.stat().st_mtime_ns) + str(banks.stat().st_mtime_ns) + track + event_id).encode()).hexdigest()
    cache_dir.mkdir(parents=True, exist_ok=True)
    output = cache_dir / (key + '.wav')
    if output.is_file():
        return output
    lib = c.CDLL(str(dll))
    def call(name, *args):
        rc = getattr(lib, name)(*args)
        if rc:
            raise RuntimeError(f'{name}: FMOD {rc}')
    system, core = c.c_void_p(), c.c_void_p()
    call('FMOD_Studio_System_Create', c.byref(system), VERSION)
    tmp_name = None
    try:
        call('FMOD_Studio_System_GetCoreSystem', system, c.byref(core))
        call('FMOD5_System_SetOutput', core, 5)
        call('FMOD5_System_SetSoftwareFormat', core, 48000, 3, 0)
        call('FMOD5_System_SetDSPBufferSize', core, 512, 4)
        fd, tmp_name = tempfile.mkstemp(prefix='fmod-', suffix='.wav', dir=cache_dir)
        os.close(fd)
        path_buffer = c.create_string_buffer(os.fsencode(tmp_name))
        call('FMOD_Studio_System_Initialize', system, 32, 4, 0, path_buffer)
        def load(path):
            handle = c.c_void_p()
            call('FMOD_Studio_System_LoadBankFile', system, os.fsencode(path), 0, c.byref(handle))
            return handle
        for name in ('Master.bank', 'Master.strings.bank', 'Master.assets.bank'):
            path = banks / name
            if path.is_file(): load(path)
        candidates = sorted(p for p in banks.glob('*.bank') if not p.name.endswith('.assets.bank') and not p.name.startswith('Master'))
        preferred = 'Voice_' if track == 'voice' else 'SFX_'
        candidates.sort(key=lambda p: not p.name.startswith(preferred))
        event = c.c_void_p()
        for bank in candidates:
            try: handle = load(bank)
            except RuntimeError: continue
            if guid:
                guid_buffer = (c.c_ubyte * 16).from_buffer_copy(guid.bytes_le)
                rc = lib.FMOD_Studio_System_GetEventByID(system, guid_buffer, c.byref(event))
            else:
                rc = lib.FMOD_Studio_System_GetEvent(system, event_id.encode('utf-8'), c.byref(event))
            if not rc and event.value:
                assets = bank.with_name(bank.stem + '.assets.bank')
                if assets.is_file(): load(assets)
                break
            call('FMOD_Studio_Bank_Unload', handle)
        else:
            raise ValueError('本机 FMOD 音频库未找到此事件')
        call('FMOD_Studio_EventDescription_LoadSampleData', event)
        call('FMOD_Studio_System_FlushSampleLoading', system)
        length = c.c_int()
        call('FMOD_Studio_EventDescription_GetLength', event, c.byref(length))
        if length.value > 30000:
            raise ValueError('音频事件超过 30 秒')
        instance = c.c_void_p()
        call('FMOD_Studio_EventDescription_CreateInstance', event, c.byref(instance))
        try:
            call('FMOD_Studio_EventInstance_Start', instance)
            for _ in range(max(100, min(3000, math.ceil(max(1, length.value) / (512 / 48)) + 100))):
                call('FMOD_Studio_System_Update', system)
        finally:
            call('FMOD_Studio_EventInstance_Release', instance)
    finally:
        import sys
        failed = sys.exc_info()[0] is not None
        try:
            call('FMOD_Studio_System_Release', system)
        except BaseException:
            failed = True
            raise
        finally:
            if failed and tmp_name:
                Path(tmp_name).unlink(missing_ok=True)
    try:
        with wave.open(tmp_name, 'rb') as wav:
            pcm = wav.readframes(wav.getnframes())
            if not pcm or not any(pcm):
                raise ValueError('音频事件未生成可听到的声音（可能需要游戏参数）')
        os.replace(tmp_name, output)
        tmp_name = None
        return output
    finally:
        if tmp_name and os.path.exists(tmp_name): os.unlink(tmp_name)
