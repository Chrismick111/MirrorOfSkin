"""Apply stock-only attack exclusions to a snapshot, never to saved preferences."""
import hashlib
import json
from pathlib import Path


def catalog_matches(root, index):
    try:
        config = Path(root).resolve().parents[1]/'config/settings.json'
        game = Path(json.loads(config.read_bytes())['game_path']['value'])
        if not game.is_absolute() or not game.drive or game.drive.startswith(chr(92)):
            raise ValueError('local game directory required')
        paths = index.catalog_paths(game)
        matched = paths and index.signature(paths) == '72886c86b75444b60ecb8fda81f482ccb714eee3022530764b8dfe40beaf1f0e'
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        matched = False
    return bool(matched)


def _trial_bindings(verified, rules, catalog):
    for identity, (model, asset) in verified.items():
        row = catalog[identity]
        if (rules[model].get('borrow_motion_trial') is True and
                not row.get('auto_discovered') and '_mask' not in row and
                'attack' not in (row.get('excluded_actions') or ())):
            yield identity, model, asset


def snapshot_rules(root, catalog, data_root, index, warn, *, trials=None):
    """Keep a directory mismatch separate from a damaged workbench package."""
    if trials is not None:
        trials.clear()
    if not catalog_matches(root, index):
        warn('游戏资源目录未匹配，保留原动作设置和资源地址')
        return {}, {}
    try:
        manifest = Path(root) / 'compatibility.json'
        hashes = json.loads(manifest.read_bytes())['package_files'] if manifest.is_file() else {}
        rules = _rules(hashes)
        verified = affected(catalog, data_root, warn, rules)
        addresses = verified_addresses(catalog, data_root, warn, hashes)
        if trials is not None:
            trials.update(_trial_bindings(verified, rules, catalog))
        return verified, addresses
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        # The writer has not published a new pool yet. Do not turn missing
        # rules into permission to use every unverified attack.
        raise ValueError('工作台动作规则缺失或损坏，已停止写入外观池。请恢复插件的原始规则文件。') from error


def _rule_table(name, hashes):
    blob = Path(__file__).with_name(name).read_bytes()
    # Early workbench trees predate these tables and list none of them.
    if hashes and 'Workbench/pool/stock_attack_policy.py' in hashes:
        expected = hashes['Workbench/pool/' + name]
        if hashlib.sha256(blob).hexdigest() != expected:
            raise ValueError('package digest mismatch: ' + name)
    table = json.loads(blob)
    if not isinstance(table, dict):
        raise ValueError('invalid rule table: ' + name)
    return table


def _digest(path):
    if not 16 <= path.stat().st_size <= 16 + 512*140 + 1048576:
        raise ValueError('invalid SST1 length')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rules(hashes=None):
    rules=_rule_table('stock_attack_rules.json', hashes)
    legacy=_rule_table('stock_legacy_fallback.json', hashes)
    if rules.keys() & legacy.keys():
        raise ValueError('duplicate stock attack fallback')
    rules.update(legacy)
    return rules


def verified_addresses(catalog, data_root, warn, hashes=None):
    """Correct legacy synthesized addresses only for identical stock models and SST1s."""
    records=_rule_table('stock_address_fixes.json', hashes)
    result={}
    for model,rule in records.items():
        identity='story_'+model
        item=catalog.get(identity)
        if (not item or rule['identity']!=identity or item.get('identity_id')!=identity or
                item.get('appearance_name')!=model or item.get('asset_key')!=rule['asset'] or
                item.get('entry_kind','appearance')!='appearance' or item.get('import_source') or
                item.get('group_id') or item.get('no_attack')):
            continue
        try:
            digest=_digest(Path(data_root)/'Assets/runtime/story_native'/(identity+'.bin'))
        except (OSError,ValueError):
            digest=None
        if digest==rule['binary']:
            result[identity]=(model,rule['asset'],rule['address'])
        else:
            warn('动作文件已变化，保留原资源地址 '+model)
    return result


def row_address(row, original, addresses):
    binding=addresses.get(row.get('identity_id'))
    if (binding and row.get('entry_kind','appearance')=='appearance' and
            not row.get('group_id') and not row.get('import_source') and not row.get('no_attack') and
            (row.get('appearance_name'),original)==binding[:2]):
        return binding[2]
    return original


