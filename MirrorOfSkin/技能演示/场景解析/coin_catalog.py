"""Discover playable attack slots and join them to authored skill coin costs."""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re

import mos_data
import performance_scene
import resource_catalog
from resource_tools import unity
from scan_units import _catalog_paths
from skill_ui import (_appearance, _archive_index, _author_units, _identifier,
                      _key, _pattern_skills, _rows, _scope_data)
from stock_coin_recipe import _list

_MOTION = re.compile(r'S([1-9]|1[0-9]|2[01])', re.I)
_DEFENSE_TYPES = {'GUARD', 'EVADE', 'COUNTER'}


def _attack_detail(motion):
    match = _MOTION.fullmatch(motion) if isinstance(motion, str) else None
    if match:
        number = int(match[1])
        return number + (6 if number <= 10 else 13)
    return None


def _entries(document):
    return (entry for group in document.values() if isinstance(group, dict)
            for entry in group.get('entries', []) if isinstance(entry, dict))


def _imported_entry(identity, data_root):
    try:
        path = Path(data_root or mos_data.data_dir(create=False)) / 'Assets/runtime/all_sinners_pools.json'
        document = json.loads(path.read_bytes())
        return next((entry for entry in _entries(document) if entry.get('identity_id') == identity), {})
    except (OSError, ValueError, AttributeError):
        return {}


def _groups(scene, evidence, verified=None):
    claims = defaultdict(set)
    for detail, ident, count in evidence:
        claims[detail].add((ident, count))
    groups = {}
    for skill in scene['skills']:
        detail = skill['detail']
        if not (7 <= detail <= 16 or 24 <= detail <= 34) or (verified is not None and detail not in verified):
            continue
        if not any(part.get('source') and part.get('duration', 1) > 0 for part in skill['parts']):
            continue
        groups.setdefault(detail, skill)
    result = []
    for detail, skill in sorted(groups.items()):
        options = sorted({count for _, count in claims[detail] if count is not None})
        status = ('ambiguous' if len(options) > 1 else 'known'
                  if options and all(count is not None for _, count in claims[detail]) else 'unknown')
        number = detail - (6 if detail <= 16 else 13)
        result.append(dict(detail=detail, label=f'S{number}', coins=options[0] if status == 'known' else None,
                           skillId=skill['id'], coinStatus=status, coinOptions=options))
    return result


def _skill_index(skills):
    by_id = defaultdict(list)
    for skill in skills:
        if ident := _identifier(skill.get('id')):
            by_id[ident].append(skill)
    return by_id


def _skill_evidence(appearance, units, skills):
    """Pair selected unit definitions with gameplay skill records and authored motion names."""
    key = _appearance(appearance)
    owners = [unit for unit in units if _appearance(unit.get('appearance')) == key]
    return _evidence_for(key, owners, _skill_index(skills))


def _evidence_for(key, owners, by_id, *, with_order=False):
    declared = set()
    defenses = set()
    for owner in owners:
        declared.update(_identifier(row.get('skillId')) for row in _list(owner.get('attributeList'))
                        if isinstance(row, dict))
        defenses.update(_identifier(value) for value in _list(owner.get('defenseSkillIDList')))
        declared.update(_pattern_skills(owner.get('patternList')))
        declared.update(_identifier(value) for value in _list(owner.get('skillIDList')))
    for ident in sorted(declared - defenses - {None}):
        for definition in by_id.get(ident, ()):
            levels = definition.get('skillData')
            if not isinstance(levels, list):
                # Enemy definitions can store the skill directly.
                levels = [definition]
            current = {}
            for level in sorted((row for row in levels if isinstance(row, dict)),
                                key=lambda row: _identifier(row.get('gaksungLevel')) or 0):
                current.update(level)
                if isinstance(current.get('defType'), str) and current['defType'] in _DEFENSE_TYPES:
                    continue
                motion, look = current.get('skillMotion'), key
                abilities = _list(current.get('abilityScriptList'))
                overrides = [row['scriptName'] for row in abilities if isinstance(row, dict)
                             and isinstance(row.get('scriptName'), str)]
                appearances = {_appearance(name.removeprefix('ChangeAppearance_')) for name in overrides
                               if name.startswith('ChangeAppearance_')}
                motions = {name.removeprefix('ChangeSkillMotion_') for name in overrides
                           if name.startswith('ChangeSkillMotion_')}
                if len(appearances) > 1 or len(motions) > 1:
                    continue
                look = next(iter(appearances), look)
                motion = next(iter(motions), motion)
                coins = current.get('coinList')
                if look == key and (detail := _attack_detail(motion)) is not None:
                    count = len(coins) if (isinstance(coins, list) and 0 < len(coins) <= 128
                                           and all(isinstance(coin, dict) for coin in coins)) else None
                    if with_order:
                        yield detail, ident, count, _coin_order(coins, overrides) if count else ()
                    else:
                        yield detail, ident, count


