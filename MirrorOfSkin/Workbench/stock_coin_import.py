"""Build a wearable appearance from the stock models referenced by a mod's coins."""
from pathlib import Path, PurePosixPath
import re
from import_progress import progress_range


def _locate(names, unity, progress=None):
    from resource_catalog import build_index, fingerprint, load_index, resolve_roots

    roots = resolve_roots()
    root, index_dir = roots['resource_root'], roots['index_dir']
    if root is None:
        raise ValueError('找不到已下载的游戏模型，请在工作台确认游戏资源目录。')

    def resolve(index):
        found = {name: [] for name in names}
        for relative, entry in index['entries'].items():
            matches = names.intersection(entry.get('prefabs', {}))
            if not matches:
                continue
            path = (root / relative).resolve()
            if not path.is_relative_to(root) or not path.is_file() or fingerprint(path) != entry.get('fingerprint'):
                continue
            for name in matches:
                address = entry['prefabs'][name].replace('\\', '/')
                if PurePosixPath(address).stem == name and '/SD/' in address:
                    found[name].append((path, address))
        return found

    report = progress_range(progress)
    report(0, '正在查找所需的游戏外观')
    index, _ = load_index(index_dir, root, auto_build=False)
    found = resolve(index) if index is not None else None
    if found is None or any(len(matches) != 1 for matches in found.values()):
        last_percent = -1

        def scanned(done, total, changed):
            nonlocal last_percent
            percent = done * 99 // max(total, 1)
            if percent != last_percent or done == total:
                report(percent, f'正在索引游戏资源（{done}/{total}）')
                last_percent = percent

        report(0, '正在建立游戏资源索引')
        found = resolve(build_index(root, index_dir, unity_py=unity, progress=scanned))
    for name, matches in sorted(found.items()):
        if len(matches) != 1:
            raise ValueError(f'逐币外观 {name} 在已下载游戏资源中有 {len(matches)} 个匹配，请核对游戏资源目录。')
    return {name: matches[0] for name, matches in found.items()}


