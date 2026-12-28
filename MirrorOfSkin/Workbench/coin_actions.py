"""Per-wearer, per-look and per-form visual choices. Never edit combat data."""
from functools import lru_cache
import hashlib,json,os,tempfile,re,threading,time
from pathlib import Path

WORKBENCH_VERSION='2.0.0'
import coin_transfer as transfer
FILE='skill_coin_actions.json'
PLUS='skill_coin_actions_plus.json'
INDEX_SHA='931d049456a0442970bb0e86934f6a2dabf1db273cd4d01e76a695b741b2efff'
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg='技能动作参数无效'):
    if not ok:raise ValueError(msg)

_RESOURCE_OVERRIDE_FILE='resource-updates.json'
_RESOURCE_OVERRIDE_LOCK=threading.RLock()
_RESOURCE_OVERRIDE_CACHE={'key':None,'doc':{}}
_RESOURCE_PENDING=threading.local()

def _canonical_resource_name(name):
    return name[6:] if isinstance(name,str) and name.startswith('story_') else name

def _resource_override_path():
    explicit=os.environ.get('LIMBUS_RESOURCE_OVERRIDES')
    if explicit:return Path(explicit)
    import mos_data
    return mos_data.data_dir(create=False)/_RESOURCE_OVERRIDE_FILE

def _valid_resource_doc(doc):
    if not isinstance(doc,dict) or doc.get('schema')!=1:return False
    models=doc.get('models',{});windows=doc.get('windows',{});tracks=doc.get('tracks',{})
    if not all(isinstance(x,dict) for x in (models,windows,tracks)):return False
    h32=re.compile('[0-9a-f]{32}');h64=re.compile('[0-9a-f]{64}')
    for name,row in models.items():
        pair=row.get('pair') if isinstance(row,dict) else None
        sha=row.get('sha') if isinstance(row,dict) else None
        if (not isinstance(name,str) or not isinstance(pair,list) or len(pair)!=2
                or not all(isinstance(x,str) and h32.fullmatch(x) for x in pair)
                or not isinstance(sha,str) or not h64.fullmatch(sha)):return False
    return (all(isinstance(k,str) and isinstance(v,str) and h64.fullmatch(v) for k,v in windows.items())
            and all(isinstance(k,str) and isinstance(v,str) and h64.fullmatch(v) for k,v in tracks.items()))

def _read_resource_override_doc():
    path=_resource_override_path()
    with _RESOURCE_OVERRIDE_LOCK:
        try:
            st=path.stat()
            key=(str(path),st.st_size,st.st_mtime_ns)
            if _RESOURCE_OVERRIDE_CACHE['key']==key:return _RESOURCE_OVERRIDE_CACHE['doc']
            raw=path.read_bytes()
            if len(raw)>4*1024*1024:raise ValueError('资源更新缓存过大')
            doc=json.loads(raw.decode('utf-8'))
            if not _valid_resource_doc(doc):doc={}
        except (OSError,ValueError,UnicodeError):
            key=None;doc={}
        _RESOURCE_OVERRIDE_CACHE['key']=key;_RESOURCE_OVERRIDE_CACHE['doc']=doc
        return doc

def _merged_resource_override_doc():
    doc=_read_resource_override_doc()
    pending=getattr(_RESOURCE_PENDING,'doc',None)
    if not pending:return doc
    out={k:(dict(v) if isinstance(v,dict) else v) for k,v in doc.items()}
    for field in ('models','windows','tracks'):
        merged=dict(doc.get(field,{}));merged.update((pending.get(field) or {}))
        out[field]=merged
    if pending.get('resource_root'):out['resource_root']=pending['resource_root']
    return out

def resource_override_root():
    pending=getattr(_RESOURCE_PENDING,'doc',None)
    return pending.get('resource_root') if isinstance(pending,dict) else None

def resource_override_model(name):
    row=_merged_resource_override_doc().get('models',{}).get(_canonical_resource_name(name))
    return row if isinstance(row,dict) else None

def effective_model_pair(name,default=None):
    row=resource_override_model(name)
    return list(row['pair']) if row else default

def effective_model_sha(name,default=None):
    row=resource_override_model(name)
    return row['sha'] if row else default

def effective_window_digest(owner,default,model=None):
    doc=_merged_resource_override_doc();owner=str(owner)
    pending=getattr(_RESOURCE_PENDING,'doc',None)
    if model is None:
        try:
            phases=index()['phases'].get(owner)
            if phases:model=phases[0][0]
        except Exception:model=None
    if isinstance(pending,dict) and model:
        row=(pending.get('models') or {}).get(_canonical_resource_name(model))
        if row:return row['sha']
    if owner in doc.get('windows',{}):return doc['windows'][owner]
    return default

def effective_track_digest(alias,default):
    doc=_merged_resource_override_doc()
    return doc.get('tracks',{}).get(alias,default)

def _resource_override_signature():
    try:return hashlib.sha256(_resource_override_path().read_bytes()).digest()
    except OSError:return b''

@lru_cache(1)
def index():
    raw=(Path(__file__).parent/'data/coin_index.json').read_bytes()
    check(sha(raw)==INDEX_SHA,'技能动作目录已变化，请核对工作台文件')
    data=json.loads(raw)
    # A few models only exist in the exact, fingerprinted actor catalog.
    for sid,ref in references()['skills'].items():
        if not ref['exact']:continue
        person,stage,model=ref['identity'],ref['stage'],ref['model']
        check(person in data['people'] and sid in data['people'][person]['skills'])
        if person not in data['phases']:
            check(stage==1 and model.startswith(person+'_'))
            data['phases'][person]=[[model,0]]
        check(1<=stage<=len(data['phases'][person]) and data['phases'][person][stage-1][0]==model)
    return data

@lru_cache(1)
def catalog_names():
    raw=(Path(__file__).parent/'data/coin_names.json').read_bytes()
    check(sha(raw)=='475354efebdf5afe3a7f1cf22d7c7ac3aa39cc695ae4bd628ed27c69009e2698','动作来源索引已变化，请核对工作台文件')
    result=json.loads(raw)
    check(result['index']==INDEX_SHA,'动作来源索引不匹配')
    for sid,ref in references()['skills'].items():
        if not ref['exact']:continue
        person,stage=ref['identity'],ref['stage']
        src=index()['people'][person]['skills'][sid]
        expected=[str(src['detail'])+'/'+str(i-1) for i in src['parts']]
        check(expected and expected==[c['slot'] for c in ref['clips']])
        seq=result['sequence'].setdefault(person+'|'+str(stage),dict(compare={},skills=[]))
        check(not any(str(row[0])==sid for row in seq['skills']))
        seq['skills'].append([int(sid),src['name'],expected])
        seq['skills'].sort(key=lambda row:row[0])
    return result

def names():return catalog_names()['models']

@lru_cache(1)
def _references_base():
    raw=(Path(__file__).parent/'data/coin_refs.json').read_bytes()
    check(sha(raw)=='c97eae453cd3ab62c54384c9d4560e5292940c469790ba54ceebd277c8baaa58','本招演示目录有变，请核对工作台文件')
    data=json.loads(raw)
    check(data['index']==INDEX_SHA,'本招演示目录不匹配')
    return data

def references():
    data=_references_base()
    overrides=_merged_resource_override_doc().get('models',{})
    if not overrides:return data
    changed=False;models={}
    for name,row in data['models'].items():
        eff=overrides.get(_canonical_resource_name(name))
        if eff and isinstance(row,dict) and row.get('pair') is not None:
            updated=dict(row,pair=list(eff['pair']),sha=eff['sha'])
            if updated!=row:changed=True
            row=updated
        models[name]=row
    return dict(data,models=models) if changed else data

def stock_options(identity,stage):
    db=index()
    look,form=db['phases'][identity][stage-1]
    choices=db['looks'].get(look,{})
    if len(db['phases'][identity])==1:return choices
    def matches(name):
        tags=re.findall(r'(?i)(?:^|_)Phase_?(\d+)(?=_|$)',name)
        # A shared prefab proves its default clips, not a second controller state.
        if not tags:return form==0 or sum(k==look for k,_ in db['phases'][identity])==1
        return all(int(tag)==stage for tag in tags)
    return {k:v for k,v in choices.items() if matches(v[0])}

@lru_cache(1)
def extensions():
    result={}
    for sid,ref in references()['skills'].items():
        if not ref['exact']:continue
        person,n=ref['identity'],ref['stage']
        stock=stock_options(person,n)
        for c in ref['clips']:
            slot=c['slot']
            if slot in stock:
                check(stock[slot][0]==c['timeline'])
                continue
            check(slot not in index()['looks'].get(ref['model'],{}))
            key=(person,n,slot)
            check(key not in result,'同一形态的片段来源不唯一')
            result[key]=(sid,c['timeline'])
    return result

# Single-coin slots missing from the old bundled catalog. Pin the original
# download, timeline and body for both donor and destination lookups.
DOWNLOAD_MARKERS={
    ('10917_Rodion_ScissorsAppearance','7/0'):('1091701',
        '6772cf28bf61808889c0c23a6f13454b4f6e388950d06f1fd15c6d3f604b9ae1',
        -327836763306384895,-6205756283802803711),
    ('10614_Honglu_RingFinger_FatherAppearance','11/0'):('1061405',
        'c44e8c5403924a00c0927d00981e570e6600eceafecd9807f540bd851a8c9d01',
        3255358070631499380,9167655571691013748),
}

@lru_cache(1)
def marker_attacks():
    """Only the pinned single-form sequences audited with the old hit markers.
    The catalog hash in references() covers both the slot list and bundle hashes.
    """
    db=index()
    data=references()
    found={}
    for sid,ref in data['skills'].items():
        if ref['exact'] or ref.get('animator') or ref.get('linked'):continue
        p=ref['identity'];m=ref['model']
        if db['phases'].get(p)!=[[m,0]] or ref['stage']!=1:continue
        record=data['models'][m]
        if record['links']:continue
        if not record['catalog']:
            if len(ref['clips'])!=1:continue
            pin=DOWNLOAD_MARKERS.get((m,ref['clips'][0]['slot']))
            if not pin or pin[:2]!=(sid,record['sha']):continue
        skills=db['people'][p]['skills']
        s=skills[sid];d=s['detail']
        if sum(v['detail']==d for v in skills.values())!=1:continue
        seq=ref['clips']
        if not seq or s['parts']!=list(range(1,len(seq)+1)):continue
        slots={c['slot']:c['timeline'] for c in seq}
        if [c['slot'] for c in seq]!=[f'{d}/{i}' for i in range(len(seq))]:continue
        stock={k:v[0] for k,v in stock_options(p,1).items() if k.startswith(str(d)+'/')}
        if not stock.items()<=slots.items() or stock==slots:continue
        found.setdefault(p,{})[sid]=(s['name'],slots,list(stock))
    return found

# Explicit coin indices with one independent extra timeline after the numbered cuts.
BRANCHES={'10913': {'digest': 'dcbcf7b9f95b7b4f162a8c2b961918edb8cba724c8000a75d82709f7463c1946',
           'model': '10913_Rodion_KnightOfDespairAppearance',
           'groups': {'1091303': {'detail': 9,
                                  'legacy': ['9/0', '9/1', '9/3'],
                                  'tracks': [['9/0',
                                              'Rodion_KnightOfDespair_S3_Timeline_1',
                                              -8839612870078329538,
                                              -6412608486910030530],
                                             ['9/1',
                                              'Rodion_KnightOfDespair_S3_Timeline_2',
                                              -4559196497843410738,
                                              6191879565390358734],
                                             ['9/2',
                                              'Rodion_KnightOfDespair_S3_Timeline_3',
                                              6013498885320421269,
                                              -2783295515548962923],
                                             ['9/3',
                                              'Rodion_KnightOfDespair_S3_Timeline_4',
                                              2606410305074582903,
                                              -7965790961555909257]]},
                      '1091307': {'detail': 13,
                                  'legacy': ['13/1', '13/2', '13/3'],
                                  'tracks': [['13/0',
                                              'Rodion_KnightOfDespair_S7_Timeline_1 1',
                                              -4719271010949981476,
                                              -2560586303731524900],
                                             ['13/1',
                                              'Rodion_KnightOfDespair_S7_Timeline_2 1',
                                              -1409624440711814357,
                                              -8088946756986739925],
                                             ['13/2',
                                              'Rodion_KnightOfDespair_S7_Timeline_3 1',
                                              -3085613091212663923,
                                              -3699544020725111923],
                                             ['13/3',
                                              'Rodion_KnightOfDespair_S7_Timeline_4 1',
                                              -2488349521958466262,
                                              7505905267178278186]]}}}}

# These attacks declare three coins but also contain a conditional replay.
# The fourth timeline stays separate, and has never been a fourth coin.
REROLLS={'10516': {'model': '10516_Meursault_Heishou_Si_EliteAppearance',
           'digest': '38c62cc45a6c1a6c4a9d4300b9ac3a480ce8c38b8fdae6ea7539080ff0321c59',
           'groups': {'1051602': {'detail': 8,
                                  'legacy': [],
                                  'tracks': [['8/0',
                                              'Meursault_Heishou_Si_Elite_S2_Timeline_1',
                                              377351527262357563,
                                              -7819833538962814917],
                                             ['8/1',
                                              'Meursault_Heishou_Si_Elite_S2_Timeline_2',
                                              6108062949842429628,
                                              2279078351092393660],
                                             ['8/2',
                                              'Meursault_Heishou_Si_Elite_S2_Timeline_3',
                                              -7401571377346028583,
                                              4301521438866889689],
                                             ['8/3',
                                              'Meursault_Heishou_Si_Elite_S2_Timeline_4',
                                              4252207759159360911,
                                              -8536391427293151857]]}}},
 '11018': {'model': '11018_Sinclair_NightDrifterAppearance',
           'digest': 'a438ad05a39715870c28f0840507088ba20b920191921cb6fce0c68369ef35e5',
           'groups': {'1101802': {'detail': 8,
                                  'legacy': [],
                                  'tracks': [['8/0',
                                              'Sinclair_NightDrifter_S2_Timeline',
                                              1308440090272036922,
                                              -2186726292834650054],
                                             ['8/1',
                                              'Sinclair_NightDrifter_S2_Timeline_2',
                                              -5555527201448724331,
                                              -7076391683884451691],
                                             ['8/2',
                                              'Sinclair_NightDrifter_S2_Timeline_3',
                                              7588993862068845743,
                                              2286189147383708847],
                                             ['8/3',
                                              'Sinclair_NightDrifter_S2_Timeline_4',
                                              -1805395756533103999,
                                              3637367254411100801]]}}}}
BRANCHES.update(REROLLS)
# Local choices checked on both physical tracks. No independent fourth coin.
BRANCH_CHOICES={'1091303': ['11/1', '15/1', '7/0', '7/1'], '1091307': ['11/1', '15/1', '7/0', '7/1'], '1051602': ['9/1', '9/2', '9/3', '10/0', '8/1'], '1101802': ['7/0']}

def paired_tail(owner,stage,sid,slot):
    spec=BRANCHES.get(owner,{}).get('groups',{}).get(sid)
    return bool(stage==1 and spec and sid in BRANCH_CHOICES and spec['tracks'][2][0]==slot)


def tail_choice(owner,stage,sid,value):
    return value in BRANCH_CHOICES[sid] or unpack_choice(owner,stage,value)[:2]!=(owner,stage)

def branch_group(identity,stage,slot):
    if stage!=1:return None
    for group in BRANCHES.get(identity,{}).get('groups',{}).values():
        if any(v[0]==slot for v in group['tracks']):return group

def branch_locked(identity,stage,slot):
    group=branch_group(identity,stage,slot)
    return bool(group and slot in [x[0]for x in group['tracks'][2:]])

# The base and alternate models may have exactly the same timeline names.
# Only a reviewed model with one physical cut can use this table.
PRIMARY_CUTS={'11016_Sinclair_BuffetAppearance': {'model': '11016_Sinclair_BuffetAppearance',
                                     'other': '11016_Sinclair_Buffet_PerfectAppearance',
                                     'digest': '383047142af0c49888bd0cbd96ce2a9da7fc34c3f365d4e0a81102be1edfd640',
                                     'identity': '11016',
                                     'slots': {'7/0': {'skill': '1101601',
                                                       'title': 'Sinclair_Buffet_S1_Timeline_1',
                                                       'timeline': 3564450116567516451,
                                                       'body': 753267869725639971,
                                                       'coins': 1},
                                               '8/0': {'skill': '1101602',
                                                       'title': 'Sinclair_Buffet_S2_Timeline_1',
                                                       'timeline': -2229361618983652758,
                                                       'body': 5844579140698501738,
                                                       'coins': 2},
                                               '26/0': {'skill': '1101609',
                                                        'title': 'Sinclair_Buffet_S13_Timeline_1',
                                                        'timeline': -3414659396566833948,
                                                        'body': 3560931131154638052,
                                                        'coins': 1}}}}

def primary_cuts(identity,stage):
    if stage!=1:return {}
    phases=index()['phases'][identity]
    profile=PRIMARY_CUTS.get(phases[0][0])
    if not profile:return {}
    check(profile['identity']==identity and phases==[[profile['model'],0],[profile['other'],1]],
          '普通形态目录已变化')
    return profile['slots']

DEFENSE_TARGETS={
    ('10909',1):{'16/0':'Rodion_TCorp_S10_Timeline'},
    ('10309',1):{'16/0':'Donquixote_TCorp_S10_Timeline'},
    ('10716',1):{'12/0':'Heathcliff_Thumb_Disciple_S6_Timeline_1'},
    ('10212',1):{'12/0':'Faust_Heishou_Jaro_S6_Timeline_01'},
    ('10815',1):{'12/0':'Ishmael_LCD_Aengdu_Duel_Win_Timeline_1',
                 '13/0':'Ishmael_LCD_Aengdu_Duel_Win_Timeline_2'},
}

def options(identity,stage,*,classic=False):
    slots=stock_options(identity,stage).copy()
    if not classic:
        for target,title in DEFENSE_TARGETS.get((identity,stage),{}).items():
            check(target not in slots,'守备目标与已有片段冲突')
            slots[target]=[title,0]
    for (person,n,slot),(_,timeline) in extensions().items():
        if (person,n)==(identity,stage):slots[slot]=[timeline,0]
    if not classic and stage==1:
        for k,row in primary_cuts(identity,stage).items():
            check(k not in slots,'普通形态片段已被其他技能占用')
            slots[k]=[row['title'],0]
        for group in BRANCHES.get(identity,{}).get('groups',{}).values():
            for key,title,_,_ in group['tracks']:
                check(slots.setdefault(key,[title,0])[0]==title,'额外演出与动作目录不匹配')
        for _,clips,_ in marker_attacks().get(identity,{}).values():
            for k,name in clips.items():slots.setdefault(k,[name,0])
    return slots

def original(person,skill,coin):
    db=index()
    entry=db['people'][person]['skills'][skill]
    detail=str(entry['detail'])
    slot=detail+'/'+str(entry['parts'][coin-1]-1)
    hits=[]
    for n,(model,_) in enumerate(db['phases'].get(person,()),1):
        if skill not in names().get(model,{}).get('original',()):continue
        pairs=names()[model]['ids'].get(detail,())
        if [int(skill),entry['name']] not in pairs:continue
        available=stock_options(person,n)
        # Partial overlap with a shorter skill does not identify the longer sequence.
        if all(detail+'/'+str(part-1) in available for part in entry['parts']):
            hits.append(dict(identity=person,stage=n,slot=slot,timeline=available[slot][0]))
    return hits[0] if len(hits)==1 else None

@lru_cache(1)
def originals():
    result={skill:[original(person,skill,n+1) for n in range(len(entry['parts']))]
            for person,p in index()['people'].items() for skill,entry in p['skills'].items()}
    for skill,ref in references()['skills'].items():
        if not ref['exact']:continue
        check(not any(result[skill]) and len(result[skill])==len(ref['clips']))
        result[skill]=[dict(**clip,identity=ref['identity'],stage=ref['stage'],reference=skill,linked=ref.get('linked',False))
                       for clip in ref['clips']]
    return result

@lru_cache(1)
def sources():
    return {s:[dict(**clip,identity=r['identity'],stage=r['stage'],reference=s)
               for clip in r['clips']] for s,r in references()['skills'].items() if not r['exact']}

def context(identity,stage,person,skill):
    db=index()
    check(type(identity)is str and identity in db['phases'])
    phases=db['phases'][identity]
    check(type(stage)is int and 1<=stage<=len(phases))
    look,form=phases[stage-1]
    choices=options(identity,stage,classic=True)
    check(type(person)is str and person in db['people'])
    skills=db['people'][person]['skills']
    check(type(skill)is str and skill in skills)
    return look,form,choices,skills[skill]

def key(identity,stage,person,skill):
    return '|'.join((identity,str(stage),person,skill))

def resolve(identity,stage,person,skill,slots):
    look,form,choices,entry=context(identity,stage,person,skill)
    check(isinstance(slots,list) and len(slots)==len(entry['parts']),'硬币数与该技能不符')
    result=[]
    for coin,(source,choice) in enumerate(zip(entry['parts'],slots),1):
        row=dict(coin=coin,sourcePart=source,action=None)
        if choice is not None:
            check(type(choice)is str and choice in choices,'所选片段不属于此外观形态')
            d,j=map(int,choice.split('/'))
            name,ms=choices[choice]
            row['action']=dict(detail=d,part=j,timeline=name,durationMs=ms)
        result.append(row)
    return dict(identity=identity,stage=stage,model=look,form=form,person=person,
                skill=skill,sourceDetail=entry['detail'],coins=result)

def read_rules(path):
    raw=path.read_bytes() if path.exists() else b''
    doc=json.loads(raw) if raw else dict(schema=1,index=INDEX_SHA,rules={})
    check(type(doc)is dict and type(doc.get('schema'))is int and doc['schema']==1 and
          doc.get('index')==INDEX_SHA and type(doc.get('rules'))is dict and set(doc)=={'rules','schema','index'},
          '个人动作方案版本不匹配，已保留原文件')
    for ref,slots in doc['rules'].items():
        row=ref.split('|')
        check(len(row)==4 and row[1].isdecimal() and row[1]==str(int(row[1])))
        resolve(row[0],int(row[1]),row[2],row[3],slots)
    return raw,doc

def read_profile(path):
    raw,base=read_rules(path)
    extra=path.with_name(PLUS)
    ext=extra.read_bytes() if extra.exists() else b''
    patch=json.loads(ext) if ext else dict(schema=1,index=INDEX_SHA,rules={})
    check(type(patch)is dict and set(patch)=={'schema','index','rules'} and
          type(patch['schema'])is int and patch['schema']==1 and patch['index']==INDEX_SHA and
          type(patch['rules'])is dict and (ext or not extra.exists()),'扩展动作方案不完整，已保留原文件')
    rules=base['rules'].copy()
    conflicts=[]
    for key,item in patch['rules'].items():
        parts=key.split('|')
        check(len(parts)==4 and parts[1].isdecimal() and parts[1]==str(int(parts[1])))
        check(type(item)is dict and set(item)=={'previous','slots'})
        args=parts[0],int(parts[1]),parts[2],parts[3]
        resolve(*args,item['slots'])
        if item['previous'] is not None:resolve(*args,item['previous'])
        if item['previous']!=rules.get(key):
            conflicts.append(key)
        elif any(item['slots']):rules[key]=item['slots']
        else:rules.pop(key,None)
    revision=sha(raw) if not ext else sha(bytes.fromhex(sha(raw))+bytes.fromhex(sha(ext)))
    return revision,dict(base,rules=rules),base,patch,conflicts

def load(path):
    return read_profile(path)[:2]

