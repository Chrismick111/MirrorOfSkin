import copy, datetime, json, os, pathlib, re, tempfile
from contextlib import contextmanager
import director
import rulesets
import chapter_nine

DIR = 'schemes'
BACKUP = '读取前自动备份'
_NAME = re.compile(r'^[^\\/:*?"<>|\x00-\x1f]{1,40}$')
_RULE_FILE = re.compile(r'^(全局|global|persona-\d+)\.json$')


def _path(root, name):
    name = str(name or '').strip()
    if not _NAME.match(name) or name.startswith('.') or name.endswith('.'):
        raise ValueError('方案名无效：1-40 个字符，不能包含 \\ / : * ? " < > |')
    return pathlib.Path(root) / DIR / (name + '.json'), name


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf8')
    os.replace(temp, path)


def capture(root):
    _, cards = rulesets.list_rulesets(root, lambda _: False)
    controls = director.snapshot(root)['config']
    return {'schema': 4, 'director': {key:value for key,value in controls.items() if key != 'forms'},
            'settings': {'enabled': bool(rulesets.settings(root).get('enabled', True))},
            'ruleset_activation': {card['id']: {'name': card['name'], 'enabled': card['active']} for card in cards}}


def _activation(value):
    if not isinstance(value, dict):
        raise ValueError('方案中的规则集激活状态无效')
    result = {}
    for identifier, entry in value.items():
        row = {'enabled': entry} if type(entry) is bool else entry
        if not isinstance(row, dict) or type(row.get('enabled')) is not bool:
            raise ValueError('方案中的规则集激活状态无效：' + identifier)
        if 'name' in row and not isinstance(row['name'], str):
            raise ValueError('方案中的规则集名称无效：' + identifier)
        result[identifier] = row
    return result


def normalize(doc, root=None):
    if not isinstance(doc, dict):
        raise ValueError('方案格式不支持')
    doc = copy.deepcopy(doc)
    settings = doc.get('settings')
    if settings is not None and (not isinstance(settings, dict) or
                                 ('enabled' in settings and type(settings['enabled']) is not bool)):
        raise ValueError('方案中的随机开关格式无效')
    if 'ruleset_activation' in doc:
        doc['ruleset_activation'] = _activation(doc['ruleset_activation'])
    if doc.get('schema') == 4:
        if 'ruleset_activation' not in doc:
            raise ValueError('方案缺少规则集激活状态')
        return doc
    legacy = doc.get('stage_director')
    if doc.get('schema') == 1 and isinstance(doc.get('characters'), dict):
        doc = {**doc, 'schema': 3, 'pools': {'schema': 1, 'characters': doc['characters']}}
    elif doc.get('schema') == 2 and isinstance(doc.get('pools'), dict):
        doc['schema'] = 3
    if doc.get('schema') != 3 or not isinstance(doc.get('pools'), dict):
        raise ValueError('方案格式不支持')
    def check_profiles(profiles):
        if not isinstance(profiles, dict) or any(
            not isinstance(p, dict) or not isinstance(p.get('entries', []), list)
            for p in profiles.values()
        ):
            raise ValueError('方案中的人格池条目无效')
    check_profiles(doc['pools'].get('characters', {}))
    rules = doc.get('rulesets')
    if rules is not None:
        if not isinstance(rules, dict) or not isinstance(rules.get('files', {}), dict):
            raise ValueError('方案中的规则集格式无效')
        for name, data in rules.get('files', {}).items():
            if not _RULE_FILE.match(name) or not isinstance(data, dict):
                raise ValueError('方案中的规则集文件无效：' + str(name))
            if name in ('global.json', '全局.json'):
                check_profiles(data.get('pools', {}))
            elif not isinstance(data.get('entries', []), list):
                raise ValueError('方案中的专属规则条目无效')
        state = rules.get('state')
        if state is not None and (not isinstance(state, dict) or not isinstance(state.get('active', {}), dict)):
            raise ValueError('方案中的规则启用状态无效')
    normalized = {**doc, 'settings': settings}
    families = chapter_nine.families(root) if root is not None else {}
    return chapter_nine.clean_document(normalized, chapter_nine.defaults(root) if root is not None else {},
                                       legacy, chapter_nine.phase_aliases(families))


def _names(root):
    return {identity: str(entry.get('name') or entry.get('appearance_name') or identity)
            for identity, entry in rulesets.catalog(root).items()}


