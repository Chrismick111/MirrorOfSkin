"""Upgrade old appearance-group selections to ordinary appearance entries."""
import importlib.util
import json
import os
import re
from functools import lru_cache
from pathlib import Path

MATTHIAS = 'story_1327_MiddleFinger_fatherAppearance'
MATTHIAS_FOURTH = 'story_1327_MiddleFinger_father_Phase4Appearance'
WOLF = 'story_1422_RingFinger_FauvismeDocent_WolfAppearance'
WOLF_MASK = 'story_1423_RingFinger_FauvismeDocent_Wolf2pAppearance'
MIRROR_VARIANTS = {'10314', '10215', '11015'}


def families(root):
    """Expose each authored encounter independently, with private stage resources."""
    path = Path(root) / 'Workbench/data/chapter_nine_profiles.json'
    result = {}
    for profile in _read(path) or []:
        alternate = profile.get('alternate_stages')
        for stages in (profile['stages'], alternate):
            if not stages:
                continue
            canonical = stages[0]['identity_id']
            variant = ''
            if alternate:
                if profile['identity'] in MIRROR_VARIANTS:
                    variant = '镜牢' if stages is alternate else '剧情'
                elif profile['identity'] == '10415':
                    variant = '终战' if stages is alternate else '普通'
            result[canonical] = dict(parent_id=profile['identity'], name=profile['enemy'], variant=variant,
                                     role=profile['role'], stages=stages,
                                     condition=profile['condition'])
    registry = _read(path.with_name('appearance_pairs.json'))
    for form in registry.get('native_forms', []):
        if form.get('identity') == 10915 and form.get('appearances') == [WOLF, WOLF_MASK]:
            result[WOLF] = dict(parent_id='10915', name='卢佛', role='环指野兽派讲解员',
                                variant='', stages=[{'identity_id': look} for look in form['appearances']],
                                condition='跟随罗佳本体的形态，普通时使用卢佛，戴面具后使用狼形态。')
            break
    return result


def phase_aliases(family_data):
    aliases = {MATTHIAS_FOURTH: MATTHIAS}
    for canonical, family in family_data.items():
        for stage in family['stages']:
            identity = stage['identity_id']
            if identity not in family_data:
                # When two encounters share a later resource, a legacy
                # standalone selection follows the primary encounter.
                aliases.setdefault(identity, canonical)
    return aliases


def pool_identity(identity, aliases=None):
    if aliases is None:
        aliases = phase_aliases({})
    return aliases.get(identity, identity) if isinstance(identity, str) else identity


def _read(path):
    return json.loads(path.read_bytes()) if path.is_file() else {}


