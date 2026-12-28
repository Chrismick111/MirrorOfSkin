"""Locate a cached bundle from the Addressables binary catalog.

The catalog maps every asset key to a location, and each location's first bundle
dependency carries the AssetBundleRequestOptions whose ``bundle_name`` is the
Unity download cache's outer folder. The inner folder is the 32-hex prefix of the
bundle file name, so a known asset resolves to exactly one file:

    <cache_root>/<bundle_name>/<32-hex of bundle file name>/__data

``internal_id`` is the asset path inside the bundle, which is the same container
key the scanners enumerate. Building ``internal_id -> bundle`` therefore answers
"which bundle holds this prefab or sprite" without opening a single bundle.

Format notes (verified against Limbus Company's shipped catalog):
  - header: magic(i32), version(i32), KeysOffset, IdOffset, InstanceProviderOffset,
    SceneProviderOffset, InitObjectsArrayOffset, BuildResultHashOffset (u32 each).
  - strings are offset-encoded: 0x80000000 = UTF16, 0x40000000 = dynamic (segmented,
    low 30 bits = offset). A basic string stores its int32 length at (offset-4); a
    dynamic string is a linked list of parts joined by a separator.
  - arrays store their byte length at (offset-4).
  - Never search the file for plain text: long keys are split on separators and
    deduplicated into a shared string pool, so a literal search both misses and
    false-matches. Parse the structures instead.
"""
from functools import lru_cache
import hashlib
import json
import os
import pathlib
import re

MAGIC = b'\x42\x89\xe3\x0d'
MASK_DYN, MASK_UNI, MASK_OFF = 0x40000000, 0x80000000, 0x3FFFFFFF
ENV_CATALOG_DIR = 'LIMBUS_ADDRESSABLE_CATALOG_DIR'
MAP_NAME = 'catalog-map-%s-%s.json'

# Internal ids the workbench can use: appearance prefabs, every sprite family
# auto_artwork.classify_asset recognises, and the static tables that map an
# appearance name to the portrait id it actually uses. Both scanners share this
# one set so the parsed map is built once and read from disk afterwards.
PREFAB_PREFIX = 'Assets/Resources_moved/Prefab/SD/'
RELEVANT_PATTERNS = (
    r'/Prefab/SD/.*\.prefab$',
    r'/Sprite/Unit/Portrait/',
    r'/SkinPreview/',
    r'/SkinPreview-Archived/',
    r'/Sprite/Chapter/',
    r'card_pack/Canto_Pilgrimage',
    r'Sprite/Banner/banner_Dawn_en',
    r'stage-node-id_910603',
    r'static-data/(?:enemy|abnormality-unit)/',
)


