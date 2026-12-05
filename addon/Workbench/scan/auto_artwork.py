"""Incrementally gather directly decodable local Unity portraits and chapter art.

Never replaces existing/custom portraits. Ambiguous and atlas-only sprites are
reported for a later pass instead of installing an unverified image.
"""
import hashlib, json, os, pathlib, re
import scan_chapters

# 同一个进程里复用已经打开的 bundle，避免扫描阶段和提取阶段重复 load。
ENV_CACHE = {}
ENV_CACHE_LIMIT = 12

# 外观 prefab 在 bundle 内的容器路径前缀；catalog_index.PREFAB_PREFIX 与之相同。
SD_PREFAB_PREFIX = 'Assets/Resources_moved/Prefab/SD/'


def load_env(unity, path):
    key = str(path)
    env = ENV_CACHE.get(key)
    if env is not None:
        return env
    env = unity.load(key)
    if len(ENV_CACHE) >= ENV_CACHE_LIMIT:
        ENV_CACHE.pop(next(iter(ENV_CACHE)))
    ENV_CACHE[key] = env
    return env


def atomic_write(path, data, binary=False):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.write-tmp')
    if binary:
        tmp.write_bytes(data)
    else:
        tmp.write_text(data, encoding='utf8')
    os.replace(tmp, path)


def _read_source_index(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8-sig'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def load_source_paths(root):
    wb = pathlib.Path(root) / 'Workbench'
    base = _read_source_index(wb / 'data/portrait_source_paths.json')
    local = _read_source_index(wb / 'portrait_source_paths.local.json')
    result = dict(base) if isinstance(base, dict) else {}
    if isinstance(local, dict):
        for identity, key in local.items():
            if isinstance(identity, str) and isinstance(key, str) and key.startswith('Assets/'):
                result.setdefault(identity, key)
    return result


def save_source_backfill(root, backfill, appearances):
    if not backfill:
        return
    path = pathlib.Path(root) / 'Workbench/portrait_source_paths.local.json'
    local = _read_source_index(path)
    local = dict(local) if isinstance(local, dict) else {}
    existing = load_source_paths(root)
    for identity, key in backfill.items():
        if identity in appearances and isinstance(key, str) and key.startswith('Assets/') and identity not in existing:
            local[identity] = key
    if local:
        atomic_write(path, json.dumps(local, ensure_ascii=False, indent=2) + '\n')


def manifest_revision(manifest):
    blob = json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':')).encode('utf8')
    return hashlib.sha256(blob).hexdigest()[:16]


def prefilter_asset(key):
    """只有这些前缀可能包含头像/章节图，先粗筛再跑正则。"""
    low = str(key).lower().replace('\\', '/')
    return ('/sprite/' in low or '/skinpreview' in low or
            '/card_pack/' in low or 'stage-node-id_' in low)


def candidates(pools, known, local, *, root=None):
    result = {}
    def available(manifest, identity, folder):
        row = manifest.get(identity)
        if root is None:
            return identity in manifest
        if not isinstance(row, dict):
            return False
        name = row.get('file')
        return (isinstance(name, str) and
                re.fullmatch(r'[0-9a-f]{24}\.png', name) is not None and
                (pathlib.Path(root) / 'Workbench' / folder / name).is_file())
    for p in pools.values():
        for e in p.get('entries', []):
            ident = str(e.get('identity_id', ''))
            name = str(e.get('appearance_name', ''))
            if not ident or available(known, ident, 'portraits') or available(local, ident, 'local_portraits'):
                continue
            m = re.match(r'^(\d+)_', name)
            if m and not (ident.startswith('story_') and re.fullmatch(r'10[1-9]\d{2}|11[0-2]\d{2}', m.group(1))):
                result.setdefault(m.group(1), []).append(ident)
    return result