@lru_cache(maxsize=1)
def _template_appearances():
    # FaustLauncher imports this module by filename without adding Workbench to sys.path.
    path = Path(__file__).with_name('merged_appearances.py')
    spec = importlib.util.spec_from_file_location('_retired_appearance_presets', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = {}
    for key, name, members in module.FAMILIES:
        family = module.family_info(key, name, members)
        for group_id in [family['group_id'], *family['group_ids']]:
            result[group_id] = members[0]
    return result


def _definitions(config):
    result = {}
    if not isinstance(config, dict):
        return result
    for group in (config or {}).get('groups', []):
        stages = group.get('stages') if isinstance(group, dict) else None
        if stages and isinstance(stages[0], dict) and stages[0].get('identity_id'):
            result[group['id']] = (stages[0]['identity_id'], group.get('enabled', True))
    return result


def defaults(root):
    path = Path(root) / 'Workbench/data/chapter_nine_profiles.json'
    return {'ch9_' + row['identity']: row['stages'][0]['identity_id']
            for row in (_read(path) or [])}


def canonical_entries(rows, aliases):
    """Resolve catalog or native pool rows without migrating retired groups."""
    profile = {'entries': rows}
    _convert_entries(profile, {}, aliases)
    return profile['entries']


def _convert_entries(profile, definitions, aliases):
    rows = profile.get('entries', [])
    has_groups = any(isinstance(row, dict) and row.get('entry_kind') == 'group' for row in rows)
    if not any(isinstance(row, dict) and
               (row.get('entry_kind') == 'group' or
                pool_identity(row.get('identity_id'), aliases) != row.get('identity_id')) for row in rows):
        return
    converted, by_identity = [], {}
    explicit = set()
    phase_families = set(aliases.values())
    for row in rows:
        if not isinstance(row, dict):
            converted.append(row)
            continue
        from_group = row.get('entry_kind') == 'group'
        if from_group:
            group_id = row.get('group_id', '')
            if group_id in definitions:
                identity, enabled = definitions[group_id]
            elif isinstance(group_id, str) and group_id.startswith('merged_'):
                identity, enabled = _template_appearances().get(group_id), True
            else:
                identity, enabled = row.get('identity_id'), True
            if not identity:
                # A deleted group with no representative was already skipped by the launcher.
                continue
            row = dict(row, entry_kind='appearance', identity_id=identity)
            row.pop('group_id', None)
            row.pop('borrow_motion', None)
            if not enabled:
                row['weight'] = 0
        original = row.get('identity_id')
        identity = pool_identity(original, aliases)
        if identity != original:
            row = dict(row, identity_id=identity)
            row.pop("borrow_motion", None)
        else:
            row = dict(row)
        if identity and identity in by_identity:
            first = by_identity[identity]
            if identity in phase_families:
                # Canonical selection owns weight and enabled state, including
                # an explicit zero. Otherwise retain the first saved variant.
                if not from_group and original == identity and identity not in explicit:
                    combined = dict(first, **row)
                    for key in ('weight', 'enabled', 'attack_playback'):
                        if key not in row:
                            combined.pop(key, None)
                    first.clear()
                    first.update(combined)
                    explicit.add(identity)
                else:
                    for key, value in row.items():
                        if key not in ('weight', 'enabled', 'attack_playback'):
                            first.setdefault(key, value)
            elif has_groups:
                first['weight'] = first.get('weight', 1) + row.get('weight', 1)
            else:
                converted.append(row)
        else:
            converted.append(row)
            if identity:
                by_identity[identity] = row
                if not from_group and original == identity:
                    explicit.add(identity)
    peak = max((row.get('weight', 1) for row in by_identity.values()), default=0)
    if peak > 1000000:
        # Keep the same selection probabilities when merged weights exceed the per-entry limit.
        for row in by_identity.values():
            row['weight'] = 1000000 * (row.get('weight', 1) / peak)
    profile['entries'] = converted


def clean_document(doc, retired, legacy=None, aliases=None):
    aliases = phase_aliases({}) if aliases is None else aliases
    definitions = {key: (identity, True) for key, identity in retired.items()}
    definitions.update(_definitions(legacy))
    definitions.update(_definitions(doc.pop('stage_director', None)))
    rules = doc.get('rulesets') or {}
    files = rules.get('files') or {}
    removed = {'chapter:' + key[4:] for key in retired if key.startswith('ch9_')}
    for name, rule in list(files.items()):
        identity = str(rule.get('identity', ''))
        group_id = 'ch9_' + identity
        rows = rule.get('entries') or []
        if (name == 'persona-' + identity + '.json' and len(rows) == 1 and
                rows[0].get('entry_kind') == 'group' and rows[0].get('group_id') == group_id and group_id in retired):
            del files[name]
            removed.add('identity:' + identity)
        else:
            _convert_entries(rule, definitions, aliases)
            for profile in rule.get('pools', {}).values():
                _convert_entries(profile, definitions, aliases)
    pools = doc.get('pools') or doc
    for profile in pools.get('characters', {}).values():
        _convert_entries(profile, definitions, aliases)
    state = rules.get('state') or {}
    for sinner, key in list(state.get('active', {}).items()):
        if key in removed:
            del state['active'][sinner]
    if (state.get('selected') or {}).get('id') in removed:
        state['selected'] = None
    return doc


def _backup(root, path):
    if not path.is_file():
        return
    backup = root / 'appearance-family-backup' / path.relative_to(root)
    if backup.exists():
        return
    backup.parent.mkdir(parents=True, exist_ok=True)
    temporary = backup.with_suffix('.backup-tmp')
    temporary.write_bytes(path.read_bytes())
    os.replace(temporary, backup)


def _save_if_changed(root, path, data):
    if data == _read(path):
        return
    _backup(root, path)
    tmp = path.with_suffix('.migration-tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')
    os.replace(tmp, path)


def migrate(root, stage_files):
    """Caller holds the common save lock. Remove definitions only after all live references are migrated."""
    root = Path(root)
    retired = defaults(root)
    aliases = phase_aliases(families(root))
    old_file = root / 'stage_director.json'
    legacy = _read(old_file)
    for path in (root / 'schemes').glob('*.json'):
        try:
            doc = _read(path)
            if not isinstance(doc, dict) or doc.get('schema') not in (1, 2, 3):
                continue
            clean_document(doc, retired, legacy, aliases)
        except (ValueError, TypeError, AttributeError, KeyError):
            # An unreadable preset should stay available for repair without blocking game startup.
            continue
        _save_if_changed(root, path, doc)
    folder = root / 'rulesets'
    paths = [p for p in folder.glob('*.json') if re.fullmatch(r'global\.json|persona-\d+\.json', p.name)]
    files = {p.name: _read(p) for p in paths}
    state, pools = root / 'ruleset_state.json', root / 'custom_pools.json'
    doc = clean_document({'pools': _read(pools), 'rulesets': {'files': files, 'state': _read(state)}}, retired, legacy, aliases)
    _save_if_changed(root, state, doc['rulesets']['state'])
    _save_if_changed(root, pools, doc['pools'])
    for path in paths:
        if path.name in files:
            _save_if_changed(root, path, files[path.name])
        else:
            _backup(root, path)
            path.unlink()
    names = root / 'Workbench/appearance_names.json'
    local_names = _read(names)
    if isinstance(local_names, dict):
        for alias, canonical in aliases.items():
            if alias in local_names:
                local_names.setdefault(canonical, local_names[alias])
        _save_if_changed(root, names, local_names)
    stage_files.ensure_runtime(root)
    _backup(root, old_file)
    old_file.unlink(missing_ok=True)