class Catalog:
    """Read-only view of one binary catalog file."""

    def __init__(self, path):
        self.data = pathlib.Path(path).read_bytes()
        if self.data[:4] != MAGIC:
            raise ValueError('catalog magic 不符：%s' % path)
        self.version = int.from_bytes(self.data[4:8], 'little', signed=True)
        if not 1 <= self.version <= 3:
            raise ValueError('不支持的 catalog 版本 %d：%s' % (self.version, path))
        self.keys_off = int.from_bytes(self.data[8:12], 'little')
        self._cache = {}

    def i32(self, p):
        return int.from_bytes(self.data[p:p + 4], 'little', signed=True)

    def u32(self, p):
        return int.from_bytes(self.data[p:p + 4], 'little')

    def _basic_string(self, off, uni):
        ln = self.i32(off - 4)
        return self.data[off:off + ln].decode('utf-16-le' if uni else 'latin-1')

    def _dynamic_string(self, off, sep):
        parts, pos = [], off
        for _ in range(100000):
            part_off = self.u32(pos)
            nxt = self.u32(pos + 4)
            parts.append(self.string(part_off))
            if nxt == 0xFFFFFFFF:
                break
            pos = nxt
        if len(parts) == 1:
            return parts[0]
        return sep.join(reversed(parts) if self.version > 1 else parts)

    def string(self, enc, sep=None):
        if enc == 0xFFFFFFFF:
            return None
        cache_key = (enc, sep)
        if cache_key in self._cache:
            return self._cache[cache_key]
        uni = bool(enc & MASK_UNI)
        dynamic = bool(enc & MASK_DYN) and bool(sep)
        off = enc & MASK_OFF
        value = self._dynamic_string(off, sep) if dynamic else self._basic_string(off, uni)
        self._cache[cache_key] = value
        return value

    def offset_array(self, enc):
        if enc == 0xFFFFFFFF:
            return []
        ln = self.i32(enc - 4)
        return [self.u32(enc + 4 * i) for i in range(ln // 4)]

    def iter_keys(self):
        """Yield (key, locationListOffset) for every catalog key."""
        offsets = self.offset_array(self.keys_off)
        for i in range(0, len(offsets), 2):
            if i + 1 >= len(offsets):
                break
            try:
                key = self._decode_string(offsets[i])
            except Exception:
                continue
            yield key, offsets[i + 1]

    def _decode_string(self, off):
        """Decode a serialized System.String wrapper (DecodeV2 of one value)."""
        if off == 0xFFFFFFFF:
            return None
        obj_off = self.u32(off + 4)
        if obj_off == 0xFFFFFFFF:
            return ''
        s_off = self.u32(obj_off)
        sep_byte = self.data[obj_off + 4]
        return self.string(s_off, chr(sep_byte) if sep_byte else None)

    def _bundle_options(self, off):
        """AssetBundleRequestOptions -> {'bundle_name': ...} or None."""
        if off == 0xFFFFFFFF:
            return None
        obj_off = self.u32(off + 4)
        if obj_off == 0xFFFFFFFF:
            return None
        name_off = self.u32(obj_off + 4)
        if name_off == 0xFFFFFFFF:
            return None
        return {'bundle_name': self.string(name_off, '_')}

    def primary_bundles(self, list_off):
        """Yield (internal_id, (outer, inner)) for one key's locations.

        Only the first bundle dependency is used: later dependencies are shared
        helpers (shaders, monoscripts) that every asset references.
        """
        for loc in self.offset_array(list_off):
            internal = self.string(self.u32(loc + 4), '/')
            options = None
            for dep in self.offset_array(self.u32(loc + 12)):
                options = self._bundle_options(self.u32(dep + 20))
                if options and options.get('bundle_name'):
                    internal_id = self.string(self.u32(dep + 4), '/') or ''
                    match = re.search(r'([0-9a-f]{32})', os.path.basename(internal_id), re.I)
                    if match:
                        yield internal, (options['bundle_name'], match.group(1).lower())
                        break


def catalog_paths(game_dir):
    """Installed catalog plus every downloaded one, in resolution order.

    An explicit LIMBUS_ADDRESSABLE_CATALOG_DIR wins; otherwise the game's own
    StreamingAssets catalog comes first and the Unity download cache's catalogs
    follow, because downloaded content is what a player actually has on disk.
    """
    if game_dir is None:
        return ()
    data = pathlib.Path(game_dir) / 'LimbusCompany_Data'
    installed = data / 'StreamingAssets/aa/catalog.bin'
    override = os.environ.get(ENV_CATALOG_DIR)
    if override:
        downloaded = pathlib.Path(override)
    else:
        try:
            title = [line.strip() for line in (data / 'app.info').read_text(encoding='utf-8-sig').splitlines()[:2]]
        except (OSError, ValueError):
            return (installed,)
        if len(title) != 2 or any(part in ('', '.', '..') or pathlib.Path(part).name != part for part in title):
            return (installed,)
        profile = pathlib.Path(os.environ.get('USERPROFILE') or pathlib.Path.home())
        downloaded = profile / 'AppData/LocalLow' / title[0] / title[1] / 'com.unity.addressables'
    return (installed, *sorted(downloaded.glob('catalog*.bin')))


def static_bundle_records(blob):
    """Extract the static-data bundle path and cache key from catalog records."""
    for match in re.finditer(rb'static_s[0-9]+_[0-9]+_assets_all_([a-f0-9]{32})\.bundle', blob):
        version = match[1].decode('ascii')
        fields = match.end() + 8
        start = fields + 20
        key = blob[start:start + 32]
        if (blob[fields:start] == bytes.fromhex(version) + b'\x20\x00\x00\x00'
                and re.fullmatch(rb'[a-f0-9]{32}', key)):
            yield match[0].decode('ascii'), key.decode('ascii'), version


@lru_cache(maxsize=4)
def _static_records(path, modified, size):
    return tuple(static_bundle_records(path.read_bytes()))


def complete_bundle_header(path):
    """Require a complete UnityFS header and the declared on-disk length."""
    import struct
    try:
        with path.open('rb') as stream:
            size = os.fstat(stream.fileno()).st_size
            header = stream.read(256)
        if not header.startswith(b'UnityFS\0') or len(header)<12:
            return False
        version = struct.unpack_from('>I',header,8)[0]
        if version not in (6,7,8): return False
        first = header.index(b'\0',12)
        second = header.index(b'\0',first+1)
        if first==12 or second==first+1: return False
        offset=second+1
        total, packed, unpacked, flags = struct.unpack_from('>QIII',header,offset)
        data_start = offset+20
        if version>=7: data_start = (data_start+15) & ~15
        return total==size and 0<packed<=size-data_start and unpacked>0
    except (OSError,ValueError,struct.error):
        return False

def current_static_bundle(game_dir):
    """Check one critical data dependency; never scan or hash all bundles."""
    paths = catalog_paths(game_dir)
    if not paths:
        return None
    path = paths[-1]
    stat = path.stat()
    resources = os.environ.get('LIMBUS_RESOURCE_ROOT')
    if resources:
        cache = pathlib.Path(resources)
    else:
        try:
            lines = (pathlib.Path(game_dir) / 'LimbusCompany_Data/app.info').read_text(encoding='utf-8-sig').splitlines()
        except OSError:
            lines = []
        title = [part.strip() for part in lines[:2]]
        cache = None
        if len(title) == 2 and all(part not in ('', '.', '..') and pathlib.Path(part).name == part for part in title):
            profile = pathlib.Path(os.environ.get('USERPROFILE') or pathlib.Path.home())
            cache = profile / 'AppData/LocalLow/Unity' / '_'.join(title)
    installed = pathlib.Path(game_dir) / 'LimbusCompany_Data/StreamingAssets/aa'
    for name, key, version in _static_records(path, stat.st_mtime_ns, stat.st_size):
        choices = list(installed.glob('*/' + name))
        if cache is not None:
            choices.insert(0, cache / key / version / '__data')
        for candidate in choices:
            if complete_bundle_header(candidate):
                return candidate
    return None


def signature(paths):
    """Cheap identity for the catalog set; moves when the game updates."""
    parts = []
    for path in paths:
        try:
            parts.append(path.name + ':' + path.with_suffix('.hash').read_text(encoding='utf-8-sig').strip())
            continue
        except (OSError, ValueError):
            pass
        try:
            stat = path.stat()
            parts.append('%s:%d:%d' % (path.name, stat.st_size, stat.st_mtime_ns))
        except OSError:
            continue
    return hashlib.sha256('\n'.join(parts).encode('utf-8')).hexdigest()


def internal_map(game_dir, cache_dir, patterns, *, _paths=None):
    """{internal_id: (outer, inner)} for internal ids matching any pattern.

    Cached per catalog signature and pattern set, so only the first run pays for
    parsing; afterwards this is one small JSON read.
    """
    paths = catalog_paths(game_dir) if _paths is None else _paths
    if not paths:
        return None
    tag = hashlib.sha256('\n'.join(patterns).encode('utf-8')).hexdigest()[:12]
    target = pathlib.Path(cache_dir) / (MAP_NAME % (signature(paths)[:16], tag))
    try:
        stored = json.loads(target.read_text(encoding='utf-8'))
        if isinstance(stored, dict):
            return {k: tuple(v) for k, v in stored.items()
                    if isinstance(v, list) and len(v) == 2}
    except (OSError, ValueError, TypeError):
        pass
    compiled = [re.compile(p, re.I) for p in patterns]
    found = {}
    parsed = 0
    for path in paths:
        try:
            catalog = Catalog(path)
        except (OSError, ValueError):
            continue
        parsed += 1
        for key, offset in catalog.iter_keys():
            if not isinstance(key, str):
                continue
            for internal, pair in catalog.primary_bundles(offset):
                if not internal or internal in found:
                    continue
                if any(rx.search(internal) for rx in compiled):
                    found[internal] = pair
    if not parsed:
        return None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + '.tmp')
        temp.write_text(json.dumps(found, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        os.replace(temp, target)
    except OSError:
        pass
    return found


def cache_paths(roots, pairs):
    """Resolve (outer, inner) pairs to the __data files that exist on disk."""
    found = set()
    for outer, inner in pairs:
        for root in roots:
            candidate = pathlib.Path(root) / outer / inner / '__data'
            if candidate.is_file():
                found.add(candidate)
                break
    return sorted(found)


def bundle_paths_for(game_dir, roots, cache_dir, patterns, prefix=None):
    """Cache __data paths whose bundle holds a matching internal id.

    ``prefix`` narrows the result to one internal-id family (the appearance
    prefabs) without changing which map is cached, so both scanners share one
    parse. Returns None when no catalog is readable or nothing resolved, so
    callers keep their full cache walk instead of silently finding nothing.
    """
    try:
        mapping = internal_map(game_dir, cache_dir, patterns)
    except (OSError, ValueError):
        return None
    if not mapping:
        return None
    pairs = {pair for internal, pair in mapping.items()
             if prefix is None or internal.startswith(prefix)}
    paths = cache_paths(roots, pairs)
    # A stale installed catalog may shadow an exact downloaded prefab.
    # Only unambiguous, existing replacements qualify; never guess by basename.
    if prefix == PREFAB_PREFIX and len(paths) < len(pairs):
        missing = {name for name,pair in mapping.items() if name.startswith(prefix)
                   and not cache_paths(roots,[pair])}
        alternatives = {}
        for downloaded in catalog_paths(game_dir)[1:]:
            try:
                newer = internal_map(game_dir,cache_dir,patterns,_paths=(downloaded,)) or {}
            except (OSError,ValueError):
                continue
            for name in missing.intersection(newer):
                alternatives.setdefault(name,set()).update(cache_paths(roots,[newer[name]]))
        paths = sorted(set(paths).union(*(values for values in alternatives.values() if len(values)==1)))
    return paths or None