def prefab_sprite(env, appearance):
    """Return the visible default SpriteRenderer attached to this exact prefab."""
    names = {}; transforms = {}; parents = {}; owners = {}; renderers = []; objects = {}
    for obj in env.objects:
        try:
            objects[obj.path_id] = obj
            kind = obj.type.name
            if kind == 'GameObject':
                names[obj.path_id] = obj.parse_as_dict().get('m_Name', '')
            elif kind in ('Transform', 'RectTransform'):
                data = obj.parse_as_dict(); go = data['m_GameObject']['m_PathID']
                transforms[go] = obj.path_id; owners[obj.path_id] = go
                parents[obj.path_id] = data['m_Father']['m_PathID']
            elif kind == 'SpriteRenderer':
                renderers.append(obj.parse_as_dict())
        except Exception:
            continue
    found = []
    for data in renderers:
        go = data.get('m_GameObject', {}).get('m_PathID'); node = go
        for _ in range(64):
            parent = parents.get(transforms.get(node))
            if not parent or parent not in owners:
                break
            node = owners[parent]
        ref = data.get('m_Sprite') or {}; pid = ref.get('m_PathID')
        if names.get(node) != appearance or ref.get('m_FileID') or not pid or not data.get('m_Enabled', 1):
            continue
        obj = objects.get(pid)
        if obj and obj.type.name == 'Sprite':
            rank = {'[SpRenderer]': 0, 'FrontSprite': 1}.get(names.get(go), 2)
            found.append((rank, pid, obj))
    if not found:
        return None
    found.sort(key=lambda item: (item[0], item[1]))
    return found[0][2].read().image


def classify_asset(key):
    m = re.search(r'/Sprite/Unit/Portrait/(?:[^/]+/)*(\d+)_portrait\.png$', key, re.I)
    if m:
        return ('portrait', m.group(1))
    m = re.search(r'/SkinPreview/(?:[^/]+/)*(\d+)\.png$', key, re.I)
    if m:
        return ('preview', m.group(1))
    m = re.search(r'/SkinPreview-Archived/(?:[^/]+/)*(1(?:0[1-9]|1[0-2])\d{2})_[^/]*_idle\.png$', key, re.I)
    if m:
        return ('archive_preview', m.group(1))
    if re.search(r'/(?:Sprite/Chapter/[^/]+|card_pack/Canto_Pilgrimage|Sprite/Banner/banner_Dawn_en|stage-node-id_910603)\.png$', key, re.I):
        return ('chapter', pathlib.PurePosixPath(key).name)
    return None


def scan_bundle(payload, unity):
    """处理单个 bundle：建索引、收集别名、顺手恢复精确来源图片。"""
    bundle = str(payload['bundle'])
    targets = dict(payload['targets'])
    chapter_targets = payload.get('chapter_targets', {})
    known = set(payload['known_sources'])
    names = set(payload['appearance_names'])
    needs_discovery = payload['needs_discovery']
    needs_art_scan = payload['needs_art_scan']
    row = {'art_keys': [], 'prefab_keys': [], 'cab_keys': [],
           'fingerprint': payload['fingerprint']}
    aliases = {}
    saved = 0; failed = 0
    try:
        env = unity.load(bundle)
        row['cab_keys'] = [str(x) for x in getattr(env, 'cabs', ())]
        for key, obj in env.container.items():
            text = str(key)
            low = text.lower().replace('\\', '/')
            if (needs_discovery and '/prefab/sd/' in low and low.endswith('.prefab') and
                    pathlib.PurePosixPath(text).stem in names):
                row['prefab_keys'].append(text)
            if needs_discovery and ('/static-data/enemy/' in low or '/static-data/abnormality-unit/' in low):
                try:
                    raw = obj.read().m_Script
                    if isinstance(raw, bytes):
                        raw = raw.decode('utf-8-sig')
                    table = json.loads(raw)
                    for entry in table.get('list', []) if isinstance(table, dict) else []:
                        if isinstance(entry, dict) and isinstance(entry.get('appearance'), str):
                            values = aliases.setdefault(entry['appearance'], [])
                            for field in ('sdPortrait', 'viewid', 'nameID', 'id'):
                                value = entry.get(field)
                                if value is not None and str(value) not in values:
                                    values.append(str(value))
                except Exception:
                    pass
            if needs_art_scan and (low in known or prefilter_asset(low)) and classify_asset(text):
                row['art_keys'].append(text)
            dests = list(targets.get(low, ())) or None
            if '/sprite/chapter/' in low:
                basename = low.rsplit('/', 1)[-1]
                if basename in chapter_targets:
                    dests = (dests or []) + [chapter_targets[basename]]
            if dests:
                try:
                    image = obj.read().image
                    for dest in dests:
                        path = pathlib.Path(dest)
                        if path.is_file():
                            continue
                        path.parent.mkdir(parents=True, exist_ok=True)
                        tmp = path.with_name(path.name + '.resource-tmp')
                        image.save(tmp, format='PNG')
                        os.replace(tmp, path)
                        saved += 1
                except Exception:
                    failed += 1
    except Exception as exc:
        failed += 1
        row['error'] = str(exc)[:200]
    row['art_keys'] = list(dict.fromkeys(row['art_keys']))
    row['prefab_keys'] = list(dict.fromkeys(row['prefab_keys']))
    return {'row': row, 'aliases': aliases, 'saved': saved, 'failed': failed}