def put(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.coin-',delete=False) as stream:
        tmp=Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:os.replace(tmp,path)
    except OSError:
        # Successful replacement already consumed the temporary name.
        tmp.unlink(missing_ok=True)
        raise

def rehearse(identity,stage,person,skill,slots):
    plan=resolve(identity,stage,person,skill,slots)
    clips=[]
    for n,slot in enumerate(slots):
        if slot is None:
            src=originals()[skill][n]
            check(src is not None,'第 '+str(n+1)+' 币未指定，且无可靠的本体对照。请先为本招选择动作。')
            clips.append(dict(src,coin=n+1,origin='original'))
        else:
            clips.append(dict(identity=identity,stage=stage,slot=slot,coin=n+1,
                              timeline=plan['coins'][n]['action']['timeline'],origin='choice'))
    return clips

COPIES='skill_appearance_copies.json'

@lru_cache(None)
def numbered_attacks(identity,stage):
    """Match one unambiguous, numbered attack run after a separate prelude.
    Keep the existing g<detail> save key and the original physical slot order.
    """
    db=index()
    if identity not in db['people'] or len(db['phases'][identity])!=1 or stage!=1:return {}
    model,form=db['phases'][identity][0]
    if form:return {}
    skills=db['people'][identity]['skills']
    available=stock_options(identity,stage)
    found={}
    for sid,skill in skills.items():
        ref=references()['skills'].get(sid)
        if not ref or ref['exact'] or (ref['identity'],ref['stage'],ref['model'])!=(identity,stage,model):continue
        d=skill['detail'];count=len(skill['parts'])
        if not count or skill['parts']!=list(range(1,count+1)) or sum(s['detail']==d for s in skills.values())!=1:continue
        rows=ref['clips']
        if len(rows) not in (count+1,count+2) or any(r['slot']!=f'{d}/{i}' for i,r in enumerate(rows)):continue
        opener=re.fullmatch(r'(.+_S\d+_Timeline_)(Start|Ready(?:_1)?)',rows[0]['timeline'])
        if not opener:continue
        prefix=opener[1]
        if len(rows)==count+2 and not re.fullmatch(re.escape(prefix.rsplit('_S',1)[0])+r'_Reload_Timeline_\d+',rows[-1]['timeline']):continue
        order=[f'{d}/{i}' for i in range(1,count+1)]
        if {s for s in available if s.startswith(str(d)+'/')}!=set(order):continue
        for i,slot in enumerate(order,1):
            name=rows[i]['timeline']
            if name!=available[slot][0] or not (name==prefix+str(i) or
                    (count==1 and opener[2]=='Ready_1' and name==prefix+'Fire_1')):break
        else:
            found['g'+str(d)]=(sid,skill['name'],order)
    return found

# Independent prefab routes generated by map_forms.py from pinned resources.
FORM_ROUTES={'10215_Faust_Ring_Disciple_CastOffAppearance': {'digest': 'a8277bbec629a331c493a0026ac1d3e5680d0b76b62826ca90abf3cb3892005f',
                                                 'groups': {'g8': {'skill': '1021506',
                                                                   'slots': ['8/0', '8/1', '8/2'],
                                                                   'timelines': ['Faust_Ring_Disciple_CastOff_S2_Timeline_1',
                                                                                 'Faust_Ring_Disciple_CastOff_S2_Timeline_2',
                                                                                 'Faust_Ring_Disciple_CastOff_S2_Timeline_3'],
                                                                   'tracks': [4821322296165743037,
                                                                              4512742137508508596,
                                                                              -1488511839035617839]},
                                                            'g9': {'skill': '1021507',
                                                                   'slots': ['9/0', '9/1', '9/2', '9/3'],
                                                                   'timelines': ['Faust_Ring_Disciple_CastOff_S3_Timeline_1',
                                                                                 'Faust_Ring_Disciple_CastOff_S3_Timeline_2',
                                                                                 'Faust_Ring_Disciple_CastOff_S3_Timeline_3',
                                                                                 'Faust_Ring_Disciple_CastOff_S3_Timeline_4'],
                                                                   'tracks': [3036989381149004206,
                                                                              2221688884769009137,
                                                                              -656821540038246858,
                                                                              -817994615088618533]}},
                                                 'identity': '10215',
                                                 'stage': 2},
 '10401_Ryoshu_Base_CP9Appearance': {'digest': '9ed9d54c3e0b833558d612124aa89d108f772524574d8cdd66ca5a25c280ecb6',
                                     'groups': {'g7': {'skill': '1040101',
                                                       'slots': ['7/0'],
                                                       'timelines': ['Ryoshu_Base_CP9_S1_Timeline'],
                                                       'tracks': [-3011240289834822165]},
                                                'g8': {'skill': '1040102',
                                                       'slots': ['8/0', '8/1'],
                                                       'timelines': ['Ryoshu_Base_CP9_S2_Timeline_1',
                                                                     'Ryoshu_Base_CP9_S2_Timeline_2'],
                                                       'tracks': [-8330777704108089500, 110981505821895939]},
                                                'g9': {'skill': '1040103',
                                                       'slots': ['9/0', '9/1', '9/2'],
                                                       'timelines': ['Ryoshu_Base_CP9_S3_Timeline_1',
                                                                     'Ryoshu_Base_CP9_S3_Timeline_2',
                                                                     'Ryoshu_Base_CP9_S3_Timeline_3'],
                                                       'tracks': [8481180328914168088,
                                                                  7757526695148147516,
                                                                  -2079960154408846400]}},
                                     'identity': '10401',
                                     'stage': 2},
 '10701_Heathclif_Base_C6Appearance': {'digest': '359b6b1a8c9c02a63fe40854c80552352900bc883a8e5af0a937bcec2e73be71',
                                       'groups': {'g7': {'skill': '1070101',
                                                         'slots': ['7/0'],
                                                         'timelines': ['Heathclif_C6_S1_Timeline_1'],
                                                         'tracks': [7367843049363349645]},
                                                  'g8': {'skill': '1070102',
                                                         'slots': ['8/0', '8/1'],
                                                         'timelines': ['Heathclif_C6_S2_Timeline_1_1',
                                                                       'Heathclif_C6_S2_Timeline_2_1'],
                                                         'tracks': [6323637082558715030, 5133925287734055237]},
                                                  'g9': {'skill': '1070103',
                                                         'slots': ['9/0', '9/1'],
                                                         'timelines': ['Heathclif_C6_S3_Timeline_1_1',
                                                                       'Heathclif_C6_S3_Timeline_2_1'],
                                                         'tracks': [-3721539851401805746, 7483846009361868909]}},
                                       'identity': '10701',
                                       'stage': 2},
 '10710_Heathclif_WHunt_RideAppearance': {'digest': '191373e1ba7f8e12eda1fae8b4f30c7537d1328ca06d7a01a032b41ec079f023',
                                          'groups': {'g8': {'skill': '1071002',
                                                            'slots': ['8/0', '8/1', '8/2'],
                                                            'timelines': ['Heathclif_WHunt_Ride_S2_Timeline_1',
                                                                          'Heathclif_WHunt_Ride_S2_Timeline_2',
                                                                          'Heathclif_WHunt_Ride_S2_Timeline_3_1'],
                                                            'tracks': [-5806548028848486046,
                                                                       -3713828238044740161,
                                                                       4440515847605713350]}},
                                          'identity': '10710',
                                          'stage': 2},
 '10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance': {'digest': '06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c',
                                                           'groups': {'g8': {'skill': '1091502',
                                                                             'slots': ['8/0', '8/1'],
                                                                             'timelines': ['Rodion_RingFinger_FauvismeDocent_S2_Timeline_1',
                                                                                           'Rodion_RingFinger_FauvismeDocent_S2_Timeline_2'],
                                                                             'tracks': [1484745869987106105,
                                                                                        -8893247595386568069]},
                                                                      'g9': {'skill': '1091503',
                                                                             'slots': ['9/0', '9/1', '9/2', '9/3'],
                                                                             'timelines': ['Rodion_RingFinger_FauvismeDocent_S3_Timeline_1',
                                                                                           'Rodion_RingFinger_FauvismeDocent_S3_Timeline_2',
                                                                                           'Rodion_RingFinger_FauvismeDocent_S3_Timeline_3',
                                                                                           'Rodion_RingFinger_FauvismeDocent_S3_Timeline_4'],
                                                                             'tracks': [3891348081251892295,
                                                                                        8440167435449939715,
                                                                                        -8684644466758829657,
                                                                                        -839983331022991010]}},
                                                           'identity': '10915',
                                                           'stage': 2}}

# Editing hints only. Recheck live bindings before applying.
FORM_PAIRS={'10215_Faust_Ring_Disciple_CastOffAppearance': {'8/0': ['10/1', '7/0', '7/1', '8/1', '8/2', '9/0', '9/1', '9/3'],
                                                 '8/1': ['10/1', '7/0', '7/1', '8/2', '9/0', '9/1', '9/3'],
                                                 '8/2': ['10/1', '7/0', '7/1', '8/1', '9/0', '9/1', '9/3'],
                                                 '9/0': ['10/1', '7/0', '7/1', '8/1', '8/2', '9/1', '9/3'],
                                                 '9/1': ['10/1', '7/0', '7/1', '8/1', '8/2', '9/0', '9/3'],
                                                 '9/2': ['10/1', '7/0', '7/1', '8/1', '8/2', '9/0', '9/1', '9/3'],
                                                 '9/3': ['10/1', '7/0', '7/1', '8/1', '8/2', '9/0', '9/1']},
 '10401_Ryoshu_Base_CP9Appearance': {'7/0': ['8/0', '8/1', '9/1'],
                                     '8/0': ['7/0', '8/1', '9/1'],
                                     '8/1': ['7/0', '8/0', '9/1'],
                                     '9/0': ['8/0', '8/1', '9/1'],
                                     '9/1': ['7/0', '8/0', '8/1'],
                                     '9/2': ['8/0', '8/1', '9/1']},
 '10701_Heathclif_Base_C6Appearance': {'7/0': ['8/0', '8/1', '9/0', '9/1'],
                                       '8/0': ['7/0', '8/1', '9/0', '9/1'],
                                       '8/1': ['7/0', '8/0', '9/0', '9/1'],
                                       '9/0': ['7/0', '8/0', '8/1', '9/1'],
                                       '9/1': ['7/0', '8/0', '8/1', '9/0']},
 '10710_Heathclif_WHunt_RideAppearance': {'8/0': ['7/0'], '8/1': ['7/0'], '8/2': ['7/0']},
 '10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance': {'8/0': ['10/1', '10/2', '11/0', '7/1', '8/1', '9/3'],
                                                           '8/1': ['10/1', '10/2', '11/0', '7/0', '7/1', '9/3'],
                                                           '9/0': ['10/1', '10/2', '11/0', '7/1', '8/1', '9/3'],
                                                           '9/1': ['10/1', '10/2', '11/0', '7/1', '8/1', '9/3'],
                                                           '9/2': ['10/1', '10/2', '11/0', '7/1', '8/1', '9/3'],
                                                           '9/3': ['10/1', '10/2', '11/0', '7/0', '7/1', '8/1']}}

# Verified secondary-prefab skills with explicit per-coin indices.
FORM_ROUTES.update({'10314_Donquixote_Index_Disciple_AwakenAppearance': {'identity': '10314',
                                                      'stage': 2,
                                                      'digest': 'faee33e4a3e60f171401d2f62bdce4d9c26a3c7af6d4789f24ef60688812ab16',
                                                      'groups': {'g8': {'skill': '1031406',
                                                                        'slots': ['8/0', '8/1', '8/2'],
                                                                        'timelines': ['Donquixote_Index_Disciple_Awaken_S2_Timeline_1 '
                                                                                      '1',
                                                                                      'Donquixote_Index_Disciple_Awaken_S2_Timeline_1 '
                                                                                      '2',
                                                                                      'Donquixote_Index_Disciple_Awaken_S2_Timeline_1 '
                                                                                      '3'],
                                                                        'tracks': [-323041045895806086,
                                                                                   -562011889952348045,
                                                                                   8123477451221990367]},
                                                                 'g9': {'skill': '1031407',
                                                                        'slots': ['9/0',
                                                                                  '9/1',
                                                                                  '9/2',
                                                                                  '9/3'],
                                                                        'timelines': ['Donquixote_Index_Disciple_Awaken_S3_Timeline_1 '
                                                                                      '1',
                                                                                      'Donquixote_Index_Disciple_Awaken_S3_Timeline_1 '
                                                                                      '2',
                                                                                      'Donquixote_Index_Disciple_Awaken_S3_Timeline_1 '
                                                                                      '3',
                                                                                      'Donquixote_Index_Disciple_Awaken_S3_Timeline_1 '
                                                                                      '4'],
                                                                        'tracks': [437851579780732620,
                                                                                   8279260268850836446,
                                                                                   -3905354917826899736,
                                                                                   -5422945874898181877]}}}})
FORM_PAIRS.update({'10314_Donquixote_Index_Disciple_AwakenAppearance': {'8/0': ['8/2', '9/2'],
                                                      '8/1': ['8/2', '9/2'],
                                                      '8/2': ['9/2'],
                                                      '9/0': ['8/2', '9/2'],
                                                      '9/1': ['8/2', '9/2'],
                                                      '9/2': ['8/2'],
                                                      '9/3': ['8/2', '9/2']}})

# Only the verified secondary form. Preserve legacy stage-local copy keys.
FORM_ROUTES.update({'11016_Sinclair_Buffet_PerfectAppearance': {'identity': '11016',
                                             'stage': 2,
                                             'digest': '383047142af0c49888bd0cbd96ce2a9da7fc34c3f365d4e0a81102be1edfd640',
                                             'groups': {'g7': {'slots': ['7/0', '7/1', '7/2'],
                                                               'skill': '1101606',
                                                               'tracks': [-4758818332831308340,
                                                                          -6909320768315367505,
                                                                          -6287508388215794453],
                                                               'timelines': ['Sinclair_Buffet_S1_Timeline_1',
                                                                             'Sinclair_Buffet_S1_Timeline_2',
                                                                             'Sinclair_Buffet_S1_Timeline_3']},
                                                        'g8': {'slots': ['8/0', '8/1', '8/2'],
                                                               'skill': '1101607',
                                                               'tracks': [2774816897346568951,
                                                                          -7023933199029342899,
                                                                          4948084824193949146],
                                                               'timelines': ['Sinclair_Buffet_S2_Timeline',
                                                                             'Sinclair_Buffet_S2_Timeline_2',
                                                                             'Sinclair_Buffet_S2_Timeline_3']},
                                                        'g9': {'slots': ['9/0', '9/1', '9/2', '9/3'],
                                                               'skill': '1101610',
                                                               'tracks': [-2490319366746990869,
                                                                          5732603774658474726,
                                                                          6803630833374440267,
                                                                          2387794431157472285],
                                                               'timelines': ['Sinclair_Buffet_S3_Timeline_1',
                                                                             'Sinclair_Buffet_S3_Timeline_2 1',
                                                                             'Sinclair_Buffet_S3_Timeline_3',
                                                                             'Sinclair_Buffet_S3_Timeline_4']}},
                                             'effects': {8571707274062529271: {'body': 2774816897346568951,
                                                                               'actors': [2435450397247865591,
                                                                                          2774816897346568951,
                                                                                          -7812880821890055433,
                                                                                          6640526031215264503],
                                                                               'tracks': {-7812880821890055433: {-7812880821890055433: '1fa23481e8b1a5467b473010c489003c20ee1d55f5a8427c1593a9e628e73514',
                                                                                                                 -7559827102526471433: '0b3a9a5eee2b15f8b36fe29448f45c4ec239021703b7f776b4bde76c2876ba95',
                                                                                                                 -3029931266238643465: 'c1472bbc908d1b8f9a605fba721630d3cb9ee3ec3bd4270b9664745a6f061ed1',
                                                                                                                 -942299647753059593: 'bac2b9e222e3e6a580014006a6458e278365707f8008e2bff1ddb3d9da708a61'},
                                                                                          6640526031215264503: {6640526031215264503: '09ea150b3a9de449e53498260c69ffad4f17c6872be1f55b71e033e84cacb7e7',
                                                                                                                5925266787962651383: '8d6fc476dea063eca6b038221223377b3503338b4770468a10937852f63df044',
                                                                                                                492852276444528040: '62669aacdd3d43b5061ee69699b5631167da9ae58ae78ccb7261a32417fe134b'}}}},
                                             'retained': ['9/0']}})
FORM_PAIRS.update({'11016_Sinclair_Buffet_PerfectAppearance': {'7/0': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/0',
                                                     '8/1',
                                                     '8/2',
                                                     '9/2',
                                                     '9/3'],
                                             '7/1': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/2',
                                                     '8/0',
                                                     '8/1',
                                                     '8/2',
                                                     '9/2',
                                                     '9/3'],
                                             '7/2': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '8/0',
                                                     '8/1',
                                                     '8/2',
                                                     '9/2',
                                                     '9/3'],
                                             '8/0': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/1',
                                                     '8/2',
                                                     '9/2',
                                                     '9/3'],
                                             '8/1': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/0',
                                                     '8/2',
                                                     '9/2',
                                                     '9/3'],
                                             '8/2': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/0',
                                                     '8/1',
                                                     '9/2',
                                                     '9/3'],
                                             '9/0': [],
                                             '9/1': ['10/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/0',
                                                     '8/1',
                                                     '8/2',
                                                     '9/2'],
                                             '9/2': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/0',
                                                     '8/1',
                                                     '8/2',
                                                     '9/3'],
                                             '9/3': ['10/1',
                                                     '11/1',
                                                     '11/2',
                                                     '12/0',
                                                     '7/0',
                                                     '7/1',
                                                     '7/2',
                                                     '8/0',
                                                     '8/1',
                                                     '8/2',
                                                     '9/2']}})

# Both forms use the same physical group key. The first timeline is
# a prelude in each form and is never a selectable attack coin.
FORM_ROUTES.update({'11009_Sinclair_PhilipAppearance': {'identity': '11009',
                                     'stage': 1,
                                     'digest': '083938e3c9ced0c284b388f93fb5a0be56cf4c80a55aeb86f0afb7e19f743100',
                                     'groups': {'g9': {'slots': ['9/1', '9/2'],
                                                       'skill': '1100903',
                                                       'tracks': [-3013907345562003140, 8859338544946068025],
                                                       'timelines': ['SInclair_Philip_S3_Timeline_1',
                                                                     'SInclair_Philip_S3_Timeline_2'],
                                                       'prelude': -5830997761795270649}},
                                     'primary': True},
 '11009_Sinclair_Philip_AwakenAppearance': {'identity': '11009',
                                            'stage': 2,
                                            'digest': '083938e3c9ced0c284b388f93fb5a0be56cf4c80a55aeb86f0afb7e19f743100',
                                            'groups': {'g9': {'slots': ['9/1'],
                                                              'skill': '1100905',
                                                              'tracks': [-4537457849462218920],
                                                              'timelines': ['SInclair_Philip_Awaken_S3_Timeline_1'],
                                                              'prelude': 3952469446735551516}},
                                            'twins': {-8563416809773207661: [4524537928665329555, 1519536280702414739],
                                                      5226257745733578868: [982541878214619252, -7178336919279931276],
                                                      663479800202754158: [1519113597574871150, 444705596601170030],
                                                      -3173914777246114987: [-6794209164511356075, 7271435023541984085],
                                                      6821287608565927742: [4937640418066140990, -5273825026711253186]},
                                            'effects': {3973700477404520280: {'body': -4537457849462218920,
                                                                              'actors': [354225347462504280,
                                                                                         -4537457849462218920,
                                                                                         -9199442111606874280,
                                                                                         838223384205467480],
                                                                              'tracks': {838223384205467480: {2558150916888600408: '7b0a996872bfbde05a86e2870f87f705fd040d21b732f0638e01525f7b75919b',
                                                                                                              -8996176598672990376: 'aa72cae213d7f6bd998a66e3f33cf028eb9e7715524a3f4fe4601b84213ee32d',
                                                                                                              -5404942950498427048: '73fe0e660fc37cbeed71bdeefde235bc811f035ccc3327b8611f49de9dfce4e2',
                                                                                                              -3809424581552824488: 'ba733526efdc1614c379c176a67bb310db45541f70d4b9b3e1d181bd476466bf',
                                                                                                              838223384205467480: 'ecbb2d2bdfd40973e0a9f0b1b03bd20c7e727a4e065bef5a26348dfbe7350d67',
                                                                                                              -5595160925390495912: '9186e40b6f1dd7e4c1a79579a3b6291ae792665396d05cecc5a51bcdaeead20e',
                                                                                                              5082907368556666712: 'fb200d08015f8a909d4bbab89e99e4684d9d30a6d55599a913ad9060b9e24a74'}}}}}})
FORM_PAIRS.update({'11009_Sinclair_PhilipAppearance': {'9/1': ['7/0', '8/0', '8/1', '8/2', '9/2'], '9/2': ['7/0', '8/0', '8/1', '8/2']},
 '11009_Sinclair_Philip_AwakenAppearance': {'9/1': ['7/0', '7/1', '8/0', '8/1', '8/2']}})

# Verified phase-specific S5. Keep the physical 2|g11 storage key.
FORM_ROUTES['11016_Sinclair_Buffet_PerfectAppearance']['groups']['g11']={'slots': ['11/0', '11/1', '11/2', '11/3', '11/4'],
 'tracks': [7347229915857301483,
            4917039263876957777,
            -7880156751979202451,
            3499488802072376753,
            5221768391150250747],
 'timelines': ['Sinclair_Buffet_S5_Timeline_2 2',
               'Sinclair_Buffet_S5_Timeline_2 1',
               'Sinclair_Buffet_S5_Timeline_3',
               'Sinclair_Buffet_S5_Timeline_4',
               'Sinclair_Buffet_S5_Timeline_5'],
 'skill': '1101611'}
FORM_ROUTES['11016_Sinclair_Buffet_PerfectAppearance']['effects'].update({7554068406297376177: {'actors': [3499488802072376753, 1399829189294962097],
                       'body': 3499488802072376753,
                       'tracks': {1399829189294962097: {-7807032461317818959: '5c670c863fc467979b26e55c8bcd3faacb8f6ecb05721829a3ed1fe3317167ab',
                                                        1399829189294962097: 'b6dc0eb6ae44d4187143eb3ec2e3fd6062bfbd4f325f7e2eb079ea0d201c40eb'}}},
 -1133625694292366597: {'actors': [5221768391150250747, -6602203052248225029, -2016284989168243973],
                        'body': 5221768391150250747,
                        'tracks': {-6602203052248225029: {-6602203052248225029: 'ca041b9ffa661c9fb7ad9241f411e9e7999516d5289834e74351e64e74af8294',
                                                          3644733079043681019: 'eb1c63b3f63273bcd0044a0052f0df4be51f6d1086377e001a2ce35637b0f083',
                                                          6667570445688089339: '13a27441575dd0a10a470d6f2ac83bef3ac513d1ca4d8fa518cc6247cd7eaac2'},
                                   -2016284989168243973: {-2016284989168243973: '2ca78dfb87751b9bd8c1f39b1bdbcb9b1fc5834b0d29a6a370a967e09b34e5cb',
                                                          -456774127374980357: '1c4520fe51af5135475810c1bb15299cb5a2fe34610fa3ed2e2184f059799087'}}}})
FORM_PAIRS['11016_Sinclair_Buffet_PerfectAppearance'].update({'7/0': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3'],
 '7/1': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3'],
 '7/2': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '8/0', '8/1', '8/2', '9/2', '9/3'],
 '8/0': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/1', '8/2', '9/2', '9/3'],
 '8/1': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/2', '9/2', '9/3'],
 '8/2': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '9/2', '9/3'],
 '9/0': [],
 '9/1': ['10/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2'],
 '9/2': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/3'],
 '9/3': ['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2'],
 '11/0': ['10/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2'],
 '11/1': ['10/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3'],
 '11/2': ['10/1', '11/1', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3'],
 '11/3': ['10/1', '11/1', '11/2', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3'],
 '11/4': ['10/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2']})

# Second-form S4. Match the actual motion list, not the S6 text in its first title.
FORM_ROUTES['11016_Sinclair_Buffet_PerfectAppearance']['groups']['g10']={'slots': ['10/0', '10/1'],
 'tracks': [-1764060675062254752, 6874850554494999506],
 'timelines': ['Sinclair_Buffet_S6_Timeline_1', 'Sinclair_Buffet_S4_Timeline_4'],
 'skill': '1101608',
 'timeline_ids': [8489691340053656416, 6716466372964801490]}
FORM_PAIRS['11016_Sinclair_Buffet_PerfectAppearance'].update({'10/0': ['10/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2'],
 '10/1': ['11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3']})

FORM_ROUTES['10215_Faust_Ring_Disciple_CastOffAppearance']['groups']['g7']={'owners': ['1021501', '1021505'],
 'slots': ['7/0', '7/1'],
 'tracks': [-3332018496805546111, -819184220756101616],
 'timelines': ['Faust_Ring_Disciple_CastOff_S1_Timeline_1',
               'Faust_Ring_Disciple_CastOff_S1_Timeline_2'],
 'skill': '1021501'}
FORM_PAIRS['10215_Faust_Ring_Disciple_CastOffAppearance'].update({'7/0': ['10/1', '7/1', '8/1', '8/2', '9/0', '9/1', '9/3'],
 '7/1': ['10/1', '7/0', '8/1', '8/2', '9/0', '9/1', '9/3']})

FORM_ROUTES['10314_Donquixote_Index_Disciple_AwakenAppearance']['groups']['g7']={'owners': ['1031401', '1031405'],
 'slots': ['7/0', '7/1'],
 'tracks': [7699424535987915312, -8847371846929370505],
 'timelines': ['Donquixote_Index_Disciple_Awaken_S1_Timeline_1 1',
               'Donquixote_Index_Disciple_Awaken_S1_Timeline_1 2'],
 'skill': '1031401'}
FORM_PAIRS['10314_Donquixote_Index_Disciple_AwakenAppearance'].update({'7/0': ['8/2', '9/2'], '7/1': ['8/2', '9/2']})

_long_model='11016_Sinclair_Buffet_PerfectAppearance'
FORM_PAIRS[_long_model]['9/0']=['10/1', '11/1', '11/2', '11/3', '12/0', '7/0', '7/1', '7/2', '8/0', '8/1', '8/2', '9/2', '9/3']
FORM_ROUTES[_long_model]['groups']['g9']['windowSlot']='9/0'

def form_routes(identity,stage):
    model,form=index()['phases'][identity][stage-1]
    route=FORM_ROUTES.get(model)
    if not route or (not form and not route.get('primary')) or (identity,stage)!=(route['identity'],route['stage']):return {}
    return route['groups']

# A single visual timeline for an entire two-coin move. No inferred ordinal.
WHOLE_TRACKS={'10704': ('1070401', '10704_Heathclif_NCorpAppearance', '1c288edd7234e8e5d0ec519deb2d28292ed9838d8dcb9ca73f57f3baea009563', 'Heathclif_NCorp_S1_Timeline', -8945003711607490299, -5077057108439090939),
 '10304': ('1030401',
           '10304_Donquixote_NCorpAppearance',
           'e286585366aec7de2956623f2fcf96b3d3cd82ae2f1da02e99eba21f4f707c44',
           'Donquixote_NCorp_S1_Timeline',
           325125402271414217,
           -8508399179844225079),
 '11002': ('1100201',
           '11002_Sinclair_SwordGroupAppearance',
           '20a13308883e7bf8a6f0b4f12ffec557058f4a132740572a824e239dba02bcf2',
           'Sinclair_SwordGroup_S1_Timeline',
           -3185169757791339703,
           5788069732464769865),
 '11202': ('1120201',
           '11202_Gregor_LiuAssoAppearance',
           'f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103',
           'Gregor_LiuAsso_S1_Timeline',
           7748247691135195387,
           3013880788871911675),
 '11203': ('1120301',
           '11203_Gregor_TommyAppearance',
           'f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103',
           'Gregor_S1_Timeline',
           -7314081567091246312,
           305723787993627416),
 '11204': ('1120401',
           '11204_Gregor_JackAppearance',
           'f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103',
           'Gregor_Jack_S1_Timeline',
           -9029809216476758593,
           4280133569234386367),
 '11205': ('1120501',
           '11205_Gregor_ChainsawFixerAppearance',
           '1d61697319448f2bd66b989ea0356de0221bcf14b6dc3a38e4acf29f8baa8502',
           'Gregor_ChainsawFixer_S1_Timeline',
           4068634191484744535,
           -6917554463265590441)}

# The leading preparation has no editable slot. The alternate ending
# is a separate physical cut; never count it as another logical coin.
FINISHERS={'10609_Honglu_YurodivyAppearance': {'identity': '10609',
                                     'stage': 1,
                                     'digest': '62831098de3257351c669f1674c21c02fbc0307a9de288a1dc4c9536bb06f886',
                                     'effects': {2993387647758810547: {'actors': [-6899837052061172301, 7341008384508673459],
                                                                       'tracks': {7341008384508673459: {7341008384508673459: '4105ca03f134a01f0e5b2b910434f9832f5c3a130d8b753bdb993cbbd5d7fe46',
                                                                                                        -8116037890314093133: 'f50b141ab95141b279262ce0603e708cce6ade537c1b7bb68e4d4c0e9dfec53f',
                                                                                                        6662363369077652915: '897d80700d1a4bcc9b9efb0ce75553c5cce8a4743ca322b81ee7083e9cff9b51'}},
                                                                       'body': -6899837052061172301},
                                                 828819034166750958: {'actors': [4328724142055976686, -5046144784824307986],
                                                                      'tracks': {-5046144784824307986: {-5046144784824307986: '04023310f26743dfdf20b33edd6c249824482ccca9749cc963e876a30d87449d',
                                                                                                        -1234691000853303570: '856cb2b875ea27ac01496608b5ce749bd32fc271c1f75882318666db3f78b70a',
                                                                                                        4542908154635316974: '136c6649ea2f823b75a9ba81d8d98909175244dd16317d50ede21c4689bc92bc'}},
                                                                      'body': 4328724142055976686},
                                                 8315681030163496211: {'actors': [-3532663928253219565, -5910146280631468781],
                                                                       'tracks': {-5910146280631468781: {-5910146280631468781: '65a5b4665a426c83df3ddec34e26467a377acb2713b19502fb8316be07c5ca98',
                                                                                                         2382300077148372243: '3d36ee5020d4c2a8352408871afd1e853b801f31286483ffebebdc882d62bb92',
                                                                                                         7081125445726600467: '136c6649ea2f823b75a9ba81d8d98909175244dd16317d50ede21c4689bc92bc'}},
                                                                       'body': -3532663928253219565},
                                                 -7630145032388108233: {'actors': [8336471027048882231, -945219741801865161],
                                                                        'tracks': {-945219741801865161: {-945219741801865161: '2e1696646b814e4bc420bbb11ccaea0f415f21d15a73145b4200dce38398bbb7',
                                                                                                         -7443867175419928521: 'a19e3abc80f2ddb01519b38ddfc5ea85b8119109fa48d6a1ec3323f9b3e24281',
                                                                                                         3266482970519380023: '136c6649ea2f823b75a9ba81d8d98909175244dd16317d50ede21c4689bc92bc'}},
                                                                        'body': 8336471027048882231}},
                                     'key': 'g9',
                                     'detail': 9,
                                     'skill': '1060903',
                                     'tracks': [['9/0', 'Honglu_Yurodivy_S3_Timeline_Start', 1125689758770205419, -7270827728907070741],
                                                ['9/1', 'Honglu_Yurodivy_S3_Timeline_1', 2993387647758810547, -6899837052061172301],
                                                ['9/2', 'Honglu_Yurodivy_S3_Timeline_2', 828819034166750958, 4328724142055976686],
                                                ['9/3', 'Honglu_Yurodivy_S3_Timeline_3', 8315681030163496211, -3532663928253219565],
                                                ['9/4', 'Honglu_Yurodivy_S3_Timeline_4', -7630145032388108233, 8336471027048882231],
                                                ['9/5', 'Honglu_Yurodivy_S3_Timeline_4_2', 4937483438915600664, -983004052459470568]],
                                     'legacy': ['9/1', '9/2', '9/3', '9/4', '9/5'],
                                     'equivalent': {'9/2': ['9/3'], '9/3': ['9/2']}}}

def split_group(identity,stage):
    if stage!=1:return None
    model=index()['phases'][identity][0][0]
    profile=FINISHERS.get(model)
    if profile and profile['identity']==identity:return profile

def split_view(item):
    """Expose the authored ending separately, without rewriting any on-disk file."""
    profile=split_group(item['identity'],1)
    if not profile:return item
    rules=item['rules'].copy()
    head='1|'+profile['key'];tail=head+'extra'
    check(tail not in rules,'旧副本包含独立收尾记录，已保留原文件')
    if head not in rules:return item
    picks=rules.pop(head)
    check(type(picks)is list and len(picks)==len(profile['legacy']) and any(picks)
          and all(v is None or type(v)is str and v for v in picks),'原动作组的片段数不符，已保留原文件')
    if any(picks[:-1]):rules[head]=picks[:-1]
    if picks[-1]:rules[tail]=picks[-1:]
    return dict(item,rules=rules)

def split_storage(item):
    if not item:return item
    profile=split_group(item['identity'],1)
    if not profile:return item
    rules=item['rules'].copy()
    head='1|'+profile['key'];tail=head+'extra'
    n=len(profile['legacy'])-1
    main=rules.pop(head,[None]*n)
    end=rules.pop(tail,[None])
    check(len(main)==n and len(end)==1,'硬币或收尾段数量不符')
    if any(main) or any(end):rules[head]=main+end
    saved=dict(item,rules=rules)
    check(split_view(saved)==item,'片段存储顺序不符')
    return saved

def unchanged_slice(identity,stage,dest,choice):
    spec=split_group(identity,stage)
    return bool(spec and choice and choice in spec['equivalent'].get(dest,()))

# A single verified attack timeline can also be named by a defense skill.
# No mapping to the defense coin is inferred. Require a separate impact notice.
WHOLE_TRACKS.update({'10904': ('1090401',
           '10904_Rodion_NCorpAppearance',
           '6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68',
           'Rodion_NCorp_S1_S2_Timeline_1',
           -1040848646941837366,
           2582006271596230602),
 '10905': ('1090501',
           '10905_Rodion_EliteFixerAppearance',
           '74bbc4b3c0f9ecf3fecb1ae575f14e43cfe108bac18cbf8390f4733c7f9bb900',
           'Rodion_EliteFixer_S1_Timeline',
           -428856871937576818,
           -6409030906211995506)})
DEFENSE_NAMES={'10904': [[1090401, '忠诚钉击'], [1090404, '反击']], '10905': [[1090501, '发动引擎'], [1090504, '预热']]}

def defense_notice(identity):
    names=DEFENSE_NAMES.get(identity)
    if not names:return None
    return dict(id=str(names[1][0]),name=names[1][1],attack=names[0][1])

def defense_for_copy(item):
    if item['rules'].get('1|g7',[None])[0]:
        return defense_notice(item['identity'])

# This attack has fewer visual timelines than logical coins. Preserve the
# legacy three-slot file format. Only one identical donor across all slots
# has a well-defined meaning for every possible order of the four coins.
UNIFORM_TRACKS={'11203': {'g9': {'model': '11203_Gregor_TommyAppearance',
                  'digest': 'f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103',
                  'slots': ['9/0', '9/1', '9/2'],
                  'views': [-1009268599167064555, -4753441819201732904, -4216478381641471004],
                  'tracks': [1970204611324864021, 7168337507876830936, -7958769039604159516],
                  'uniform': ['7/0', '8/0'],
                  'skill': '1120303',
                  'count': 4,
                  'titles': ['Gregor_S3_Timeline_1',
                             'Gregor_S3_Timeline_2',
                             'Gregor_S3_Timeline_3']}}}

UNIFORM_TRACKS['10115']={'g9':{'digest': '933513db7eff6cde6497ffee40acc06ce4a71b19b56cb3e0df756966b4b5d942',
 'model': '10115_YiSang_Index_FatherAppearance',
 'owners': {'1011503': 4, '1011505': 9},
 'slots': ['9/0', '9/1', '9/2'],
 'titles': ['YiSang_Index_father_S3_Timeline_1',
            'YiSang_Index_father_S3_Timeline_2',
            'YiSang_Index_father_S3_Timeline_3'],
 'tracks': [-3043627642500162601, 7907891975412499828, 1862282833421365610],
 'uniform': ['10/2', '11/1', '13/0', '13/1', '14/0', '14/1', '14/2', '7/2', '8/0', '8/1'],
 'views': [8121078279512054743, 1986600922040943988, 1389366795635683690]}}

def uniform_spec(identity,stage,skill):
    if stage==1:return UNIFORM_TRACKS.get(identity,{}).get(skill)

def uniform_choice(spec,slots):
    first=strip_fx(slots[0]) if has_fx(slots[0]) else slots[0]
    return (len(slots)==len(spec['slots']) and (first in spec['uniform'] or type(first)is str and '|' in first)
            and all(x==slots[0] for x in slots))