def _copy_assets(names, progress=None):
    """Resolve exact saved copies with the editor's source contract, never the active override."""
    import coin_battle
    import coin_demo
    import coin_install
    from skin_assets import _roots

    report = progress_range(progress)
    assets, stamps = {}, {}
    for i, name in enumerate(sorted(names)):
        report(i * 100 // len(names), '正在核对原动作来源：' + name)
        root, paths, exact = coin_demo.candidates(name)
        require(exact and len(paths) == 1, '无法唯一确定原动作来源：' + name)
        path = root / paths[0][0]
        retire = None
        if path.name == '__original':
            addon = Path(__file__).resolve().parents[1]
            launcher = coin_install.location(SimpleNamespace(addon_root=addon))
            info = coin_install.owned(launcher / 'mods' / coin_install.NAME)
            retire = coin_install.handoff(info) or coin_install.retired()
            require(retire is not None, '无法核对现有逐币投放，请先恢复原动作')
        source = coin_battle.Source(name, retire=retire)
        require(source.path == path and source.digest == paths[0][3], '原动作来源已变化，请重新导入')
        matches = [key for key, _, _ in _roots(source.env)
                   if '/SD/' in key and PurePosixPath(key).stem == name]
        require(len(matches) == 1 and len(source.apps.get(name, ())) == 1, '原动作模型不唯一：' + name)
        source.check()
        assets[name] = (path, matches[0])
        stamps[name] = (root, paths, source.active, getattr(source, 'active_sha', None))
        del source
    return assets, stamps


def _check_copy_sources(stamps):
    from coin_demo import candidates, fingerprint
    for name, (root, paths, active, active_sha) in stamps.items():
        require(candidates(name) == (root, paths, True), '导入期间原动作来源已变化：' + name)
        if active is not None:
            require(active.resolve() == active and active.is_file() and active.stat().st_size <= 96*1024*1024
                    and fingerprint(active) == active_sha, '导入期间逐币投放已变化：' + name)
        else:
            require(not (root / paths[0][0]).with_name('__original').exists(), '导入期间出现其他模组：' + name)


def _motion_detail(name):
    match = re.fullmatch(r'S([1-9][0-9]?)', name or '')
    if match:
        number = int(match[1])
        if 1 <= number <= 10:
            return number + 6
        if 11 <= number <= 21:
            return number + 13
    raise ValueError(f'不能确认逐币攻击动作槽位：{name}')


def _attack_sequences(recipe):
    if recipe['issues']:
        issue = recipe['issues'][0]
        raise ValueError(f"逐币演出配置缺少可验证的数据：{issue['code']}（技能 {issue.get('skillId', '未知')}）")
    sequences = []
    for skill in recipe['skills']:
        level = max(skill['levels'], key=lambda item: item['gaksungLevel'])
        coins = level['coins']
        if skill['role'] == 'defense':
            if any(c['appearance'] != recipe['appearance'] or c['motion'] not in ('Default', 'Guard', 'Evade') for c in coins):
                raise ValueError('此包声明了单独的守备换形，尚不能完整转换。')
            continue
        if not coins or len(coins) > 128 or skill['skillTier'] not in (1, 2, 3):
            raise ValueError(f"逐币技能的阶或硬币数无法转换：{skill['skillId']}")
        parts = []
        for coin in coins:
            if not coin['appearance'] or type(coin['fragment']) is not int or coin['fragment'] < 1:
                raise ValueError(f"逐币技能缺少身体或动作片段：{skill['skillId']}，硬币 {coin['coinIndex']}")
            parts.append((coin['appearance'], _motion_detail(coin['motion']), coin['fragment'] - 1))
        sequences.append((skill, tuple(parts)))
    return sequences


def _allocate_groups(sequences, occupied):
    free = iter(d for d in (*range(7, 17), *range(24, 35)) if d not in occupied)
    slots, routes = {}, []
    for skill, parts in sequences:
        if parts not in slots:
            slot = next(free, None)
            if slot is None:
                raise ValueError('可用攻击动作槽不足，无法容纳所有逐币演出。')
            slots[parts] = slot
        routes.append([skill['skillId'], skill['skillTier'], len(parts), slots[parts],
                       0 if skill['role'] == 'attack' else 1])
    if not slots or len(routes) > 128:
        raise ValueError('工作台支持每个逐币外观包含 1 至 128 条攻击技能映射。')
    return {slot: parts for parts, slot in slots.items()}, routes


def _stock_dependency(base, address, keys, *, exact=False):
    from skin_assets import _dependency
    _, separator, relative = address.partition('/SD/')
    if not separator or PurePosixPath(relative).stem != base:
        raise ValueError('基础外观与资源路径不一致')
    if exact:
        import coin_actions as a
        db = a.index()
        owner = base.partition('_')[0]
        if owner in db['people'] and any(m == base for m, _ in db['phases'].get(owner, ())):
            expected = 'SD_Personality/' + base + '.prefab'
            if expected not in keys or _dependency(base, address, keys) != expected:
                raise ValueError('本机目录没有唯一的人格形态：' + base)
            return expected
    if '/' not in relative:
        return _dependency(base, address, keys)
    key = 'SD_' + relative
    if key not in keys:
        raise ValueError('游戏资源目录中缺少逐币外观的基础人格：' + key)
    return key


def _capture_parts(expected, source, donor, keys, selection):
    from skin_motions import _appearance_reader, _timeline, _number, motion_timing
    _, read, kind = _appearance_reader(donor.objects[donor.root])
    for key, ref in zip(keys, selection['timelineAssets']):
        info = _timeline(read(ref['m_PathID']), read, kind)
        if (not info or not info['visual'] or not info['hits'] or not info['name']
                or any(not _number(t) or t < 0 or not _number(delay) or delay < 0 for t, delay in info['hits'])):
            raise ValueError(f'无法核对动作来源：{source} {key}')
        expected[(source, *key)] = motion_timing(info)


def _verify_copy(original, actions, groups, expected, before, after):
    for slot, timing in before.items():
        if after.get(slot) != timing:
            raise ValueError(f'副本改变了原动作槽 {slot} 的片段或时序，已取消导入')
    for category in ('defense', 'clash', 'attack'):
        actual = {row['detail']: row for row in actions[category]}
        for row in original[category]:
            if actual.get(row['detail']) != row:
                raise ValueError(f"副本未保留原外观动作槽 {row['detail']}，已取消导入")
    attacks = {row['detail']: row for row in actions['attack']}
    for slot, parts in groups.items():
        result = attacks.get(slot)
        if (not result or len(result['parts']) != len(parts) or len(result['hits']) != len(parts)
                or len(after.get(slot, ())) != len(parts)):
            raise ValueError(f'副本动作槽 {slot} 硬币数量不符，已取消导入')
        for i, key in enumerate(parts):
            source = expected.get(key)
            if (not source or source != after[slot][i] or source[0] != result['parts'][i]
                    or [hit[0] for hit in source[1]] != result['hits'][i]):
                raise ValueError(f'副本动作槽 {slot} 第 {i+1} 币的片段或时序不符，已取消导入')


def build_coin_record(declaration, recipe, work, unity, name, keys, archive_name, identity, *, progress=None):
    from imported_catalog import display_name
    from skin_assets import _roots
    from skin_motions import analyze_motion
    from stock_appearance_composite import build

    report = progress_range(progress)
    base = recipe['appearance']
    sequences = _attack_sequences(recipe)
    names = {base} | {part[0] for _, parts in sequences for part in parts}
    if recipe.get('exactSkillOnly'):
        assets, stamps = _copy_assets(names, progress_range(report, 0, 35))
    else:
        assets = _locate(names, unity, progress_range(report, 0, 35))
    report(35, '正在读取基础外观：' + base)
    path, address = assets[base]
    env = unity.load(str(path))
    root, = [item for item in _roots(env) if item[0] == address]
    objects = env.assets[0].objects
    app, = [tree for component in objects[root[1]].read_typetree()['m_Component']
            for obj in [objects.get(component['component']['m_PathID'])]
            if obj and obj.type.name == 'MonoBehaviour'
            for tree in [obj.read_typetree()] if 'motionList' in tree]
    groups, routes = _allocate_groups(sequences, {m['_motiondetail'] for m in app['motionList']})
    checks = {}
    from phase_bindings import MODELS,check_sequences,validate
    if recipe.get('exactSkillOnly') and base in MODELS:
        require(stamps[base][1][0][3]==MODELS[base][0],'共享模型已变化')
        check_sequences(base,sequences)
        validate(base,app,objects,groups)
        checks['bound']=True
    before, after = {}, {}
    if recipe.get('exactSkillOnly'):
        from functools import partial
        expected = {}
        _, _, original = analyze_motion(env, objects[root[1]], identity.look,
                                       'Imported/' + identity.look + '.prefab', base, stock_only=True, timing_evidence=before)
        checks['inspect_selection'] = partial(_capture_parts, expected)
    del env, objects, app
    look = identity.look
    dependency = _stock_dependency(base, address, keys, exact=recipe.get('exactSkillOnly', False))
    encoded, published, layout = build(assets, base, groups, look, unity, progress=progress_range(report, 38, 92), **checks)
    report(92, '正在回读模型并检查逐币动作')
    env = unity.load(encoded)
    root, = _roots(env)
    reader = env.assets[0].objects[root[1]]
    if root[0] != published or reader.peek_name() != look:
        raise ValueError('逐币模型读回时未找到唯一的已发布外观。')
    label = display_name(declaration.package_root.name or archive_name, archive_name)
    if declaration.label:
        label += ' · ' + declaration.label
    label = name or label
    entry, timing, actions = analyze_motion(env, reader, look, 'Imported/' + look + '.prefab', label, stock_only=True,
                                            timing_evidence=after if checks else None)
    verified = {item['detail']: len(item['parts']) for item in actions['attack']}
    if any(verified.get(slot) != len(parts) for slot, parts in groups.items()):
        raise ValueError('合成后有逐币攻击缺少可播放的画面或命中时序，已取消导入。')
    if checks:
        _verify_copy(original, actions, groups, expected, before, after)
        _check_copy_sources(stamps)
    actions['coin_routes'] = routes
    entry['private_declaration'] = identity.owner
    work.mkdir(parents=True, exist_ok=True)
    bundle = work / (look + '.bundle')
    bundle.write_bytes(encoded)
    return dict(look=look, name=label, asset=published, layout=base if recipe.get('exactSkillOnly') else layout, dependency=dependency,
                bundle=bundle, entry=entry, timing=timing, actions=actions, coin_routes=routes,
                exactSkillOnly=recipe.get('exactSkillOnly',False),
                model_voice_evidence=actions.pop('model_voice_evidence', dict(state='unknown', count=0)),
                _uses_legacy_private_id=identity.uses_legacy)


"""Compile saved workbench edits to reference-only, separate appearance recipes."""
from collections import defaultdict
import hashlib
import json
from stock_appearance_composite import _selected, _validate_groups, ATTACK_DETAILS
from types import SimpleNamespace

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def _whole_sequence(item, group, info, model, picks):
    import coin_actions as a
    owner = item['identity']
    spec = a.WHOLE_TRACKS.get(owner)
    require(spec and spec[:2] == (group.get('skillId'), model)
            and group['slots'] == ['7/0'] and not info['issues']
            and len(info['matches']) == 1, '整招轨道与目标不符')
    match = info['matches'][0]
    require((match['owner'], match['skill'], match['count']) == (owner, spec[0], 2)
            and a.index()['people'][owner]['skills'][spec[0]]['parts'] == [1,2]
            and a.options(owner,1)['7/0'][0] == spec[3], '共用动作币序不符')
    require(type(picks) is dict and picks and set(picks) <= {'1','2'}, '请选择有效币位')
    seq = []
    for n in (1,2):
        if str(n) in picks:
            slots = a.group_rule(owner,1,'g7',picks[str(n)])
            require(len(slots)==1 and slots[0], '来源副本缺少替换动作')
            row, = a.resolve_copy(dict(item,rules={'1|g7':slots}),1,'g7')
            require(row['origin']=='choice', '来源动作不明确')
            seq.append(dict(row,coin=n))
        else:
            seq.append(dict(coin=n,identity=owner,stage=1,slot='7/0',timeline=spec[3],origin='original'))
    return seq


def _copy_sequences(item, groups, links, model, split=None):
    """Dedicated WBMOD4 slots do not mutate the stock clips shared by other skills."""
    import coin_actions as a
    import coin_battle as b
    identity = item['identity']
    direct, retained = {}, {}
    for key in sorted(item['rules']):
        stage, sid = key.split('|')
        require(stage == '1' and sid in groups, '目标形态或技能不匹配')
        group = groups[sid]
        info = links[0][sid]
        if group.get('whole') and key == '1|g7' and identity in a.WHOLE_TRACKS:
            picks = split[key] if split is not None else {str(i):item['rules'][key] for i in (1,2)}
            direct[sid] = _whole_sequence(item,group,info,model,picks)
            continue
        plain = (group['kind'] == 'skill' and not info['issues']
                 and len(info['matches']) == 1 and info['matches'][0]['skill'] == sid
                 and info['matches'][0]['owner'] == identity
                 and not any(group.get(flag) for flag in (
                     'whole', 'pairedTail', 'special', 'cutMotion', 'windowCoin',
                     'endingOnly', 'ending', 'prelude', 'alternate', 'formOwners',
                     'sharedOwners', 'uniformCount'))
                 and not a.uniform_spec(identity, 1, sid))
        skill = a.index()['people'].get(identity, {}).get('skills', {}).get(sid)
        if plain and skill and group['slots'] == [
                str(skill['detail']) + '/' + str(part - 1) for part in skill['parts']]:
            seq = a.resolve_copy(item, 1, sid)
            require(any(c['origin'] == 'choice' for c in seq), '规则未指定替换动作')
            direct[sid] = seq
        else:
            retained[key] = item['rules'][key]
    if retained:
        for stage, sid, owner, variant, writes in b._physical_groups(dict(item, rules=retained)):
            require(stage == 1 and owner == model and not variant, '目标形态不匹配')
            seq = a.resolve_copy(item, stage, sid)
            require(len(writes) == sum(r['origin']=='choice' for r in seq), '共用段不能独立改写')
            direct[sid] = seq
    require(len(direct) == len(item['rules']), '存在未映射的规则')
    return sorted(direct.items())


def recipe_for(item, split=None):
    import coin_actions as a
    import coin_battle as b
    identity = item['identity']
    phases = a.index()['phases']
    model, form = phases[identity][0]
    require(not form and len(phases[identity]) == 1, '多形态副本需要分别绑定')
    groups = a.group_skills(identity, 1)
    links = a.linked_groups(identity, [groups])
    require(links and item['rules'], '未找到目标技能')
    base = model.removeprefix('story_')
    origins = {base: model}
    recipe = dict(appearance=base, skills=[], issues=[])
    used = set()
    if split is not None:
        require(type(split) is dict and set(split)=={'1|g7'} and '1|g7' in item['rules']
                and identity in a.WHOLE_TRACKS and groups.get('g7',{}).get('whole'), '此招不支持逐币拆分')
    for sid, seq in _copy_sequences(item, groups, links, model, split):
        info = links[0][sid]
        require(not info['issues'] and info['matches'], '无法确认技能对应关系')
        coins = []
        for r in seq:
            source, phase = phases[r['identity']][r['stage']-1]
            require(not phase, '不支持特殊形态动作')
            name = source.removeprefix('story_')
            require(origins.setdefault(name, source) == source, '同名外观指向不同模型')
            detail, index = map(int, r['slot'].split('/'))
            require(detail in ATTACK_DETAILS and 0 <= index < 128, '仅允许攻击动作')
            number = detail - (6 if detail <= 16 else 13)
            coins.append(dict(appearance=name, motion=f'S{number}', fragment=index+1,
                              coinIndex=r['coin'], timeline=r['timeline'], origin=r['origin']))
        for pair in info['matches']:
            skill = pair['skill']
            require(pair['owner'] == identity and pair['count'] == len(seq), '人格或硬币数不匹配')
            detail = a.index()['people'][identity]['skills'][skill]['detail']
            tier = a._attack_tiers.get(skill) or a._declared_tiers.get((identity,skill,detail,len(seq)))
            require(tier in (1,2,3) and skill not in used, '缺少攻击阶或技能重复')
            used.add(skill)
            recipe['skills'].append(dict(skillId=int(skill), skillTier=tier, role='attack',
                                         levels=[dict(gaksungLevel=1, coins=coins)]))
    return recipe, origins

def _form_recipe(item, native, selected, split=None):
    import coin_actions as a
    owner = item['identity']
    db = a.index()
    phases = db['phases'][owner]
    models = [pair[0] for pair in phases]
    require(1 < len(models) <= 4 and len(set(models)) == len(models)
            and native.get('identities', {}).get(owner, {}).get('forms') == models
            and [pair[1] for pair in phases] == list(range(len(models))), '未确认形态与模型对应')
    groups = [a.group_skills(owner, n+1) for n in range(len(models))]
    links = a.linked_groups(owner, groups)
    require(links and item['rules'], '缺少技能声明')
    output = []
    for n, model in enumerate(models, 1):
        output.append(dict(stage=n, form=n-1, appearance=model, skills=[], issues=[]))
    require(type(selected) is int and 1 <= selected <= len(models), '请选择要导出的形态')
    origins = {models[selected-1]: models[selected-1]}
    require(split is None or type(split)is dict,'拆分配置无效')
    consumed=set()
    keys = []
    for key in sorted(item['rules']):
        label, sid = key.split('|')
        require(label in {str(n) for n in range(1,len(models)+1)}, '未登记的形态')
        n = int(label)
        if n != selected:
            continue
        keys.append(sid)
        stage = output[n-1]
        require(sid in groups[n-1], '技能与形态不匹配')
        group = groups[n-1][sid]
        link = links[n-1][sid]
        owners=group.get('formOwners') or [group.get('skillId',sid)]
        matches=link['matches']
        require(not link['issues'] and [m['skill'] for m in matches]==owners
                and len(owners)==len(set(owners)) and all(m['owner']==owner for m in matches),
                '技能与形态归属不符')
        if group.get('formOwners'):
            route=a.form_routes(owner,n).get(sid)
            require(route and route.get('owners')==owners and len(owners)==2,'共用轨道未确认')
        requests={k:item['rules'][key] for k in owners}
        if split is not None and key in split:
            requests=split[key]
            require(group.get('formOwners') and type(requests)is dict and requests
                    and set(requests)<=set(owners),'技能不属于此共用轨道')
            consumed.add(key)
        for match in matches:
            if match['skill'] not in requests:
                continue
            skill = match['skill']
            require(match['owner']==owner and skill in owners, '技能归属不符')
            require(not any(group.get(k) for k in ('whole','pairedTail','cutMotion','ending','windowCoin','retained','prelude','special','uniformCount')), '保留特殊轨道')
            if n>1:
                route = a.form_routes(owner,n).get(sid)
                require(route and route['skill']==owners[0] and route['slots']==group['slots'], '形态轨道未确认')
            official = db['people'][owner]['skills'][skill]
            seq = a.resolve_copy(dict(item,rules={key:requests[skill]}),n,sid)
            require(group['slots']==[f"{official['detail']}/{p-1}" for p in official['parts']]
                    and len(seq)==match['count'], '整段动作与币数不同')
            require(any(r['origin']=='choice' for r in seq),'没有选定动作')
            tier = a._attack_tiers.get(skill) or a._declared_tiers.get((owner,skill,official['detail'],len(seq)))
            require(tier in (1,2,3) and not any(s['skillId']==int(skill) for s in stage['skills']), '技能重复或缺阶')
            coins = []
            for r in seq:
                src,form=db['phases'][r['identity']][r['stage']-1]
                require(not form or (owner,n)==(r['identity'],r['stage']), '跨形态来源待核对')
                source = src.removeprefix('story_')
                require(origins.setdefault(source, src) == src, '同名外观来源不唯一')
                detail,part=map(int,r['slot'].split('/'))
                require(detail in ATTACK_DETAILS and 0<=part<128,'无效动作片段')
                coins.append(dict(appearance=src.removeprefix('story_'),motion='S'+str(detail-(6 if detail<=16 else 13)),
                                  fragment=part+1,coinIndex=r['coin'],timeline=r['timeline'],origin=r['origin']))
            stage['skills'].append(dict(skillId=int(skill),skillTier=tier,role='attack',
                                        levels=[dict(gaksungLevel=1,coins=coins)]))
    require(split is None or set(split)==consumed,'拆分请求含未选择的技能或形态')
    require(keys, '当前形态未编辑，请切换到已修改的形态')
    return output[selected-1], origins, keys


def compile_copy(item, retire, *, stage=None, native=None, split=None):
    import coin_battle as b
    import phase_bindings as pb
    bound = pb.shared(item['identity'])
    require(split is None or not bound,'该形态不支持拆分')
    if bound:
        phases = pb.a.index()['phases'][item['identity']]
        require(type(stage) is int and 1<=stage<=len(phases),'请选择当前形态')
        rules={k:v for k,v in item['rules'].items() if k.startswith(str(stage)+'|')}
        recipe,origins=pb.internal_recipe(dict(item,rules=rules))
    elif stage is None:
        recipe, origins = recipe_for(item, split)
    else:
        recipe, origins, keys = _form_recipe(item, native, stage, split)
    base = recipe['appearance']
    sequences = _attack_sequences(recipe)
    sources = {name:b.Source(model, retire=retire) for name,model in origins.items()}
    if stage is None and '1|g7' in item['rules']:
        import coin_actions as a
        spec = a.WHOLE_TRACKS.get(item['identity'])
        if spec:
            require(sources[base].digest == spec[2], '共用动作资源版本已变化')
    if stage is not None:
        from skin_assets import _catalog_keys, _roots
        addresses = [k for k, _, _ in _roots(sources[base].env)
                     if '/SD/' in k and PurePosixPath(k).stem == base]
        require(len(addresses) == 1, '形态模型地址不唯一')
        _stock_dependency(base, addresses[0], _catalog_keys(), exact=True)
        if bound:
            require(base in pb.MODELS and sources[base].digest==pb.MODELS[base][0],'共享模型版本未核对')
            pb.check_sequences(base,sequences)
        else:
            for sid in keys:
                b._check_form(sources[base], item['identity'], stage, sid)
    selected = defaultdict(dict)
    for skill, parts in sequences:
        for key, coin in zip(parts, skill['levels'][0]['coins']):
            name, detail, part = key
            prior = selected[name].setdefault((detail,part),coin['timeline'])
            require(prior == coin['timeline'], '来源片段不唯一')
    assets = {}
    for name, source in sources.items():
        require(len(source.apps.get(name,())) == 1, '没有唯一的外观模型')
        app = source.apps[name][0]
        prefab = SimpleNamespace(app=app, objects=source.objects)
        refs = _selected(prefab, name, selected[name], bound=bound)['timelineAssets']
        require(len(refs) == len(selected[name]), '时间轴数量不匹配')
        rig = source._rig(name)
        target = sources[base]._rig(base)
        require(rig[::2] == target[::2], '主体渲染层级不一致')
        for ref, title in zip(refs,selected[name].values()):
            require(source.trees[b.local(ref)]['m_Name'] == title, '时间轴名称已经变化')
        assets[name] = dict(digest=source.digest, family=source.family, revision=source.revision,
                            mirror=rig[1]!=target[1])
    occupied = {m['_motiondetail'] for m in sources[base].apps[base][0]['motionList']}
    groups, routes = _allocate_groups(sequences, occupied)
    if bound:
        pb.validate(base,sources[base].apps[base][0],sources[base].objects,groups)
    _validate_groups(groups, assets)
    require(not occupied.intersection(groups), '攻击槽冲突')
    for source in sources.values():
        source.check()
    body = dict(identity=item['identity'], assets=assets, groups=groups, routes=routes, recipe=recipe)
    digest = hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    title = item['name'] if stage is None else item['name'][:40] + ' · 形态' + str(stage)
    return dict(body, name=title, digest=digest)

def export_references(plan):
    """Emit just the declarations consumed by the existing workbench importer."""
    import io, zipfile
    from private_appearance_workflow import PrivateAppearanceWorkflow
    recipe = plan['recipe']
    pid = int(plan['identity'])
    person = dict(id=pid, appearance=recipe['appearance'], attributeList=[], mosCoinCopy=1)
    skills = []
    for skill in recipe['skills']:
        person['attributeList'].append(dict(skillId=skill['skillId'], number=1))
        coins = skill['levels'][0]['coins']
        raw = []
        for coin in coins:
            raw.append(dict(abilityScriptList=[
                dict(scriptName='ChangeAppearance_'+coin['appearance']),
                dict(scriptName='ChangeSkillMotion_'+coin['motion'], buffData=dict(turn=coin['fragment']))]))
        level = dict(gaksungLevel=1, skillMotion=coins[0]['motion'], coinList=raw)
        skills.append(dict(id=skill['skillId'], skillTier=skill['skillTier'], skillData=[level]))
    files = {'custom_limbus_data/Personality/copy.json':dict(list=[person]),
             'custom_limbus_data/Skill/actions.json':dict(list=skills),
             'custom_limbus_locale/CN/PersonalityList/title.json':dict(dataList=[dict(id=pid,title=plan['name'])])}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,'w') as archive:
        for key,data in files.items():
            archive.writestr(zipfile.ZipInfo('MOS_'+plan['digest'][:16]+'/'+key),
                             json.dumps(data,ensure_ascii=False,separators=(',',':')).encode())
    with zipfile.ZipFile(buf) as archive:
        workflow = PrivateAppearanceWorkflow.discover(archive)
        require(len(workflow.coin_recipes)==1 and not workflow.motions, '导入器未识别唯一副本')
        declaration, parsed = workflow.coin_recipes[0]
        require(parsed.get('exactSkillOnly') is True, '副本技能范围未保留')
        require(declaration.personality == str(pid) and parsed['appearance']==recipe['appearance'],
                '导入人格不匹配')
        expected = [(s['skillId'],s['skillTier'],s['role'],v) for s,v in _attack_sequences(recipe)]
        actual = [(s['skillId'],s['skillTier'],s['role'],v) for s,v in _attack_sequences(parsed)]
        require(expected==actual, '导入后技能或币序已变化')
    return buf.getvalue()