def _items(entries, names):
    items = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        try:
            weight = float(entry.get('weight', 1))
        except (TypeError, ValueError):
            continue
        if weight > 0:
            identity = str(entry.get('identity_id', ''))
            items.append(names.get(identity, identity))
    return items


def _who(sinner):
    try:
        return rulesets.SINNER_NAMES[int(sinner) - 101]
    except (TypeError, ValueError, IndexError):
        return str(sinner)


def summary(root, doc, names=None):
    if names is None:
        names = _names(root)
    if 'ruleset_activation' in doc:
        pools = rulesets.pools(root)
        _, cards = rulesets.list_rulesets(root, lambda _: False, pools)
        by_id = {card['id']:card for card in cards}
        groups = []
        for identifier, saved in doc['ruleset_activation'].items():
            card = by_id.get(identifier)
            if card is None:
                groups.append({'label': saved.get('name') or identifier, 'active': None,
                               'items': [], 'missing': True})
                continue
            groups.append({'label': saved.get('name') or card['name'], 'active': saved['enabled'],
                           'items': _items(rulesets.entries(root, card, pools), names)})
        return {'groups': groups, 'count': sum(len(group['items']) for group in groups)}
    groups = []
    rules = doc.get('rulesets') or {}
    # Old documents without a saved activation snapshot do not restore rule states.
    for sinner, profile in sorted((doc['pools'].get('characters') or {}).items()):
        items = _items((profile or {}).get('entries'), names)
        groups.append({'label': _who(sinner) + ' · 罪人池', 'active': None, 'items': items})
    for name, data in sorted((rules.get('files') or {}).items()):
        if name in ('global.json', '全局.json'):
            pools = data.get('pools') or {}
            if isinstance(data.get('entries'), list) or not pools:
                items = _items(data.get('entries'), names)
                groups.append({'label': '所有角色', 'active': None, 'items': items})
            else:
                for sinner, profile in sorted(pools.items()):
                    items = _items((profile or {}).get('entries'), names)
                    groups.append({'label': '全局 · ' + _who(sinner), 'active': None, 'items': items})
        else:
            identity = str(data.get('identity', ''))
            items = _items(data.get('entries'), names)
            groups.append({'label': _who(data.get('sinner')) + ' · ' + names.get(identity, identity) + ' 专属',
                           'active': None, 'items': items})
    return {'groups': groups, 'count': sum(len(g['items']) for g in groups)}