def scan_bundle_worker(payload):
    """子进程入口：UnityPy 必须在子进程里自己准备。"""
    from resource_tools import unity as get_unity
    UnityPy = get_unity()
    return scan_bundle(payload, UnityPy)


class BundleReader:
    """Resolve Unity external CABs across the player's downloaded cache."""
    def __init__(self, unity, paths, index=None):
        self.unity = unity
        self.paths = iter(paths)
        self.cabs = {}
        self._cab_loaded = {}
        if index:
            for path, row in index.items():
                for cab in row.get('cab_keys', []):
                    self.cabs.setdefault(cab.lower(), path)

    def find(self, name):
        name = name.lower()
        if name in self.cabs:
            return self.cabs[name]
        for path in self.paths:
            try:
                env = load_env(self.unity, path)
                for cab in env.cabs:
                    self.cabs.setdefault(str(cab).lower(), path)
            except Exception:
                continue
            if name in self.cabs:
                return self.cabs[name]
        return None

    def image(self, bundle, key):
        env = load_env(self.unity, bundle)
        loaded = self._cab_loaded.setdefault(str(bundle), set())
        for _ in range(12):
            try:
                return env.container[key].read().image
            except FileNotFoundError as exc:
                match = re.search(r'File (cab-[0-9a-f]+(?:\.ress)?) not found', str(exc), re.I)
                if not match:
                    raise
                cab = match.group(1).lower(); dep = self.find(cab)
                if dep is None or cab in loaded:
                    raise
                env.load_file(str(dep)); loaded.add(cab)
        raise ValueError('图片资源依赖过多')