def _coin_order(coins, overrides):
    # A motion-changing ability supplies its own fragment selection, handled by
    # the importer materializing that private route. Do not guess from coin count.
    if any(name.startswith('ChangeSkillMotion_') for name in overrides):
        return ()
    order = []
    for index, coin in enumerate(coins, 1):
        scripts = _list(coin.get('abilityScriptList'))
        if any(isinstance(row, dict) and str(row.get('scriptName', '')).startswith(
                ('ChangeSkillMotion_', 'ChangeAppearance_')) for row in scripts):
            return ()
        part = coin.get('actionIndex', index)
        if type(part) is not int or not 1 <= part <= 128:
            return ()
        order.append(part)
    return tuple(order)


def import_evidence(archive, records):
    """Retain gameplay evidence for the exact declaration chosen at import."""
    @lru_cache(maxsize=None)
    def members():
        return _archive_index(archive)

    @lru_cache(maxsize=None)
    def scope(root):
        return _scope_data(archive, members(), root, None)[0]

    for record in records:
        entry = record.get('entry', {})
        owner = entry.get('private_declaration')
        if not isinstance(owner, dict) or not isinstance(owner.get('root'), str):
            continue
        target = _identifier(owner.get('personality'))
        address = record.get('_source_address')
        if not target or not address:
            continue
        definitions = scope(_key(owner['root']))
        units = _author_units(definitions, target, address)
        # The importer's declaration binds these unit/part records to the selected prefab.
        selected = [dict(unit, appearance=address) for unit in units]
        routes = set(_evidence_for(_appearance(address), selected, _skill_index(definitions['skill']), with_order=True))
        rows = {row[:3] for row in routes}
        sequences = sorted([detail, ident, list(order)] for detail, ident, _, order in routes if order)
        if sequences:
            entry['original_coin_sequences'] = sequences
        if rows:
            entry['original_coin_costs'] = [list(row) for row in
                                            sorted(rows, key=lambda item: (item[0], item[1], item[2] or 0))]


def _cache_candidates(blob):
    return static_bundle_records(blob)


@lru_cache(maxsize=4)
def _catalog_candidates(catalog, mtime_ns, size):
    return tuple(_cache_candidates(catalog.read_bytes()))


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


def static_asset_json(content):
    """UnityPy may expose a BOM-prefixed TextAsset as a decoded string."""
    return json.loads(content.removeprefix('\ufeff') if isinstance(content, str) else content)


def _stock_path(roots):
    game = roots.get('game_dir')
    resource = roots.get('resource_root')
    if game is None:
        return None
    for catalog in reversed(_catalog_paths(game)):
        try:
            stat = catalog.stat()
            candidates = _catalog_candidates(catalog, stat.st_mtime_ns, stat.st_size)
        except OSError:
            continue
        for filename, key, version in candidates:
            local = Path(resource) / key / version / '__data' if resource else None
            if local and local.is_file():
                return local
            for path in catalog.parent.glob('*/' + filename):
                if path.is_file():
                    return path
    return None