def affected(catalog, data_root, warn, rules=None):
    if rules is None:
        rules = _rules()
    verified = {}
    for model, rule in rules.items():
        key = 'story_' + model
        item = catalog.get(key)
        if not item:
            continue
        if (rule['identity'] != key or item.get('identity_id') != key or
                item.get('appearance_name') != model or item.get('asset_key') != rule['asset'] or
                item.get('entry_kind', 'appearance') != 'appearance' or item.get('no_attack') or
                item.get('import_source') or item.get('group_id')):
            continue
        names = rule['slots']
        if 'metadata_sha256' in rule:
            # Some shipped models predate named story slots. Check all their
            # authored timings and indices rather than inferring names.
            payload=json.dumps(item.get('story_metadata'),sort_keys=True,separators=(',',':')).encode()
            aligned=(not item.get('story_timeline_names') and not item.get('verified_attack_details')
                     and hashlib.sha256(payload).hexdigest()==rule['metadata_sha256'])
        else:
            aligned=(names and item.get('story_timeline_names')==names and
                     item.get('verified_attack_details')==[int(k) for k in names])
        if not aligned:
            warn('专属动作组已变化，需重新匹配外观 ' + model)
            continue
        try:
            actual = _digest(Path(data_root)/'Assets/runtime/story_native'/(key+'.bin'))
        except (OSError, ValueError):
            actual = None
        if actual != rule['binary']:
            warn('专属动作文件与已核对版本不同，需重新匹配外观 ' + model)
            continue
        verified[key] = (model,rule['asset'])
    return verified


def annotate(catalog, data_root, aliases, *, addon=None):
    """Annotate the transient catalogue only. Never use a custom display name as a key."""
    for row in catalog.values():
        row.pop('attack_coverage',None)
        row.pop('can_borrow_motion',None)
    try:
        rules=_rules()
        status=json.loads(Path(__file__).with_name('stock_visual_status.json').read_bytes())
        verified=affected(catalog,data_root,lambda _:None,rules)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return
    if addon is not None:
        import catalog_index
        if catalog_matches(addon, catalog_index):
            for key, _, _ in _trial_bindings(verified, rules, catalog):
                if key not in aliases:
                    catalog[key]['can_borrow_motion'] = True
    for key,(model,_) in verified.items():
        row=catalog[key]
        if row.get('import_source') or row.get('group_id'):continue
        rule=rules[model]
        detail=status.get(model,{}) if isinstance(status,dict) else {}
        if not isinstance(detail,dict) or any(detail.get(k)!=rule.get(k) for k in ('bundle','binary')):
            detail={}
        note={k:detail.get(k,0) for k in ('segments','covered','idle','missing','phase_slots')}
        if not all(type(v) is int and 0<=v<=512 for v in note.values()):continue
        parent=aliases.get(key)
        for identity in dict.fromkeys((key,parent)):
            item=catalog.get(identity)
            if item and not item.get('import_source'):
                item.setdefault('attack_coverage',[]).append(dict(note,model=model,linked=key!=identity))


# A visual-only body uses the existing protocol 75 route. The wearer still
# owns combat timing. Eligibility is supplied by the build, never a pool row.
_STATIC_BODY = 0x40000000
_AUTO_DISCOVERY = 0x80000000


def protect(mask, row, verified, actions, *, moving_bodies=()):
    """Apply release decisions only after catalog + SST1 verification.

    A moving body changes automatic attack fallback only. Explicit exclusions
    are already present in mask. Retain the preparation guard independently.
    The default release contains no newly accepted moving bodies.
    """
    key = row.get('identity_id')
    binding = (row.get('appearance_name'), row.get('asset_key'))
    if (row.get('entry_kind', 'appearance') != 'appearance' or row.get('no_attack')
            or row.get('group_id') or row.get('import_source') or key not in verified
            or verified[key] != binding):
        return mask
    attack = actions['attack']
    prep = actions['attack-preparation']
    if (moving_bodies and (key, *binding) in moving_bodies
            and '_mask' not in row and not row.get('auto_discovered')
            and not mask & (_AUTO_DISCOVERY | _STATIC_BODY | attack)
            and 'attack' not in (row.get('excluded_actions') or ())):
        return mask | _STATIC_BODY | prep
    return mask | attack | prep