# Physical aliases outside the indexed skill list. Never infer these from a
# matching title. The original bundle and every reference are checked on use.
MOTION_MIRRORS={
    '10814':('10814_Ishmael_MiddleFinger_DiscipleAppearacne','2aecf8419a30a3f41ae4aa09859c595496bd5ed8b92fdb571d14ac5488e6765a',{
        '9/0':('1081403','1081403',1,('11/0',),-8640593425722565031,8489455293220527705),
        '9/1':('1081403','1081403',2,('11/1',),-4870328472833889842,4961675701916002766),
        '9/2':('1081403','1081403',3,('11/2',),5175870513323483929,1356728374806749977),
        '9/3':('1081403','1081403',4,('11/3',),3158166322326154021,3326431149650094885)}),
    '10110':('10110_Yisang_DeadButterflyAppearance','705be75e7984f4b0fde344daa512f73d795dd50f20fc1a8c8518e6e91d37b4c1',{
        '9/1':('g9','1011003',1,('15/1',),1225216577590419526,5347215042898714694),
        '9/2':('g9','1011003',2,('15/2',),-8324925720479578169,59925755102971847)}),
    '10512':('10512_Meursault_LeiHengAppearance','ae6aaf8076c7aa6d498ca62615d6a2b430f2f410dca9eadc2408c40b0dd7971f',{
        '11/3':('1051205','1051205',4,('12/0',),245494497792775076,-7139200042671058012)}),
    '10910':('10910_Rodion_DevyatAppearance','6a339be8fc857d3c9e097a183eb1e78eb4aebc3db438fbfe46d5ab03fda0a844',{
        '9/1':('1091003','1091003',2,('10/1','10/2'),8253126995016870168,-5902291871600809704)})}

def motion_mirror(identity,stage,slot):
    if stage==1 and identity in MOTION_MIRRORS:return MOTION_MIRRORS[identity][2].get(slot)

def mirror_primary(identity,stage,slot):
    # For readback only. The other motion group never gains write permission.
    if stage==1 and identity in MOTION_MIRRORS:
        return next((key for key,pin in MOTION_MIRRORS[identity][2].items() if slot in pin[3]),None)

# UI consent for formerly preview-only targets, indexed by rules, not filenames.
ATTACK_WINDOWS={
    ('10512',1,'1051203'):(3,'9/2'),
    ('10512',1,'1051205'):(5,'11/4'),
}

def mirror_token(sid,coin,aliases):
    return sid+'#'+str(coin)+'='+','.join(aliases)

def mirror_impacts(item):
    impacts=[]
    identity=item['identity']
    for key in sorted(item['rules']):
        n,skill=key.split('|')
        row=group_skills(identity,int(n))[skill]
        for j,value in enumerate(item['rules'][key],1):
            m=row.get('mirrors',{}).get(str(j))
            if m and value:impacts.append(m['token'])
    return impacts

@lru_cache(48)
def group_skills(identity,stage):
    """The appearance supplies its own skill order, independently of the wearer."""
    slots=options(identity,stage)
    seq=catalog_names()['sequence'].get(identity+'|'+str(stage),{})
    result={}
    assigned=set()
    for sid,title,order in seq.get('skills',[]):
        check(order and all(s in slots for s in order) and str(sid) not in result)
        result[str(sid)]=dict(name=title,slots=order,kind='skill')
        assigned.update(order)
    if stage==1:
        for sid,(title,clips,_) in marker_attacks().get(identity,{}).items():
            check(sid not in result and assigned.isdisjoint(clips))
            result[sid]=dict(name=title,slots=list(clips),kind='skill')
            assigned.update(clips)
    if stage==1 and identity in BRANCHES:
        spec=BRANCHES[identity]
        check(index()['phases'][identity]==[[spec['model'],0]],'动作形态已变化')
        for sid,group in spec['groups'].items():
            skill=index()['people'][identity]['skills'][sid]
            seq=[r[0]for r in group['tracks']]
            check(skill['parts']==[1,2,3] and skill['detail']==group['detail']
                  and seq==[str(group['detail'])+'/'+str(i)for i in range(4)]
                  and assigned.isdisjoint(seq),'特殊演出币序已变化')
            result[sid]=dict(kind='skill',name=skill['name'],slots=seq[:3],special=True,pairedTail=True)
            result['g'+str(group['detail'])]=dict(kind='segments',name=skill['name']+' · 第四段（仅预演）',slots=seq[3:])
            assigned.update(seq)
    for k,row in primary_cuts(identity,stage).items():
        sid=row['skill']
        skill=index()['people'][identity]['skills'][sid]
        ref=references()['skills'][sid]
        model=index()['phases'][identity][stage-1][0]
        count=row['coins']
        check(sid not in result and k not in assigned and k not in aliased_slots(model)
              and count in (1,2) and skill['parts']==list(range(1,count+1))
              and k==str(skill['detail'])+'/0' and ref['model']==model and ref['stage']==stage
              and ref['identity']==identity and ref['clips']==[{'slot':k,'timeline':row['title']}],
              '普通形态的动作归属已改变')
        result[sid]=dict(name=skill['name'],skillId=sid,kind='whole' if count==2 else 'skill',
                         slots=[k],whole=count==2)
        assigned.add(k)
    # Preserve access to physical segments without inventing a skill or coin.
    for slot in sorted(set(slots)-assigned,key=lambda s:tuple(map(int,s.split('/')))):
        detail=slot.split('/')[0]
        model=index()['phases'][identity][stage-1][0]
        label=index()['labels'].get(model,{}).get(detail,'')
        title='动作组 '+detail+(' · '+label if label else ' · 原名待核')
        result.setdefault('g'+detail,dict(name=title,slots=[],kind='segments'))['slots'].append(slot)
    split=split_group(identity,stage)
    if split:
        sid=split['skill'];key=split['key'];d=split['detail']
        skill=index()['people'][identity]['skills'][sid]
        seq=split['legacy']
        model=index()['phases'][identity][stage-1][0]
        check(index()['phases'][identity]==[[model,0]] and names()[model]['ids'][str(d)]==[[int(sid),skill['name']]]
              and skill['detail']==d and [str(d)+'/'+str(v) for v in skill['parts']]==seq[:-1]
              and result.get(key,{}).get('slots')==seq and result[key]['kind']=='segments'
              and all(slots[k][0]==title for k,title,_,_ in split['tracks'][1:])
              and not set(seq).intersection(aliased_slots(model)),'技能或额外收尾的片段顺序已变化')
        result[key]=dict(kind='skill',name=skill['name'],skillId=sid,slots=seq[:-1],ending=key+'extra')
        result[key+'extra']=dict(kind='segments',name=skill['name']+' · 额外收尾（仅预演）',slots=seq[-1:],endingOnly=True)
    if stage==1 and identity in WHOLE_TRACKS:
        sid,model,_,timeline,_,_=WHOLE_TRACKS[identity]
        skill=index()['people'][identity]['skills'][sid]
        check(index()['phases'][identity]==[[model,0]] and skill['detail']==7 and skill['parts']==[1,2]
              and names()[model]['ids']['7']==DEFENSE_NAMES.get(identity,[[int(sid),skill['name']]])
              and result.get('g7',{}).get('slots')==['7/0'] and slots['7/0'][0]==timeline
              and '7/0' not in aliased_slots(model),'本招的共用动作目录已变化')
        result['g7'].update(name=skill['name'],kind='whole',skillId=sid,whole=True)
        if identity in DEFENSE_NAMES:
            check(DEFENSE_NAMES[identity][0]==[int(sid),skill['name']],'共用动作的技能名称已变化')
            result['g7']['defense']=defense_notice(identity)
    for key,(sid,title,order) in numbered_attacks(identity,stage).items():
        if sid not in result and result.get(key,{}).get('slots')==order:
            result[key].update(name=title,kind='skill',skillId=sid)
    if stage==1:
        for key,pin in UNIFORM_TRACKS.get(identity,{}).items():
            if 'owners' in pin:
                owners=pin['owners']
                model=pin['model']
                entry=result.get(key,{})
                detail=key[1:]
                refs=index()['people'][identity]['skills']
                check(index()['phases'][identity]==[[model,0]] and entry.get('kind')=='segments' and
                      names()[model]['ids'][detail]==[[int(k),refs[k]['name']]for k in owners] and
                      all(str(refs[k]['detail'])==detail and refs[k]['parts']==list(range(1,v+1))for k,v in owners.items()) and
                      entry.get('slots')==pin['slots'] and [slots[x][0]for x in pin['slots']]==pin['titles'] and
                      all(x in slots and x not in pin['slots']for x in pin['uniform']),'共用动作或技能归属已变化')
                entry.update(uniformSources=pin['uniform'],sharedOwners=owners,uniformCount=next(iter(owners.values())))
                continue
            sid=pin['skill']
            rec=index()['people'][identity]['skills'][sid]
            entry=result.get(key,{})
            model=pin['model']
            check(index()['phases'][identity]==[[model,0]] and entry.get('kind')=='segments' and
                  rec['parts']==list(range(1,pin['count']+1)) and key=='g'+str(rec['detail']) and
                  names()[model]['ids'][str(rec['detail'])]==[[int(sid),rec['name']]] and
                  entry.get('slots')==pin['slots'] and [slots[x][0]for x in pin['slots']]==pin['titles'] and
                  all(x in slots and x not in pin['slots']for x in pin['uniform']),'整招动作段或技能归属已变化')
            entry.update(skillId=sid,name=rec['name'],uniformSources=pin['uniform'],uniformCount=pin['count'])
    for key,route in form_routes(identity,stage).items():
        sid=route['skill']
        skill=index()['people'][identity]['skills'][sid]
        check(result.get(key,{}).get('kind')=='segments' and result[key]['slots']==route['slots']
              and route['slots']==[str(skill['detail'])+'/'+str(i if 'prelude' in route else i-1) for i in skill['parts']]
              and [slots[s][0] for s in route['slots']]==route['timelines'],'形态动作顺序不符')
        current=index()['phases'][identity][stage-1][0]
        if 'owners' in route:
            ids=route['owners']
            skills=index()['people'][identity]['skills']
            check(stage>1 and ids[0]==sid and len(ids)==len(set(ids))==2 and
                  names()[current]['ids'][str(skill['detail'])]==[[int(k),skills[k]['name']] for k in ids] and
                  all(skills[k]['detail']==skill['detail'] and skills[k]['parts']==skill['parts'] for k in ids),
                  '形态共用的技能或硬币顺序已变化')
            result[key]['formOwners']=ids
        locked=FORM_ROUTES[current].get('retained',())
        if route.get('windowSlot'):
            result[key]['windowCoin']=route['slots'].index(route['windowSlot'])+1
        elif locked:result[key]['retained']=[j for j,k in enumerate(route['slots'],1) if k in locked]
        result[key].update(name=skill['name'],kind='skill',skillId=sid,alternate=stage>1,
                           prelude='prelude' in route,
                           compatible=[FORM_PAIRS[current][k] for k in route['slots']])
        if route.get('owners'):
            result[key]['name']=' / '.join(dict.fromkeys(skills[k]['name'] for k in ids))
    if stage==1 and identity in MOTION_MIRRORS:
        model,digest,pins=MOTION_MIRRORS[identity]
        check(index()['phases'][identity][0][0]==model,'共用动作模型已变化')
        for slot,(key,sid,coin,aliases,tl,body) in pins.items():
            row=result[key]
            check(row['kind']=='skill' and row.get('skillId',key)==sid and row['slots'][coin-1]==slot
                  and all(result['g'+a.split('/')[0]]['kind']=='segments' for a in aliases)
                  and all(sum(g['slots'].count(x) for g in result.values())==1 for x in (slot,*aliases)),
                  '共用动作组或币序已变化')
            other=result['g'+aliases[0].split('/')[0]]['slots']
            row.setdefault('mirrors',{})[str(coin)]=dict(token=mirror_token(sid,coin,aliases),sid=sid,
                label='动作组 '+aliases[0].split('/')[0]+' 第 '+'、'.join(str(other.index(a)+1) for a in aliases)+' 段')
    if identity=='10814' and stage==1:
        for d,count in [(7,2),(8,3),(9,4)]:
            key='108140'+str(d-6)
            check(result[key]['slots']==[str(d)+'/'+str(j) for j in range(count)],'多段动作币序变化')
            result[key].update(cutMotion=True,windowHint='只换身体与随身图层，保留本币位移和停顿')
    for (owner,n,key),(coin,dest) in ATTACK_WINDOWS.items():
        if identity!=owner or stage!=n:continue
        row=result[key]
        check(row['kind']=='skill' and len(row['slots'])==coin and row['slots'][-1]==dest,'末币顺序已变化')
        row.update(windowCoin=coin,windowSkill=key,windowHint='第 '+str(coin)+' 币只改攻击动作，保留闪避、停顿和特效')
    return result

FX_SUFFIX='+fx'
def has_fx(token):
    return type(token)is str and token.endswith(FX_SUFFIX)

def strip_fx(token):
    return token[:-len(FX_SUFFIX)] if has_fx(token) else token

def fx_source_allowed(source,number=1):
    """Cross-appearance +fx accepts every valid persona form, built-in story
    appearance and imported MOD appearance. Split-track aliases still need
    their own explicit action selection."""
    if type(source)is not str or type(number)is not int:return False
    if source in transfer.TRACKS:return False
    if transfer.is_mod(source):return number==1
    if transfer.external(source):return number==1
    phases=index()['phases'].get(source)
    return bool(phases and 1<=number<=len(phases))

def unpack_choice(identity,stage,slot):
    check(type(slot)is str,'动作片段格式错误')
    fx=has_fx(slot)
    if fx:
        slot=slot[:-len(FX_SUFFIX)]
        check(slot and not has_fx(slot),'动作片段格式错误')
    if '|' in slot:
        fields=slot.split('|')
        check(len(fields)==3 and re.fullmatch('[1-9][0-9]?',fields[1]),'外观来源格式错误')
        source,number,slot=fields
        number=int(number)
        check((source,number)!=(identity,stage),'本组动作应直接引用片段')
        # Cross-appearance whole-timeline clone: all valid persona forms, story
        # appearances and imported MOD appearances; split-track aliases stay explicit.
        if fx:
            check(fx_source_allowed(source,number),
                  '跨外观连同特效暂不支持分轨别名来源，请单独选择对应分轨动作'
                  if source in transfer.TRACKS else
                  'MOD 外观仅支持形态 1' if transfer.is_mod(source) and number!=1 else
                  '该来源不支持跨外观连同特效')
    else:source,number=identity,stage
    if transfer.external(source):
        check(number==1 and transfer.valid(slot),'MOD 来源无效')
        return source,number,slot
    check(source in index()['phases'] and 1<=number<=len(index()['phases'][source]),'找不到来源外观或形态')
    check(slot in source_options(source,number),'该形态没有所选动作')
    return source,number,slot

def group_rule(identity,stage,skill,slots):
    check(type(identity)is str and identity in index()['phases'])
    check(type(stage)is int and 1<=stage<=len(index()['phases'][identity]))
    check(type(skill)is str and skill in group_skills(identity,stage),'此外观形态没有这项技能')
    seq=group_skills(identity,stage)[skill]['slots']
    check(type(slots)is list and len(slots)==len(seq),'片段数量不符')
    for slot in slots:
        if slot is not None:unpack_choice(identity,stage,slot)
    return [x if strip_fx(x)!=old else None for x,old in zip(slots,seq)]

def copy_name(s):
    check(type(s)is str and 1<=len(s.strip())<=48 and s.isprintable(),'请输入 1 至 48 个可显示字符')
    return s.strip()

COPY_EXTRA='skill_appearance_copies_plus.json'
COPY_DOWNLOAD='skill_appearance_copies_download.json'

def _old_segment(identity,key):
    for sid,(_,slots,old) in marker_attacks().get(identity,{}).items():
        if old and key=='1|g'+old[0].split('/')[0]:return sid,slots,old

# Keep older physical segment selections by address, including the fourth cut.
COPY_BRANCH='skill_appearance_copies_branches.json'

def _project_segments(item):
    routes=BRANCHES.get(item['identity'])
    if not routes:return item
    rules=item['rules'].copy()
    for sid,profile in routes['groups'].items():
        old='1|g'+str(profile['detail'])
        check('1|'+sid not in rules,'旧副本含未识别的特殊技能记录，已保留旧文件')
        if old not in rules:continue
        raw=rules.pop(old)
        check(type(raw)is list and len(raw)==len(profile['legacy']) and any(raw)
              and all(x is None or type(x)is str and x for x in raw),
              '旧片段组数量不符或已重复，已保留旧文件')
        pairs=dict(zip(profile['legacy'],raw))
        seq=[pairs.get(row[0]) for row in profile['tracks']]
        if any(seq[:-1]):rules['1|'+sid]=seq[:-1]
        if seq[-1]:rules[old]=seq[-1:]
    return dict(item,rules=rules)

def _uses_branch(item):
    groups=BRANCHES.get(item['identity'],{}).get('groups',{})
    for key,slots in item['rules'].items():
        if any(key in ('1|'+sid,'1|g'+str(row['detail'])) for sid,row in groups.items()):return True
        for pick in slots:
            if pick and groups and '|' not in pick and branch_group(item['identity'],1,pick) and pick not in options(item['identity'],1,classic=True):return True
            if pick and '|' in pick:
                peer,n,slot=pick.split('|')
                if peer in BRANCHES and slot not in options(peer,int(n),classic=True):return True
    return False


COPY_REROLL='skill_appearance_copies_rerolls.json'
COPY_PRIMARY='skill_appearance_copies_primary.json'

def _uses_primary(item):
    owner=item['identity']
    for key,slots in item['rules'].items():
        n,sid=key.split('|')
        if any(v['skill']==sid for v in primary_cuts(owner,int(n)).values()):return True
        for token in slots:
            if token:
                other,stage,k=unpack_choice(owner,int(n),token)
                if not transfer.external(other) and k in primary_cuts(other,stage):return True
    return False

def _uses_reroll(item):
    owner=item['identity']
    for key,slots in item['rules'].items():
        n,sid=key.split('|')
        for skill,group in REROLLS.get(owner,{}).get('groups',{}).items():
            if sid in (skill,'g'+str(group['detail'])):return True
        for choice in slots:
            if not choice:continue
            other,stage,slot=unpack_choice(owner,int(n),choice)
            if other in REROLLS and branch_group(other,stage,slot):return True
    return False

def _copy_doc(raw):
    doc=json.loads(raw) if raw is not None else dict(schema=1,index=INDEX_SHA,copies={})
    check(type(doc)is dict and set(doc)=={'schema','index','copies'} and
          type(doc['schema'])is int and doc['schema']==1 and doc['index']==INDEX_SHA and
          type(doc['copies'])is dict,'自定义外观目录不匹配，已保留原文件')
    return doc

def _read_copies(path):
    # Project old physical groups by slot, never by the length of the new skill.
    raw=path.read_bytes() if path.exists() else None
    base=_copy_doc(raw)
    extra=path.with_name(COPY_EXTRA)
    ext=extra.read_bytes() if extra.exists() else None
    patch=_copy_doc(ext)
    copies={}
    for uid,item in base['copies'].items():
        check(type(item)is dict and type(item.get('identity'))is str and type(item.get('rules'))is dict)
        rules=item['rules'].copy()
        for key,picks in item['rules'].items():
            alias=_old_segment(item['identity'],key)
            if not alias:continue
            sid,slots,old=alias
            check(type(picks)is list and len(picks)==len(old) and '1|'+sid not in rules,'旧片段与本招冲突，已保留原文件')
            by_slot=dict(zip(old,rules.pop(key)))
            rules['1|'+sid]=[by_slot.get(slot) for slot in slots]
        copies[uid]=dict(item,rules=rules)
    for uid,row in patch['copies'].items():
        check(type(row)is dict and set(row)=={'previous','item'} and row['previous']==base['copies'].get(uid),
              '同一副本已在旧版修改，已保留两个版本，请核对扩展方案')
        copies[uid]=row['item']
    download=path.with_name(COPY_DOWNLOAD)
    raw_download=download.read_bytes() if download.exists() else None
    layer=_copy_doc(raw_download)
    conflicts={}
    for uid,row in layer['copies'].items():
        check(type(row)is dict and set(row)=={'previous','item'})
        if row['previous']!=copies.get(uid):
            # Never silently point a saved battle plan at the other revision.
            conflicts[uid]=copies.pop(uid,None)
        copies[uid]=row['item']
    # The original files remain readable on downgrade. Project after comparing
    # prior revisions so their saved keys and conflict checks are unaffected.
    for uid,item in list(copies.items()):
        check(type(item)is dict and type(item.get('identity'))is str and type(item.get('rules'))is dict)
        copies[uid]=_project_segments(item)
    def overlay(filename):
        target=path.with_name(filename)
        raw=target.read_bytes() if target.exists() else None
        data=_copy_doc(raw)
        for uid,row in data['copies'].items():
            check(type(row)is dict and set(row)=={'previous','item'})
            if row['previous']!=copies.get(uid):conflicts[uid]=copies.get(uid)
            copies[uid]=row['item']
        return data,raw
    branch,branch_raw=overlay(COPY_BRANCH)
    reroll,reroll_raw=overlay(COPY_REROLL)
    primary,primary_raw=overlay(COPY_PRIMARY)
    doc=dict(base,copies=copies)
    seen={}
    for uid,item in doc['copies'].items():
        check(re.fullmatch('copy_[0-9a-f]{32}',uid) and type(item)is dict and
              set(item)=={'name','identity','rules'} and type(item['rules'])is dict)
        ident=item['identity']
        check(type(ident)is str and ident in index()['phases'])
        item=doc['copies'][uid]=split_view(item)
        name=copy_name(item['name'])
        check(name==item['name'])
        origin=4 if uid in primary['copies'] else 3 if uid in reroll['copies'] else 2 if uid in branch['copies'] else int(uid in layer['copies'])
        owners=seen.setdefault(name.casefold(),set())
        check(origin not in owners,'同一版本的副本名称重复')
        owners.add(origin)
        for key,slots in item['rules'].items():
            pair=key.split('|')
            check(len(pair)==2 and re.fullmatch('[1-9][0-9]*',pair[0]))
            check(group_rule(ident,int(pair[0]),pair[1],slots)==slots and any(slots))
    extended=set(layer['copies'])|set(branch['copies'])|set(reroll['copies'])|set(primary['copies'])
    if extended:
        doc['aliases']={};doc['conflicts']={}
        used=set(seen)
        for uid in sorted(extended):
            item=copies[uid]
            name=item['name']
            if uid in conflicts:
                doc['conflicts'][uid]=copies.pop(uid)
            elif len(seen[name.casefold()])>1:
                label=name+' · 新版'
                n=1
                while label.casefold() in used:
                    n+=1
                    label=name+' · 新版 '+str(n)
                used.add(label.casefold())
                doc['aliases'][uid]=label
    version=sha(raw or b'') if ext is None else sha(bytes.fromhex(sha(raw or b''))+bytes.fromhex(sha(ext)))
    if raw_download is not None:version=sha(bytes.fromhex(version)+raw_download)
    if branch_raw is not None:version=sha(bytes.fromhex(version)+branch_raw)
    if reroll_raw is not None:version=sha(bytes.fromhex(version)+reroll_raw)
    if primary_raw is not None:version=sha(bytes.fromhex(version)+primary_raw)
    return version,doc,base,patch,layer,branch,reroll,primary

def read_copies(path):
    return _read_copies(path)[:2]

def _uses_download(item):
    identity=item['identity']
    for key,slots in item['rules'].items():
        n,sid=key.split('|')
        if any(pin[0]==sid for pin in DOWNLOAD_MARKERS.values()):return True
        for slot in slots:
            if not slot:continue
            other,stage,source=unpack_choice(identity,int(n),slot)
            if not transfer.external(other) and (index()['phases'][other][stage-1][0],source) in DOWNLOAD_MARKERS:return True
    return False

def _uses_new_slots(item):
    identity=item['identity']
    for key,slots in item['rules'].items():
        n,sid=key.split('|')
        if sid in marker_attacks().get(identity,{}):return True
        for slot in slots:
            if not slot:continue
            other,stage,source=unpack_choice(identity,int(n),slot)
            if transfer.external(other) or source not in options(other,stage,classic=True):return True
    return False

def copy_list(doc):
    rows=[dict(uid=k,name=doc.get('aliases',{}).get(k,v['name']),identity=v['identity'],count=len(v['rules']),
               formKeys=[] if k in doc.get('conflicts',{}) else list(v['rules']))
          for k,v in doc['copies'].items()]
    return rows+[dict(uid=k,name=v['name']+' · 版本冲突',identity=v['identity'],count=len(v['rules']))
                 for k,v in doc.get('conflicts',{}).items()]

def resolve_copy(item,stage,skill):
    identity=item['identity']
    seq=group_skills(identity,stage)[skill]['slots']
    selected=item['rules'].get(str(stage)+'|'+skill,[None]*len(seq))
    slots=group_rule(identity,stage,skill,selected)
    clips=[]
    for n,(s,old) in enumerate(zip(slots,seq),1):
        source,number,slot=unpack_choice(identity,stage,s or old)
        clips.append(dict(coin=n,identity=source,stage=number,slot=slot,timeline=transfer.title(slot) if transfer.external(source) else source_options(source,number)[slot][0],
                          origin='choice' if s else 'original',withFx=has_fx(s)))
    return clips

@lru_cache(1)
def _battle_bundle_rows():
    refs=json.loads((Path(__file__).parent/'data/coin_bundles.json').read_bytes())
    return refs

def _battle_families():
    refs=_battle_bundle_rows()
    return {identity:[effective_model_pair(model,refs.get(model.removeprefix('story_'))) if form==0 else None
                      for model,form in phases] for identity,phases in index()['phases'].items()}

def _battle_peers(identity):
    families=_battle_families()
    return [[peer for peer,models in families.items() if peer!=identity and family and family in models]
            for family in families[identity]]

def source_options(identity,stage):
    result=options(identity,stage)
    model=index()['phases'][identity][stage-1][0]
    if stage==1 and model in transfer.EXTRA and identity==model:
        for slot,name in transfer.EXTRA[model][1].items():
            check(result.setdefault(slot,[name,0])[0]==name,'补充动作与已有时间轴冲突')
    return result

def source_stages(identity):
    db=index()
    check(type(identity)is str and identity in db['phases'],'无效的动作来源')
    def sequence(n):
        seq=catalog_names()['sequence'].get(identity+'|'+str(n))
        extra=marker_attacks().get(identity,{}) if n==1 else {}
        branches=BRANCHES.get(identity,{}).get('groups',{}) if n==1 else {}
        if not numbered_attacks(identity,n) and not extra and not form_routes(identity,n) and not branches and not split_group(identity,n) and not primary_cuts(identity,n):return seq
        skills=list((seq or {}).get('skills',[]))
        skills.extend([int(sid),title,list(clips)] for sid,(title,clips,_) in extra.items())
        for sid in branches:
            row=group_skills(identity,n)[sid]
            skills.append([int(sid),row['name'],row['slots']])
        for row in group_skills(identity,n).values():
            if row.get('formOwners'):
                for sid in row['formOwners']:
                    rec=[int(sid),index()['people'][identity]['skills'][sid]['name'],row['slots']]
                    if rec not in skills:skills.append(rec)
            elif 'skillId' in row and not row.get('whole') and not row.get('uniformCount'):skills.append([int(row['skillId']),row['name'],row['slots']])
        return dict(seq or {'compare':{}},skills=sorted(skills))
    return [dict(stage=n,model=m,form=f,bundle=_battle_families()[identity][n-1],options=source_options(identity,n),titles=db['labels'].get(m,{}),
                 sources=names().get(m,dict(ids={},shared={},cached=[],original=[])),
                 sequence=sequence(n))
            for n,(m,f) in enumerate(db['phases'][identity],1)]

@lru_cache(1)
def skill_links():
    def checked(filename,digest):
        raw=(Path(__file__).parent/'data'/filename).read_bytes()
        check(sha(raw)==digest,'技能对应表已变化')
        return json.loads(raw)
    pairs=checked('appearance_pairs.json','1dcd8569eead6620818f4d34f23efe4403b74948f1831c4c66df336742e15563')
    links=checked('parent_child_skill_bindings.json','b2e920f064de9c27ef378152aa46e0e4b238f840fd6d9f7799a9ea6fc6da6dec')
    owners={}
    for pair in pairs['pairs']:
        owners.setdefault(pair['pool_id'],set()).add(str(pair['identity']))
    return links,owners

def match_group(identity,n,sid,entry,links,owners):
    if entry.get('endingOnly'):
        return dict(issues=['额外收尾仅供预演，请在外观组还原该段再应用'],matches=[])
    uniform=uniform_spec(identity,n,sid)
    if not uniform and entry['kind'] not in ('skill','whole'):return {'issues':['片段组没有确定的硬币顺序'],'matches':[]}
    sid=entry.get('skillId',sid)
    db=index()
    model=db['phases'][identity][n-1][0]
    people=db['people']
    matches=[];issues=[]
    if identity in people:
        detail=people[identity]['skills'].get(sid,{}).get('detail')
        rows=[(k,detail,detail) for k in entry.get('formOwners',[sid])]
        if uniform and 'owners' in uniform:
            rows=[(k,people[identity]['skills'][k]['detail'],int(sid[1:])) for k in uniform['owners']]
    else:
        rows=[(str(r['source_id']),r.get('source_detail'),r.get('donor_detail'))
              for r in links.get(model,()) if str(r['donor_id'])==sid]
    for src,d,look in rows:
        if sum(x[0]==src for x in rows)!=1:
            issues.append(src+' 对应不唯一');continue
        if not d or not look or min(d,look)<1:
            issues.append(src+' 缺少攻击币序');continue
        pool=[identity] if identity in people else owners.get(model,())
        candidates=[p for p in pool if src in people.get(p,{}).get('skills',{})]
        if len(candidates)!=1 or (identity not in people and db['parents'].get(identity,candidates[0])!=candidates[0]):
            issues.append(src+' 形态或人格待核');continue
        owner=candidates[0]
        original=people[owner]['skills'][src]
        if original['detail']!=d or not all(int(slot.split('/')[0])==look for slot in entry['slots']):
            issues.append(src+' 动作组不符');continue
        count=len(original['parts'])
        primary=primary_cuts(identity,n).get(entry['slots'][0],{}) if len(entry['slots'])==1 else {}
        whole=entry.get('whole') and count==2 and (
            (entry['slots']==['7/0'] and identity in WHOLE_TRACKS) or
            (primary.get('skill')==sid and primary.get('coins')==2))
        if uniform:
            check(entry['slots']==uniform['slots'])
            if 'owners' in uniform:check(uniform['owners'].get(src)==count and d==look)
            else:check(uniform['count']==count and uniform['skill']==sid)
        elif count!=len(entry['slots']) and not whole:
            issues.append(src+' 币数不符（人格 '+str(count)+'，外观 '+str(len(entry['slots']))+'）');continue
        matches.append(dict(owner=owner,person=people[owner]['name'],skill=src,title=original['name'],count=count))
    return dict(matches=matches,issues=list(dict.fromkeys(issues)) if rows else ['暂无明确的人格技能对应'])

