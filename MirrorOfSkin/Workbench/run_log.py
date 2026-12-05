"""Read bounded pages of complete UTF-8 log records without mutating the files."""
import hashlib
import json
import os
import re
import time


MAIN = 'native_runtime.log'
NAMES = (MAIN, 'native.log', 'diagnostic_log.txt', 'diagnostic_log-previous.txt', 'python_process_lifecycle.log')
ARCHIVE = re.compile(r'(?:native(?:_runtime)?|diagnostic_log)[.-][\w.-]+\.(?:log|txt)|'
                     r'(?:native(?:_runtime)?\.log|diagnostic_log\.txt)\.(?:previous|\d+)')
BLOCK = 64 * 1024
PAGE_BYTES = 2 * 1024 * 1024
PREVIEW = 1200
TIME = re.compile(r'\d{4}-\d\d-\d\d[ T]\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?')
LEVEL = re.compile(r'(?:\blevel=|\[|^|\]\s+)(error|fatal|critical|warning|warn|info|debug|trace)\b', re.I)
SOURCE = re.compile(r'\b(?:source|logger)=([^\s]+)')
EVENT = re.compile(r'\b(?:event|kind)=([\w.:-]+)')
LEVELS = {'fatal': 'error', 'critical': 'error', 'warn': 'warning', 'trace': 'debug',
          '50': 'error', '40': 'error', '30': 'warning', '20': 'info', '10': 'debug'}
LEGACY_ERROR = re.compile(r'失败|错误|异常|卡死|\b(?:failed|stalled|error)\b', re.I)
LEGACY_WARN = re.compile(r'警告|不可用|被占用|回退|\b(?:warn|fallback)\b', re.I)

if os.name == 'nt':
    import ctypes
    from ctypes import wintypes
    import msvcrt

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    create_file = kernel.CreateFileW
    create_file.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create_file.restype = wintypes.HANDLE
    close_handle = kernel.CloseHandle
    close_handle.argtypes = (wintypes.HANDLE,)
    close_handle.restype = wintypes.BOOL

    def open_shared(path):
        # FILE_SHARE_DELETE is essential. The game's MoveFileExW must be
        # allowed to rename the current log while a page or export is reading.
        handle = create_file(str(path), 0x80000000, 7, None, 3, 0x80, None)
        if handle == ctypes.c_void_p(-1).value:
            error = ctypes.get_last_error()
            if error in (2, 3):
                raise FileNotFoundError(str(path))
            raise ctypes.WinError(error)
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            close_handle(handle)
            raise
        try:
            return os.fdopen(fd, 'rb')
        except BaseException:
            os.close(fd)
            raise
else:
    def open_shared(path):
        return path.open('rb')


def sources(root):
    archives = sorted((p.name for p in root.iterdir() if ARCHIVE.fullmatch(p.name) and p.is_file()),
                      reverse=True)
    return [{'id': name, 'label': name} for name in (MAIN, *(n for n in NAMES[1:] + tuple(archives)
                                                         if (root / n).is_file() and n != MAIN))]


def file_id(file):
    stat = os.fstat(file.fileno())
    return f'{stat.st_dev:x}-{stat.st_ino:x}', stat.st_size


def open_source(root, name, expected=''):
    if name not in NAMES and not ARCHIVE.fullmatch(name):
        raise ValueError('未知日志来源')
    candidates = [name]
    if expected:
        candidates.extend(item['id'] for item in sources(root) if item['id'] != name)
    for candidate in candidates:
        path = root / candidate
        if not path.resolve().is_relative_to(root.resolve()):
            continue
        try:
            file = open_shared(path)
        except FileNotFoundError:
            continue
        identity, size = file_id(file)
        if not expected or identity == expected:
            return file, identity, size, candidate
        file.close()
    return None, '', 0, name


