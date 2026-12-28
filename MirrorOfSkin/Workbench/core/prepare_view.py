"""Human-readable, session-scoped preparation evidence."""
import ctypes, os, re, hashlib, threading

def process_alive(pid):
    if not isinstance(pid,int) or pid<=0:return False
    if os.name!='nt':
        try:os.kill(pid,0);return True
        except OSError:return False
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];kernel.OpenProcess.restype=ctypes.c_void_p
    kernel.CloseHandle.argtypes=[ctypes.c_void_p];kernel.CloseHandle.restype=ctypes.c_int
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:return False
    try:
        kernel.QueryFullProcessImageNameW.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_uint32)]
        kernel.QueryFullProcessImageNameW.restype=ctypes.c_int
        size=ctypes.c_uint32(32768);buffer=ctypes.create_unicode_buffer(size.value)
        return bool(kernel.QueryFullProcessImageNameW(handle,0,buffer,ctypes.byref(size))) and os.path.basename(buffer.value).lower()=='limbuscompany.exe'
    finally:kernel.CloseHandle(handle)

def current_session_start(pid, line):
    import datetime
    import ctypes.wintypes as wt
    match = re.search(r'\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3}) pid=', line)
    if not match or os.name!='nt': return False
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[wt.DWORD,wt.BOOL,wt.DWORD]
    kernel.OpenProcess.restype=wt.HANDLE
    kernel.GetProcessTimes.argtypes=[wt.HANDLE]+[ctypes.POINTER(wt.FILETIME)]*4
    kernel.CloseHandle.argtypes=[wt.HANDLE]
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:return False
    try:
        clocks=[wt.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle,*[ctypes.byref(c) for c in clocks]):return False
        born=((clocks[0].dwHighDateTime<<32)|clocks[0].dwLowDateTime)/10000000-11644473600
        return datetime.datetime.fromisoformat(match[1]).timestamp()+0.001 >= born
    except (OSError,ValueError,OverflowError):
        return False
    finally:kernel.CloseHandle(handle)

def config_paths(root):
    paths=[root/'random_settings.json',root/'custom_pools.json',root/'ruleset_state.json',root/'Assets/runtime/all_sinners_pools.json']
    directory=root/'rulesets'
    if directory.exists():paths.extend(sorted(directory.glob('*.json')))
    return paths

def config_digest(root):
    h=hashlib.sha256()
    for path in config_paths(root):
        try:h.update(path.read_bytes())
        except OSError:pass
        h.update(b'\0')
    return h.hexdigest()

def session_lines(log,pid):
    if not isinstance(pid,int):return []
    lines=log.splitlines();tag='pid=%d '%pid
    starts=[i for i,line in enumerate(lines) if tag in line and 'native worker started' in line]
    return [line for line in lines[starts[-1]:] if tag in line] if starts else []

def summarize(log,pid,alive,catalog):
    if not alive:return {'connected':False,'loaded':[],'shown':[]}
    lines=session_lines(log,pid)
    if not lines:return {'connected':True,'loaded':[],'shown':[],'evidence_missing':True}
    by_identity={str(e.get('identity_id','')):e for e in catalog}
    by_look={str(e.get('appearance_name','')):e for e in catalog}
    loaded={};shown={};failed={}
    # Both readiness and missing-target receipts use %.40s in protocol 75.
    short_looks={}
    for row in catalog:
        look=str(row.get('appearance_name',''))
        if len(look)<40 or not look.isascii():
            continue
        prefix=look[:40]
        prior=short_looks.setdefault(prefix, row)
        if prior is None or prior.get('identity_id')!=row.get('identity_id') or prior.get('appearance_name')!=look:
            short_looks[prefix]=None
    def add(dest,key,kind):
        item=(by_identity.get(key) if kind=='identity' else by_look.get(key)) or {}
        if kind=='look' and dest is not shown and len(key)==40:
            item=short_looks.get(key) or {}
            if not item:
                key=key+'…'
        label=str(item.get('name') or '未识别名称的外观')
        canonical=str(item.get('identity_id') or key)
        if key:dest.setdefault(canonical,{'name':label})
        if dest is shown:
            failed.pop(canonical, None)
            if kind == 'identity' and key.startswith('story_'):
                failed.pop(key[6:], None)
        elif dest is failed and not item:
            dest[canonical]['name']=key
    for line in lines:
        mark = _MARKERS.search(line)
        if not mark:
            continue
        event = mark.group(1)
        match = _appearance(event, line)
        if match:
            target = failed if event == '元数据：目标缺失 外观=' else loaded if event == 'skin ready ' else shown
            add(target, match[1], match[0])
    return {'connected':True,'ready':any('hooks installed' in line for line in lines),'loaded':list(loaded.values()),'shown':list(shown.values()),'missingMotion':list(failed.values()),'evidence_missing':False}