def listing(root):
    folder = pathlib.Path(root) / DIR
    result = []
    if not folder.is_dir():
        return result
    names = None
    for path in sorted(folder.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            raw = json.loads(path.read_text(encoding='utf-8-sig'))
            doc = normalize(raw, root)
        except (OSError, ValueError):
            continue
        if names is None:
            names = _names(root)
        result.append(dict(summary(root, doc, names), name=path.stem, saved_at=raw.get('saved_at', '')))
    return result


def get(root, name):
    path, name = _path(root, name)
    if not path.is_file():
        raise ValueError('方案不存在：' + name)
    doc = json.loads(path.read_text(encoding='utf-8-sig'))
    normalize(doc, root)
    return doc


def save(root, name, overwrite=False, doc=None):
    path, name = _path(root, name)
    if path.exists() and not overwrite:
        raise ValueError('已存在同名方案：' + name)
    if doc is None:
        doc = capture(root)
    else:
        normalize(doc, root)
        doc = dict(doc)
    doc.update(name=name, saved_at=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'))
    _write(path, doc)
    return name


def delete(root, name):
    path, name = _path(root, name)
    path.unlink(missing_ok=True)


def load(store, name, known):
    return load_document(store, name, get(store.root, name), known)


def load_document(store, name, data, known):
    root = pathlib.Path(store.root)
    doc = normalize(data, root)
    with store.lock:
        initial = store.director_snapshot()
        playback = doc.get('director')
        if playback is not None:
            if not isinstance(playback, dict):
                raise ValueError('方案中的演出编排格式无效')
            playback = dict(playback, forms=initial['config'].get('forms', {}))
            director.validate(playback, known)
        activation = doc.get('ruleset_activation')
        state, settings, expected, notices = _plan_activation(root, activation, doc.get('settings'))
        paths = set()
        if playback is not None:
            paths.update(root / p for p in ('director.json', 'director.workbench.bak', 'workbench_rules.bin',
                                           'workbench_forms.bin', 'workbench_playback.bin'))
        if settings is not None:
            paths.update((root / 'random_settings.json', root / 'stop_random.flag'))
        if state is not None:
            paths.add(root / rulesets.STATE)
        with backed_up_switch(root, paths):
            if playback is not None and playback != initial['config']:
                store.save_director(playback, initial['revision'], known)
            if state is not None:
                rulesets.save_activation(root, state, settings)
            elif settings is not None:
                rulesets._write(root / 'random_settings.json', settings)
            if settings is not None:
                flag = root / 'stop_random.flag'
                if settings['enabled']:
                    flag.unlink(missing_ok=True)
                elif not flag.exists():
                    flag.touch()
            if expected is not None:
                _, cards = rulesets.list_rulesets(root, lambda _: False)
                actual = {card['id'] for card in cards if card['active']}
                if actual != expected or rulesets.settings(root)['characters'] != rulesets.enabled_characters(rulesets.state(root)):
                    raise ValueError('规则集激活状态核对失败，已恢复读取前的配置')
    return {'loaded': name, 'activation_notices':notices}


@contextmanager
def backed_up_switch(root, paths):
    paths = set(paths) | {_path(root, BACKUP)[0]}
    before = {p: p.read_bytes() if p.exists() else None for p in paths}
    try:
        save(root, BACKUP, overwrite=True)
        yield
    except Exception as apply_error:
        failed = []
        for p, content in before.items():
            try:
                if content is None:
                    p.unlink(missing_ok=True)
                elif not p.exists() or p.read_bytes() != content:
                    fd, tmp = tempfile.mkstemp(dir=p.parent)
                    try:
                        with os.fdopen(fd, 'wb') as stream:
                            stream.write(content)
                        os.replace(tmp, p)
                    finally:
                        pathlib.Path(tmp).unlink(missing_ok=True)
            except OSError:
                failed.append(p.name)
        if failed:
            raise OSError('方案读取失败，以下文件未能恢复：' + ', '.join(sorted(failed))) from apply_error
        raise


def _plan_activation(root, saved, saved_settings):
    current_settings = rulesets.settings(root)
    settings = dict(current_settings)
    if saved_settings is not None and 'enabled' in saved_settings:
        settings['enabled'] = saved_settings['enabled']
    if saved is None:
        return (None, settings if settings != current_settings else None, None,
                ['这个旧方案没有保存规则集激活状态，已保留当前启停。'])

    current, cards = rulesets.list_rulesets(root, lambda _: False)
    by_id = {card['id']:card for card in cards}
    active = {card['id'] for card in cards if card['active']}
    matched = set(saved) & by_id.keys()
    requested = {identifier for identifier in matched if saved[identifier]['enabled']}
    protected = active - matched
    missing = sorted(saved.keys() - by_id.keys())
    notices = ['已跳过不存在的规则集 ' + ', '.join(missing)] if missing else []
    scopes = {identifier: by_id[identifier]['sinner'] for identifier in requested}
    if len(scopes) != len(set(scopes.values())) or ('global' in requested and len(requested) > 1):
        raise ValueError('方案中的激活状态不符合原规则集的范围互斥')

    accepted = set()
    for identifier in sorted(requested):
        conflict = any(identifier == 'global' or keep == 'global' or by_id[keep]['sinner'] == scopes[identifier]
                       for keep in protected)
        if conflict:
            notices.append('已保留方案中未记录的启用规则，跳过「' + by_id[identifier]['name'] + '」。')
        else:
            accepted.add(identifier)
    expected = protected | accepted
    if not matched:
        return None, settings if settings != current_settings else None, None, notices
    state = dict(current, active=dict(current['active']))
    if expected != active:
        if 'global' in expected or current['global']:
            state['active'] = {}
        else:
            for identifier in active - expected:
                state['active'][by_id[identifier]['sinner']] = 'none'
        state['global'] = 'global' in expected
        for identifier in expected - {'global'}:
            card = by_id[identifier]
            state['active'][card['sinner']] = identifier if card['kind'] == 'identity' else 'sinner'
    settings.setdefault('enabled', True)
    settings['characters'] = rulesets.enabled_characters(state)
    if state == current:
        return None, settings if settings != current_settings else None, expected, notices
    return dict(rulesets._read(root/rulesets.STATE, {}), **state), settings, expected, notices