def export_saved_copy(store, body):
    import coin_actions as a
    import coin_demo as cd
    import coin_install as ins
    import hashlib, os, tempfile
    fields = {'op','identity','uid','revision'}
    a.check(set(body) in (fields,fields|{'stage'},fields|{'pairCopies'},fields|{'stage','pairCopies'}), '副本请求不完整')
    stage = body.get('stage')
    if 'stage' in body:
        a.check(type(stage) is int and stage > 0, '形态序号无效')
    uid = body['uid']
    a._table_root(store, uid)
    profile = store.root/a.COPIES
    with store.lock:
        rev, doc = a.read_copies(profile)
        item = doc['copies'].get(uid)
        a.check(item and uid not in doc.get('conflicts',{}) and rev == body['revision']
                and item['identity']==body['identity'], '副本已变化，请重新打开')
        split=None
        if 'pairCopies' in body:
            refs=body['pairCopies']
            a.check(type(refs)is dict and refs and set(refs)<=set(item['rules']),'共用技能选择无效')
            split={}
            for key,choices in refs.items():
                a.check(type(choices)is dict and 1<=len(choices)<=2,'请指定共用技能的来源')
                split[key]={}
                for skill,source in choices.items():
                    a.check(type(source)is str and source not in doc.get('conflicts',{}),'来源副本无效')
                    other=doc['copies'].get(source)
                    a.check(other and other['identity']==item['identity'] and key in other['rules'],'来源副本没有该形态的动作')
                    split[key][skill]=other['rules'][key]
    a.check(cd._lock.acquire(False), '正在读取其他动作，请稍后重试')
    try:
        previous = ins.owned(ins.location(store)/'mods'/ins.NAME)
        native = None
        from phase_bindings import shared
        external_forms = stage is not None and not shared(item['identity'])
        if external_forms:
            path = store.root / 'native_forms.json'
            a.check(path.is_file() and path.resolve()==path.absolute(), '未找到本机形态表')
            raw = path.read_bytes()
            native = json.loads(raw)
            a.check(isinstance(native,dict) and isinstance(native.get('identities'),dict)
                    and isinstance(native['identities'].get(item['identity']),dict), '本机形态表无效')
        plan = compile_copy(item,ins.handoff(previous),stage=stage,native=native,split=split)
        payload = export_references(plan)
        checksum = hashlib.sha256(payload).hexdigest()
        with store.lock:
            a.check(a.read_copies(profile)[0] == rev, '导出期间方案已变')
            if external_forms:
                a.check(path.read_bytes()==raw, '导出期间形态表已变')
            folder = store.root.resolve()/'CoinExports'
            a.check(folder.resolve()==folder, '导出目录异常')
            folder.mkdir(exist_ok=True)
            dest = folder/('MOS-'+plan['identity']+'-'+checksum[:16]+'.zip')
            a.check(dest.parent == folder and dest.resolve()==dest, '导出位置异常')
            if not dest.exists():
                with tempfile.NamedTemporaryFile(dir=folder,delete=False) as temp:
                    staged = Path(temp.name)
                    try:temp.write(payload)
                    except BaseException:
                        temp.close()
                        staged.unlink(missing_ok=True)
                        raise
                try:os.link(staged,dest)
                finally:staged.unlink(missing_ok=True)
            a.check(dest.stat().st_size==len(payload) and dest.read_bytes()==payload,'导出文件冲突')
            return dict(path=str(dest),sha256=checksum,skills=len(plan['routes']))
    finally:
        cd._lock.release()