class Reader:
    def __init__(self, file, stream, immutable=False, measure=False):
        self.file, self.stream, self.immutable = file, stream, immutable
        self.bytes_read = 0
        self.blocks = []
        self.timings = {key: 0.0 for key in ('read_ms','decode_ms','json_ms','filter_ms')} if measure else None

    def tick(self):
        return time.perf_counter() if self.timings is not None else 0

    def elapsed(self, key, start):
        if self.timings is not None:
            self.timings[key] += (time.perf_counter() - start) * 1000

    def read(self, offset, count):
        for start, block in self.blocks:
            if start <= offset and offset + count <= start + len(block):
                return block[offset - start:offset - start + count]
        start = self.tick()
        self.file.seek(offset)
        data = self.file.read(count)
        self.bytes_read += len(data)
        if len(data) >= 4096:
            self.blocks.insert(0, (offset, data))
            del self.blocks[2:]
        self.elapsed('read_ms', start)
        return data

    def signature(self, end):
        start = max(0, end - 64)
        return hashlib.blake2s(self.read(start, end - start), digest_size=8).hexdigest()

    def complete_end(self, size):
        if self.immutable:
            return size
        end = size
        while end:
            start = max(0, end - BLOCK)
            block = self.read(start, end - start)
            found = block.rfind(b'\n')
            if found >= 0:
                return start + found + 1
            end = start
        return 0

    def backward(self, end):
        line_end = end
        cursor = max(0, end - 1) if end and self.read(end - 1, 1) == b'\n' else end
        while cursor:
            start = max(0, cursor - BLOCK)
            for cached_start, cached in self.blocks:
                if start <= cached_start < cursor <= cached_start + len(cached):
                    start = cached_start
                    break
            block = self.read(start, cursor - start)
            split = block.rfind(b'\n')
            while split >= 0:
                line_start = start + split + 1
                yield line_start, line_end
                line_end = line_start
                split = block.rfind(b'\n', 0, split)
            cursor = start
        if line_end:
            yield 0, line_end

    def forward(self, start, end):
        line_start = start
        while start < end:
            block = self.read(start, min(BLOCK, end - start))
            if not block:
                break
            split = block.find(b'\n')
            while split >= 0:
                line_end = start + split + 1
                yield line_start, line_end
                line_start = line_end
                split = block.find(b'\n', split + 1)
            start += len(block)
        if self.immutable and line_start < end:
            yield line_start, end

    def record(self, start, end, args):
        raw = self.read(start, min(end - start, PREVIEW))
        truncated = len(raw) < end - start
        preview_bytes = raw
        now = self.tick()
        if truncated:
            # Ignore a partial code point at the preview boundary only.
            raw = raw.decode('utf-8-sig', 'replace')
            raw = raw.rstrip('\ufffd')
        else:
            raw = raw.decode('utf-8-sig', 'replace').rstrip('\r\n')
        self.elapsed('decode_ms', now)
        fields = {}
        if raw.startswith('{') and not truncated:
            now = self.tick()
            try:
                fields = json.loads(raw)
            except (ValueError, RecursionError):
                pass
            if not isinstance(fields, dict):
                fields = {}
            self.elapsed('json_ms', now)
        now = self.tick()
        stamp = TIME.search(str(fields.get('timestamp') or fields.get('time') or raw[:160]))
        stamp = stamp.group().replace('T', ' ') if stamp else ''
        level = LEVEL.search(raw[:200])
        explicit = fields.get('level') or fields.get('levelname') or fields.get('severity') or (level[1] if level else '')
        if not explicit:
            explicit = 'error' if LEGACY_ERROR.search(raw) else 'warning' if LEGACY_WARN.search(raw) else 'info'
        level = str(explicit).lower()
        level = LEVELS.get(level, level)
        if level not in ('error', 'warning', 'info', 'debug'):
            level = 'info'
        if args.get('level') and args['level'] != level:
            self.elapsed('filter_ms', now)
            return None
        since, until = (args.get(key, '').replace('T', ' ') for key in ('since', 'until'))
        if (since and stamp < since) or (until and (not stamp or stamp[:len(until)] > until)):
            self.elapsed('filter_ms', now)
            return None
        query = args.get('q', '')[:200].casefold()
        if query and query not in raw.casefold():
            if not truncated:
                self.elapsed('filter_ms', now)
                return None
            # UTF-8 matching includes data beyond the collapsed preview.
            import codecs
            decode = codecs.getincrementaldecoder('utf8')('replace')
            tail = ''
            for offset in range(start, end, BLOCK):
                latest = (tail + decode.decode(self.read(offset, min(BLOCK, end - offset)))).casefold()
                if query in latest:
                    break
                tail = latest[-len(query):]
            else:
                self.elapsed('filter_ms', now)
                return None
        origin = SOURCE.search(raw[:240])
        event = fields.get('event') or fields.get('kind')
        if not isinstance(event, str):
            match = EVENT.search(raw[:320])
            event = match[1] if match else ''
        summary = fields.get('message') or fields.get('msg')
        self.elapsed('filter_ms', now)
        row = {'stream': self.stream, 'offset': start, 'end': end, 'text': raw, 'long': truncated or len(raw) > 220,
               'level': level, 'time': stamp,
               'source': str(fields.get('source') or fields.get('logger') or (origin[1] if origin else ''))[:120]}
        if event:
            row['event'] = event[:160]
        if isinstance(summary, str) and summary:
            row['summary'] = summary[:500]
        if row['long']:
            row['fingerprint'] = hashlib.blake2s(preview_bytes, digest_size=8).hexdigest()
        return row