def linked_groups(identity,groups):
    try:links,owners=skill_links()
    except (OSError,ValueError):
        return None
    return [{sid:match_group(identity,n,sid,row,links,owners) for sid,row in group.items()}
            for n,group in enumerate(groups,1)]


# AP118 MSCOIN01 data. No game calls, no renderer, no timers or persistent worker.
import struct
_attack_tiers = {'107801': 1, '107802': 1, '107803': 1, '107804': 1, '107901': 1, '107902': 1, '107903': 2, '107904': 2, '107905': 2, '107906': 2, '107907': 3, '107908': 3, '107909': 3, '108001': 1, '108002': 1, '108003': 1, '108101': 1, '108102': 1, '108103': 1, '108201': 1, '108202': 1, '108203': 1, '108204': 1, '112204': 1, '112205': 1, '112305': 1, '112309': 1, '112601': 1, '112602': 1, '112603': 1, '112604': 1, '112701': 1, '112702': 1, '112704': 3, '112801': 1, '112802': 1, '112803': 1, '112804': 1, '113101': 1, '113102': 1, '113103': 1, '113201': 1, '113202': 1, '113203': 1, '113301': 1, '113302': 1, '113303': 2, '113304': 3, '113306': 3, '113501': 1, '113502': 2, '113503': 3, '113504': 2, '113505': 2, '113507': 2, '113601': 1, '113602': 1, '113603': 2, '113604': 3, '113605': 3, '113701': 1, '113702': 1, '113703': 2, '113705': 2, '113706': 2, '113707': 3, '114101': 1, '114102': 1, '114103': 1, '114104': 2, '114105': 2, '114106': 2, '114107': 2, '114108': 3, '114109': 3, '114110': 3, '114301': 1, '114501': 1, '114502': 2, '114503': 1, '114504': 2, '114505': 3, '114506': 3, '114507': 3, '114601': 1, '114602': 2, '114603': 3, '114604': 3, '114605': 3, '115201': 1, '115202': 1, '115203': 1, '115204': 2, '115205': 1, '115207': 1, '115208': 1, '115209': 2, '115210': 2, '115211': 2, '115212': 2, '115213': 2, '115301': 1, '115303': 1, '115401': 1, '115402': 1, '115403': 1, '115404': 1, '115701': 1, '115702': 2, '115703': 3, '115704': 3, '115705': 3, '115706': 1, '115707': 2, '115708': 3, '115709': 3, '115801': 1, '115802': 1, '115803': 1, '115804': 1, '115805': 1, '115901': 1, '115902': 1, '115903': 1, '115904': 1, '115905': 1, '116001': 1, '116002': 2, '116003': 3, '116005': 1, '116501': 1, '116502': 1, '116503': 1, '116601': 1, '116602': 1, '116603': 1, '116604': 1, '116701': 1, '116702': 2, '116703': 3, '116705': 1, '116801': 1, '116802': 2, '116803': 3, '116901': 1, '116902': 2, '116903': 3, '117001': 1, '117002': 2, '117003': 3, '117501': 2, '117502': 2, '117503': 2, '117511': 2, '117512': 2, '117513': 2, '117514': 2, '117517': 2, '118308': 3, '118309': 3, '118310': 3, '118701': 1, '118703': 1, '118704': 2, '118707': 1, '122301': 1, '122302': 1, '122303': 3, '122304': 2, '122305': 3, '122401': 1, '122402': 2, '122403': 2, '122404': 3, '122405': 3, '122501': 1, '122502': 2, '122503': 2, '122504': 3, '122505': 3, '122601': 1, '122602': 2, '122603': 2, '122604': 3, '122605': 3, '122701': 1, '122702': 2, '122703': 2, '122704': 3, '122705': 3, '122801': 1, '122802': 1, '122803': 1, '122804': 1, '122805': 1, '122807': 1, '122808': 1, '122901': 1, '122902': 1, '122903': 1, '122904': 1, '122905': 1, '122907': 1, '123804': 1, '123807': 1, '123808': 1, '123901': 1, '123902': 1, '124001': 1, '124002': 1, '124003': 1, '124004': 1, '124005': 1, '124006': 1, '124007': 1, '124010': 1, '124011': 1, '124012': 1, '124105': 3, '124106': 3, '124107': 3, '124201': 1, '124202': 1, '124204': 1, '124205': 1, '124206': 1, '124207': 1, '124209': 1, '124301': 1, '124302': 1, '124303': 1, '124304': 1, '124306': 1, '124701': 1, '124702': 1, '124703': 3, '124704': 2, '124705': 2, '124706': 2, '124707': 3, '124708': 3, '127201': 1, '127202': 1, '127203': 2, '127204': 2, '127205': 3, '127208': 3, '127209': 3, '128801': 1, '128802': 2, '128803': 3, '128804': 3, '128805': 3, '128901': 3, '128902': 1, '128903': 2, '128904': 2, '129101': 1, '129102': 1, '129103': 2, '129105': 1, '129701': 1, '129702': 1, '129703': 1, '129705': 1, '129706': 1, '129707': 1, '129708': 1, '129709': 1, '130301': 1, '130302': 1, '130303': 1, '130305': 1, '130306': 1, '130307': 1, '130308': 1, '130501': 1, '130502': 2, '130503': 3, '130505': 2, '130506': 3, '130601': 1, '130602': 2, '130603': 3, '130604': 3, '130702': 1, '130703': 3, '130705': 2, '130706': 1, '130707': 1, '130708': 2, '130709': 3, '130711': 3, '130712': 1, '130801': 3, '130802': 3, '130803': 3, '130804': 3, '130805': 3, '130806': 3, '130807': 3, '130901': 2, '130902': 2, '130903': 2, '130904': 2, '130906': 2, '130907': 2, '130908': 2, '130909': 2, '131401': 1, '131402': 2, '131403': 2, '131404': 3, '131405': 2, '131406': 2, '131407': 3, '131804': 2, '131805': 2, '131807': 3, '131809': 1, '131810': 1, '131901': 1, '131902': 1, '131903': 2, '131904': 3, '131905': 3, '132001': 2, '132002': 2, '132003': 2, '132004': 2, '132005': 2, '132007': 2, '132101': 2, '132102': 2, '132103': 2, '132104': 2, '132105': 2, '132106': 2, '132107': 2, '132109': 2, '132110': 2, '132201': 1, '132202': 1, '132203': 2, '132204': 2, '132205': 3, '132206': 1, '132207': 1, '132208': 3, '132209': 3, '132210': 3, '132211': 2, '132212': 3, '132213': 2, '132214': 2, '132216': 2, '132217': 2, '132218': 2, '132219': 3, '132501': 1, '132502': 1, '132503': 3, '132504': 3, '132505': 1, '132506': 2, '132507': 3, '132508': 3, '132509': 3, '132701': 1, '132702': 1, '132703': 3, '132704': 2, '132706': 3, '132707': 1, '132708': 1, '132709': 3, '132710': 2, '132712': 3, '132801': 1, '132802': 1, '132803': 2, '132804': 2, '132805': 3, '133101': 1, '133102': 1, '133103': 1, '133104': 3, '133105': 1, '133108': 1, '133601': 1, '133602': 1, '133603': 2, '133604': 3, '133605': 3, '133701': 1, '133702': 2, '133703': 3, '133704': 3, '133705': 3, '133706': 3, '133803': 2, '133804': 2, '133805': 1, '133806': 1, '133807': 3, '133808': 3, '133901': 1, '133902': 2, '133903': 2, '133904': 2, '133905': 2, '133906': 3, '133907': 3, '133908': 3, '133909': 3, '134101': 1, '134102': 1, '134103': 3, '134104': 2, '134106': 3, '134107': 1, '134108': 2, '134109': 3, '134502': 1, '134503': 1, '134504': 3, '134508': 1, '134605': 3, '134701': 1, '134702': 1, '134703': 1, '134704': 2, '134705': 2, '134706': 2, '134707': 3, '134708': 3, '134709': 3, '134711': 3, '134801': 1, '134802': 1, '134803': 1, '134804': 2, '134805': 2, '134806': 2, '134807': 3, '134808': 3, '134809': 3, '134810': 1, '134811': 3, '134812': 3, '134901': 1, '134902': 2, '134903': 3, '135201': 1, '135202': 2, '135203': 3, '135204': 3, '135304': 2, '135305': 2, '135307': 3, '135309': 1, '135310': 1, '135401': 1, '135402': 1, '135403': 2, '135404': 3, '135405': 3, '135501': 1, '135502': 1, '135503': 3, '135504': 3, '135505': 1, '135506': 2, '135507': 3, '135508': 3, '135509': 3, '135602': 1, '135603': 3, '135605': 2, '135606': 1, '135607': 1, '135608': 2, '135609': 3, '135611': 3, '135612': 1, '135701': 3, '135702': 3, '135703': 3, '135704': 3, '135705': 3, '135706': 3, '135707': 3, '135801': 2, '135802': 2, '135803': 2, '135804': 2, '135806': 2, '135807': 2, '135808': 2, '135809': 2, '136301': 2, '136302': 2, '136303': 2, '136304': 2, '136305': 2, '136307': 2, '136401': 2, '136402': 2, '136403': 2, '136404': 2, '136405': 2, '136406': 2, '136407': 2, '136409': 2, '136410': 2, '136501': 1, '136502': 2, '136503': 2, '136504': 3, '136505': 3, '136601': 1, '136602': 1, '136603': 1, '136604': 1, '136901': 1, '136902': 1, '136903': 1, '136904': 1, '137801': 1, '137802': 1, '137803': 1, '137804': 1, '137901': 1, '137902': 2, '137903': 2, '137904': 3, '137905': 2, '137906': 2, '137907': 3, '138001': 1, '138002': 1, '138003': 1, '138004': 2, '138005': 2, '138006': 2, '138007': 3, '138008': 3, '138009': 3, '138010': 3, '138101': 1, '138102': 1, '138103': 1, '138104': 2, '138105': 2, '138106': 2, '138107': 3, '138108': 3, '138109': 3, '138110': 3, '138111': 3, '138201': 1, '138202': 1, '138203': 3, '138204': 2, '138206': 3, '138207': 1, '138208': 1, '138209': 3, '138210': 2, '138212': 3, '138213': 1, '138214': 1, '138215': 3, '138216': 2, '138218': 3, '138219': 1, '138220': 2, '138221': 3, '138301': 1, '138302': 1, '138303': 1, '138304': 3, '138305': 1, '138801': 1, '138802': 1, '138803': 2, '138804': 2, '138805': 3, '139001': 2, '139002': 2, '139003': 3, '139004': 3, '139005': 3, '139007': 3, '139101': 2, '139102': 2, '139201': 2, '139202': 2, '139203': 2, '139301': 1, '139302': 1, '139303': 2, '139304': 2, '139305': 3, '139306': 3, '139401': 2, '139402': 2, '139403': 2, '139501': 2, '139502': 2, '139601': 2, '139602': 2, '139701': 2, '139702': 2, '139801': 1, '139802': 1, '139803': 1, '139804': 1, '139805': 1, '139901': 1, '139902': 1, '139903': 1, '139904': 2, '139905': 3, '139906': 3, '140001': 1, '140002': 1, '140003': 1, '140004': 1, '140005': 2, '140006': 2, '140007': 3, '140008': 3, '140101': 1, '140103': 3, '140104': 2, '140201': 1, '140203': 3, '140204': 2, '140301': 1, '140302': 2, '140303': 3, '140304': 2, '140401': 1, '140402': 2, '140403': 3, '140404': 2, '140406': 3, '140407': 3, '140501': 1, '140502': 1, '140503': 1, '140504': 1, '140505': 1, '140507': 1, '140508': 1, '140601': 1, '140602': 2, '140603': 3, '140605': 2, '140606': 3, '140701': 3, '140702': 3, '140703': 3, '140704': 3, '140705': 3, '140801': 2, '140802': 2, '140803': 2, '140804': 2, '140901': 2, '140902': 2, '140903': 2, '140904': 2, '140905': 2, '140906': 2, '141001': 1, '141002': 1, '141003': 1, '141004': 2, '141005': 3, '141006': 3, '141101': 1, '141102': 1, '141103': 1, '141104': 2, '141105': 3, '141106': 3, '141201': 1, '141202': 1, '141203': 1, '141204': 2, '141205': 3, '141206': 3, '141704': 3, '141705': 3, '142201': 1, '142202': 1, '142203': 2, '142204': 3, '142301': 1, '142302': 1, '142303': 2, '142304': 3, '142305': 3, '143401': 1, '143402': 1, '143403': 2, '143404': 3, '143501': 1, '143502': 1, '143503': 2, '143504': 3, '143505': 3, '144801': 1, '144802': 2, '144803': 3, '144804': 2, '144901': 1, '144902': 2, '144903': 3, '144904': 2, '145001': 1, '145002': 2, '145003': 3, '145005': 1, '145006': 2, '145007': 3, '145009': 1, '145010': 1, '145011': 1, '145101': 1, '145102': 2, '145103': 3, '145104': 3, '145105': 1, '145106': 2, '145107': 3, '145108': 3, '145109': 1, '145110': 1, '145111': 1, '145201': 1, '145202': 2, '145203': 3, '145301': 1, '145302': 2, '145303': 3, '146501': 1, '146502': 1, '146503': 2, '146504': 2, '146505': 2, '146506': 3, '146601': 1, '146602': 1, '146603': 2, '146604': 2, '146605': 2, '146606': 2, '146701': 1, '146702': 1, '146703': 1, '146705': 1, '146801': 1, '146802': 1, '147401': 1, '147402': 1, '147403': 2, '147404': 3, '147405': 3, '147407': 2, '147408': 3, '147409': 3, '147501': 1, '147502': 2, '147503': 3, '147601': 1, '147602': 1, '147603': 1, '147604': 1, '147605': 1, '147606': 1, '147607': 1, '147608': 1, '147609': 1, '147610': 1, '147701': 1, '147702': 1, '147703': 1, '147801': 1, '147802': 1, '147803': 1, '147901': 1, '147902': 1, '147903': 1, '148003': 3, '148101': 1, '148102': 1, '148103': 1, '148104': 1, '148105': 1, '148106': 1, '148107': 1, '148108': 1, '148109': 1, '148201': 1, '148202': 1, '148203': 2, '148204': 3, '148301': 1, '148302': 1, '148303': 2, '148304': 3, '148305': 3, '148401': 1, '148402': 1, '148403': 1, '148404': 2, '148405': 2, '148406': 3, '148407': 1, '148408': 1, '148409': 2, '148410': 3, '148412': 2, '148413': 3, '148501': 1, '148502': 2, '148503': 3, '148504': 3, '148505': 3, '148601': 1, '148602': 2, '148603': 3, '148605': 1, '148606': 2, '148607': 3, '148608': 3, '148609': 1, '148610': 1, '148701': 1, '148702': 2, '148703': 3, '148705': 1, '148706': 2, '148707': 3, '148708': 3, '148709': 3, '148801': 1, '148802': 2, '148803': 1, '148804': 1, '148805': 2, '148806': 3, '148807': 1, '148901': 1, '148902': 1, '148903': 1, '148904': 1, '148906': 1, '149001': 1, '149002': 1, '149003': 1, '149004': 1, '149006': 1, '149101': 1, '149102': 1, '149103': 2, '149401': 1, '149402': 2, '149403': 2, '149404': 3, '149501': 1, '149502': 2, '149503': 3, '149504': 3, '149505': 1, '149506': 3, '149601': 1, '149602': 1, '149603': 2, '149604': 2, '149606': 1, '149607': 3, '149608': 1, '149609': 3, '149610': 3, '149701': 1, '150101': 1, '150102': 1, '150103': 2, '150104': 3, '150105': 3, '150106': 2, '150107': 3, '150108': 3, '150201': 1, '150202': 2, '150203': 3, '150301': 1, '150302': 2, '150303': 1, '150304': 2, '150305': 2, '150306': 1, '150307': 3, '150401': 1, '150402': 2, '150403': 3, '150404': 2, '150405': 3, '150501': 1, '150502': 2, '150503': 3, '150601': 1, '150602': 2, '150603': 2, '150604': 1, '150605': 3, '150606': 2, '150607': 1, '150608': 3, '150609': 3, '150610': 1, '151701': 1, '151702': 1, '151703': 2, '151704': 1, '151705': 1, '151706': 3, '151707': 2, '151708': 2, '151709': 3, '151711': 2, '151712': 2, '151713': 3, '151714': 2, '151801': 1, '151902': 1, '151903': 2, '151904': 2, '151905': 3, '152101': 1, '152102': 2, '152103': 3, '152104': 3, '152106': 1, '152107': 1, '152201': 1, '152202': 2, '152203': 3, '152205': 3, '152301': 1, '152302': 2, '152303': 3, '152304': 3, '152305': 1, '152401': 3, '152402': 3, '152403': 1, '152404': 3, '152406': 3, '152601': 1, '152602': 2, '152603': 3, '152701': 1, '152702': 2, '152703': 3, '154401': 1, '154402': 2, '154403': 3, '154501': 1, '154502': 1, '154503': 1, '154601': 1, '154602': 1, '154603': 1, '154701': 1, '154702': 1, '154703': 1, '154801': 1, '154802': 1, '154803': 1, '154901': 1, '154902': 1, '154903': 2, '154904': 2, '154905': 2, '154906': 3, '155001': 1, '155002': 2, '155003': 2, '155004': 3, '155101': 1, '155102': 1, '155103': 2, '155104': 3, '155105': 3, '155107': 2, '155108': 3, '155109': 3, '155201': 1, '155202': 2, '155203': 3, '155302': 1, '155303': 2, '155304': 2, '155305': 3, '155701': 1, '155702': 1, '155703': 2, '155704': 2, '155706': 1, '155707': 3, '155708': 1, '155709': 3, '155710': 3, '156001': 1, '156002': 2, '156003': 3, '156004': 2, '156005': 3, '156101': 1, '156102': 2, '156103': 3, '156201': 1, '156202': 1, '156203': 2, '156204': 3, '156301': 1, '156302': 1, '156303': 2, '156304': 3, '156305': 3, '156401': 1, '156402': 2, '156403': 2, '156404': 1, '156405': 3, '156406': 2, '156407': 1, '156408': 3, '156409': 3, '156410': 1, '156501': 1, '156502': 2, '156503': 3, '156601': 1, '156602': 2, '156603': 3, '156604': 3, '156701': 1, '156702': 1, '156703': 2, '156704': 2, '156705': 2, '156706': 2, '156801': 1, '156802': 1, '156803': 1, '156804': 2, '156805': 2, '156806': 3, '156807': 1, '156808': 1, '156809': 2, '156810': 3, '156812': 2, '156813': 3, '156901': 1, '157801': 1, '157802': 2, '157803': 3, '157804': 3, '157805': 1, '157806': 3, '158001': 1, '158002': 1, '158003': 2, '158004': 3, '158005': 3, '158101': 1, '158102': 2, '158103': 3, '158104': 3, '158106': 1, '158201': 1, '158202': 2, '158203': 3, '158301': 1, '158302': 2, '158303': 3, '158304': 3, '158401': 1, '158402': 2, '158403': 3, '158404': 3, '158501': 1, '158502': 2, '158503': 3, '158504': 3, '158601': 3, '158701': 1, '158702': 1, '158703': 2, '158704': 2, '158705': 3, '500101': 1, '500102': 1, '500104': 2, '500105': 1, '500107': 3, '500108': 3, '500110': 3, '500112': 1, '500114': 3, '500115': 3, '500116': 1, '500601': 1, '500602': 1, '500603': 2, '500604': 3, '500701': 1, '500702': 1, '500703': 2, '500704': 3, '500705': 3, '501201': 1, '501202': 2, '501203': 3, '501205': 1, '501206': 2, '501207': 3, '501209': 1, '501210': 1, '501211': 1, '501301': 1, '501302': 2, '501303': 3, '501304': 3, '501305': 1, '501306': 2, '501307': 3, '501308': 3, '501309': 1, '501310': 1, '501311': 1, '501901': 1, '501902': 2, '501903': 1, '501904': 2, '501905': 3, '501906': 3, '501907': 3, '600201': 1, '600202': 2, '600204': 3, '600205': 1, '600206': 2, '600207': 3, '600703': 3, '600704': 3, '600706': 3, '601101': 1, '601102': 2, '601103': 3, '800201': 2, '800202': 2, '800203': 3, '800204': 3, '800205': 3, '800207': 3, '800301': 2, '800302': 2, '800401': 2, '800402': 2, '800403': 2, '800501': 2, '800502': 2, '800601': 2, '800602': 2, '800701': 2, '800702': 2, '800801': 2, '800802': 2, '800901': 2, '800902': 2, '800903': 2, '801001': 2, '801002': 2, '801101': 2, '801102': 2, '801201': 2, '801202': 3, '801203': 2, '801204': 3, '801205': 2, '801301': 1, '801302': 2, '801303': 3, '801401': 1, '801402': 2, '801403': 3, '801501': 2, '801502': 3, '801503': 2, '801504': 3, '801601': 2, '801602': 2, '801701': 2, '801702': 2, '801801': 2, '801802': 2, '801901': 2, '801902': 1, '801903': 2, '802101': 2, '802102': 3, '802103': 1, '802401': 1, '802403': 3, '802404': 2, '802501': 1, '802502': 2, '802503': 3, '802504': 2, '802701': 1, '802703': 2, '802801': 1, '802802': 2, '802803': 3, '802804': 2, '802807': 3, '802808': 3, '802901': 1, '802902': 2, '802903': 1, '802904': 2, '802905': 3, '802906': 3, '802907': 3, '802908': 3, '802909': 2, '803001': 1, '803002': 2, '803003': 3, '803004': 1, '803005': 1, '803006': 3, '803007': 3, '803008': 3, '803009': 3, '803101': 1, '803102': 1, '803103': 1, '803104': 2, '803105': 3, '803106': 3, '803201': 1, '803202': 1, '803203': 1, '803204': 1, '803205': 2, '803206': 2, '803207': 3, '803208': 3, '803301': 1, '803302': 2, '803303': 2, '803305': 2, '803401': 2, '803402': 2, '803501': 2, '803502': 2, '803601': 2, '803602': 2, '803701': 2, '803702': 2, '803801': 2, '803802': 2, '803901': 2, '803902': 2, '803903': 2, '803904': 2, '804101': 2, '804102': 2, '804103': 2, '804104': 2, '804105': 2, '804106': 2, '804201': 2, '804202': 2, '804203': 2, '804301': 2, '804302': 2, '804303': 2, '804304': 2, '804305': 2, '804401': 2, '804402': 2, '804403': 2, '804404': 2, '804405': 2, '804406': 2, '804407': 2, '804408': 2, '804409': 2, '804501': 2, '804502': 2, '804503': 2, '804504': 2, '804505': 2, '804506': 2, '804507': 2, '804509': 2, '804510': 2, '804601': 2, '804602': 2, '804603': 2, '804604': 2, '804605': 2, '804701': 2, '804702': 2, '804703': 2, '804705': 2, '804801': 2, '804802': 2, '804803': 2, '804804': 2, '804805': 2, '804806': 2, '804901': 2, '804902': 2, '804903': 2, '804904': 2, '804905': 2, '804906': 2, '804907': 2, '804908': 2, '804909': 2, '804910': 2, '805001': 2, '805002': 2, '805003': 2, '805004': 2, '805005': 2, '805006': 2, '805201': 2, '805401': 2, '805402': 2, '805403': 2, '805405': 2, '805901': 2, '805902': 2, '805903': 2, '805904': 2, '806001': 2, '806301': 2, '806302': 2, '806303': 2, '806304': 2, '806305': 2, '806401': 2, '806402': 2, '806501': 2, '806502': 2, '806601': 2, '806602': 2, '806701': 2, '806702': 2, '806801': 2, '806802': 2, '806901': 2, '806902': 2, '808202': 2, '808203': 1, '808204': 2, '808205': 3, '808206': 3, '808208': 3, '808301': 1, '808302': 2, '808303': 3, '808304': 1, '808305': 1, '808306': 3, '808307': 3, '808308': 3, '808309': 3, '808401': 1, '808402': 1, '808403': 1, '808404': 2, '808405': 3, '808406': 3, '808501': 1, '808502': 1, '808503': 1, '808504': 1, '808505': 2, '808506': 2, '808507': 3, '808508': 3, '808601': 2, '808602': 2, '808603': 2, '808604': 2, '808605': 2, '808606': 2, '808607': 2, '808609': 2, '808610': 2, '808701': 2, '808702': 2, '808703': 2, '808704': 2, '808705': 2, '808801': 2, '808901': 2, '808902': 2, '808903': 2, '808905': 2, '809001': 2, '809002': 2, '809003': 2, '809004': 2, '809005': 2, '809006': 2, '809201': 2, '809202': 2, '809203': 2, '809204': 2, '809401': 2, '809402': 3, '809501': 2, '809502': 2, '809503': 2, '809601': 2, '809602': 2, '809603': 2, '809604': 2, '809605': 2, '809606': 2, '809701': 1, '809702': 1, '809703': 1, '809705': 1, '809801': 1, '809802': 1, '809803': 1, '809901': 1, '809902': 1, '809906': 1, '809907': 1, '809909': 1, '810001': 1, '810002': 1, '810003': 1, '810004': 1, '810005': 1, '810006': 1, '810101': 1, '810102': 1, '810103': 1, '810104': 1, '810105': 1, '810106': 1, '810201': 1, '810202': 1, '810203': 1, '810204': 1, '810205': 1, '810206': 1, '810207': 1, '810208': 1, '810301': 1, '810302': 1, '810303': 1, '810306': 1, '810307': 1, '810309': 1, '810311': 1, '810312': 1, '810401': 1, '810402': 1, '810404': 1, '810405': 1, '810406': 1, '810407': 1, '810408': 1, '810503': 1, '810504': 1, '810505': 1, '810507': 1, '810508': 1, '810509': 1, '810601': 1, '810602': 1, '810604': 1, '810605': 1, '810606': 1, '810607': 1, '810608': 1, '810609': 1, '810610': 1, '810611': 1, '810701': 1, '811001': 1, '811002': 1, '811003': 1, '811004': 1, '811101': 1, '811102': 1, '811103': 1, '811104': 1, '811301': 1, '811302': 1, '811303': 1, '811304': 1, '813601': 1, '813701': 1, '813702': 1, '813703': 1, '813704': 1, '813705': 1, '813706': 1, '813901': 1, '813902': 1, '813903': 1, '813904': 1, '813905': 1, '813906': 1, '813907': 1, '813908': 1, '814101': 1, '814102': 1, '814103': 1, '814104': 1, '814105': 1, '814106': 1, '814201': 2, '814202': 2, '814203': 2, '814204': 2, '814205': 2, '814401': 2, '814402': 2, '814403': 2, '814404': 2, '814405': 2, '814406': 2, '814407': 2, '814408': 2, '814409': 2, '814410': 2, '814701': 1, '814702': 1, '814703': 1, '814801': 1, '814802': 1, '814803': 1, '814901': 1, '814902': 1, '814903': 1, '815001': 1, '815002': 1, '815003': 1, '815101': 1, '815102': 2, '815103': 3, '815201': 1, '815202': 2, '815203': 3, '815301': 1, '815302': 1, '815303': 1, '815304': 1, '815305': 1, '815405': 1, '815409': 1, '815901': 1, '815902': 1, '815903': 1, '816001': 1, '816002': 1, '816003': 1, '816101': 1, '816102': 2, '816103': 3, '816201': 1, '816202': 2, '816203': 3, '816301': 1, '816302': 2, '816303': 3, '816401': 1, '816402': 1, '816403': 1, '816404': 1, '816405': 1, '816501': 1, '816502': 1, '816503': 1, '816504': 1, '816505': 1, '816506': 1, '816509': 1, '816601': 1, '816602': 1, '816603': 1, '816604': 1, '816605': 1, '816606': 1, '817001': 1, '817002': 1, '817003': 1, '817004': 1, '817005': 1, '817006': 1, '817009': 1, '817101': 1, '817102': 1, '817103': 1, '817104': 1, '817105': 1, '817106': 1, '817107': 1, '817108': 1, '817110': 1, '817201': 1, '817202': 1, '817203': 1, '817204': 1, '817205': 1, '817206': 1, '817301': 1, '817302': 1, '817303': 1, '817304': 1, '817305': 1, '817306': 1, '817307': 1, '817309': 1, '817310': 1, '817402': 1, '817403': 1, '817404': 1, '819201': 1, '819202': 1, '819203': 1, '819204': 1, '819205': 1, '826302': 1, '826303': 1, '826304': 1, '826305': 1, '826401': 1, '826402': 1, '826403': 1, '827701': 1, '827702': 1, '827703': 1, '827704': 1, '827705': 1, '827707': 1, '827708': 1, '827801': 1, '827802': 1, '827803': 1, '827804': 1, '827805': 1, '827807': 1, '827901': 1, '827902': 1, '827903': 1, '835001': 1, '835002': 1, '835003': 1, '835004': 1, '835005': 1, '835007': 1, '835008': 1, '836301': 1, '836302': 1, '836303': 1, '836305': 1, '836601': 1, '836602': 1, '836603': 1, '836604': 1, '836606': 1, '837101': 1, '837102': 2, '837103': 2, '837104': 3, '837105': 2, '837201': 1, '837202': 1, '837203': 2, '837204': 2, '837205': 3, '837206': 3, '837208': 2, '837301': 1, '837302': 2, '837303': 3, '837401': 1, '837402': 2, '837403': 3, '837501': 1, '837502': 2, '837503': 2, '837504': 3, '837505': 2, '837601': 1, '837602': 1, '837603': 1, '837604': 1, '837605': 1, '837607': 1, '837701': 1, '837801': 1, '837802': 1, '837803': 1, '837804': 1, '837805': 1, '837806': 1, '837808': 1, '837901': 1, '837902': 2, '837903': 2, '837905': 2, '837906': 2, '837907': 3, '838001': 1, '838002': 1, '838003': 1, '838004': 3, '838005': 2, '838006': 2, '838007': 3, '838008': 2, '838009': 2, '838010': 3, '838011': 3, '838101': 1, '838102': 1, '838103': 1, '838104': 1, '838105': 1, '838107': 1, '838604': 3, '838704': 3, '838901': 1, '838902': 1, '838903': 1, '838904': 1, '838905': 1, '838906': 1, '838909': 1, '839001': 1, '839002': 1, '839401': 1, '839402': 2, '839403': 3, '839601': 1, '840302': 1, '840303': 1, '841001': 1, '841002': 1, '841003': 1, '841004': 1, '841005': 1, '841006': 1, '841007': 1, '841010': 1, '841011': 1, '841012': 1, '841013': 1, '841402': 2, '851001': 1, '851002': 1, '851003': 1, '851004': 1, '851005': 1, '851006': 1, '851007': 1, '851901': 1, '851902': 1, '851903': 1, '851904': 1, '851905': 1, '851906': 1, '851909': 1, '852101': 1, '852102': 1, '852103': 1, '852301': 1, '852302': 1, '852303': 1, '852701': 1, '852702': 1, '852703': 1, '852704': 1, '852705': 1, '852706': 1, '852707': 1, '852708': 1, '852709': 1, '852801': 1, '852802': 1, '852803': 1, '852901': 1, '852902': 1, '853001': 1, '853002': 1, '853901': 2, '853902': 2, '853903': 2, '853904': 2, '853905': 2, '853909': 2, '854001': 2, '854101': 2, '854102': 2, '854103': 2, '854104': 2, '854106': 2, '854107': 2, '854201': 2, '854202': 2, '854203': 2, '854204': 2, '854206': 2, '854401': 2, '854402': 2, '854403': 3, '854405': 2, '854406': 3, '854501': 2, '854502': 2, '854503': 2, '854504': 2, '854701': 2, '854702': 2, '854703': 2, '854704': 2, '854706': 2, '854901': 3, '854902': 3, '854903': 3, '854904': 3, '854905': 3, '854906': 3, '855001': 2, '855002': 2, '855003': 2, '855004': 2, '855006': 2, '855007': 2, '855008': 2, '855009': 2, '855101': 1, '855102': 2, '855103': 3, '855501': 1, '855502': 1, '855503': 2, '855504': 2, '855505': 3, '855506': 3, '855601': 1, '855602': 2, '855603': 3, '855604': 3, '855605': 3, '856401': 2, '856402': 2, '856501': 2, '856502': 2, '856601': 2, '856602': 2, '856701': 2, '856702': 2, '856703': 2, '856801': 2, '856802': 2, '856901': 2, '856902': 2, '857001': 2, '857002': 2, '857101': 1, '857201': 1, '857701': 2, '857702': 2, '857703': 2, '857704': 2, '857705': 2, '857712': 2, '857801': 2, '857802': 2, '857803': 2, '857804': 2, '857805': 2, '857807': 2, '857808': 2, '858501': 2, '858502': 2, '858503': 2, '858504': 2, '858505': 2, '858506': 2, '860501': 1, '860502': 1, '860503': 1, '860504': 1, '860505': 1, '860506': 1, '860507': 1, '860801': 1, '860802': 1, '860803': 2, '860804': 2, '860805': 3, '860806': 3, '860807': 3, '862801': 1, '862901': 1, '862902': 1, '862903': 1, '862904': 1, '862905': 1, '862906': 1, '863001': 1, '863002': 1, '863003': 3, '863004': 2, '863005': 2, '863006': 3, '863007': 3, '863201': 2, '863202': 2, '863203': 2, '863212': 2, '863213': 2, '863301': 2, '863302': 2, '863303': 2, '863311': 2, '863312': 2, '863313': 2, '863314': 2, '863317': 2, '874101': 2, '874102': 2, '874103': 2, '874105': 2, '874201': 2, '874202': 2, '874203': 2, '874204': 2, '874205': 2, '874301': 2, '874401': 2, '874402': 2, '874403': 2, '874404': 2, '874405': 2, '874406': 2, '874601': 2, '874602': 2, '874603': 2, '874604': 2, '874801': 2, '874802': 2, '874803': 2, '874804': 2, '874805': 2, '874806': 2, '874901': 1, '874902': 1, '874903': 1, '874904': 1, '874905': 1, '874906': 1, '874909': 1, '875101': 1, '875102': 1, '875103': 1, '875104': 1, '875105': 1, '875106': 1, '875107': 1, '877205': 2, '877311': 3, '899901': 1, '899902': 1, '899903': 1, '899904': 1, '899905': 1, '950101': 2, '950201': 2, '950202': 2, '950301': 2, '950302': 2, '950401': 2, '950402': 1, '950403': 2, '950501': 2, '950503': 1, '950504': 2, '950601': 2, '950602': 1, '950603': 2, '950701': 2, '950702': 2, '950704': 3, '950801': 2, '950802': 2, '950804': 3, '950901': 2, '950902': 2, '950904': 2, '950905': 2, '950906': 3, '951001': 1, '951002': 1, '951003': 1, '951004': 1, '951005': 1, '951101': 1, '951102': 2, '951103': 3, '951201': 1, '951202': 2, '951203': 3, '951301': 2, '951303': 3, '951304': 3, '951401': 2, '951403': 3, '951404': 3, '951501': 1, '951503': 3, '951504': 3, '951601': 1, '951603': 3, '951604': 3, '951701': 1, '951702': 2, '951704': 3, '951705': 3, '951706': 3, '951801': 1, '951802': 1, '951803': 1, '951804': 1, '951805': 2, '951806': 2, '951807': 3, '951808': 3, '951901': 1, '951902': 1, '951903': 1, '951904': 1, '951905': 1, '951906': 1, '951909': 1, '952101': 1, '952102': 1, '952103': 1, '952104': 2, '952105': 3, '952106': 3, '952201': 1, '952203': 3, '952204': 2, '952301': 1, '952303': 3, '952304': 2, '952401': 2, '952402': 3, '952404': 2, '952502': 2, '952503': 2, '952601': 1, '952602': 1, '952603': 1, '952701': 1, '952702': 1, '952703': 1, '952801': 1, '952802': 2, '952803': 3, '952804': 2, '952901': 1, '952902': 2, '952903': 3, '952904': 2, '952906': 3, '952907': 3, '953201': 2, '953202': 1, '953203': 2, '953204': 3, '953205': 3, '953206': 3, '953301': 1, '953302': 2, '953303': 3, '953304': 1, '953305': 1, '953306': 3, '953307': 3, '953308': 3, '953309': 3, '953401': 1, '953402': 1, '953403': 1, '953404': 1, '953405': 1, '953406': 1, '953407': 1, '953501': 1, '953502': 1, '953503': 1, '953504': 1, '953601': 1, '953602': 1, '953701': 1, '953702': 1, '955001': 3, '955101': 1, '955102': 1, '955103': 1, '955104': 2, '955105': 2, '955106': 2, '955107': 3, '955108': 3, '955109': 3, '955110': 3, '955201': 1, '955202': 1, '955203': 1, '955204': 2, '955205': 2, '955206': 2, '955207': 3, '955208': 3, '955209': 3, '955210': 3, '955211': 3, '955301': 1, '955302': 1, '955303': 1, '955304': 1, '955401': 1, '955404': 3, '955405': 1, '955505': 3, '955602': 1, '955603': 1, '955604': 2, '955605': 3, '955606': 1, '955607': 3, '956301': 1, '956302': 1, '956303': 3, '956304': 2, '956305': 2, '956306': 2, '956401': 3, '956501': 3, '956601': 3, '956701': 1, '956702': 1, '956703': 2, '956704': 2, '956705': 3, '956706': 3, '956707': 2, '956708': 3, '956709': 3, '956710': 2, '956711': 3, '956712': 3, '956802': 1, '956803': 1, '956804': 2, '956805': 2, '956806': 3, '956807': 3, '956902': 1, '956903': 1, '956904': 1, '956905': 2, '956906': 2, '956907': 3, '956908': 3, '956909': 3, '957001': 1, '960101': 2, '960102': 2, '960103': 2, '960104': 2, '960106': 2, '960301': 2, '960302': 2, '960303': 2, '960304': 2, '960501': 2, '960502': 2, '960503': 2, '960504': 2, '960506': 2, '960507': 2, '960508': 2, '960509': 2, '961001': 1, '961002': 2, '961003': 3, '961004': 3, '961005': 3, '961101': 2, '961102': 2, '961201': 2, '961202': 2, '961301': 2, '961302': 2, '961401': 2, '961402': 2, '961403': 2, '961501': 2, '961502': 2, '961601': 2, '961602': 2, '961701': 2, '961702': 2, '961801': 1, '961802': 2, '961803': 3, '962001': 3, '962002': 3, '962003': 3, '962004': 3, '962005': 3, '962006': 3, '962007': 3, '962101': 2, '962102': 2, '962103': 2, '962104': 2, '962105': 2, '962106': 2, '962107': 2, '962109': 2, '962110': 2, '962201': 2, '962202': 2, '962203': 3, '962205': 2, '962206': 3, '962301': 1, '962302': 1, '962303': 2, '962304': 2, '962305': 3, '962306': 3, '962401': 2, '962402': 2, '962403': 2, '962404': 2, '962405': 2, '962409': 2, '962501': 2, '999901': 3, '999902': 3, '999903': 3, '999904': 3, '999905': 3, '999906': 3, '999907': 3, '999908': 3, '999909': 3, '1000105': 1, '1000106': 1, '1000107': 1, '1000110': 1, '1010101': 1, '1010102': 2, '1010103': 3, '1010201': 1, '1010202': 3, '1010203': 2, '1010301': 1, '1010302': 2, '1010303': 3, '1010401': 1, '1010402': 2, '1010403': 3, '1010501': 1, '1010502': 2, '1010503': 3, '1010601': 1, '1010602': 2, '1010603': 3, '1010701': 1, '1010702': 2, '1010703': 3, '1010801': 1, '1010802': 2, '1010803': 3, '1010901': 1, '1010902': 2, '1010903': 3, '1011001': 1, '1011002': 2, '1011003': 3, '1011101': 1, '1011102': 2, '1011103': 3, '1011201': 1, '1011202': 2, '1011203': 3, '1011301': 1, '1011302': 2, '1011303': 3, '1011401': 1, '1011402': 2, '1011403': 3, '1011405': 3, '1011501': 1, '1011502': 2, '1011503': 3, '1011505': 3, '1011601': 1, '1011602': 2, '1011603': 3, '1011605': 3, '1011701': 1, '1011702': 2, '1011703': 3, '1011705': 3, '1020101': 1, '1020102': 2, '1020103': 3, '1020201': 1, '1020202': 2, '1020203': 3, '1020301': 1, '1020302': 2, '1020303': 3, '1020401': 1, '1020402': 2, '1020403': 3, '1020501': 1, '1020502': 2, '1020503': 3, '1020601': 1, '1020602': 2, '1020603': 3, '1020701': 1, '1020702': 2, '1020703': 3, '1020801': 1, '1020802': 2, '1020803': 3, '1020901': 1, '1020902': 2, '1020903': 3, '1021001': 1, '1021002': 2, '1021003': 3, '1021101': 1, '1021102': 2, '1021103': 3, '1021105': 3, '1021201': 1, '1021202': 2, '1021203': 3, '1021205': 3, '1021301': 1, '1021302': 2, '1021303': 3, '1021305': 3, '1021401': 1, '1021402': 2, '1021403': 3, '1021501': 1, '1021502': 2, '1021503': 3, '1021505': 1, '1021506': 2, '1021507': 3, '1021601': 1, '1021602': 2, '1021603': 3, '1021605': 1, '1021606': 3, '1030101': 1, '1030102': 2, '1030103': 3, '1030201': 1, '1030202': 2, '1030203': 3, '1030301': 1, '1030302': 2, '1030303': 3, '1030401': 1, '1030402': 2, '1030403': 3, '1030501': 1, '1030502': 2, '1030503': 3, '1030601': 1, '1030602': 2, '1030603': 3, '1030701': 1, '1030702': 2, '1030703': 3, '1030801': 1, '1030802': 2, '1030803': 3, '1030901': 1, '1030902': 2, '1030903': 3, '1031001': 1, '1031002': 2, '1031003': 3, '1031005': 1, '1031006': 2, '1031007': 3, '1031101': 1, '1031102': 2, '1031103': 3, '1031201': 1, '1031202': 2, '1031203': 3, '1031205': 1, '1031206': 2, '1031207': 3, '1031301': 1, '1031302': 2, '1031303': 3, '1031401': 1, '1031402': 2, '1031403': 3, '1031405': 1, '1031406': 2, '1031407': 3, '1031501': 1, '1031502': 2, '1031503': 3, '1031505': 1, '1031506': 3, '1031601': 1, '1031602': 2, '1031603': 3, '1031605': 3, '1040101': 1, '1040102': 2, '1040103': 3, '1040201': 1, '1040202': 2, '1040203': 3, '1040301': 1, '1040302': 2, '1040303': 3, '1040401': 1, '1040402': 2, '1040403': 3, '1040501': 1, '1040502': 2, '1040503': 3, '1040601': 1, '1040602': 2, '1040603': 3, '1040701': 1, '1040702': 2, '1040703': 3, '1040801': 1, '1040802': 2, '1040803': 3, '1040901': 1, '1040902': 2, '1040903': 3, '1041001': 1, '1041002': 2, '1041003': 3, '1041005': 3, '1041101': 1, '1041102': 2, '1041103': 3, '1041201': 1, '1041202': 2, '1041203': 3, '1041205': 3, '1041206': 3, '1041301': 1, '1041302': 2, '1041303': 3, '1041401': 1, '1041402': 2, '1041403': 3, '1041405': 1, '1041406': 3, '1041501': 1, '1041502': 2, '1041503': 3, '1041505': 1, '1041506': 2, '1041507': 3, '1041508': 3, '1041601': 1, '1041602': 2, '1041603': 3, '1041605': 3, '1050101': 1, '1050102': 2, '1050103': 3, '1050201': 1, '1050202': 2, '1050203': 3, '1050301': 1, '1050302': 2, '1050303': 3, '1050401': 1, '1050402': 2, '1050403': 3, '1050501': 1, '1050502': 2, '1050503': 3, '1050601': 1, '1050602': 2, '1050603': 3, '1050701': 1, '1050702': 2, '1050703': 3, '1050801': 1, '1050802': 2, '1050803': 3, '1050901': 1, '1050902': 2, '1050903': 3, '1051001': 1, '1051002': 2, '1051003': 3, '1051101': 1, '1051102': 2, '1051103': 3, '1051201': 1, '1051202': 2, '1051203': 3, '1051205': 3, '1051301': 1, '1051302': 2, '1051303': 3, '1051305': 3, '1051401': 1, '1051402': 2, '1051403': 3, '1051501': 1, '1051502': 2, '1051503': 3, '1060101': 1, '1060102': 2, '1060103': 3, '1060201': 1, '1060202': 2, '1060203': 3, '1060301': 1, '1060302': 2, '1060303': 3, '1060401': 1, '1060402': 2, '1060403': 3, '1060501': 1, '1060502': 2, '1060503': 3, '1060601': 1, '1060602': 2, '1060603': 3, '1060701': 1, '1060702': 2, '1060703': 3, '1060801': 1, '1060802': 2, '1060803': 3, '1060901': 1, '1060902': 2, '1060903': 3, '1061001': 1, '1061002': 2, '1061003': 3, '1061101': 1, '1061102': 2, '1061103': 3, '1061105': 2, '1061106': 3, '1061108': 1, '1061201': 1, '1061202': 2, '1061203': 3, '1061301': 1, '1061302': 2, '1061303': 3, '1061305': 3, '1061306': 3, '1061401': 1, '1061402': 2, '1061403': 3, '1061405': 1, '1061406': 3, '1061408': 2, '1061501': 1, '1061502': 2, '1061503': 3, '1061601': 1, '1061602': 2, '1061603': 3, '1061701': 1, '1061702': 2, '1061703': 3, '1070101': 1, '1070102': 2, '1070103': 3, '1070201': 1, '1070202': 2, '1070203': 3, '1070301': 1, '1070302': 2, '1070303': 3, '1070401': 1, '1070402': 2, '1070403': 3, '1070501': 1, '1070502': 2, '1070503': 3, '1070601': 1, '1070602': 2, '1070603': 3, '1070701': 1, '1070702': 2, '1070703': 3, '1070801': 1, '1070802': 2, '1070803': 3, '1070901': 1, '1070902': 2, '1070903': 3, '1071001': 1, '1071002': 2, '1071003': 3, '1071005': 3, '1071101': 1, '1071102': 2, '1071103': 3, '1071105': 3, '1071201': 1, '1071202': 2, '1071203': 3, '1071205': 1, '1071301': 1, '1071302': 2, '1071303': 3, '1071401': 1, '1071402': 2, '1071403': 3, '1071405': 3, '1071501': 1, '1071502': 2, '1071503': 3, '1071505': 3, '1071507': 1, '1071601': 1, '1071602': 2, '1071603': 3, '1071606': 3, '1071701': 1, '1071702': 2, '1071703': 3, '1071705': 3, '1080101': 1, '1080102': 2, '1080103': 3, '1080201': 1, '1080202': 2, '1080203': 3, '1080301': 1, '1080302': 2, '1080303': 3, '1080401': 1, '1080402': 2, '1080403': 3, '1080501': 1, '1080502': 2, '1080503': 3, '1080601': 1, '1080602': 2, '1080603': 3, '1080701': 1, '1080702': 2, '1080703': 3, '1080801': 1, '1080802': 2, '1080803': 3, '1080901': 1, '1080902': 2, '1080903': 3, '1081001': 1, '1081002': 2, '1081003': 3, '1081101': 1, '1081102': 2, '1081103': 3, '1081201': 1, '1081202': 2, '1081203': 3, '1081205': 1, '1081301': 1, '1081302': 2, '1081303': 3, '1081305': 3, '1081401': 1, '1081402': 2, '1081403': 3, '1081501': 1, '1081502': 2, '1081503': 3, '1081505': 2, '1081506': 3, '1081601': 1, '1081602': 2, '1081603': 3, '1090101': 1, '1090102': 2, '1090103': 3, '1090201': 1, '1090202': 2, '1090203': 3, '1090301': 1, '1090302': 2, '1090303': 3, '1090401': 1, '1090402': 2, '1090403': 3, '1090501': 1, '1090502': 2, '1090503': 3, '1090601': 1, '1090602': 2, '1090603': 3, '1090701': 1, '1090702': 2, '1090703': 3, '1090801': 1, '1090802': 2, '1090803': 3, '1090901': 1, '1090902': 2, '1090903': 3, '1091001': 1, '1091002': 2, '1091003': 3, '1091101': 1, '1091102': 2, '1091103': 3, '1091105': 3, '1091201': 1, '1091202': 2, '1091203': 3, '1091301': 1, '1091302': 2, '1091303': 3, '1091305': 1, '1091306': 2, '1091307': 3, '1091401': 1, '1091402': 2, '1091403': 3, '1091501': 1, '1091502': 2, '1091503': 3, '1091505': 3, '1091601': 1, '1091602': 2, '1091603': 3, '1091605': 1, '1091606': 2, '1091607': 3, '1091701': 1, '1091702': 2, '1091703': 3, '1091705': 1, '1091706': 2, '1100101': 1, '1100102': 2, '1100103': 3, '1100201': 1, '1100202': 2, '1100203': 3, '1100301': 1, '1100302': 2, '1100303': 3, '1100401': 1, '1100402': 2, '1100403': 3, '1100501': 1, '1100502': 2, '1100503': 3, '1100601': 1, '1100602': 2, '1100603': 3, '1100701': 1, '1100702': 2, '1100703': 3, '1100801': 1, '1100802': 2, '1100803': 3, '1100901': 1, '1100902': 2, '1100903': 3, '1100905': 3, '1101001': 1, '1101002': 2, '1101003': 3, '1101101': 1, '1101102': 2, '1101103': 3, '1101201': 1, '1101202': 2, '1101203': 3, '1101301': 1, '1101302': 2, '1101303': 3, '1101401': 1, '1101402': 2, '1101403': 3, '1101501': 1, '1101502': 2, '1101503': 3, '1101601': 1, '1101602': 2, '1101603': 3, '1101605': 1, '1101606': 1, '1101607': 2, '1101608': 2, '1101609': 3, '1101610': 3, '1101611': 3, '1101701': 1, '1101702': 2, '1101703': 3, '1101705': 3, '1110101': 1, '1110102': 2, '1110103': 3, '1110201': 1, '1110202': 2, '1110203': 3, '1110301': 1, '1110302': 2, '1110303': 3, '1110401': 1, '1110402': 2, '1110403': 3, '1110501': 1, '1110502': 2, '1110503': 3, '1110601': 1, '1110602': 2, '1110603': 3, '1110701': 1, '1110702': 2, '1110703': 3, '1110801': 1, '1110802': 2, '1110803': 3, '1110901': 1, '1110902': 2, '1110903': 3, '1111001': 1, '1111002': 2, '1111003': 3, '1111101': 1, '1111102': 2, '1111103': 3, '1111201': 1, '1111202': 2, '1111203': 3, '1111301': 1, '1111302': 2, '1111303': 3, '1111401': 1, '1111402': 2, '1111403': 3, '1111501': 1, '1111502': 2, '1111503': 3, '1111505': 1, '1111506': 2, '1111507': 3, '1111508': 3, '1111509': 3, '1111601': 1, '1111602': 2, '1111603': 3, '1111605': 3, '1111606': 3, '1111608': 3, '1120101': 1, '1120102': 2, '1120103': 3, '1120201': 1, '1120202': 2, '1120203': 3, '1120301': 1, '1120302': 2, '1120303': 3, '1120401': 1, '1120402': 2, '1120403': 3, '1120501': 1, '1120502': 2, '1120503': 3, '1120601': 1, '1120602': 2, '1120603': 3, '1120701': 1, '1120702': 2, '1120703': 3, '1120801': 1, '1120802': 2, '1120803': 3, '1120901': 1, '1120902': 2, '1120903': 3, '1121001': 1, '1121002': 2, '1121003': 3, '1121101': 1, '1121102': 2, '1121103': 3, '1121201': 1, '1121202': 2, '1121203': 3, '1121301': 1, '1121302': 2, '1121303': 3, '1121305': 1, '1121306': 3, '1121401': 1, '1121402': 2, '1121403': 3, '1121501': 1, '1121502': 2, '1121503': 3, '1121505': 3, '1121601': 1, '1121602': 2, '1121603': 3, '1121605': 3, '1121701': 1, '1121702': 2, '1121703': 3, '1121705': 1, '1121706': 2, '2010111': 3, '2010112': 3, '2010211': 3, '2010221': 3, '2010311': 3, '2010321': 3, '2010411': 3, '2010421': 3, '2010511': 3, '2010521': 3, '2010611': 3, '2010621': 3, '2010711': 3, '2010721': 3, '2010811': 3, '2010821': 3, '2010911': 3, '2010921': 3, '2020111': 3, '2020211': 3, '2020221': 3, '2020311': 3, '2020321': 3, '2020411': 3, '2020421': 3, '2020511': 3, '2020521': 3, '2020611': 3, '2020621': 3, '2020711': 3, '2020721': 3, '2020811': 3, '2020821': 3, '2020911': 3, '2020921': 3, '2021011': 3, '2021021': 3, '2021111': 3, '2021112': 3, '2021121': 3, '2030111': 3, '2030112': 3, '2030211': 3, '2030221': 3, '2030311': 3, '2030321': 3, '2030411': 3, '2030421': 3, '2030511': 3, '2030521': 3, '2030611': 3, '2030621': 3, '2030711': 3, '2030721': 3, '2030811': 3, '2030821': 3, '2030911': 3, '2030921': 3, '2031011': 3, '2031021': 3, '2040111': 3, '2040211': 3, '2040221': 3, '2040311': 3, '2040321': 3, '2040411': 3, '2040421': 3, '2040511': 3, '2040521': 3, '2040611': 3, '2040621': 3, '2040711': 3, '2040721': 3, '2040811': 3, '2040821': 3, '2040911': 3, '2040921': 3, '2050111': 3, '2050112': 3, '2050211': 3, '2050221': 3, '2050311': 3, '2050321': 3, '2050411': 3, '2050421': 3, '2050511': 3, '2050521': 3, '2050611': 3, '2050621': 3, '2050711': 3, '2050721': 3, '2050811': 3, '2050821': 3, '2050911': 3, '2050921': 3, '2051011': 3, '2051021': 3, '2060111': 3, '2060112': 3, '2060211': 3, '2060221': 3, '2060311': 3, '2060321': 3, '2060411': 3, '2060421': 3, '2060511': 3, '2060521': 3, '2060611': 3, '2060621': 3, '2060711': 3, '2060721': 3, '2060811': 3, '2060812': 3, '2060821': 3, '2060911': 3, '2060921': 3, '2061011': 3, '2061021': 3, '2061111': 3, '2061121': 3, '2070111': 3, '2070211': 3, '2070221': 3, '2070311': 3, '2070321': 3, '2070411': 3, '2070421': 3, '2070511': 3, '2070521': 3, '2070611': 3, '2070621': 3, '2070711': 3, '2070721': 3, '2070811': 3, '2070821': 3, '2070911': 3, '2070921': 3, '2080111': 3, '2080211': 3, '2080221': 3, '2080311': 3, '2080321': 3, '2080411': 3, '2080421': 3, '2080511': 3, '2080521': 3, '2080611': 3, '2080621': 3, '2080711': 3, '2080721': 3, '2080811': 3, '2080821': 3, '2080911': 3, '2080921': 3, '2081011': 3, '2081021': 3, '2090111': 3, '2090211': 3, '2090221': 3, '2090311': 3, '2090321': 3, '2090411': 3, '2090421': 3, '2090511': 3, '2090521': 3, '2090611': 3, '2090621': 3, '2090711': 3, '2090721': 3, '2090811': 3, '2090821': 3, '2090911': 3, '2090921': 3, '2091011': 3, '2091021': 3, '2100111': 3, '2100211': 3, '2100221': 3, '2100311': 3, '2100321': 3, '2100411': 3, '2100421': 3, '2100511': 3, '2100521': 3, '2100611': 3, '2100621': 3, '2100711': 3, '2100721': 3, '2100811': 3, '2100821': 3, '2100911': 3, '2100921': 3, '2110111': 3, '2110112': 3, '2110211': 3, '2110221': 3, '2110311': 3, '2110321': 3, '2110411': 3, '2110421': 3, '2110511': 3, '2110521': 3, '2110611': 3, '2110621': 3, '2110711': 3, '2110721': 3, '2110811': 3, '2110821': 3, '2110911': 3, '2110921': 3, '2120111': 3, '2120211': 3, '2120221': 3, '2120311': 3, '2120321': 3, '2120411': 3, '2120421': 3, '2120511': 3, '2120521': 3, '2120611': 3, '2120621': 3, '2120711': 3, '2120721': 3, '2120811': 3, '2120821': 3, '2120911': 3, '2120912': 3, '2120921': 3, '2121011': 3, '2121021': 3, '3050101': 1, '3050102': 2, '3050103': 3, '4050101': 1, '4050102': 2, '4050103': 3, '7104701': 2, '7104702': 3, '7104704': 1, '7104802': 2, '7104803': 2, '7104901': 1, '7104902': 2, '7104903': 3, '7105001': 1, '7105002': 2, '7105003': 3, '7105101': 1, '7105102': 1, '7105201': 1, '7105202': 2, '7105301': 1, '7105302': 2, '7105401': 2, '7105402': 1, '7105403': 3, '7105501': 2, '7105502': 3, '7105601': 2, '7105602': 1, '7105603': 2, '7105701': 1, '7105702': 2, '7105703': 3, '7105801': 1, '7105802': 2, '7105803': 3, '7106101': 1, '7106102': 1, '7106103': 1, '7106201': 1, '7106202': 1, '7106203': 1, '7106301': 1, '7106302': 1, '7106303': 1, '7106401': 1, '7106402': 1, '7106403': 1, '7106501': 1, '7106502': 2, '7106503': 2, '7106504': 3, '7106601': 1, '7106602': 2, '7106603': 3, '8001001': 2, '8001002': 1, '8001003': 1, '8001004': 1, '8001005': 2, '9000101': 1, '9000102': 1, '9000103': 2, '9000201': 1, '9000202': 1, '9000203': 2, '9000204': 2, '9000301': 1, '9000302': 1, '9000303': 2, '9000304': 2, '9000401': 1, '9000501': 1, '9000601': 1, '9000701': 2, '9000702': 2, '9000801': 2, '9000901': 1, '9001001': 1, '9001002': 2, '9001101': 2, '9001201': 2, '9001202': 2, '9001301': 2, '9001302': 2, '9001401': 2, '9001501': 2, '9001502': 2, '9001601': 2, '9001602': 2, '9001701': 1, '9001702': 2, '9001703': 1, '9001801': 1, '9001802': 2, '9001803': 1, '9001901': 1, '9001902': 2, '9001903': 1, '9002001': 1, '9002002': 1, '9002003': 2, '9002101': 1, '9002301': 2, '9002302': 2, '9002303': 2, '9002401': 2, '9002402': 2, '9002403': 1, '9002404': 2, '9002502': 2, '9002601': 2, '9002602': 2, '9002603': 2, '9002604': 3, '9002701': 2, '9002801': 2, '9002803': 3, '9002901': 2, '9003001': 2, '9003002': 1, '9003101': 2, '9003201': 1, '9003202': 2, '9003301': 1, '9003302': 2, '9003401': 3, '9003502': 2, '9003503': 3, '9003602': 2, '9003603': 3, '9003701': 3, '9003801': 1, '9003803': 3, '9003901': 1, '9003903': 3, '9004001': 3, '9004101': 1, '9004102': 2, '9004201': 1, '9004202': 1, '9004301': 1, '9004302': 1, '9004401': 1, '9004402': 1, '9004501': 1, '9004502': 1, '9004503': 1, '9004601': 1, '9004603': 1, '9004605': 1, '9004606': 1, '9004607': 1, '9004701': 1, '9004702': 1, '9004801': 1, '9004802': 1, '9004901': 1, '9004902': 1, '9004903': 1, '9005001': 1, '9005002': 1, '9005003': 1, '9005101': 1, '9005102': 1, '9005103': 1, '9005201': 1, '9005202': 1, '9005203': 1, '9005301': 1, '9005302': 1, '9005303': 1, '9005401': 1, '9005402': 1, '9005403': 1, '9005501': 1, '9005502': 1, '9005503': 1, '9005601': 1, '9005602': 1, '9005603': 1, '9005701': 1, '9005702': 1, '9005703': 1, '9005704': 1, '9005801': 1, '9005802': 1, '9005803': 1, '9005901': 1, '9005902': 1, '9005903': 1, '9006001': 1, '9006002': 1, '9006003': 1, '9006101': 1, '9006102': 1, '9006103': 1, '9006104': 1, '9006801': 1, '9006802': 1, '9006803': 1, '9007001': 1, '9007002': 1, '9007003': 1, '9007101': 1, '9007103': 1, '9007104': 1, '9007701': 2, '9007702': 2, '9007703': 2, '9007704': 2, '9007801': 2, '9007802': 2, '9007803': 2, '9007804': 2, '9007901': 2, '9007902': 2, '9007903': 2, '9007904': 2, '9008001': 2, '9008002': 2, '9008003': 2, '9008004': 2, '9008101': 2, '9008102': 2, '9008103': 2, '9008104': 2, '9008105': 2, '9008201': 1, '9008202': 1, '9008203': 1, '9008301': 1, '9008302': 1, '9008303': 1, '9008401': 1, '9008402': 1, '9008404': 1, '9008501': 1, '9008502': 1, '9008504': 1, '9008601': 1, '9008602': 1, '9008603': 1, '9008605': 1, '9008701': 1, '9008702': 1, '9008703': 1, '9008705': 1, '9008801': 1, '9008802': 1, '9008803': 1, '9008804': 1, '9008901': 1, '9008902': 1, '9008903': 1, '9009001': 1, '9009002': 1, '9009003': 1, '9009101': 1, '9009102': 1, '9009103': 1, '9009201': 1, '9009202': 1, '9009203': 1, '9009301': 1, '9009302': 1, '9009303': 1, '9009401': 1, '9009402': 1, '9009403': 1, '9009501': 1, '9009502': 1, '9009503': 1, '9009601': 1, '9009602': 1, '9009603': 1, '9009605': 1, '9009701': 1, '9009702': 1, '9009703': 1, '9009705': 1, '9009801': 1, '9009802': 1, '9009803': 1, '9009804': 1, '9009901': 1, '9009902': 1, '9009903': 1, '9009904': 1, '9010001': 1, '9010002': 1, '9010003': 1, '9010101': 1, '9010102': 1, '9010201': 1, '9010202': 1, '9010301': 1, '9010302': 1, '9010401': 1, '9010402': 1, '9010403': 1, '9011001': 1, '9011002': 2, '9011003': 3, '9011101': 1, '9011102': 2, '9011103': 3, '9011201': 1, '9011202': 2, '9011203': 3, '9011301': 1, '9011302': 2, '9011303': 3, '9011401': 1, '9011402': 2, '9011403': 3, '9011501': 1, '9011502': 2, '9011503': 3, '9011601': 1, '9011602': 2, '9011603': 3, '9011701': 1, '9011702': 2, '9011703': 3, '9011801': 1, '9011802': 2, '9011803': 3, '9011901': 1, '9011902': 2, '9011903': 3, '9012001': 1, '9012002': 1, '9012003': 1, '9012101': 1, '9012102': 1, '9012103': 1, '9012201': 1, '9012202': 1, '9012203': 1, '9012204': 1, '9012301': 1, '9012302': 1, '9012303': 1, '9012403': 1, '9012501': 1, '9012502': 1, '9012503': 1, '9012504': 1, '9012601': 1, '9012602': 1, '9012603': 1, '9012701': 1, '9012702': 1, '9012703': 1, '9012801': 1, '9012802': 1, '9012803': 1, '9012901': 1, '9012902': 1, '9012903': 1, '9013001': 1, '9013002': 1, '9013003': 1, '9013101': 1, '9013102': 1, '9013103': 1, '9013201': 1, '9013202': 1, '9013203': 1, '9013301': 1, '9013302': 1, '9013303': 1, '9013304': 1, '9013601': 1, '9013602': 1, '9013603': 1, '9013604': 1, '9013701': 1, '9013702': 2, '9013703': 3, '9013704': 2, '9013801': 1, '9013802': 2, '9013803': 3, '9013804': 2, '9014001': 1, '9014002': 1, '9014003': 2, '9014101': 1, '9014102': 1, '9014103': 2, '9014201': 1, '9014202': 2, '9014203': 3, '9014301': 1, '9014302': 1, '9014303': 2, '9014304': 3, '9014401': 1, '9014402': 1, '9014403': 2, '9014404': 3, '9014501': 1, '9014502': 2, '9014503': 2, '9014601': 1, '9014602': 2, '9014603': 2, '9014701': 1, '9014702': 2, '9014703': 2, '9014801': 1, '9014802': 2, '9014803': 3, '9014901': 1, '9014902': 2, '9014903': 3, '9015001': 1, '9015002': 2, '9015003': 3, '9015101': 1, '9015102': 2, '9015103': 3, '9015201': 1, '9015202': 2, '9015203': 3, '9015301': 1, '9015302': 2, '9015303': 3, '9015401': 1, '9015402': 2, '9015403': 2, '9015404': 3, '9015501': 1, '9015502': 2, '9015503': 2, '9015504': 3, '9015601': 1, '9015602': 2, '9015603': 3, '9015701': 1, '9015702': 2, '9015703': 3, '9015801': 1, '9015802': 2, '9015803': 3, '9015901': 1, '9015902': 2, '9015903': 3, '9016001': 1, '9016002': 1, '9016101': 1, '9016102': 1, '9016103': 1, '9016901': 1, '9016902': 2, '9016903': 3, '9017001': 1, '9017002': 2, '9017003': 3, '9017101': 1, '9017102': 2, '9017103': 2, '9017104': 3, '9017201': 1, '9017202': 2, '9017203': 2, '9017204': 3, '9017301': 1, '9017302': 2, '9017303': 3, '9017401': 1, '9017402': 2, '9017403': 3, '9017501': 1, '9017502': 2, '9017503': 2, '9017504': 3, '9017601': 1, '9017602': 2, '9017603': 2, '9017604': 3, '9017801': 1, '9017802': 1, '9017803': 1, '9017901': 1, '9017902': 1, '9017903': 1, '9018001': 1, '9018002': 1, '9018003': 1, '9018004': 1, '9018101': 1, '9018102': 1, '9018103': 1, '9018201': 1, '9018202': 1, '9018203': 1, '9018301': 1, '9018302': 2, '9018303': 3, '9018401': 1, '9018402': 2, '9018403': 3, '9018501': 1, '9018502': 1, '9018503': 1, '9018601': 1, '9018602': 1, '9018603': 1, '9018701': 1, '9018702': 2, '9018703': 3, '9018704': 3, '9018706': 3, '9019301': 1, '9019302': 2, '9019303': 3, '9019401': 1, '9019402': 2, '9019403': 3, '9019501': 1, '9019502': 2, '9019503': 3, '9019505': 3, '9019601': 1, '9019602': 2, '9019603': 3, '9019605': 3, '9019701': 1, '9019702': 2, '9019703': 3, '9019705': 3, '9019801': 1, '9019802': 1, '9019803': 1, '9019901': 1, '9019902': 1, '9019903': 1, '9020001': 1, '9020002': 1, '9020003': 1, '9020004': 1, '9020101': 1, '9020102': 2, '9020103': 3, '9020201': 1, '9020202': 2, '9020203': 3, '9020301': 1, '9020302': 2, '9020303': 3, '9020401': 1, '9020402': 2, '9020403': 3, '9020501': 1, '9020502': 1, '9020503': 1, '9020601': 1, '9020602': 1, '9020603': 1, '9020701': 1, '9020702': 1, '9020703': 1, '9020801': 1, '9020802': 1, '9020803': 1, '9020901': 1, '9020902': 1, '9020903': 1, '9020904': 1, '9021001': 1, '9021002': 2, '9021003': 3, '9021101': 1, '9021102': 2, '9021103': 3, '9021201': 1, '9021202': 2, '9021203': 3, '9021301': 1, '9021302': 2, '9021303': 3, '9021401': 1, '9021402': 2, '9021403': 3, '9021501': 1, '9021502': 2, '9021503': 3, '9021601': 1, '9021602': 2, '9021603': 3, '9021701': 1, '9021702': 2, '9021703': 3, '9021801': 1, '9021802': 2, '9021803': 3, '9100101': 1, '9100102': 1, '9100103': 1, '9100104': 1, '9100105': 2, '9100106': 1, '9100109': 2, '9100201': 2, '9100202': 2, '9100203': 3, '9100205': 1, '9100301': 1, '9100302': 2, '9100303': 3, '9100304': 2, '9100305': 1, '9100401': 1, '9100402': 2, '9100403': 2, '9100404': 2, '9100405': 3, '9100501': 1, '9100502': 2, '9100503': 2, '9100504': 3, '9100601': 1, '9100602': 2, '9100603': 3, '9100604': 3, '9100605': 3, '9100701': 1, '9100702': 1, '9100703': 1, '9100704': 1, '9100705': 1, '9100706': 1, '9100708': 1, '9100801': 1, '9100802': 1, '9100803': 1, '9100804': 1, '9100805': 1, '9100806': 1, '9100901': 1, '9100902': 1, '9100903': 1, '9100904': 1, '9100905': 1, '9100906': 1, '9101001': 1, '9101101': 1, '9101102': 1, '9101103': 1, '9101104': 1, '9101201': 1, '9101202': 1, '9101203': 1, '9101204': 1, '9101206': 1, '9101301': 1, '9101302': 1, '9101303': 2, '9101304': 2, '9101305': 3, '9101401': 1, '9101402': 1, '9101403': 1, '9101404': 1, '9101501': 1, '9101502': 2, '9101503': 3, '9101504': 2, '9101601': 1, '9101602': 2, '9101603': 3, '9101701': 1, '9101702': 1, '9101703': 2, '9101704': 2, '9101705': 3, '9101707': 2, '9101801': 1, '9101802': 2, '9101803': 3, '9101805': 2, '9101806': 3, '9101905': 3, '9102001': 1, '9102002': 1, '9102003': 1, '9102004': 1, '9102101': 1, '9102102': 1, '9102103': 1, '9102104': 1, '9102106': 1, '9102201': 1, '9102202': 2, '9102203': 3, '9102205': 3, '9102301': 1, '9102302': 2, '9102303': 3, '9102401': 1, '9102402': 1, '9102403': 2, '9102404': 2, '9102405': 3, '9102407': 2, '9102506': 1, '9102601': 1, '9102602': 2, '9102603': 3, '9102605': 3, '9102701': 1, '9102702': 2, '9102801': 1, '9102802': 2, '9102901': 1, '9102902': 1, '9103001': 1, '9103002': 1, '9103101': 1, '9103102': 1, '9103401': 1, '9103402': 2, '9103403': 3, '9103501': 1, '9103502': 2, '9103503': 3, '9103601': 1, '9103602': 2, '9103603': 3, '9103604': 3, '9103701': 1, '9103702': 2, '9103703': 3, '9103704': 3, '9103801': 1, '9103802': 2, '9103803': 3, '9103804': 3, '9104301': 1, '9104302': 2, '9104303': 3, '9104401': 1, '9104402': 2, '9104403': 3, '9104501': 1, '9104502': 2, '9104503': 3, '9104601': 1, '9104602': 2, '9104603': 3, '9105701': 1, '9105702': 2, '9105703': 3, '9105801': 1, '9105802': 2, '9105803': 3, '9105901': 1, '9105902': 1, '9105903': 1, '9106001': 1, '9106002': 1, '9106003': 1, '9106101': 1, '9106102': 1, '9106103': 1, '9106201': 1, '9106202': 1, '9106203': 1, '9106301': 1, '9106302': 1, '9106303': 1, '9106401': 1, '9106402': 1, '9106403': 1, '9106601': 1, '9106602': 2, '9106603': 3, '9740101': 1, '9740102': 1, '9740104': 1, '9740201': 1, '9740202': 1, '9740301': 1, '9740302': 1, '9740303': 1, '9740401': 1, '9740402': 1, '9740403': 1, '9740501': 1, '9740502': 1, '9740503': 1, '9740504': 1, '9740505': 1, '9740506': 1, '9740601': 1, '9740602': 1, '9740701': 1, '9740702': 1, '9740703': 1, '9740801': 1, '9740802': 1, '9740803': 1, '9740901': 1, '9740902': 1, '9740903': 1, '9741001': 1, '9741002': 1, '9741003': 1, '9750101': 1, '9750102': 1, '9750103': 1, '9750201': 1, '9750202': 1, '9750203': 1, '9750301': 1, '9750302': 1, '9750303': 1, '9750401': 1, '9750402': 1, '9750403': 1, '9750501': 1, '9750502': 1, '9750503': 1, '9750601': 1, '9750602': 1, '9750603': 1, '9750701': 1, '9750702': 1, '9750703': 1, '9900101': 1, '9900102': 1, '9900103': 1, '9900201': 1, '9900202': 1, '9900203': 1, '9900301': 1, '9900302': 1, '9900303': 1, '9900401': 1, '9900501': 1, '9900601': 1, '9900701': 1, '9900801': 1, '9900901': 1, '9901001': 1, '9901101': 1, '9901201': 1, '9901301': 1, '9901401': 1, '9901501': 1, '9901601': 1, '9901701': 1, '9901801': 1, '9901802': 1, '9901901': 1, '9902001': 1, '9902101': 1, '9902201': 1, '9902301': 1, '9902401': 1, '9902501': 1, '9902601': 1, '40000101': 1, '40000102': 2, '40000103': 3, '40000201': 1, '40000202': 2, '40000203': 3, '40000301': 1, '40000302': 2, '40000303': 3, '40000306': 3, '40000307': 3, '40000501': 1, '40000502': 3, '40000601': 1, '40000602': 1, '40000603': 2, '40000604': 3, '40000605': 2, '40000701': 1, '40000702': 2, '40000703': 3, '40000705': 3, '40000802': 1, '40000803': 2, '40000804': 3, '40000901': 1, '40000902': 1, '40000903': 2, '40000904': 3, '40000905': 2, '40000908': 3, '40000909': 3, '40000910': 3, '40001001': 1, '40001002': 2, '40001003': 2, '40001004': 2, '40001005': 1, '40001006': 2, '40001007': 3, '40001008': 2, '40001101': 1, '40001102': 2, '40001103': 1, '40001104': 2, '40001107': 3, '40001201': 3, '40001202': 3, '40001203': 3, '40001204': 3, '40001205': 3, '40001206': 3, '40001207': 3, '40001208': 3, '40001209': 3, '40001301': 1, '40001302': 2, '40001303': 3, '40001304': 3, '40001305': 3, '40001306': 2, '40001501': 1, '40001502': 1, '40001503': 2, '40001504': 2, '40001505': 3, '40001506': 3, '40003701': 1, '40003702': 1, '40003703': 2, '40003704': 2, '40003705': 3, '40003801': 1, '40003802': 2, '40003803': 3, '40003804': 3, '40003805': 2, '40003901': 3, '40004001': 1, '40004002': 2, '40004004': 3, '40004101': 1, '40004102': 2, '40004103': 1, '40004104': 2, '40004105': 3, '40004106': 3, '40004107': 3}