@lru_cache(maxsize=2)
def _stock_evidence(path, modified_ns, size):
    reader = unity()
    resource_catalog._ensure_unity_config(reader)
    env = reader.load(str(path))
    units, skills = [], []
    for address, pointer in env.container.items():
        prefix = 'assets/resources_moved/staticdata/static-data/'
        folder = address.casefold().removeprefix(prefix).split('/', 1)[0]
        if not address.casefold().startswith(prefix) or folder not in (
                'personality', 'enemy', 'enemy-unit', 'assistant', 'abnormality-unit', 'abnormality-part', 'skill'):
            continue
        try:
            content = pointer.read().m_Script
            rows = _rows(static_asset_json(content))
        except (AttributeError, KeyError, OSError, TypeError, ValueError):
            continue
        (skills if folder == 'skill' else units).extend(rows)
    by_appearance = defaultdict(list)
    for unit in units:
        if key := _appearance(unit.get('appearance')):
            by_appearance[key].append(unit)
    by_id = _skill_index(skills)
    return {key: frozenset(_evidence_for(key, owners, by_id, with_order=True)) for key, owners in by_appearance.items()}


def _route_evidence(config):
    for line in config:
        if line.startswith('S|'):
            for route in line[2:].split(';'):
                fields = route.split(',')
                if len(fields) == 5 and all(re.fullmatch(r'[0-9]{1,10}', field) for field in fields):
                    skill, _, count, detail, _ = map(int, fields)
                    if 1 <= count <= 128:
                        yield detail, skill, count


def catalog(appearance, roots=None, *, data_root=None, addon=None):
    roots = roots or resource_catalog.resolve_roots()
    scene = performance_scene.load(appearance, roots, data_root=data_root, addon=addon, decode_frames=False)
    if not scene['skills']:
        return []
    evidence = []
    verified = None
    if scene.get('imported'):
        identity = scene['imported']['identity']
        entry = _imported_entry(identity, data_root)
        verified = entry.get('verified_attack_details')
        if not isinstance(verified, list):
            verified = None
        evidence = [tuple(row) for row in entry.get('original_coin_costs', [])
                    if isinstance(row, list) and len(row) == 3 and type(row[0]) is int
                    and type(row[1]) is int and (row[2] is None or type(row[2]) is int and 1 <= row[2] <= 128)]
        locator = performance_scene.import_packages.locator_path(
            data_root or mos_data.data_dir(create=False), identity)
        try:
            config = performance_scene._regular_file(locator.with_suffix('.cfg'), 16_384)
            routes = list(_route_evidence(config.read_text(encoding='ascii').splitlines()))
            # Generated routes describe the actual slot after remapping.
            routed = {row[0] for row in routes}
            evidence = [row for row in evidence if row[0] not in routed] + routes
        except (OSError, ValueError):
            pass
    elif path := _stock_path(roots):
        try:
            stat = path.stat()
            stock = _stock_evidence(path, stat.st_mtime_ns, stat.st_size)
            evidence = [row[:3] for row in stock.get(_appearance(scene['appearance']), ())]
        except (OSError, ValueError, RuntimeError):
            pass
    return _groups(scene, evidence, verified)


def order_evidence(scene, roots, data_root):
    """Return verified coin routes without reading the appearance scene again."""
    if scene.get('imported'):
        identity = scene['imported']['identity']
        entry = _imported_entry(identity, data_root)
        recorded = []
        for row in entry.get('original_coin_sequences', ()):
            if not isinstance(row, list) or len(row) != 3:
                continue
            detail, ident, order = row
            if (type(detail) is int and type(ident) is int and isinstance(order, list)
                    and 1 <= len(order) <= 128 and all(type(value) is int and 1 <= value <= 128 for value in order)):
                recorded.append((detail, ident, len(order), tuple(order)))
        locator = performance_scene.import_packages.locator_path(data_root or mos_data.data_dir(create=False), identity)
        try:
            config = performance_scene._regular_file(locator.with_suffix('.cfg'), 16_384)
            routes = [(detail, ident, count, tuple(range(1, count+1))) for detail, ident, count
                      in _route_evidence(config.read_text(encoding='ascii').splitlines())]
        except (OSError, ValueError):
            routes = []
        generated = {row[0] for row in routes}
        return [row for row in recorded if row[0] not in generated] + routes
    try:
        path = _stock_path(roots)
        if path:
            stat = path.stat()
            return _stock_evidence(path, stat.st_mtime_ns, stat.st_size).get(_appearance(scene['appearance']), ())
    except (OSError, ValueError, RuntimeError):
        pass
    return ()