def page(root, args):
    name = args.get('source', MAIN)
    earlier = 'before' in args
    following = 'after' in args and not earlier
    archived = args.get('archived') == '1'
    file, stream, size, current = open_source(root, name, args.get('stream', '') if earlier or archived else '')
    if file is None:
        return {'rows': [], 'state': 'missing', 'sources': sources(root), 'read_bytes': 0}
    with file:
        reader = Reader(file, stream, bool(ARCHIVE.fullmatch(current) or current == 'diagnostic_log-previous.txt'),
                        args.get('measure')=='1')
        limit = max(1, min(5000, int(args.get('limit', '2000'))))
        offset = int(args.get('after', '0'))
        reset = following and (stream != args.get('stream') or not 0 <= offset <= size or
                               reader.signature(offset) != args.get('anchor'))
        if archived and reset:
            return {'rows': [], 'state': 'missing', 'read_bytes': reader.bytes_read}
        append = following
        if reset:
            # An open reader may observe the new file well after rotation.
            # Deliver that backlog from its start, without replacing old rows.
            offset = 0
        if earlier:
            end = int(args['before'])
            if not 0 <= end <= size or (args.get('before_anchor') and
                                       reader.signature(end) != args['before_anchor']):
                return {'rows': [], 'state': 'missing', 'read_bytes': reader.bytes_read}
        else:
            end = size if append else reader.complete_end(size)
        scans = reader.forward(offset, end) if append else reader.backward(end)
        rows = []
        cursor = offset if append else end
        for left, right in scans:
            cursor = right if append else left
            record = reader.record(left, right, args)
            if record is not None:
                rows.append(record)
            if len(rows) >= limit or (cursor - offset if append else end - cursor) >= PAGE_BYTES:
                break
        if not append:
            rows.reverse()
        result = {'rows': rows, 'stream': stream, 'state': 'reset' if reset else 'ok'}
        if append or not earlier:
            after = cursor if append else end
            result.update(after=after, anchor=reader.signature(after), more=(append and cursor < end
                                                                          and (len(rows) >= limit or cursor - offset >= PAGE_BYTES)))
        if not append:
            result.update(before=cursor or None, before_anchor=reader.signature(cursor) if cursor else None)
        if reset or (not append and not earlier):
            result['sources'] = sources(root)
        result['read_bytes'] = reader.bytes_read
        if reader.timings is not None:
            result['timings'] = reader.timings
        return result