def _inspect_clip(cd,ident,stage,slot,store=None):
    if transfer.external(ident):
        src=transfer.imported(store,ident)
        transfer.frames(src,slot)
        return dict(identity=ident,stage=stage,form=0,model=transfer.model_name(ident),slot=slot,timeline=transfer.title(slot),
                    sha256=src.digest,preferredCache=True,linked=False,external=0,extension=None)
    
    extra=extensions().get((ident,stage,slot))
    model,form=index()['phases'][ident][stage-1]
    expected=source_options(ident,stage)[slot][0]
    if model in transfer.SD_ROOTS or (stage==1 and ident==model and model in transfer.EXTRA and slot in transfer.EXTRA[model][1]):
        src=transfer.imported(store,model)
        transfer.frames(src,slot,expected)
        transfer.validate(src)
        return dict(identity=ident,stage=stage,form=form,model=model,slot=slot,timeline=expected,
                    sha256=src.digest,preferredCache=True,linked=False,external=len(src.deps),extension=None)
    linked=None
    if extra:
        ref=references()['skills'][extra[0]]
        if ref.get('animator'):raise ValueError('ANIMATOR_STATE')
        if ref.get('linked'):linked=ident
        m,asset,paths,catalog,t=cd.reference_source(dict(identity=ident,stage=stage,slot=slot,reference=extra[0]))
        if (m,t)!=(model,expected):raise ValueError('SOURCE_CHANGED')
    else:asset,paths,catalog=cd.candidates(model)
    if len(paths)!=1:raise ValueError('AMBIGUOUS_RESOURCE')
    if slot in primary_cuts(ident,stage):
        check(paths[0][3]==PRIMARY_CUTS[model]['digest'],'RESOURCE_CHANGED')
    deps=cd.dependencies_for(model,slot,asset,paths,bool(extra))
    detail,part=map(int,slot.split('/'))
    reader=cd.ps.unity()
    cd.ps.resource_catalog._ensure_unity_config(reader)
    scripts=cd.ps.script_types.shared(asset)
    _,extracted=cd._scene(asset,paths[0],model,deps,linked,detail,reader,scripts)
    matches=[]
    matched_owner=None
    for owner in extracted['variants']:
        for motion in owner['motions']:
            if motion['detail']!=detail:continue
            for piece in motion['parts']:
                if piece['index']!=part or piece.get('name')!=expected:continue
                if linked:
                    actor=ref['actor'][slot]
                    if piece['actor_path']!=[actor[0]] or owner['body_binding']['actorLayerPath']!=actor[1]:
                        raise ValueError('WRONG_LINKED_ACTOR')
                # A repeated motion row can point at the very same Timeline.
                if owner is matched_owner and piece.get('ref') and piece==matches[-1]:continue
                matches.append(piece)
                matched_owner=owner
    if len(matches)!=1:raise ValueError('UNRESOLVED_TIMELINE')
    if cd.fingerprint(asset/paths[0][0])!=paths[0][3]:raise ValueError('RESOURCE_CHANGED')
    return dict(identity=ident,stage=stage,form=form,model=model,slot=slot,timeline=expected,
                sha256=paths[0][3],preferredCache=bool(catalog),linked=bool(linked),external=len(deps),
                extension=extra[0] if extra else None)