_MARKERS = re.compile(r'\] (hooks installed|pool rows=|workbench draw rules applied revision=|workbench forms loaded revision=|skin ready |battle start appearance |visual event |apply look=|元数据：目标缺失 外观=)')
# SessionEvidence and the display must agree about which field identifies an appearance.
_APPEARANCE = {
    '元数据：目标缺失 外观=': ('look', re.compile(r'元数据：目标缺失 外观=([A-Za-z0-9_]{1,64})$')),
    'skin ready ': ('look', re.compile(r'\blook=(\S+)')),
    'battle start appearance ': ('identity', re.compile(r'\bidentity=(\S+)')),
    'visual event ': ('identity', re.compile(r'\bselected=(\S+)[ \t]+shown=1(?=[ \t]|$)')),
    'apply look=': ('look', re.compile(r'apply look=[ \t]*(?:应用外观=)?([^\s=]+)(?=[ \t]|$)')),
}
_POOL_ROWS = re.compile(r'\] pool rows=[ \t]*(?:池行数=)?([0-9]{1,4})[ \t]*\r?$', re.MULTILINE)

def _appearance(event, line):
    if event not in _APPEARANCE:
        return None
    kind, pattern = _APPEARANCE[event]
    match = pattern.search(line)
    return (kind, match[1]) if match else None

class SessionEvidence:
    """Keep only the most recent session's preparation events, across log polls."""
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.key = None
        self.position = 0
        self.events = {}

    def read(self, pid):
        if type(pid) is not int or pid <= 0:
            return ''
        tag = (' pid=%d ' % pid).encode()
        with self.lock:
            try:
                with self.path.open('rb') as stream:
                    stat = os.fstat(stream.fileno())
                    key = (pid, stat.st_dev, stat.st_ino)
                    if self.key != key or stat.st_size < self.position:
                        self.events.clear()
                        self.position = 0
                        self.key = key
                    stream.seek(self.position)
                    while stream.tell() < stat.st_size:
                        raw = stream.readline()
                        if not raw.endswith(b'\n'):
                            break
                        self.position = stream.tell()
                        if tag not in raw:
                            continue
                        if b'] native worker started' in raw:
                            self.events = {'start': raw.decode('utf8','replace').rstrip()}
                            continue
                        if not self.events:
                            continue
                        line = raw.decode('utf8','replace').rstrip()
                        mark = _MARKERS.search(line)
                        if not mark:
                            continue
                        event = mark.group(1)
                        if event in _APPEARANCE:
                            match = _appearance(event, line)
                            if not match:
                                continue
                            event = (event, match[1])
                        # Preserve the order of the latest failure and the latest positive receipt.
                        self.events.pop(event, None)
                        self.events[event] = line
            except OSError:
                self.key = None
                return ''
            if not current_session_start(pid,self.events.get('start','')):return ''
            return '\n'.join(self.events.values())

def pool_status(pool, evidence, root):
    if not evidence or pool.get('config_revision') != config_digest(root):
        return '等待运行中的插件读取'
    published, applied = pool.get('published'), pool.get('applied')
    if type(published) is int and type(applied) is int and applied == published:
        if published > 0:
            return '核心已读取成员与权重'
        # Revision zero is the startup snapshot, before the first hot update.
        receipt = _POOL_ROWS.search(evidence) if published == 0 else None
        if receipt and int(receipt[1]) <= 4096:
            return '核心已读取成员与权重'
    return '已发布，等待核心读取'