def extract(root, cache, unity, files=None, *, game=None, index=None,
            progress=lambda *args, **kwargs: None, portraits=True, images=True,
            aliases=None, search_bundles=None, pools=None, sources=None):
    root = pathlib.Path(root); cache = pathlib.Path(cache)
    wb = root / 'Workbench'; out = wb / 'local_portraits'
    out.mkdir(parents=True, exist_ok=True)

    def load(path, default):
        try:
            return json.loads(pathlib.Path(path).read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            return default

    def report(stage, done, total, message='', **extra):
        progress(stage, done, total, message, **extra)

    manifest_path = out / 'local_portraits.json'
    manifest = load(manifest_path, {})
    pools = load(root / 'Assets/runtime/all_sinners_pools.json', {}) if pools is None else pools
    appearances = {str(e.get('identity_id', '')): str(e.get('appearance_name', ''))
                   for p in pools.values() for e in p.get('entries', [])}
    wanted = candidates(pools, load(wb / 'portrait_manifest.json', {}), manifest, root=root)
    source_paths = load_source_paths(root)
    if not isinstance(source_paths, dict):
        source_paths = {}
    source_lookup = {}
    for identity, source in source_paths.items():
        if identity in appearances and isinstance(source, str) and source.startswith('Assets/'):
            source_lookup.setdefault(source.lower().replace('\\', '/'), []).append(identity)
    already = {identity for identities in wanted.values() for identity in identities}
    curated = load(wb / 'portrait_manifest.json', {})
    for identity in source_paths:
        if identity not in appearances or identity in already:
            continue
        row = manifest.get(identity, {}); known = curated.get(identity, {})
        if isinstance(row, dict) and (out / str(row.get('file', ''))).is_file():
            continue
        if isinstance(known, dict) and (wb / 'portraits' / str(known.get('file', ''))).is_file():
            continue
        wanted['@' + identity] = [identity]
    if not portraits:
        wanted = {}

    def flush_manifest():
        atomic_write(manifest_path,
                     json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
        return manifest_revision(manifest)

    matches = {}; explicit = {}; chapters = {}; errors = []
    bundle_paths = ([cache / key for key in index] if index is not None else
                    list(files if files is not None else
                         (pathlib.Path(d) / '__data' for d, _, f in os.walk(cache) if '__data' in f)))
    indexed = ({str(cache / key): row for key, row in index.items()} if index is not None else None)
    reader = BundleReader(unity, bundle_paths, indexed)
    if search_bundles:
        ordered = [str(p) for p in bundle_paths]
        known_paths = set(ordered)
        ordered.extend(str(p) for p in search_bundles if str(p) not in known_paths)
        reader.paths = iter(ordered)
    if sources is not None:
        # 目录只用来补 prefab 索引，不参与 art 路径：候选取自 index，这样
        # BundleReader 仍拿得到 cab_keys，外部贴图 CAB 才能 O(1) 命中。
        pass
    if index is not None:
        paths = ((cache / key, row['art_keys']) for key, row in index.items())
    else:
        paths = ((p, None) for p in bundle_paths)
    for path, keys in paths:
        try:
            if keys is None:
                keys = load_env(unity, path).container
            for key in keys:
                for identity in source_lookup.get(str(key).lower().replace('\\', '/'), ()):
                    explicit.setdefault(identity, []).append((str(path), key, 'known_source'))
                if not prefilter_asset(key):
                    continue
                hit = classify_asset(key)
                if not hit:
                    continue
                kind, ident = hit
                if kind == 'chapter':
                    chapters.setdefault(ident, []).append((str(path), key))
                else:
                    matches.setdefault(ident, []).append((str(path), key, kind))
        except Exception as exc:
            errors.append({'bundle': str(path), 'error': str(exc)[:200]})

    added = []; unresolved = []; backfill = {}
    for count, (ident, identities) in enumerate(wanted.items(), 1):
        revision = manifest_revision(manifest)
        report('portraits', count, len(wanted), '正在提取外观头像',
               added=len(added), revision=revision)
        rows = matches.get(ident, [])
        if not rows and aliases:
            alternatives = {str(alt) for identity in identities
                            for alt in aliases.get(appearances.get(identity, ''), ())
                            if str(alt) in matches}
            if len(alternatives) == 1:
                rows = matches[next(iter(alternatives))]
        for identity in identities:
            preferred = (explicit.get(identity) or
                         [r for r in rows if r[2] == 'portrait'] or
                         [r for r in rows if r[2] == 'preview'] or
                         [r for r in rows if r[2] == 'archive_preview'])
            if len({str(row[1]).lower().replace('\\', '/') for row in preferred}) != 1:
                unresolved.append(identity)
                continue
            failure = None
            for bundle, key, kind in preferred:
                try:
                    img = reader.image(bundle, key)
                    filename = hashlib.sha256(key.encode('utf8')).hexdigest()[:24] + '.png'
                    tmp = out / (filename + '.tmp')
                    img.save(tmp, format='PNG'); os.replace(tmp, out / filename)
                    manifest[identity] = {'file': filename, 'source': key, 'kind': kind}
                    added.append(identity)
                    backfill[identity] = key
                    # 每成功一张就落盘，前端可以边扫边显示。
                    revision = flush_manifest()
                    report('portraits', count, len(wanted), '已提取 ' + identity,
                           added=len(added), revision=revision)
                    failure = None
                    break
                except Exception as exc:
                    failure = {'asset': key, 'error': str(exc)[:200]}
            if failure is not None:
                unresolved.append(identity); errors.append(failure)

    report('prefab', 0, 1, '正在检查外观 prefab', added=len(added),
           revision=manifest_revision(manifest))
    prefab_index = {}
    if sources is not None:
        if portraits:
            for key, path in sources.items():
                if key.startswith(SD_PREFAB_PREFIX) and key.endswith('.prefab'):
                    prefab_index.setdefault(pathlib.PurePosixPath(key).stem, []).append(
                        (pathlib.Path(path), key))
    elif index:
        for rel, row in index.items():
            for key in row.get('prefab_keys', []):
                prefab_index.setdefault(pathlib.PurePosixPath(key).stem, []).append((cache / rel, key))
    if prefab_index:
        from custom_portraits import get as custom_image
        for identity, look in appearances.items():
            if identity.startswith('story_WBImp_') or identity == 'story_BRolandBaseAppearance':
                continue
            if custom_image(root, identity) is not None or identity in added:
                continue
            existing = manifest.get(identity, {})
            if isinstance(existing, dict) and (out / str(existing.get('file', ''))).is_file():
                continue
            known = load(wb / 'portrait_manifest.json', {}).get(identity, {})
            if isinstance(known, dict) and (wb / 'portraits' / str(known.get('file', ''))).is_file():
                continue
            options = prefab_index.get(look, [])
            if len(options) != 1:
                continue
            path, key = options[0]
            try:
                image = prefab_sprite(load_env(unity, path), look)
                if image is None:
                    continue
                filename = hashlib.sha256(('prefab:' + key).encode('utf8')).hexdigest()[:24] + '.png'
                tmp = out / (filename + '.tmp')
                image.save(tmp, format='PNG'); os.replace(tmp, out / filename)
                manifest[identity] = {'file': filename, 'source': key, 'kind': 'prefab_sprite'}
                added.append(identity); backfill[identity] = key
                if identity in unresolved:
                    unresolved.remove(identity)
                revision = flush_manifest()
                report('prefab', 1, 1, '已提取 ' + identity,
                       added=len(added), revision=revision)
            except Exception as exc:
                errors.append({'asset': key, 'error': str(exc)[:200]})
    if added:
        flush_manifest()
    save_source_backfill(root, backfill, appearances)

    report('chapter', 0, 1, '正在检查章节图片', added=len(added),
           revision=manifest_revision(manifest))
    folder = wb / 'chapter_art'
    manifest_file = folder / 'discovered-assets.json'
    previous = scan_chapters.read(manifest_file)
    known = dict(previous)
    cards_file = folder / 'chapters.discovered.json'
    old_cards = scan_chapters.read(cards_file)
    curated = load(wb / 'data/chapter_cards.json', {})
    curated.update(scan_chapters.read(folder / 'chapters.json'))
    detected = scan_chapters.detect(game, chapters, errors)
    new_images = []
    for count, (name, options) in enumerate(sorted(chapters.items(), key=lambda pair: pair[1][0][0]), 1):
        report('chapter', count, len(chapters), '正在提取章节图片',
               added=len(added), revision=manifest_revision(manifest))
        if not images or len({key.lower().replace('\\', '/') for _, key in options}) != 1:
            continue
        bundle, key = options[0]
        mark = index[str(pathlib.Path(bundle).relative_to(cache))]['fingerprint'] if index is not None else None
        filename = hashlib.sha256(key.encode('utf8')).hexdigest()[:24] + '.png'
        if previous.get(name, {}).get('fingerprint') == mark and (folder / filename).is_file():
            continue
        failure = None
        for candidate, candidate_key in dict.fromkeys(options):
            try:
                img = reader.image(candidate, candidate_key)
                folder.mkdir(parents=True, exist_ok=True)
                tmp = folder / (filename + '.tmp')
                img.save(tmp, format='PNG'); os.replace(tmp, folder / filename)
                mark = index[str(pathlib.Path(candidate).relative_to(cache))]['fingerprint'] if index is not None else None
                known[name] = dict(file=filename, source=candidate_key, fingerprint=mark)
                new_images.append(name); failure = None; break
            except Exception as exc:
                failure = dict(asset=candidate_key, error=str(exc)[:200])
        if failure:
            errors.append(failure)
    report('chapter', len(chapters), len(chapters), '章节图片检查完成',
           added=len(added), revision=manifest_revision(manifest))
    if images and known != previous:
        scan_chapters.save(manifest_file, known)
    art = {name.lower(): row for name, row in known.items()}
    cards = dict(old_cards)
    missing = []
    for key, row in detected.items():
        card = dict(row)
        asset = card.pop('asset') or ''
        image = art.get(asset.lower(), {}).get('file')
        if images and image and (folder / image).is_file():
            card.update(image=image, art_note='本地游戏章节图片')
        elif images and not (curated.get(key, {}).get('image') and (folder / curated[key]['image']).is_file()):
            missing.append(key)
        cards[key] = card
    scan_chapters.save(cards_file, cards)
    return dict(added=added, unresolved=unresolved, chapters_detected=len(detected),
                new_chapters=sorted(set(detected) - set(old_cards) - set(curated)),
                disabled=not images, chapter_extracted=new_images,
                chapter_unresolved=missing, errors=errors)