def _h(raw):return hashlib.sha256(raw).digest()

def _copy_hash(uid,item):
    # A canonical single-copy profile. A different saved appearance does not
    # invalidate this one. For a single copy this agrees with AP118's revision.
    doc=dict(schema=1,index=INDEX_SHA,copies={uid:item})
    return _h(json.dumps(doc,ensure_ascii=False,sort_keys=True,indent=1).encode())

def _field(s,n):
    raw=s.encode()
    check(s.isprintable() and 0<len(raw)<n and not set(s).intersection('/\\:'),'INVALID_LABEL')
    return raw.ljust(n,b'\0')

def _pack_clip(c,r,base=None):
    check(all(c[k]==r[k] for k in ('identity','stage','slot','timeline')) and
          ((transfer.model_name(c['identity']),0) if transfer.external(c['identity']) else
           tuple(index()['phases'][c['identity']][c['stage']-1]))==(r['model'],r['form']),'SOURCE_CHANGED')
    d,n=map(int,r['slot'].split('/'))
    # Only these pinned solo clips resolve to a verified actor in linked_actor.
    from split_slots import WINDOWS
    solo=(base and base!='11116' and r['identity']=='11116' and r['stage']==1
          and d==12 and n<3 and r['sha256']==WINDOWS['11116'][0])
    check((7<=d<=16 or 24<=d<=34) and 0<=n<128 and 0<=r['form']<128 and
          1<=r['stage']<=99 and (not r['linked'] or c['origin']=='original' or solo),'UNSUPPORTED_CLIP')
    check(re.fullmatch('[0-9a-f]{64}',r['sha256']) and int(r['sha256'],16),'SOURCE_CHANGED')
    keys=['identity','stage','form','model','slot','timeline','sha256','extension','external','linked']
    ref=_h(json.dumps([r[k] for k in keys],ensure_ascii=False,separators=(',',':')).encode())
    raw=struct.pack('<4I32s32sI',d,n,r['stage'],r['form'],bytes.fromhex(r['sha256']),ref,int(c['origin']=='choice'))
    origin=(_field(r['identity'],128)+_field(r['model'],192)+_field(r['timeline'],256)+
            struct.pack('<II',int(r['extension'] or 0),r['external']))
    return raw,origin

def _table_root(store,uid):
    check(type(uid)is str and re.fullmatch('copy_[a-f0-9]{32}',uid) and int(uid[5:],16))
    root=store.root.resolve()
    dest=root/'MotionTables'/uid
    check(dest.resolve()==dest,'动作表目录异常')
    return dest

# Pinned local declarations omitted by the legacy display catalogue.
_declared_tiers = {
    ('10516', '1051602', 8, 3): 2,
    ('11018', '1101802', 8, 3): 2,
    ('10516', '1051601', 7, 2): 1,
    ('10516', '1051603', 9, 4): 3,
    ('10516', '1051605', 10, 5): 3,
    ('11018', '1101801', 7, 2): 1,
    ('11018', '1101803', 9, 3): 3,
    ('11018', '1101805', 13, 1): 3,
    ('11018', '1101806', 14, 3): 3,
}

def _table_components(verify=False):
    base=Path(__file__).resolve().parents[1]
    raw=(base/'compatibility.json').read_bytes()
    core='7f74e07187047f10a7472a5cd3651afce7e19e11bcc94e2122926a01e3afd766'
    if verify:
        meta=json.loads(raw)
        check(meta['version']==WORKBENCH_VERSION and meta['protocol']==75 and
              meta['dll']=='SinnersNative-v64.dll' and sha((base/meta['dll']).read_bytes())==core,
              '工作台与核心版本不符')
        for name in ('guard_bridge.py','guard_api.py','guard_catalog.json','guard_rules.py','guard_copy.py','defense_selector.py','coin_actions.py','coin_battle.py','split_slots.py','coin_timeline.py','coin_fxclone.py','paired_tracks.py','coin_linked.py','coin_transfer.py','coin_rig.py','coin_spine.py','mod_materials.py','data/coin_sources.json','coin_install.py','coin_hot.py','coin_follow.py','follow_pins.py','coin_partner.py','fx/sprite_sequence.py','battle_binding.py','coin_demo.py','data/coin_index.json','data/coin_names.json',
                     'data/coin_refs.json','data/parent_child_skill_bindings.json','data/appearance_pairs.json'):
            key='Workbench/'+name
            check(sha((base/key).read_bytes())==meta['package_files'][key],'工作台动作目录已变化，请检查安装')
    return bytes.fromhex(core)+_h(raw+b'\0'+_resource_override_signature())

def _table_key(uid,item):
    return bytes.fromhex(uid[5:])+_copy_hash(uid,item)+_h(item['identity'].encode())

def _compile_table(uid,item,components,resolve,*,store=None):
    from guard_bridge import table_binding,SINGLE_COIN_GROUPS
    base=item['identity']
    groups=[group_skills(base,i+1) for i in range(len(index()['phases'][base]))]
    links=linked_groups(base,groups)
    check(links is not None,'没有可核实的技能对应表')
    candidates={};seen={};entries={}
    for key in sorted(item['rules']):
        n,sid=key.split('|');n=int(n)
        info=links[n-1][sid]
        spec=uniform_spec(base,n,sid)
        if spec and not uniform_choice(spec,item['rules'][key]):
            entries[key]=dict(reason='本招没有独立币序，所有片段须选择同一兼容动作')
            continue
        locked=FORM_ROUTES.get(index()['phases'][base][n-1][0],{}).get('retained',())
        window=form_routes(base,n).get(sid,{}).get('windowSlot')
        if locked and any(v and (v in locked or (dest in locked and
                          (dest!=window or ('|' not in v and v not in groups[n-1][sid]['compatible'][j]))))
                          for j,(dest,v) in enumerate(zip(groups[n-1][sid]['slots'],item['rules'][key]))):
            entries[key]=dict(reason='连续演出不能用作来源，攻击区间请改用核对通过的同形态动作')
            continue
        if any(unchanged_slice(base,n,dest,v) for dest,v in zip(groups[n-1][sid]['slots'],item['rules'][key])):
            entries[key]=dict(reason='所选片段与本币身体动作相同，请重置或换段')
            continue
        if base in BRANCHES and any(v and branch_locked(base,n,slot) and
                                     (not paired_tail(base,n,sid,slot) or not tail_choice(base,n,sid,v)) for slot,v in
                                     zip(groups[n-1][sid]['slots'],item['rules'][key])):
            entries[key]=dict(reason='第三币请选末两段都可用的动作，第四段不能单独应用')
            continue
        defense=None
        if not info['matches'] and groups[n-1][sid]['kind']=='segments':
            defense=table_binding(base,n,sid)
            if defense and (base,n,sid) in SINGLE_COIN_GROUPS:
                choices=item['rules'][key]
                if not (defense[3]==1 and len(choices)==SINGLE_COIN_GROUPS[base,n,sid]
                        and choices[0] and len(set(choices))==1 and '|' not in choices[0]):
                    entries[key]=dict(reason='一枚守备币包含多段演出，请在守备面板统一选择同形态动作')
                    continue
        if not defense and (not info['matches'] or info['issues']):
            entries[key]=dict(reason='、'.join(info['issues']) or '缺少对应技能')
            continue
        batch=[defense] if defense else []
        for pair in info['matches']:
            owner=pair['owner'];src=pair['skill']
            action=index()['people'][owner]['skills'][src]['detail']
            count=pair['count']
            tier=_attack_tiers.get(src)
            if tier is None:
                tier=_declared_tiers.get((owner,src,action,count))
            if not tier or not 1<=count<=128 or not 1<=action<128 or not 1<=n<=99:
                entries[key]=dict(reason='缺少明确的攻击阶或币序');break
            batch.append((int(owner),int(src),tier,count,action,n))
        if key in entries:continue
        candidates[key]=batch
        for owner,skill,_,_,_,stage in batch:
            which=(owner,skill,stage)
            if which in seen:
                entries[key]=dict(reason='同一原招有多个指定')
                entries[seen[which]]=dict(reason='同一原招有多个指定')
            seen[which]=key
    routes=[];clips=[];origins=[];memo={}
    for key,batch in candidates.items():
        if key in entries:continue
        stage,sid=key.split('|');seq=resolve_copy(item,int(stage),sid)
        check(len(routes)+len(batch)<=128,'副本对应的技能超过 128 招，请拆分副本')
        pieces=[];fallback=False
        try:
            for i,c in enumerate(seq,1):
                check(c['coin']==i)
                address=(c['identity'],c['stage'],c['slot'])
                source,number,slot=address
                borrowed=False
                if not transfer.external(source):
                    model,form=index()['phases'][source][number-1]
                    borrowed=model.startswith('story_') and [model,form]!=list(index()['phases'][base][int(stage)-1])
                cache_key=(address,borrowed)
                if cache_key not in memo:
                    # A Timeline can exist without a body that can be borrowed.
                    if borrowed and model not in transfer.SD_ROOTS and not (number==1 and source==model and model in transfer.EXTRA and slot in transfer.EXTRA[model][1]):
                        src=transfer.imported(store,model)
                        transfer.frames(src,slot,c['timeline'])
                        transfer.validate(src)
                    memo[cache_key]=resolve(*address)
                ref=memo[cache_key]
                pieces.append(_pack_clip(c,ref,base))
                fallback|=not ref['preferredCache']
        except (OSError,ValueError,KeyError,LookupError) as exc:
            reason=str(exc) if isinstance(exc,transfer.MissingBody) else {'LINKED':'联动轨道尚未支持','ANIMATOR_STATE':'缺少时间线片段',
                    'AMBIGUOUS_RESOURCE':'来源文件不唯一','SOURCE_CHANGED':'来源发生变化',
                    'UNSUPPORTED_CLIP':'不支持该攻击片段','RESOURCE_CHANGED':'来源发生变化',
                    'UNRESOLVED_TIMELINE':'未核实到唯一时间线'}.get(str(exc),'未能确认本地动作来源')
            entries[key]=dict(reason='第 '+str(i)+' 币 · '+reason)
            continue
        # Protocol 75 stores the user's choice once per logical coin. A whole
        # move assigns the same choice to both, but has one physical write.
        whole=groups[int(stage)-1][sid].get('whole',False)
        if whole:
            check(len(pieces)==1 and len(batch)==1 and batch[0][3]==2 and seq[0]['origin']=='choice',
                  '整招只接受一个动作')
            pieces=pieces*2
        spec=uniform_spec(base,int(stage),sid)
        if spec:
            expected=spec.get('owners') or {spec['skill']:spec['count']}
            check([(str(row[1]),row[3])for row in batch]==list(expected.items()) and len(pieces)==len(spec['slots']) and
                  all(v==pieces[0]for v in pieces) and all(c['origin']=='choice'for c in seq),'整招动作来源不一致')
        paired_form=groups[int(stage)-1][sid].get('formOwners')
        if paired_form:
            check([str(row[1]) for row in batch]==paired_form and all(row[3]==len(pieces) for row in batch),
                  '共用形态的技能编号或币数不一致')
        if (base,int(stage),sid) in SINGLE_COIN_GROUPS:
            check(len(batch)==1 and batch[0][3]==1 and len(pieces)==SINGLE_COIN_GROUPS[base,int(stage),sid]
                  and all(v==pieces[0] for v in pieces) and all(c['origin']=='choice' for c in seq),
                  '守备片段来源不一致')
            pieces=pieces[:1]
        for route in batch:
            if spec:pieces=[pieces[0]]*route[3]
            check(len(pieces)==route[3],'技能币数已变化')
            routes.append(struct.pack('<7I',*route,len(clips)))
            for raw,origin in pieces:
                clips.append(raw);origins.append(origin)
        entries[key]=dict(count=sum(spec['owners'].values()) if spec and 'owners' in spec else len(pieces),fallback=fallback)
        if whole:entries[key]['whole']=True
    check(len(entries)==len(item['rules']))
    included=sum('count' in e for e in entries.values())
    total=len(entries)
    state='none' if not included else 'ready' if included==total else 'partial'
    message='收录 '+str(included)+'/'+str(total)+' 招'
    if included<total:message+='，未收录原因见已改招式'
    if any(e.get('fallback') for e in entries.values()):message+='，含备用缓存'
    report=dict(state=state,total=total,included=included,entries=entries,message=message)
    tag=_table_key(uid,item)
    blob=(struct.pack('<8sIII',b'MSCOIN01',75,len(routes),len(clips))+tag+components+
          b''.join(routes)+b''.join(clips)+b''.join(origins)) if routes else b''
    return report,blob,_h(blob)+components+tag

def _table_read(folder,name,limit):
    path=folder/name
    check(path.resolve()==path and path.stat().st_size<=limit)
    return path.read_bytes()

def _table_slot(value):
    return (type(value)is int and value in (0,1)) or (type(value)is str and re.fullmatch(r'repair-[0-9a-f]{32}',value))

def _table_status(store,uid,item,expected=None):
    if not uid:return None
    try:
        root=_table_root(store,uid)
        if not (root/'current.json').exists():return None
        pointer=_table_read(root,'current.json',1024)
        if expected is not None:check(pointer==expected)
        commit=json.loads(pointer)
        slot=commit['slot']
        check(_table_slot(slot))
        folder=root/str(slot)
        pin=_table_read(folder,'actions.pin',176)
        summary=_table_read(folder,'summary.json',1024*1024)
        check(len(pin)==176 and sha(pin+summary)==commit['sha256'])
        if pin[32:]!=_table_components()+_table_key(uid,item):
            return dict(state='stale',message='副本或组件已变化，请重新生成')
        result=json.loads(summary)
        check(result['state'] in ('none','partial','ready') and set(result['entries'])==set(item['rules']))
        valid=0
        for k,e in result['entries'].items():
            if 'reason' in e:check(type(e['reason'])is str)
            else:
                stage,sid=k.split('|')
                whole=group_skills(item['identity'],int(stage))[sid].get('whole',False)
                uniform=uniform_spec(item['identity'],int(stage),sid)
                expected_count=(sum(uniform['owners'].values()) if uniform and 'owners' in uniform else
                                uniform['count'] if uniform else 2 if whole else len(item['rules'][k]))
                from guard_bridge import SINGLE_COIN_GROUPS
                repeat=SINGLE_COIN_GROUPS.get((item['identity'],int(stage),sid))
                if repeat:
                    choices=item['rules'][k]
                    check(len(choices)==repeat and choices[0] and len(set(choices))==1 and '|' not in choices[0])
                    expected_count=1
                check(e.get('whole',False) is whole and e['count']==expected_count
                      and type(e['fallback'])is bool)
                valid+=1
        check(result['total']==len(item['rules']) and result['included']==valid and type(result['message'])is str)
        blob=_table_read(folder,'actions.mst',12*1024*1024)
        check(_h(blob)==pin[:32] and bool(blob)==bool(valid))
        if blob:
            magic,proto,n,c=struct.unpack_from('<8sIII',blob)
            check(magic==b'MSCOIN01' and proto==75 and 1<=n<=128 and 1<=c<=16384)
            check(len(blob)==164+28*n+668*c and blob[20:164]==pin[96:]+pin[32:96])
        check(_table_read(root,'current.json',1024)==pointer)
        return result
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError,struct.error):
        return dict(state='damaged',message='动作表不完整，请重新生成')

def _commit_table(store,uid,result):
    report,blob,pin=result
    root=_table_root(store,uid)
    pointer=root/'current.json'
    check(pointer.resolve()==pointer)
    try:previous=_table_read(root,'current.json',1024)
    except FileNotFoundError:
        previous=None
    except OSError as exc:
        raise ValueError('当前动作表正被占用或不可读，未写入，请稍后重试') from exc
    old=None
    if previous is not None:
        try:
            meta=json.loads(previous)
            check(_table_slot(meta['slot']) and type(meta['sha256'])is str and re.fullmatch('[0-9a-f]{64}',meta['sha256']))
            old=meta['slot']
        except (ValueError,TypeError,KeyError):
            # Readable malformed pointers cannot designate a valid slot.
            # Preserve these bytes before rebuilding the derived cache.
            backup=root/('damaged-'+sha(previous)+'.json')
            check(backup.resolve()==backup)
            if not backup.exists():put(backup,previous)
            check(backup.read_bytes()==previous,'无法备份损坏的动作表索引')
    slot=1 if old==0 else 0
    if old is None and (previous is not None or (root/'0').exists() or (root/'1').exists()):
        from uuid import uuid4
        slot='repair-'+uuid4().hex
    folder=root/str(slot)
    check(folder.resolve()==folder,'动作表目录异常')
    folder.mkdir(parents=True,exist_ok=True)
    summary=json.dumps(report,ensure_ascii=False,sort_keys=True).encode()
    for name,b in [('actions.mst',blob),('actions.pin',pin),('summary.json',summary)]:
        path=folder/name
        check(path.resolve()==path)
        put(path,b)
        check(path.read_bytes()==b,'写入动作表失败，已保留上一版')
    expected=json.dumps(dict(slot=slot,sha256=sha(pin+summary))).encode()
    try:current=_table_read(root,'current.json',1024)
    except FileNotFoundError:current=None
    check(current==previous,'核对期间动作表发生变化，请重新打开')
    try:put(pointer,expected)
    except OSError as exc:
        # os.replace can succeed before temporary-file cleanup reports an error.
        # A matching overview alone cannot prove the new file was committed.
        try:actual=_table_read(root,'current.json',1024)
        except OSError:raise ValueError('无法确认动作表写入结果，请重新打开副本') from exc
        if actual!=expected:raise
        return expected,'写入时出现异常，已重新核对保存结果'
    return expected,''

def _prepare_table(store,body):
    check(set(body)=={'op','identity','uid','revision'})
    uid=body['uid']
    _table_root(store,uid)
    profile=store.root/COPIES
    with store.lock:
        rev,doc=read_copies(profile)
        item=doc['copies'].get(uid)
        check(rev==body['revision'] and item and item['identity']==body['identity'],'副本已变化，请重新打开')
        check(item['rules'],'请先保存至少一招')
    import coin_demo as cd
    check(cd._lock.acquire(False),'正在读取其他动作，请稍后重试')
    try:
        components=_table_components(True)
        result=_compile_table(uid,item,components,lambda *args:_inspect_clip(cd,*args,store=store),store=store)
        with store.lock:
            check(read_copies(profile)[0]==rev and _table_components(True)==components,'核对期间方案已变，请重新生成')
            expected,warning=_commit_table(store,uid,result)
            status=_table_status(store,uid,item,expected)
            if status!=result[0]:
                status=_table_status(store,uid,item,expected)
                warning='首次读回未确认，已重新核对保存结果'
            check(status==result[0],'无法确认动作表写入结果，请重新打开副本')
        return dict(revision=rev,table=status,warning=warning)
    finally:
        try:cd._forget()
        finally:cd._lock.release()


def aliased_slots(model):
    # Slots with a second physical reference are never a two-skill-only pair.
    aliased=set()
    for key,others in names().get(model,{}).get('shared',{}).items():
        if others:aliased.update([key,*others])
    return aliased

@lru_cache(96)
def paired_skills(identity,stage):
    """Same model, same form and same physical slots in two known skill orders."""
    db=index()
    model,form=db['phases'][identity][stage-1]
    if form or identity not in db['people']:return {}
    groups=group_skills(identity,stage)
    catalog=db['people'][identity]['skills']
    aliased=aliased_slots(model)
    owners={}
    valid=set()
    for sid,entry in groups.items():
        for pos,slot in enumerate(entry['slots']):
            owners.setdefault(slot,[]).append((sid,pos))
        skill=catalog.get(sid)
        if skill and entry['kind']=='skill' and not entry.get('alternate') and (
                entry['slots']==[str(skill['detail'])+'/'+str(j-1) for j in skill['parts']]):
            valid.add(sid)
    pairs={}
    for slot,refs in owners.items():
        if (slot in aliased and identity!='10611') or len(refs)!=2:continue
        (left,i),(right,j)=refs
        if left==right or i!=j or {left,right}-valid:continue
        for src,dst in ((left,right),(right,left)):
            pairs.setdefault(src,{}).setdefault(dst,[]).append(i)
    return {sid:dict(peer=peer,positions=sorted(pos)) for sid,links in pairs.items()
            for peer,pos in links.items() if len(links)==len(pairs[peer])==1}

# Two different slots can refer to the same Timeline. Only admit pairs for
# which both skill ordinals and the stock Timeline/body identifiers were checked.
TRACK_PAIRS={'10108': ('324cb1f0a55add2c73d45cf6ae6684a8d7cc1a33b2469da19171b155c6f61b46',
           [('1010801', 1, '7/1', '1010802', 1, '8/1', -2536491498635530055, 7174111654387577017)]),
 '10303': ('e286585366aec7de2956623f2fcf96b3d3cd82ae2f1da02e99eba21f4f707c44',
           [('1030301', 0, '7/0', '1030302', 0, '8/0', -3669135835697519130, 7103115841558341094)]),
 '10504': ('cbf12bb4dc5a00c600c3e63cc640405cfb07e98ed217f0eaa89e4c3a9f0c1c1d',
           [('1050401', 1, '7/1', '1050402', 0, '8/0', 9045195066355629277, 3533226673478253789)]),
 '10606': ('dd0f085f1a653acf0ec483c4ba2b00ba7707316d94713ae48ce1234fdf351a7d',
           [('1060601', 0, '7/0', '1060601', 1, '7/1', -7826652357991449545, -5013253048586388425)]),
 '10607': ('6d33e1bd2397a07057fbde952c0d092bb1d5ebb8e499d9eced8fbf70904cd7ba',
           [('1060701', 0, '7/0', '1060702', 0, '8/0', -5326211714229153719, -1207668200533274551),
            ('1060701', 1, '7/1', '1060702', 1, '8/1', -7894963600193667851, -4254353200462086923)]),
 '10703': ('3c64ae1d28a6f249b237012c8dfae854d0907a061e0ad097e132fb0f52417967',
           [('1070301', 0, '7/0', '1070301', 1, '7/1', -5915114993876628355, 4468633750286339197),
            ('1070301', 2, '7/2', '1070302', 3, '8/3', 2040853463520195586, 4491352605451301890),
            ('1070302', 1, '8/1', '1070302', 2, '8/2', 5816901812501827952, 769871151843004784)]),
 '10802': ('58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38',
           [('1080203', 1, '9/1', '1080203', 2, '9/2', -4072638600778720729, -3916977014750160345)]),
 '10804': ('58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38',
           [('1080402', 0, '8/0', '1080403', 0, '9/0', 6401993411894492472, -1240706498495726280)]),
 '10901': ('6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68',
           [('1090103', 0, '9/0', '1090103', 2, '9/2', -4889473973707130872, -4151123823539963896)])}
TRACK_PAIRS.update({'10904': ('6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68',
           [('g7', 0, '7/0', '1090402', 0, '8/0', -1040848646941837366, 2582006271596230602)])})

# Separate motion addresses only. The pinned older prefabs have a single
# local director with no serialized scene bindings. Keep it unchanged.
EMPTY_DIRECTORS={
    '10303':7358841903912481865, '10504':-7010028916844708370,
    '10606':-3990451568885017665, '10703':8365067665704097844,
    '10802':-1765353232979602707, '10804':-4362777652228955792,
    '10901':-3009641795719498105, '10904':7352012971247691283,
}
INDEPENDENT_TRACKS={'10108':{'7/1','8/1'},'10607':{'7/0','7/1','8/0','8/1'},
    '10303':{'7/0','8/0'}, '10504':{'7/1','8/0'}, '10606':{'7/0','7/1'},
    '10703':{'7/0','7/1','7/2','8/1','8/2','8/3'}, '10802':{'9/1','9/2'},
    '10804':{'8/0','9/0'}, '10901':{'9/0','9/2'}, '10904':{'7/0','8/0'}}

def track_links(identity,stage):
    if stage!=1 or identity not in TRACK_PAIRS:return {}
    groups=group_skills(identity,stage)
    links={}
    for left,i,x,right,j,y,_,_ in TRACK_PAIRS[identity][1]:
        for sid,pos,slot,peer,other in ((left,i,x,right,j),(right,j,y,left,i)):
            entry=groups[sid]
            whole=(entry.get('whole') and pos==0 and identity in WHOLE_TRACKS and
                   WHOLE_TRACKS[identity][0]==entry.get('skillId') and slot=='7/0')
            check((entry['kind']=='skill' or whole) and entry['slots'][pos]==slot and
                  sum(v['slots'].count(slot) for v in groups.values())==1,'共用动作币序已变化')
            side=links.setdefault(sid,{})
            check(pos not in side and (sid!=peer or pos!=other),'重复的共用动作币位')
            side[pos]=dict(peer=peer,position=other)
            if slot in INDEPENDENT_TRACKS.get(identity,()):
                check(groups[peer]['slots'][other] in INDEPENDENT_TRACKS[identity],
                      '独立币位与配对技能不符')
                side[pos]['independent']=True
    return links

def sync_pair(identity,stage,skill):
    pair=paired_skills(identity,stage).get(skill)
    if pair:return pair
    cross={i:r for i,r in track_links(identity,stage).get(skill,{}).items() if r['peer']!=skill}
    if not cross:return None
    peers={r['peer'] for r in cross.values()}
    destinations={i:r['position'] for i,r in cross.items()}
    check(len(peers)==1 and len(set(destinations.values()))==len(cross),'共用币目标不唯一')
    return dict(peer=next(iter(peers)),positions=sorted(cross),destinations=destinations)

def sync_paired(item,stage,skill,slots,peer):
    identity=item['identity']
    pair=sync_pair(identity,stage,skill)
    check(pair and type(peer)is str and peer==pair['peer'],'共用技能已变化，请重新选择')
    prefix=str(stage)+'|'
    old=item['rules'].get(prefix+skill,[None]*len(slots))
    count=len(group_skills(identity,stage)[peer]['slots'])
    other=list(item['rules'].get(prefix+peer,[None]*count))
    changed=False
    for i in pair['positions']:
        # A blank untouched coin must never erase the other skill's draft.
        j=pair.get('destinations',{}).get(i,i)
        if (slots[i] or old[i]) and other[j]!=slots[i]:
            check(slots[i]!=group_skills(identity,stage)[peer]['slots'][j],'已是共用的原动作，请恢复原动作')
            other[j]=slots[i]
            changed=True
    check(changed,'没有需要同步的硬币')
    other=group_rule(identity,stage,peer,other)
    if any(other):item['rules'][prefix+peer]=other
    else:item['rules'].pop(prefix+peer,None)

def target_skills(identity, groups):
    """Use the wearer's coin order, never the number of clips in the source."""
    catalog=index()['people'].get(identity)
    if not catalog:return {}
    out={}
    for sid,skill in catalog['skills'].items():
        alias='g'+str(skill['detail'])
        key=alias if groups[0].get(alias,{}).get('skillId')==sid else sid
        shared=groups[0].get(alias,{})
        if sid in shared.get('sharedOwners',{}):
            out[sid]=dict(skillId=sid,name=skill['name'],count=len(skill['parts']),stage=1,shared=[],
                          groupKey=alias,uniformSources=shared['uniformSources'],segmentCount=len(shared['slots']),
                          sharedOwners=shared['sharedOwners'])
            continue
        pin=uniform_spec(identity,1,key)
        if pin:
            out[key]=dict(skillId=sid,name=skill['name'],count=pin['count'],stage=1,shared=[],
                          uniformSources=pin['uniform'],segmentCount=len(pin['slots']))
            continue
        if groups[0].get(key,{}).get('whole'):
            out[key]=dict(skillId=sid,name=skill['name'],count=len(skill['parts']),stage=1,shared=[],whole=True)
            continue
        offset=0 if key==alias else 1
        order=[str(skill['detail'])+'/'+str(part-offset) for part in skill['parts']]
        found=[n for n,g in enumerate(groups,1) if key in g and
               g[key]['kind']=='skill' and g[key].get('skillId',sid)==sid and g[key]['slots']==order]
        n=found[0] if len(found)==1 else None
        shared=[]
        if n:
            other={slot for k,g in groups[n-1].items() if k!=key for slot in g['slots']}
            model=index()['phases'][identity][n-1][0]
            import split_slots
            other.update(v for v in aliased_slots(model) if not split_slots.pinned(identity,n,v))
            shared=[i for i,s in enumerate(order,1) if s in other or order.count(s)>1]
        out[key]=dict(skillId=sid,name=skill['name'],count=len(order),stage=n,shared=shared)
    # Stage-local group keys keep existing copies intact.
    for n,group in enumerate(groups,1):
        for key,row in group.items():
            if not row.get('alternate'):continue
            shared_key=any(key in g for g in groups if g is not group)
            if shared_key:
                check(row.get('prelude') and key in out and out[key]['stage']==1
                      and groups[0][key].get('prelude'),'形态动作组重复')
            else:check(key not in out,'形态动作组重复')
            # Keep the old stage-local copy key. Only supersede the placeholder
            # when the skill has no primary route. Mapped primary skills stay.
            sid=row['skillId']
            secondary_only=sid in out and out[sid]['stage'] is None
            if secondary_only:
                check(out[sid]['count']==len(row['slots']),'形态硬币数与技能不符')
                del out[sid]
            # Only the menu needs a distinct key. File and API keys stay (stage, group).
            menu=sid if shared_key else key
            check(menu not in out and (not shared_key or secondary_only),'形态技能编号重复')
            out[menu]=dict(skillId=sid,name=row['name'],count=len(row['slots']),
                           stage=n,shared=[],alternate=True)
            if row.get('formOwners'):
                out[menu]['formOwners']=row['formOwners']
                out[menu]['name']=row['name']
            if shared_key:out[menu]['groupKey']=key
            if secondary_only:out[menu]['formOnly']=True
    return out

def shared_skill(source,target,n,key):
    if source==target:return key
    groups=group_skills(target,n)
    row=group_skills(source,n)[key]
    if row['kind']=='skill':
        def detail(owner,k,g):
            sid=g.get('skillId',k)
            return index()['people'].get(owner,{}).get('skills',{}).get(sid,{}).get('detail')
        motion=detail(source,key,row)
        matches=[k for k,g in groups.items() if motion is not None and g['kind']=='skill' and detail(target,k,g)==motion]
        if key.startswith(source) and target+key[len(source):] in matches:return target+key[len(source):]
        if len(matches)==1:return matches[0]
    elif key in groups and groups[key]['kind']==row['kind']:return key
    raise ValueError('当前人格没有唯一对应的技能（'+key+'），请切换到原人格 '+source+' 后导入')


def shared_copy(store,data,target,doc):
    check(type(data)is dict and set(data)=={'format','identity','name','rules'} and data['format']=='MOS.skill-copy/1',
          '请选择由「导出方案」生成的方案文件')
    source=data['identity']
    check(type(source)is str and source in index()['phases'],'方案来源外观不存在，请核对工作台版本')
    name=copy_name(data['name'])
    used={v['name'].casefold() for v in doc['copies'].values()}|{v.casefold() for v in doc.get('aliases',{}).values()}
    used.update(v['name'].casefold() for v in doc.get('conflicts',{}).values())
    title=name
    i=1
    while title.casefold() in used:
        i+=1
        suffix='（'+str(i)+'）'
        title=name[:48-len(suffix)].rstrip()+suffix
    check(type(data['rules'])is dict and data['rules'],'方案没有自定义动作')
    rules={};external={}
    for key,slots in data['rules'].items():
        stage,_,skill=key.partition('|')
        check(re.fullmatch('[1-9][0-9]?',stage),'方案形态编号无效')
        n=int(stage)
        check(group_rule(source,n,skill,slots)==slots and any(slots),'方案含有无效的动作选择')
        check(n<=len(index()['phases'][target]),'当前人格缺少形态 '+stage+'，未导入')
        dest=shared_skill(source,target,n,skill)
        destkey=stage+'|'+dest
        check(destkey not in rules,'多个技能指向同一招，请改用原人格导入')
        picks=[None]*len(group_skills(target,n)[dest]['slots'])
        for pos,value in enumerate(slots):
            if value is None:continue
            check(pos<len(picks),'当前人格对应技能缺少第 '+str(pos+1)+' 枚硬币，未导入')
            owner,form,slot=unpack_choice(source,n,value)
            if transfer.external(owner):external.setdefault(owner,set()).add(slot)
            same=(owner,form)==(target,n)
            if not has_fx(value):suffix=''
            elif same or fx_source_allowed(owner,form):suffix=FX_SUFFIX
            else:suffix=''
            picks[pos]=(slot+suffix) if same else owner+'|'+str(form)+'|'+slot+suffix
        pin=uniform_spec(target,n,dest)
        normalized=group_rule(target,n,dest,picks)
        check(any(normalized),'对应技能与当前人格默认动作相同，请改用原人格导入')
        check(not pin or uniform_choice(pin,normalized),'对应技能需要整招使用同一动作，请改用原人格导入')
        rules[destkey]=normalized
    for owner,needed in external.items():
        try:available=transfer.stages(store,owner)[0]['options']
        except (ValueError,OSError,KeyError,IndexError):available={}
        check(needed<=available.keys(),'缺少来源动作，请先安装对应 MOD 或补全游戏资源（'+owner+'）')
    return dict(identity=target,name=title,rules=rules)


def _delete_copy_layers(path,uid,base,patch,layer,branch,reroll,primary):
    targets=[]
    layers=(
        (path,base),
        (path.with_name(COPY_EXTRA),patch),
        (path.with_name(COPY_DOWNLOAD),layer),
        (path.with_name(COPY_BRANCH),branch),
        (path.with_name(COPY_REROLL),reroll),
        (path.with_name(COPY_PRIMARY),primary),
    )
    for file,doc in layers:
        if uid not in doc['copies']:continue
        check(file.exists(),'方案存储文件缺失，已保留原文件')
        before=file.read_bytes()
        remaining=dict(doc['copies']);remaining.pop(uid,None)
        payload=json.dumps(dict(doc,copies=remaining),ensure_ascii=False,sort_keys=True,indent=1).encode('utf8')
        if payload!=before:targets.append((file,before,payload))
    check(targets,'方案不存在或已变化，请重新打开')
    # Back up every layer first; a failure here leaves all live files untouched.
    for file,before,payload in targets:
        put(file.with_suffix('.bak'),before)
    # Replace the highest layer first and the base last: an interruption then leaves
    # the copy still present in the lower layers (a retryable, consistent state)
    # instead of an upper layer whose 'previous' no longer matches its base.
    ordered=list(reversed(targets))
    written=[]
    def rollback():
        failed=[]
        for file,before,_ in reversed(written):
            try:
                put(file,before)
                check(file.read_bytes()==before)
            except (OSError,ValueError):failed.append(file.name)
        return failed
    try:
        for file,before,payload in ordered:
            written.append((file,before,payload))
            put(file,payload)
        for file,before,payload in ordered:
            check(file.read_bytes()==payload,'方案删除后核对失败')
        read_copies(path)
    except BaseException as exc:
        failed=rollback()
        if failed:
            raise ValueError('方案删除中断且无法完全恢复，请用同名 .bak 备份手动还原：'+'、'.join(failed)) from exc
        raise


def handle_copy(store,body,*,before_commit=None):
    from uuid import uuid4
    op=body['op']
    allowed={'op','identity','uid'}
    if op=='importCopy':allowed.update(('revision','data'))
    elif op=='deleteCopy':allowed.update(('revision',))
    elif op!='openCopy':allowed.update(('skill','stage','revision'))
    if op=='saveCopy':
        allowed.update(('name','slots'))
        if 'targetPerson' in body:allowed.add('targetPerson')
        if 'syncWith' in body and 'targetPerson' in body:allowed.add('syncWith')
    check(set(body)==allowed)
    identity=body['identity'];uid=body['uid']
    check(type(identity)is str and identity in index()['phases'] and type(uid)is str)
    path=store.root/COPIES
    with store.lock:
        if before_commit is not None:before_commit()
        version,doc,base,patch,layer,branch,reroll,primary=_read_copies(path)
        copies=doc['copies']
        check(uid not in doc.get('conflicts',{}),'同一副本已在旧版修改，已保留两个版本。请恢复旧版编辑前的备份后重试')
        if op=='deleteCopy':
            check(type(uid)is str and uid,'请选择要删除的方案')
            check(body['revision']==version,'外观副本已更新，请重新打开')
            check(uid in copies and copies[uid]['identity']==identity,'方案不存在或已变化，请重新打开')
            _delete_copy_layers(path,uid,base,patch,layer,branch,reroll,primary)
            version,doc=read_copies(path)
            check(uid not in doc['copies'],'方案删除后核对失败')
            return dict(uid=uid,deleted=True,copies=copy_list(doc),revision=version)
        if uid:check(uid in copies and copies[uid]['identity']==identity,'自定义外观与基础外观组不符')
        item=copies.get(uid,dict(identity=identity,rules={},name=''))
        if op=='openCopy':
            db=index()
            stages=source_stages(identity)
            missing=[]
            groups=[group_skills(identity,n+1) for n in range(len(stages))]
            others={s.split('|')[0] for slots in item['rules'].values() for s in slots if s and '|' in s}
            return dict(revision=version,copies=copy_list(doc),item=item,
                        targets={p:r['name'] for p,r in db['people'].items()},
                        targetSkills=target_skills(identity,groups),
                        pairs=[paired_skills(identity,n+1) for n in range(len(groups))],
                        trackLinks=[track_links(identity,n+1) for n in range(len(groups))],
                        unresolved={},
                        trackPlayback={alias:transfer.title(row[1]) for alias,row in transfer.TRACKS.items()},
                        trackChoices={alias:[source,slot] for alias,(source,slot,*_) in transfer.TRACKS.items()},
                        modDonors=transfer.catalog(store,missing),missingModels=missing,donors={k:transfer.stages(store,k,item) if transfer.external(k) else source_stages(k) for k in sorted(others) if k!=identity},
                        stages=stages,
                        groups=groups,peers=_battle_peers(identity),links=linked_groups(identity,groups),table=_table_status(store,uid,item))
        check(body['revision']==version,'外观副本已更新，请重新打开')
        if op=='importCopy':
            check(not uid,'导入只能新建方案')
            item=shared_copy(store,body['data'],identity,doc)
            uid='copy_'+uuid4().hex
            previous=skill=None
        else:
            stage,skill=body['stage'],body['skill']
            check(type(stage)is int and 1<=stage<=len(index()['phases'][identity]) and
                  type(skill)is str and skill in group_skills(identity,stage))
            if op=='playCopy':
                return dict(revision=version,clips=resolve_copy(item,stage,skill))
            name=copy_name(body['name'])
            if 'targetPerson' in body:
                check(body['targetPerson']==identity,'目标人格已切换，请重新选择本招')
                groups=[group_skills(identity,n+1) for n in range(len(index()['phases'][identity]))]
                targets=[row for k,row in target_skills(identity,groups).items()
                         if row['stage']==stage and row.get('groupKey',k)==skill]
                owners=groups[stage-1][skill].get('sharedOwners')
                if owners:
                    check(len(owners)==len(targets) and {t['skillId']:t['count']for t in targets}==owners and
                          all(t['sharedOwners']==owners and t['segmentCount']==len(groups[stage-1][skill]['slots'])for t in targets),
                          '请重新核对共用演出')
                else:check(len(targets)==1,'该人格的技能与形态不符或币序待核')
                target=targets[0]
                count=1 if target.get('whole') else target.get('segmentCount',target['count'])
                pin=uniform_spec(identity,stage,skill)
                if pin:
                    check(type(body['slots'])is list and (not any(body['slots']) or uniform_choice(pin,body['slots'])),
                          '请为整招选择同一个兼容动作')
                check(type(body['slots']) is list and len(body['slots'])==count,'整招只接受一个动作' if target.get('whole') else '硬币数与目标人格的技能不符')
            slots=group_rule(identity,stage,skill,body['slots'])
            previous=dict(item,rules=item['rules'].copy()) if uid else None
            if not uid or name!=item['name']:
                previous=None
                check(all(name.casefold()!=v['name'].casefold() for v in copies.values()),'该名称已存在，请换一个名字')
                check(all(name.casefold()!=v['name'].casefold() for v in doc.get('conflicts',{}).values())
                      and all(name.casefold()!=v.casefold() for v in doc.get('aliases',{}).values()),
                      '该名称已存在，请换一个名字')
                uid='copy_'+uuid4().hex
                item=copies[uid]=dict(identity=identity,rules=item['rules'].copy(),name=name)
            if 'syncWith' in body:sync_paired(item,stage,skill,slots,body['syncWith'])
            key=str(stage)+'|'+skill
            if any(slots):item['rules'][key]=slots
            else:item['rules'].pop(key,None)
        # Compare overlays and store plans in the same physical format as older releases.
        shown=item
        item=split_storage(item)
        previous=split_storage(previous)
        # Write one file only. A downgrade can still use the original copy.
        if uid in primary['copies'] or _uses_primary(item):
            if uid in primary['copies']:previous=primary['copies'][uid]['previous']
            primary['copies'][uid]=dict(previous=previous,item=item)
            dest,value=path.with_name(COPY_PRIMARY),primary
        elif uid in reroll['copies'] or _uses_reroll(item):
            if uid in reroll['copies']:previous=reroll['copies'][uid]['previous']
            reroll['copies'][uid]=dict(previous=previous,item=item)
            dest,value=path.with_name(COPY_REROLL),reroll
        elif uid in branch['copies'] or _uses_branch(item) or (previous and _uses_branch(previous)):
            if uid in branch['copies']:previous=branch['copies'][uid]['previous']
            branch['copies'][uid]=dict(previous=previous,item=item)
            dest,value=path.with_name(COPY_BRANCH),branch
        elif uid in layer['copies'] or _uses_download(item):
            if uid in layer['copies']:previous=layer['copies'][uid]['previous']
            layer['copies'][uid]=dict(previous=previous,item=item)
            dest,value=path.with_name(COPY_DOWNLOAD),layer
        elif uid in patch['copies'] or skill in marker_attacks().get(identity,{}) or _uses_new_slots(item):
            patch['copies'][uid]=dict(previous=base['copies'].get(uid),item=item)
            dest,value=path.with_name(COPY_EXTRA),patch
        else:
            base['copies'][uid]=item
            dest,value=path,base
        raw=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=1).encode('utf8')
        if not dest.exists() or dest.read_bytes()!=raw:
            if dest.exists():put(dest.with_suffix('.bak'),dest.read_bytes())
            put(dest,raw)
        version,doc=read_copies(path)
        item=shown
        check(doc['copies'][uid]==item,'副本保存后核对失败')
        return dict(uid=uid,item=item,copies=copy_list(doc),revision=version,table=_table_status(store,uid,item))

POOL_PREVIEWS='skill_pool_previews.json'

def read_previews(path):
    raw=path.read_bytes() if path.exists() else None
    cfg=json.loads(raw) if raw is not None else dict(schema=1,index=INDEX_SHA,picks={})
    check(type(cfg)is dict and set(cfg)-{'generation'}=={'schema','index','picks'} and type(cfg['schema'])is int and
          ('generation' not in cfg or (type(cfg['generation'])is str and re.fullmatch('[0-9a-f]{32}',cfg['generation']))) and
          cfg['schema']==1 and cfg['index']==INDEX_SHA and type(cfg['picks'])is dict,
          '预演偏好版本不匹配，已保留原文件')
    for ident,pick in cfg['picks'].items():
        check(type(pick)is dict and set(pick)=={'uid','stage','skill'} and
              type(pick['uid'])is str and re.fullmatch('copy_[0-9a-f]{32}',pick['uid']) and
              type(pick['stage'])is int and pick['stage']>0 and type(pick['skill'])is str,
              '预演偏好损坏，已保留原文件')
    return raw,cfg

def preview_state(cfg,doc):
    view={}
    for ident,pick in cfg['picks'].items():
        item=doc['copies'].get(pick['uid'])
        key=str(pick['stage'])+'|'+pick['skill']
        if not item or item['identity']!=ident or pick['stage']>len(index()['phases'][ident]):continue
        alias=_old_segment(ident,key)
        if alias:
            pick=dict(pick,skill=alias[0])
            key='1|'+alias[0]
        skill=group_skills(ident,pick['stage']).get(pick['skill'])
        if not skill:continue
        view[ident]=dict(**pick,name=doc.get('aliases',{}).get(pick['uid'],item['name']),title=skill['name'],original=key not in item['rules'])
    return view

def pool_previews(store,body):
    edit=body['op']=='setPoolPreview'
    check(set(body)==({'op','identity','pick','revision','picksRevision'} if edit else {'op'}))
    path=store.root/POOL_PREVIEWS
    with store.lock:
        raw,cfg=read_previews(path)
        revision,doc=read_copies(store.root/COPIES) if edit or cfg['picks'] else (None,{'copies':{}})
        if edit:
            check(body['picksRevision']==sha(raw or b'') and body['revision']==revision,
                  '副本或预演选择已更新，请关闭后重新打开')
            ident,pick=body['identity'],body['pick']
            check(type(ident)is str and ident in index()['phases'])
            if pick is None:
                cfg['picks'].pop(ident,None)
            else:
                check(type(pick)is dict and set(pick)=={'uid','stage','skill'} and
                      type(pick['uid'])is str and type(pick['stage'])is int and type(pick['skill'])is str)
                item=doc['copies'].get(pick['uid'])
                check(item and item['identity']==ident and
                      str(pick['stage'])+'|'+pick['skill'] in item['rules'],'请先保存当前外观及本招的修改')
                cfg['picks'][ident]=pick
            from uuid import uuid4
            cfg['generation']=uuid4().hex
            new=json.dumps(cfg,ensure_ascii=False,sort_keys=True,indent=1).encode('utf8')
            if raw!=new:
                if raw is not None:put(path.with_suffix('.bak'),raw)
                put(path,new)
                raw=new
        return dict(picksRevision=sha(raw or b''),picks=preview_state(cfg,doc))


def share_dialog(filename=''):
    # The launcher's embedded WebView may suppress downloads and HTML file pickers.
    import ctypes as c
    from ctypes import wintypes as w
    class OPENFILENAME(c.Structure):
        _fields_=[('size',w.DWORD),('owner',w.HWND),('instance',w.HINSTANCE),
                  ('filter',w.LPCWSTR),('custom',w.LPWSTR),('maxCustom',w.DWORD),
                  ('index',w.DWORD),('file',w.LPWSTR),('maxFile',w.DWORD),
                  ('fileTitle',w.LPWSTR),('maxTitle',w.DWORD),('folder',w.LPCWSTR),
                  ('title',w.LPCWSTR),('flags',w.DWORD),('offset',w.WORD),
                  ('extension',w.WORD),('defaultExt',w.LPCWSTR),('data',w.LPARAM),
                  ('hook',c.c_void_p),('template',w.LPCWSTR),('reserved',c.c_void_p),
                  ('reservedSize',w.DWORD),('flagsEx',w.DWORD)]
    user=c.windll.user32
    user.GetForegroundWindow.restype=w.HWND
    owner=user.GetForegroundWindow()
    title=c.create_unicode_buffer(512)
    user.GetWindowTextW(w.HWND(owner),title,len(title))
    buf=c.create_unicode_buffer(filename,32768)
    dialog=OPENFILENAME(size=c.sizeof(OPENFILENAME),owner=owner if '镜像幻化' in title.value else None,
        filter='MOS 技能方案 (*.json)\0*.json\0\0',index=1,file=c.cast(buf,w.LPWSTR),
        maxFile=len(buf),defaultExt='json',title='导出方案' if filename else '导入方案',
        # Explorer, no current directory change, existing path, overwrite prompt / existing file.
        flags=0x80000|0x8|0x800|(0x2 if filename else 0x1000))
    api=c.windll.comdlg32
    show=api.GetSaveFileNameW if filename else api.GetOpenFileNameW
    if show(c.byref(dialog)):return Path(buf.value)
    code=api.CommDlgExtendedError()
    check(not code,'Windows 文件窗口无法打开，错误码 '+str(code))
    return None


def share_file(store,body):
    saving=body['op']=='saveShareFile'
    check(set(body)=={'op','identity','uid','revision'})
    ident,uid=body['identity'],body['uid']
    check(type(ident)is str and ident in index()['phases'] and type(uid)is str)
    with store.lock:
        revision,doc=read_copies(store.root/COPIES)
        check(body['revision']==revision,'方案已更新，请重新打开')
        if saving:
            item=doc['copies'].get(uid)
            check(item and item['identity']==ident and item['rules'],'请先保存并选中有自定义动作的方案')
            data=json.dumps(dict(format='MOS.skill-copy/1',**item),ensure_ascii=False,indent=2).encode()
            check(len(data)<=65536,'方案超过 64 KB，请拆分后导出')
    # Never hold the profile lock while waiting for a person's choice.
    filename='MOS-'+re.sub(r'[\\/:*?"<>|]','_',item['name'])+'.mos-skill.json' if saving else ''
    try:
        path=share_dialog(filename)
        if not path:return dict(cancelled=True)
        check(path.suffix.lower()=='.json','请选择 JSON 方案文件')
        if saving:
            put(path,data)
            check(path.read_bytes()==data,'文件写入后核对失败，请换个位置重试')
            return dict(path=str(path))
        check(path.is_file(),'请选择已有的方案文件')
        with path.open('rb') as stream:raw=stream.read(65537)
        check(len(raw)<=65536,'方案文件不能超过 64 KB')
        try:payload=json.loads(raw.decode('utf-8-sig'))
        except (ValueError,RecursionError):raise ValueError('无法读取方案，请选择导出的 JSON 文件') from None
    except OSError as exc:
        raise ValueError('方案文件读写失败，请核对路径和权限：'+str(exc)) from None
    return handle_copy(store,dict(op='importCopy',identity=ident,uid='',revision=revision,data=payload))


def handle(store,body):
    check(type(body)is dict)
    op=body.get('op')
    if op in ('saveShareFile','openShareFile'):return share_file(store,body)
    if op in ('openFollow','saveFollow','applyFollow','removeFollow'):
        import coin_follow
        return coin_follow.handle(store,body)
    if op=='checkDefenseChoices':
        import coin_battle,coin_demo
        check(coin_demo._lock.acquire(False),'动作正在读取，请稍后重试')
        try:return coin_battle.defense_choices(store,body)
        finally:coin_demo._lock.release()
    if op=='promoteDefense':
        import guard_bridge
        return guard_bridge.promote(store,body)
    if op in ('openDefense','saveDefense'):
        import guard_api
        return guard_api.handle(store,body)
    if op=='coinFaces':
        check(set(body)=={'op'})
        from coin_demo import coin_faces
        return coin_faces()
    if op in ('poolPreviews','setPoolPreview'):return pool_previews(store,body)
    if op in ('hotApply','hotClear','hotStatus'):
        import coin_hot
        return coin_hot.handle(store,body)
    if op in ('applyCoinMod','removeCoinMod','inspectCoinMod'):
        import coin_install
        if op=='inspectCoinMod':return coin_install.inspect(store,body)
        result=coin_install.handle(store,body)
        result['delivery']=coin_install.inspect(store,None)
        return result
    if op=='exportCoinCopy':
        from stock_coin_import import export_saved_copy
        return export_saved_copy(store,body)
    if op=='autoUpdateResources':
        check(set(body)=={'op'})
        return auto_update_game_resources(store)
    if op=='prepareCopy':return _prepare_table(store,body)
    if op in ('checkCoinChoices','checkBorrowChoices'):
        import coin_battle
        return coin_battle.coin_choices(store,body)
    if op=='checkCoinDraft':
        import coin_battle
        return coin_battle.check_draft(store,body)
    if op=='donorGroup':
        check(set(body)=={'op','identity'})
        return dict(identity=body['identity'],stages=transfer.stages(store,body['identity']) if transfer.external(body['identity']) else source_stages(body['identity']))
    if op in ('openCopy','saveCopy','deleteCopy','playCopy','importCopy'):
        result=handle_copy(store,body)
        if op!='playCopy':
            import coin_install
            result['delivery']=coin_install.inspect(store,None)
        return result
    check(op in ('open','save','rehearse'))
    allowed={'op','identity'}
    if op=='save':allowed.update(('revision','stage','person','skill','slots'))
    if op=='rehearse':allowed.update(('revision','stage','person','skill'))
    check(set(body)==allowed)
    ident=body['identity']
    db=index()
    check(type(ident)is str and ident in db['phases'],'没有可核对的普通攻击片段')
    path=store.root/FILE
    with store.lock:
        version,doc,base,patch,conflicts=read_profile(path)
        rules=doc['rules']
        if op=='open':
            phases=[dict(stage=n,model=k,form=f,options=options(ident,n,classic=True),titles=db['labels'].get(k,{}),sources=names().get(k,dict(ids={},shared={},cached=[],original=[])),
                         sequence=catalog_names()['sequence'].get(ident+'|'+str(n)))
                    for n,(k,f) in enumerate(db['phases'][ident],1)]
            return dict(revision=version,people=db['people'],stages=phases,parent=db['parents'].get(ident),originals=originals(),sources=sources(),presets=sorted(k for k,v in rules.items() if any(v)),conflicts=conflicts,
                        saved={k:v for k,v in rules.items() if k.split('|')[0]==ident})
        check(body['revision']==version,'另一窗口已修改动作，请关闭后重新打开')
        params=[ident,body['stage'],body['person'],body['skill']]
        if op=='rehearse':
            context(*params)
            saved=rules.get(key(*params))
            check(saved and any(saved),'本招还没有已保存的方案')
            return dict(revision=version,clips=rehearse(*params,saved))
        slots=body['slots']
        plan=resolve(*params,slots)
        ref=key(*params)
        extended=ref in patch['rules'] or any((ident,params[1],s) in extensions() for s in slots)
        # Exactly one atomic write per save. Older releases see only their original choices.
        if extended:
            previous=base['rules'].get(ref)
            if slots==(previous or [None]*len(slots)):patch['rules'].pop(ref,None)
            else:patch['rules'][ref]=dict(previous=previous,slots=slots)
            dest,value=path.with_name(PLUS),patch
        else:
            if any(slots):base['rules'][ref]=slots
            else:base['rules'].pop(ref,None)
            dest,value=path,base
        raw=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=1).encode('utf8')
        if not dest.exists() or dest.read_bytes()!=raw:
            if dest.exists():put(dest.with_suffix('.bak'),dest.read_bytes())
            put(dest,raw)
        revision,saved=load(path)
        return dict(revision=revision,plan=plan,extended=extended,presets=sorted(k for k,v in saved['rules'].items() if any(v)))

def evaluate(doc,identity,stage,person,skill,coin,count):
    """Use actual one-based coin number, never infer it from the animation index."""
    if type(doc)is not dict or doc.get('index')!=INDEX_SHA or type(doc.get('schema'))is not int or doc['schema']!=1 or type(doc.get('rules'))is not dict:return None
    if type(coin)is not int or type(count)is not int or not 1<=coin<=count:return None
    if type(stage)is not int or any(type(x)is not str for x in (identity,person,skill)):return None
    slots=doc['rules'].get(key(identity,stage,person,skill))
    if type(slots)is not list or len(slots)!=count:return None
    try:plan=resolve(identity,stage,person,skill,slots)
    except ValueError:return None
    return plan['coins'][coin-1]['action']


_RESOURCE_STATIC_MAPS={}
_RESOURCE_APPLIERS=('coin_transfer','coin_battle','split_slots','phase_bindings','stock_audition')

def _resource_static_map(name):
    if name not in _RESOURCE_STATIC_MAPS:
        import copy
        _RESOURCE_STATIC_MAPS[name]=copy.deepcopy(globals()[name])
    return _RESOURCE_STATIC_MAPS[name]

def apply_resource_overrides(overrides=None):
    """Apply local runtime resource pins without editing package files."""
    import copy,sys
    with _RESOURCE_OVERRIDE_LOCK:
        doc=overrides if isinstance(overrides,dict) else _merged_resource_override_doc()
        models=doc.get('models',{})
        def eff(model,default):
            row=models.get(_canonical_resource_name(model))
            return row['sha'] if isinstance(row,dict) and isinstance(row.get('sha'),str) else default
        globals()['PRIMARY_CUTS']={model:dict(row,digest=eff(model,row['digest']))
            if isinstance(row,dict) and 'digest' in row else row
            for model,row in _resource_static_map('PRIMARY_CUTS').items()}
        globals()['BRANCHES']={owner:dict(row,digest=eff(row.get('model'),row.get('digest')))
            if isinstance(row,dict) and row.get('model') else row
            for owner,row in _resource_static_map('BRANCHES').items()}
        globals()['FORM_ROUTES']={model:dict(row,digest=eff(model,row['digest']))
            if isinstance(row,dict) and 'digest' in row else row
            for model,row in _resource_static_map('FORM_ROUTES').items()}
        mm={}
        for owner,row in _resource_static_map('MOTION_MIRRORS').items():
            row=list(row);row[1]=eff(row[0],row[1]);mm[owner]=tuple(row)
        globals()['MOTION_MIRRORS']=mm
        wt={}
        for owner,row in _resource_static_map('WHOLE_TRACKS').items():
            row=list(row);row[2]=eff(row[1],row[2]);wt[owner]=tuple(row)
        globals()['WHOLE_TRACKS']=wt
        ut={}
        for owner,groups in _resource_static_map('UNIFORM_TRACKS').items():
            ng={}
            for key,row in groups.items():
                row=copy.deepcopy(row)
                if isinstance(row,dict) and 'digest' in row:
                    model=row.get('model') or ((index()['phases'].get(owner) or [[None]])[0][0])
                    row['digest']=eff(model,row['digest'])
                ng[key]=row
            ut[owner]=ng
        globals()['UNIFORM_TRACKS']=ut
        globals()['REROLLS']={owner:dict(row,digest=eff(row.get('model'),row.get('digest')))
            if isinstance(row,dict) and row.get('model') else row
            for owner,row in _resource_static_map('REROLLS').items()}
        tp={}
        for owner,(digest,rows) in _resource_static_map('TRACK_PAIRS').items():
            model=(index()['phases'].get(owner) or [[owner]])[0][0]
            tp[owner]=(eff(model,digest),copy.deepcopy(rows))
        globals()['TRACK_PAIRS']=tp
        globals()['DOWNLOAD_MARKERS']={key:(row[0],eff(key[0],row[1]),row[2],row[3])
            for key,row in _resource_static_map('DOWNLOAD_MARKERS').items()}
        globals()['FINISHERS']={model:dict(row,digest=eff(model,row['digest']))
            if isinstance(row,dict) and 'digest' in row else row
            for model,row in _resource_static_map('FINISHERS').items()}
        for name in _RESOURCE_APPLIERS:
            mod=sys.modules.get(name)
            fn=getattr(mod,'apply_resource_overrides',None) if mod else None
            if fn:fn(doc)

def _resource_sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def _resource_update_catalog_sig(game):
    try:
        import coin_demo as cd
        ids=cd._catalog_ids(game)
        return hashlib.sha256('|'.join(ids).encode()).hexdigest() if ids else ''
    except Exception:return ''

def _resource_known_models():
    import coin_demo as cd,coin_transfer as transfer,split_slots as sp
    import coin_battle as battle,phase_bindings as pb
    base=Path(__file__).parent/'data'
    bundles=json.loads((base/'coin_bundles.json').read_bytes())
    sources=json.loads((base/'coin_sources.json').read_bytes())
    families=json.loads((base/'coin_families.json').read_bytes())
    refs=_references_base()
    known={}
    def add(name):
        if not isinstance(name,str) or not name:return None
        name=_canonical_resource_name(name)
        return known.setdefault(name,{'families':set(),'pairs':set(),'shas':set()})
    def pin(model,digest):
        if not isinstance(digest,str) or len(digest)!=64:return
        if model in index()['phases']:model=index()['phases'][model][0][0]
        row=add(model)
        if row is not None:row['shas'].add(digest)
    for name,pair in bundles.items():
        row=add(name)
        if row is not None and isinstance(pair,list) and len(pair)==2:
            row['families'].add(pair[0]);row['pairs'].add(tuple(pair))
    for key,info in sources.items():
        row=add(key)
        if isinstance(info,list) and len(info)>=2 and isinstance(info[0],str) and len(info[0])==32:
            row['families'].add(info[0]);row['pairs'].add(tuple(info[:2]))
    for name,fams in families.items():
        row=add(name)
        if row is not None:
            for fam in fams:row['families'].add(fam)
    for name,row in cd._PERSONA_REVISIONS.items():
        item=add(name);item['families'].add(row[0])
        pair=cd._CURRENT_PAIRS.get(name,(row[0],row[2]))
        item['pairs'].add(tuple(pair))
    for name,pair in cd._CURRENT_PAIRS.items():
        item=add(name);item['families'].add(pair[0]);item['pairs'].add(tuple(pair))
    for name,row in refs['models'].items():
        item=add(name)
        if row.get('pair'):
            item['families'].add(row['pair'][0]);item['pairs'].add(tuple(row['pair']))
        pin(name,row.get('sha'))
    for phases in index()['phases'].values():
        for model,form in phases:add(model)
    for model,row in PRIMARY_CUTS.items():pin(model,row.get('digest'))
    for owner,row in BRANCHES.items():pin(row.get('model'),row.get('digest'))
    for model,row in FORM_ROUTES.items():pin(model,row.get('digest'))
    for owner,row in MOTION_MIRRORS.items():pin(row[0],row[1])
    for owner,row in WHOLE_TRACKS.items():pin(row[1],row[2])
    for owner,groups in UNIFORM_TRACKS.items():
        for row in groups.values():
            model=row.get('model') or ((index()['phases'].get(owner) or [[None]])[0][0])
            pin(model,row.get('digest'))
    for owner,row in REROLLS.items():pin(row.get('model'),row.get('digest'))
    for owner,(digest,rows) in TRACK_PAIRS.items():
        pin((index()['phases'].get(owner) or [[owner]])[0][0],digest)
    for key,row in DOWNLOAD_MARKERS.items():pin(key[0],row[1])
    for model,row in FINISHERS.items():pin(model,row.get('digest'))
    for (model,slot),row in battle.CROSSFADE.items():pin(model,row[0])
    pin(battle._RYO_MODEL,battle._RYO_BUILD)
    for owner,(digest,level,slots) in sp.WINDOWS.items():
        phases=index()['phases'].get(owner) or []
        model=phases[level-1][0] if level<=len(phases) else (phases[0][0] if phases else None)
        pin(model,digest)
    for rows in sp.LINKED_ACTORS.values():
        for person,prefix,digest in rows:
            phases=index()['phases'].get(person) or []
            pin(phases[0][0] if phases else person,digest)
    for alias,(owner,slot,pid,digest,label) in transfer.TRACKS.items():
        model=(index()['phases'].get(owner) or [[owner]])[0][0] if owner.isdigit() else owner
        pin(model,digest)
    for model,info in transfer.EXTRA.items():pin(model,info[0])
    for model,(digest,directory) in transfer.SD_ROOTS.items():pin(model,digest)
    for model,row in pb.MODELS.items():pin(model,row[0])
    try:import stock_audition as sa
    except Exception:sa=None
    if sa:
        for table in ('_PROFILES','_LINK_TIMES','_VOICE_TIMES','_PLAYER_TIMES','_BRANCHES'):
            for key,value in getattr(sa,table,{}).items():
                rows=value if isinstance(value,list) else [value]
                for row in rows:
                    if isinstance(row,dict) and isinstance(row.get('bundle'),str) and len(row['bundle'])==64:
                        pin(row.get('name') or key,row['bundle'])
    return known

def auto_update_game_resources(store=None,*,resource_root=None,game_dir=None,write=True):
    """Scan the local Unity cache, align verified pins, and persist MOS_data overrides."""
    started=time.time()
    import concurrent.futures
    import performance_scene as ps,coin_demo as cd,coin_transfer as transfer,split_slots as sp
    import coin_battle as battle
    roots=ps.resource_catalog.resolve_roots(game_dir=game_dir,resource_root=resource_root) if (game_dir or resource_root) else ps.resource_catalog.resolve_roots()
    root=roots.get('resource_root')
    check(root and Path(root).is_dir(),'找不到游戏本地素材目录')
    root=Path(root).resolve()
    existing=_read_resource_override_doc()
    existing_models=dict(existing.get('models',{}))
    existing_windows=dict(existing.get('windows',{}))
    existing_tracks=dict(existing.get('tracks',{}))
    known=_resource_known_models()
    candidates={};ambiguous=[];missing=[]
    for model,row in sorted(known.items()):
        found=[]
        for fam in sorted(row['families']):
            d=root/fam
            if not d.is_dir():continue
            try:subs=sorted((x for x in d.iterdir() if x.is_dir() and (x/'__data').is_file()),key=lambda x:x.name)
            except OSError:subs=[]
            if len(subs)>1:ambiguous.append((model,fam,subs));found=None;break
            for sub in subs:
                original=sub/'__original'
                source_path=original if original.is_file() and cd._mos_family(fam) else sub/'__data'
                found.append((fam,sub.name,source_path))
        if found is None:continue
        if len(found)>1:ambiguous.append((model,None,[(x[0],x[1]) for x in found]));continue
        if not found:
            missing.append(model);continue
        candidates[model]=found[0]
    work=[(model,(fam,sub),path) for model,(fam,sub,path) in candidates.items()]
    unique={}
    for model,pair,path in work:unique.setdefault(pair,path)
    hashed={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8,max(2,os.cpu_count() or 4))) as pool:
        futures={pool.submit(_resource_sha,path):pair for pair,path in unique.items()}
        for fut in concurrent.futures.as_completed(futures):
            pair=futures[fut];hashed[pair]=fut.result()
    incompatible=[]
    for model,fam,subs in ambiguous:
        incompatible.append({'kind':'bundle','key':model,'reason':'存在多个本地资源版本：'+str(fam or '')+' '+str(subs)})
    actual={}
    for model,(fam,sub,path) in candidates.items():
        pair=(fam,sub)
        actual[model]=(list(pair),hashed[pair])
    pending={}
    for model,(pair,sha) in sorted(actual.items()):
        row=known[model];old=existing_models.get(model)
        expected_pairs=set(row['pairs'])
        if old:expected_pairs.add(tuple(old['pair']))
        expected_shas={old['sha']} if old else set(row['shas'])
        pair_changed=tuple(pair) not in expected_pairs
        sha_changed=bool(expected_shas) and sha not in expected_shas
        if pair_changed or sha_changed:
            pending[model]={'pair':pair,'sha':sha}
    validation_models=dict(existing_models);validation_models.update(pending)
    new_windows=dict(existing_windows);new_tracks=dict(existing_tracks)
    windows_aligned=0;tracks_aligned=0;linked_aligned=0;extras_aligned=0
    prev=getattr(_RESOURCE_PENDING,'doc',None)
    _RESOURCE_PENDING.doc={'models':validation_models,'windows':dict(existing_windows),
                           'tracks':dict(existing_tracks),'resource_root':str(root)}
    try:
        for owner,(digest,level,slots) in sp.WINDOWS.items():
            phases=index()['phases'].get(owner) or []
            model=phases[level-1][0] if level<=len(phases) else (phases[0][0] if phases else None)
            if not model or model not in pending:continue
            actual_sha=actual[model][1]
            try:
                s=battle.Source(model,retire=None)
                for slot in slots:sp.window(s,owner,level,slot)
            except Exception as exc:
                incompatible.append({'kind':'window','key':owner,'model':model,
                                     'reason':'受保护窗口结构或路径编号不兼容：'+(str(exc) or '未知变化')})
                continue
            if new_windows.get(owner)!=actual_sha:
                new_windows[owner]=actual_sha;windows_aligned+=1
        for alias,(owner,slot,pid,digest,label) in transfer.TRACKS.items():
            model=(index()['phases'].get(owner) or [[owner]])[0][0] if owner.isdigit() else owner
            key=_canonical_resource_name(model)
            if key not in pending:continue
            actual_sha=actual[key][1]
            try:
                s=battle.Source(key,retire=None)
                app=(s.apps.get(key) or [None])[0] or next((v[0] for v in s.apps.values() if v),None)
                check(app is not None,'来源动作表缺失')
                d,n=map(int,slot.split('/'))
                row=next((r for r in app.get('motionList',[]) if r.get('_motiondetail')==d),None)
                tid=0
                if row and n<len(row.get('timelineAssets') or []):
                    ref=row['timelineAssets'][n]
                    check(not ref.get('m_FileID') and ref.get('m_PathID'),'时间轴引用已变化')
                    tid=ref['m_PathID']
                elif owner=='11116' and d==12:
                    special=s.trees.get(-4012863658168354872) or {}
                    tls=special.get('timelines') or []
                    check(n<len(tls),'特殊联动时间轴已变化')
                    tid=tls[n]['m_PathID']
                check(tid in s.trees,'时间轴路径编号已变化')
                check(pid in s.trees,'轨道路径编号已变化')
                cur=pid;seen=set();reached=False
                for _ in range(32):
                    if cur==tid:reached=True;break
                    if cur in seen:break
                    seen.add(cur)
                    node=s.trees.get(cur) or {}
                    parent=node.get('m_Parent') or {}
                    if parent.get('m_FileID') or not parent.get('m_PathID'):break
                    cur=parent['m_PathID']
                check(reached,'轨道所属时间轴已变化')
            except Exception as exc:
                incompatible.append({'kind':'track','key':alias,'model':key,
                                     'reason':'受保护分轨结构或路径编号不兼容：'+(str(exc) or '未知变化')})
                continue
            if new_tracks.get(alias)!=actual_sha:
                new_tracks[alias]=actual_sha;tracks_aligned+=1
        actor_models={}
        linked_owner='11116_Outis_Wedge_OscarAppearance'
        for rows in sp.LINKED_ACTORS.values():
            for person,prefix,digest in rows:
                phases=index()['phases'].get(person) or []
                actor_models[person]=phases[0][0] if phases else person
        if linked_owner in pending or any(model in pending for model in actor_models.values()):
            try:
                s=battle.Source(linked_owner,retire=None)
                for slot,rows in sp.LINKED_ACTORS.items():
                    sp.linked_views(s,slot)
                linked_aligned+=1
            except Exception as exc:
                incompatible.append({'kind':'linked','key':'11116','model':linked_owner,
                                     'reason':'联动演出结构不兼容：'+(str(exc) or '未知变化')})
        for model in sorted(pending):
            key='story_'+model
            extra=transfer.EXTRA.get(key) or transfer.EXTRA.get(model)
            if not extra:continue
            try:
                s=battle.Source(key,retire=None)
                app=next((v[0] for v in s.apps.values() if v),None)
                check(app is not None,'补充动动作表缺失')
                for slot,name in extra[1].items():
                    d,n=map(int,slot.split('/'))
                    row=next((r for r in app.get('motionList',[]) if r.get('_motiondetail')==d),None)
                    check(row and n<len(row.get('timelineAssets') or []),'补充动作槽已变化')
                    ref=row['timelineAssets'][n]
                    check(not ref.get('m_FileID') and ref.get('m_PathID') in s.trees,'补充动作时间轴已变化')
                    check(s.trees[ref['m_PathID']].get('m_Name')==name,'补充动作时间轴名称已变化')
                extras_aligned+=1
            except Exception as exc:
                incompatible.append({'kind':'extra','key':key,'model':model,
                                     'reason':'补充动作结构不兼容：'+(str(exc) or '未知变化')})
    finally:
        if prev is None:_RESOURCE_PENDING.__dict__.pop('doc',None)
        else:_RESOURCE_PENDING.doc=prev
    final_models=dict(existing_models);final_models.update(pending)
    summary={'checked':len(actual),'updated':len(pending),'windows':windows_aligned,
             'tracks':tracks_aligned,'linked':linked_aligned,'extras':extras_aligned,
             'incompatible':len(incompatible),'missing':len(missing),
             'elapsed':round(time.time()-started,3)}
    doc={'schema':1,'catalog':_resource_update_catalog_sig(game_dir or roots.get('game_dir')),
         'updated_at':time.strftime('%Y-%m-%dT%H:%M:%S'),'models':final_models,
         'windows':new_windows,'tracks':new_tracks,'incompatible':incompatible[:64],
         'summary':summary}
    if write:
        path=_resource_override_path();path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix='.resource-updates-',dir=str(path.parent))
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as stream:
                json.dump(doc,stream,ensure_ascii=False,indent=1)
                stream.write('\n')
            os.replace(tmp,path)
        finally:
            try:os.unlink(tmp)
            except OSError:pass
        _RESOURCE_OVERRIDE_CACHE['key']=None;_RESOURCE_OVERRIDE_CACHE['doc']={}
        apply_resource_overrides()
        try:
            import coin_demo as cd
            cd.decode.cache_clear();cd._forget()
        except Exception:pass
    return dict(summary,modelsUpdated=sorted(pending),incompatibleItems=incompatible[:64],
                missingModels=missing[:64])

apply_resource_overrides()
