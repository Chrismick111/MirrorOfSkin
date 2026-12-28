"""Isolate a selected coin while preserving the original shared timeline."""
from copy import copy,deepcopy
from hashlib import sha256
from coin_battle import local,need
import coin_actions as a

def _map(value,ids):
    if isinstance(value,list):return [_map(v,ids) for v in value]
    if not isinstance(value,dict):return value
    if set(value)=={'m_FileID','m_PathID'}:
        k=value['m_PathID']
        if not value['m_FileID'] and k in ids:return dict(value,m_PathID=ids[k])
        return value.copy()
    return {k:_map(v,ids) for k,v in value.items()}

def _identity(s,model,key,slot,*,same=False):
    app,=s.apps[model]
    pid,=(k for k,v in s.trees.items() if v is app)
    d,n=map(int,slot.split('/'))
    need(key=='g'+str(d) or key.isdecimal(),'未知的独立动作组')
    idx,=(i for i,row in enumerate(app['motionList']) if row['_motiondetail']==d)
    tid=local(app['motionList'][idx]['timelineAssets'][n])
    peers=[(v['_motiondetail'],j) for v in app['motionList'] for j,x in enumerate(v['timelineAssets'])
           if x==dict(m_FileID=0,m_PathID=tid) and (v['_motiondetail'],j)!=(d,n)]
    need(s.refs[tid]==2 and len(peers)==1 and (same or peers[0][0]!=d),'时间轴未与唯一的其他动作组共用')
    return pid,idx,n,tid,peers[0]

def prepare(s,owner,key,coin):
    import guard_bridge
    model,form=a.index()['phases'][owner][0]
    groups=a.group_skills(owner,1)
    need(not form and len(a.index()['phases'][owner])==1 and type(coin)is int and key in groups
         and 1<=coin<=len(groups[key]['slots']),'独立币位不明确')
    slot=groups[key]['slots'][coin-1]
    if slot in a.INDEPENDENT_TRACKS.get(owner,()):
        link=a.track_links(owner,1).get(key,{}).get(coin-1)
        need(link and link.get('independent'),'未核对的独立攻击币')
        other=groups[link['peer']]['slots'][link['position']]
        body=s.target(owner,1,slot)[0]
        pid,idx,n,tid,peer=_identity(s,model,key,slot,same=link['peer']==key)
        need(other=='%d/%d'%peer,'共用攻击币的位置已变化')
        plan=_build(s,owner,model,pid,idx,n,tid,peer,slot,1)
        need(plan['body']==body,'独立攻击币身体轨道不一致')
        return plan
    mirror=a.motion_mirror(owner,1,slot)
    if mirror:
        # Only edit the actual attack address. An alias can be a reload,
        # a conditional animation, or more than one entry in a different group.
        group,sid,pos,aliases,tid,body=mirror
        need((key,coin)==(group,pos) and groups[key].get('skillId',key)==sid and
             s.target(owner,1,slot)[0]==body,'动作副本的实际硬币与来源不符')
        app,=s.apps[model]
        pid,=(k for k,v in s.trees.items() if v is app)
        d,n=map(int,slot.split('/'))
        idx,=(i for i,r in enumerate(app['motionList']) if r['_motiondetail']==d)
        positions=[f"{r['_motiondetail']}/{j}" for r in app['motionList']
                   for j,x in enumerate(r['timelineAssets']) if x==dict(m_FileID=0,m_PathID=tid)]
        need(sorted(positions)==sorted((slot,*aliases)),'原动作与共用位置不一致')
        peers=tuple(tuple(map(int,x.split('/'))) for x in aliases)
        plan=_build(s,owner,model,pid,idx,n,tid,peers[0],slot,1)
        need(plan['body']==body,'独立身体轨道不一致')
        return dict(plan,peers=peers)
    pid,idx,n,tid,peer=_identity(s,model,key,slot)
    if groups[key]['kind']=='segments':
        guard,attack=key,'%d/%d'%peer
    else:
        guard,attack='g'+str(peer[0]),slot
        need(groups[key]['kind']=='skill' and guard in groups and groups[guard]['kind']=='segments'
             and '%d/%d'%peer in groups[guard]['slots'],'共用方不是独立守备')
    route=guard_bridge.table_binding(owner,1,guard)
    need(route and route[3]==len(groups[guard]['slots']),'没有唯一守备声明')
    attacks=[k for k,g in groups.items() if g['kind']=='skill' and attack in g['slots']]
    duel=guard_bridge.DUEL_PEERS.get((owner,1,guard))
    if duel:
        sid,expected,digest,ids,tracks=guard_bridge.FORM_GUARDS[owner,1,guard]
        need(not attacks and key==guard and route[1]==int(sid) and route[3]==1 and
             peer==duel and model==expected and s.digest==digest and (tid,)==ids and
             (s._body_track(tid,model)[0],)==tracks,'拼点共用动作身份不匹配')
    else:
        need(len(attacks)==1 and key in (guard,attacks[0]),'没有唯一的共用攻击技能')
    if key!=guard:
        skill=a.index()['people'][owner]['skills'].get(key)
        need(skill and groups[key]['slots']==[str(skill['detail'])+'/'+str(i-1) for i in skill['parts']]
             and groups[key]['slots'].count(slot)==1 and not a.track_links(owner,1).get(key)
             and not a.uniform_spec(owner,1,key),'攻击币位没有独立对应关系')
    return _build(s,owner,model,pid,idx,n,tid,peer,slot,1)

def _fourth(s,owner,key,slot):
    import phase_bindings as pb
    need(owner=='11115' and (key,slot) in (('1111506','12/2'),('1111506','12/3'),('1111507','13/4')) and pb.shared(owner),'仅限已确认的同组币位')
    model,form=a.index()['phases'][owner][3]
    need(form==3 and s.digest==pb.MODELS[model][0],'第四形态版本不符')
    pid,idx,n,tid,peer=_identity(s,model,key,slot,same=True)
    if key=='1111507':
        need(tid==-514818045766423434 and peer==(16,0) and
             a.group_skills(owner,4)[key]['slots']==['13/'+str(i) for i in range(5)],'末段共用关系变化')
        return _build(s,owner,model,pid,idx,n,tid,peer,slot,4)
    need(tid==-2854890409125723884 and peer==(12,5-n) and
         a.group_skills(owner,4)[key]['slots']==['12/'+str(i) for i in range(5)],'共用币序变化')
    return _build(s,owner,model,pid,idx,n,tid,peer,slot,4)

def _build(s,owner,model,pid,idx,n,tid,peer,slot,stage,*,window_body=None):
    root=s.trees[tid]
    body=window_body or s._body_track(tid,model)[0]
    dest=(body,s.trees[body]) if window_body else s.get(model,slot,a.options(owner,stage)[slot][0],shared=(tid,body))
    roots=[local(x) for x in root['m_Tracks']]
    empty=stage==1 and owner in a.EMPTY_DIRECTORS and slot in a.INDEPENDENT_TRACKS[owner]
    child=(owner=='10814' and a.motion_mirror(owner,stage,slot)) or (empty and owner=='10703')
    need(window_body or body in roots or (stage==1 and child
         and local(s.trees[body]['m_Parent']) in roots),'非独立根轨道')
    keys={tid}
    if root['m_MarkerTrack']['m_PathID']:
        ptr=root['m_MarkerTrack']
        marker=local(ptr)
        row=s.trees[marker]
        need((window_body or (stage,tid,marker) in ((4,-514818045766423434,-468966960728396682),
             (1,3158166322326154021,-6893929814474478811)))
             and local(row['m_Parent'])==tid and not s.tracks[marker] and
             sum(t.get('m_MarkerTrack')==ptr for t in s.trees.values())==1 and
             not row['m_Markers']['m_Objects'] and not row['m_Clips'] and not row['m_Children'],
             '标记轨不是已核对的独立空轨道')
        keys.add(marker)
    def add(ref,parent,depth):
        k=local(ref)
        need(k not in keys and len(keys)<128 and depth<=24 and s.tracks[k]==1,'重复、过深或共用的子轨道')
        keys.add(k)
        row=s.trees[k]
        need(local(row['m_Parent'])==parent and all(local(c['m_ParentTrack'])==k for c in row.get('m_Clips',[])),'父级关系不符')
        for child in row['m_Children']:add(child,k,depth+1)
        for marker in row.get('m_Markers',{}).get('m_Objects',[]):
            mid=local(marker)
            need(mid not in keys and mid in s.trees,'标记重复或缺失')
            keys.add(mid)
    for ref in root['m_Tracks']:add(ref,tid,1)
    need(body in keys,'未包含目标身体轨道')
    director=[]
    attached=[]
    for k,obj in s.objects.items():
        if obj.type.name!='PlayableDirector':continue
        tree=obj.read_typetree()
        if (empty or window_body) and tree['m_GameObject']==s.trees[pid]['m_GameObject']:attached.append((k,tree))
        links=[v for v in tree['m_SceneBindings'] if v['key']['m_FileID']==0 and v['key']['m_PathID'] in keys]
        if links:director.append((k,tree,links))
    if window_body:
        need(len(attached)==1 and len(director)<=1,'角色导演不唯一')
        did,scene=attached[0]
        links=director[0][2] if director else []
        need(not director or director[0][0]==did,'共用动作绑定到其他导演')
    elif empty:
        need(not director and len(attached)==1,'共用动作存在其他场景绑定')
        did,scene=attached[0]
        app=s.trees[pid]
        go=app['m_GameObject']
        refs=[local(c['component']) for c in s.objects[local(go)].read_typetree()['m_Component']]
        anim=local(app['_anim'])
        null={'m_FileID':0,'m_PathID':0}
        need(did==a.EMPTY_DIRECTORS[owner] and scene['m_Enabled']==1 and scene['m_SceneBindings']==[]
             and scene['m_PlayableAsset']==app['_playableDirector']==null
             and refs.count(pid)==refs.count(did)==1
             and [k for k in refs if s.objects[k].type.name=='Animator']==[anim]
             and s.objects[anim].read_typetree()['m_GameObject']==go,'原播放组件或动画器不一致')
        links=[]
    else:
        need(len(director)==1,'未找到唯一的场景绑定')
        did,scene,links=director[0]
        need(len({local(x['key']) for x in links})==len(links) and
             [x['value'] for x in links if local(x['key'])==body]==[s.trees[pid]['_anim']],'身体轨道未绑定到目标动画器')
    ids={}
    for k in sorted(keys):
        seed=f'MOS:guard:{s.digest}:{pid}:{idx}:{n}:{k}'
        new=int.from_bytes(sha256(seed.encode()).digest()[:8],'little')&((1<<63)-1)
        need(new and new not in s.objects and new not in ids.values(),'独立引用冲突')
        ids[k]=new
    return dict(stage=stage,owner=owner,model=model,pid=pid,idx=idx,n=n,timeline=tid,body=body,dest=dest,
                did=did,scene=scene,links=links,ids=ids,peer=peer)

# The donor playable and clip are private to this coin. The original clip,
# including all callbacks, must remain byte-identical for its own skill.
_VISUAL_SOURCES={
    '8/0':(-4411445829319769198,-1713544818641471556),
    '8/1':(-2593339972280216144,-1713544818641471556),
    '9/0':(-7383601074495938375,5597016345149879032),
    '9/1':(8681306571972165996,5597016345149879032),
    '9/2':(-7556160064592272641,5597016345149879032),
}

def with_source(s,plan,pick):
    if plan['owner']!='10606':return plan
    need(pick in _VISUAL_SOURCES and s.digest==a.TRACK_PAIRS['10606'][0],'能源循环请选择本形态其他招式')
    playable,clip=_VISUAL_SOURCES[pick]
    need(local(s.trees[playable]['m_Clip'])==clip and s.objects[clip].type.name=='AnimationClip',
         '来源动画绑定发生变化')
    ids=plan['ids'].copy()
    for k in (playable,clip):
        seed=f"MOS:visual:{s.digest}:{plan['pid']}:{plan['idx']}:{plan['n']}:{k}"
        new=int.from_bytes(sha256(seed.encode()).digest()[:8],'little')&((1<<63)-1)
        need(new and new not in s.objects and new not in ids.values() and k not in ids,'动画副本引用冲突')
        ids[k]=new
    return dict(plan,ids=ids,visual=(playable,clip))

def _donor(s,plan,pick):
    model=plan['model']
    src=s
    if plan.get('visual'):
        from UnityPy.streams import EndianBinaryReader
        playable,clip=plan['visual']
        need(plan['owner']=='10606' and _VISUAL_SOURCES[pick]==(playable,clip),'来源与动画副本不符')
        obj=copy(s.objects[clip])
        raw=obj.save_typetree(dict(obj.read_typetree(),m_Events=[]))
        src=copy(s)
        src.objects=s.objects.copy()
        view=copy(s.objects[clip])
        view.reader=EndianBinaryReader(raw,endian=view.reader.endian)
        view.byte_start=0
        view.byte_size=len(raw)
        src.objects[clip]=view
    donor=src.get(model,pick,a.options(plan['owner'],plan['stage'])[pick][0],read_only=True,allow_holds=True)
    if plan.get('visual'):
        need([local(c['m_Asset']) for c in donor[1]['m_Clips']]==[playable],'来源身体片段不唯一')
    return donor


def emit(s,plan,pick,*,plans=None,imports=()):
    from UnityPy.streams import EndianBinaryReader
    model=plan['model']
    tid=plan['timeline']
    body=plan['body']
    owner=plan['owner']
    stage=plan['stage']
    ids=plan['ids']
    if 'window' not in plan:
        peer='%d/%d'%plan['peer']
        need(pick!=peer and pick in a.options(owner,stage),'不能选回同一时间轴')
        donor=_donor(s,plan,pick)
        need(donor[0]!=body,'来源与原动作为同一身体轨道')
        trial=copy(s)
        trial.objects=s.objects.copy()
        trial.redirected=set()
        trial.donors=set()
        for k in {body}|{local(p['m_Asset']) for p in plan['dest'][1]['m_Clips']}:
            trial.objects[k]=copy(s.objects[k])
        records=trial.redirect(plan['dest'],donor)
        need(len(records)==1 and records[0][0]==f'{s.family}/{body}.{s.objects[body].type_id}','需要修改共用动画绑定')
        needed={local(c['m_Asset']) for track in (plan['dest'],donor) for c in track[1]['m_Clips']}
        need(needed.isdisjoint(s.redirected),'独立守备使用了已被修改的动画绑定')
        s.donors.update(needed)
    def decode(obj,data):
        tmp=copy(obj)
        tmp.reader=EndianBinaryReader(data,endian=obj.reader.endian)
        tmp.byte_start=0
        tmp.byte_size=len(data)
        return tmp.read_typetree()
    newbody=plan['window'][body] if 'window' in plan else decode(s.objects[body],records[0][1])
    result={}
    def store(k,original,row):
        obj=copy(s.objects[original])
        need(obj.type_id>=0 and obj.save_typetree(obj.read_typetree())==obj.get_raw_data(),'引用记录无法无损往返')
        raw=obj.save_typetree(row)
        need(k not in result and decode(obj,raw)==row,'新引用回读不一致')
        result[k]=(obj.type_id,raw)
    for k,new in ids.items():
        if plan.get('visual') and k==plan['visual'][1]:
            row=dict(s.objects[k].read_typetree(),m_Events=[])
        else:row=newbody if k==body else s.trees[k]
        store(new,k,_map(row,ids))
    for k,original,row in plan.get('extra',[]):store(k,original,row)
    if plans is None:plans=[plan]
    if not plans:return result
    need(len(plans)<=128 and all((v['pid'],v['did'])==(plan['pid'],plan['did']) for v in plans),
         '独立引用必须属于同一模型与导演')
    app=deepcopy(s.trees[plan['pid']])
    scene=deepcopy(plan['scene'])
    bundle,=(obj for obj in s.objects.values() if obj.type.name=='AssetBundle')
    meta=bundle.read_typetree()
    item,=(v for _,v in meta['m_Container'] if v['asset']==app['m_GameObject'])
    start,count=item['preloadIndex'],item['preloadSize']
    table=meta['m_PreloadTable']
    need(0<=start and 0<count<=len(table)-start,'原目录范围无效')
    refs=table[start:start+count]
    added=[]
    unique=set()
    for v in sorted(plans,key=lambda row:(row['idx'],row['n'])):
        ids=v['ids']
        need(unique.isdisjoint(ids.values()),'独立引用重复')
        unique.update(ids.values())
        for k,original,_ in v.get('extra',[]):
            need(k not in unique and dict(m_FileID=0,m_PathID=original) in refs,'事件来源未加载或冲突')
            unique.add(k)
            added.append(dict(m_FileID=0,m_PathID=k))
        ptr=app['motionList'][v['idx']]['timelineAssets'][v['n']]
        need(local(ptr)==v['timeline'],'同一币位被重复指定')
        ptr['m_PathID']=ids[v['timeline']]
        for link in v['links']:
            scene['m_SceneBindings'].append(dict(link,key=_map(link['key'],ids)))
        missing=set(ids)-{p['m_PathID'] for p in refs if not p['m_FileID']}
        if missing:
            need(v['owner']=='10712' and 'window' in v and missing<={p['m_PathID'] for p in table if not p['m_FileID']},'原预加载表未覆盖所有轨道')
            added.extend(dict(m_FileID=0,m_PathID=ids[k]) for k in sorted(missing))
        added.extend(_map(ref,ids) for ref in refs if not ref['m_FileID'] and ref['m_PathID'] in ids)
    need(len(unique)<=(256 if owner=='10611' else 128),'独立轨道数量超出回读范围')
    if imports:
        need(unique.isdisjoint(imports),'独立时间轴和外观资源编号冲突')
        added.extend(dict(m_FileID=0,m_PathID=k) for k in sorted(imports))
    store(plan['pid'],plan['pid'],app)
    if any(v['links'] for v in plans):store(plan['did'],plan['did'],scene)
    item.update(preloadIndex=len(table),preloadSize=count+len(added))
    table.extend(refs+added)
    store(bundle.path_id,bundle.path_id,meta)
    return result

def shared(s,owner,stage,key,slot):
    if stage==4 and owner=='11115' and slot in ('12/2','12/3','13/4'):return _fourth(s,owner,key,slot)
    if stage!=1:return None
    model=a.index()['phases'][owner][0][0]
    if len(s.apps.get(model,()))!=1:return None
    d,n=map(int,slot.split('/'))
    motions=[x for x in s.apps[model][0]['motionList'] if x['_motiondetail']==d]
    if len(motions)!=1 or n>=len(motions[0]['timelineAssets']):return None
    if s.refs[local(motions[0]['timelineAssets'][n])]<2:return None
    mirror=a.motion_mirror(owner,stage,slot)
    if mirror:return prepare(s,owner,key,mirror[2])
    if slot in a.INDEPENDENT_TRACKS.get(owner,()):return None  # synchronized or preflight
    if key.startswith('g'):return prepare(s,owner,key,n+1)
    groups=a.group_skills(owner,stage)
    group=groups.get(key,{})
    if group.get('kind')!='skill' or slot not in group['slots']:return None
    if not any(g['kind']=='segments' and any(
            j<len(row['timelineAssets']) and row['timelineAssets'][j]==motions[0]['timelineAssets'][n]
            for row in s.apps[model][0]['motionList'] if k=='g'+str(row['_motiondetail'])
            for j in range(len(g['slots']))) for k,g in groups.items()):return None
    return prepare(s,owner,key,group['slots'].index(slot)+1)

def verify(s,actual,expected,types,why):
    """Reconstruct every extra reference before accepting a previous local override."""
    added=actual.keys()-s.objects.keys()
    need(added and len(added)<=(256 if s.digest==WINDOWS['10611'][0] else 128) and actual.keys()==s.objects.keys()|added and added<=expected.keys(),why)
    for k,obj in actual.items():
        if k in expected:
            need(obj.type_id==types[k] and sha256(obj.get_raw_data()).hexdigest()==expected[k],why)
        if k in s.objects:
            old=s.objects[k]
            need(old.type_id==obj.type_id and (obj.get_raw_data()!=old.get_raw_data())==(k in expected),why)
    apps=[(model,v) for model,items in s.apps.items() for v in items]
    pairs=[(model,k) for model,v in apps for k in expected if s.trees.get(k) is v]
    need(len(pairs)==1,why)
    model,pid=pairs[0]
    owners=[o for o,phases in a.index()['phases'].items() if len(phases)==1 and phases[0][0]==model]
    stage=1
    if model=='11115_Outis_Middle_FatherAppearance':
        need(not owners,why)
        owners=['11115']
        stage=4
    need(len(owners)==1,why)
    owner=owners[0]
    changed=actual[pid].read_typetree()
    dest=[(row['_motiondetail'],n) for row in changed['motionList'] for n,ptr in enumerate(row['timelineAssets'])
          if not ptr['m_FileID'] and ptr['m_PathID'] in added]
    need(1<=len(dest)<=128,why)
    plans=[]
    used=set()
    staged=[]
    for d,n in dest:
        slot=f'{d}/{n}'
        groups=a.group_skills(owner,stage)
        keys=[k for k,g in groups.items() if (g['kind'] in ('skill','segments') or (owner=='10904' and k=='g7' and g.get('whole'))) and slot in g['slots']]
        if pinned(owner,stage,slot):
            need(keys,why)
            matches=[]
            for pick in a.options(owner,stage):
                try:
                    trial=copy(s)
                    trial.donors=set()
                    _,candidate=project(trial,owner,stage,slot,pick)
                    if not candidate:continue
                    records=emit(s,candidate,pick,plans=[])
                except (ValueError,KeyError,IndexError):continue
                if all(k in added and actual[k].get_raw_data()==data for k,(_,data) in records.items()):
                    s.donors.update(trial.donors)
                    matched=records
                    plan=candidate
                    matches.append(pick)
            need(matches and used.isdisjoint(matched) and expected.keys().isdisjoint(plan['ids']),why)
            used.update(matched)
            plans.append(plan)
            for key in keys:staged.append((key,groups[key]['slots'].index(slot),matches,plan,slot))
            continue
        need(len(keys)==1,why)
        key=keys[0]
        pos=groups[key]['slots'].index(slot)
        plan=_fourth(s,owner,key,slot) if stage==4 else prepare(s,owner,key,pos+1)
        need(not (expected.keys() & plan['ids'].keys()) and used.isdisjoint(plan['ids'].values()),why)
        plans.append(plan)
        original_playables={local(p['m_Asset']) for p in plan['dest'][1]['m_Clips']}
        need(not original_playables.intersection(expected),why)
        sample=actual[plan['ids'][plan['body']]].read_typetree()
        paths={local(p['m_Asset']) for p in sample['m_Clips']}
        if owner=='10606':need(len(paths)==1 and paths<=added,why)
        else:need(not paths.intersection(expected),why)
        matches=[]
        records={}
        matched=None
        for pick,title in a.options(owner,stage).items():
            try:
                candidate=with_source(s,plan,pick)
                donor=_donor(s,candidate,pick)
                ids=candidate['ids']
                if not any(ids.get(k,k) in paths for k in (local(c['m_Asset']) for c in donor[1]['m_Clips'])):continue
                records=emit(s,candidate,pick,plans=[])
            except ValueError:continue
            if all(k in expected and actual[k].get_raw_data()==data for k,(_,data) in records.items()):
                matches.append(pick)
                matched=records
        need(matches,why)
        if owner=='10606':
            need(len(matches)==1,why)
            plan=plans[-1]=with_source(s,plan,matches[0])
            need(not (expected.keys() & plan['ids'].keys()) and used.isdisjoint(plan['ids'].values()),why)
        used.update(matched)
        staged.append((key,pos,matches,plan,slot))
    need(used==added and not s.donors.intersection(expected),why)
    records=emit(s,plan,matches[0],plans=plans)
    need(all(k in expected and actual[k].get_raw_data()==data for k,(_,data) in records.items()),why)
    used.update(records)
    for k in expected.keys()-used:
        need(k in s.objects and s.objects[k].type.name=='MonoBehaviour' and
             'm_InfiniteClip' in s.trees[k] and s.tracks[k]==1,why)
        s.applied[k]=actual[k].read_typetree()
    if stage==4:
        need(not any(s._body_track(tid,model)[0] in expected
                     for tid in (-2854890409125723884,-514818045766423434)),why)
    changed_slots={v[-1] for v in staged}
    for key,pos,matches,plan,slot in staged:
        s.split_applied[(owner,stage,key,pos)]=matches
        for pair in plan.get('peers',(plan['peer'],)):
            peer='%d/%d'%pair
            if peer not in changed_slots:s.split_peers[(owner,stage,peer)]=(plan['timeline'],plan['body'])

WINDOWS={'10106': ('676e63cf6a20699e308c21b75cdc79dd0c010c03632a23add67b197cca08604f',
           1,
           {'7/0': (-8479372750005587214, (5113861348950356722,)),
            '8/0': (-6083814313000438700, (3826067556654838868,)),
            '8/1': (6440731255566412138, (757944502932384106,)),
            '9/0': (6008139351283699386, (-8207663236480004422,)),
            '9/1': (-7540897944623811729, (-8412248014966131857,)),
            '9/2': (3376005989705219565, (-5221681850563330579,))}),
 '10113': ('bf78dd030c110b00f78c4387a9f1b285b2fe093ca0a8d6b31d372a65e2d7890a',
           1,
           {'9/0': (-1204583740038492272, (-4463984842537480304,))}),
 '10212': ('9f69657a5102ceb985786edc019515c137cb8307ef8b289c3a875f2ec1741e76',
           1,
           {'10/0': (6947646613818627817, (-5959398836762257687,)),
            '8/1': (-1249882727313487759, (-154819525674186639,)),
            '9/0': (-8542399391542069298, (2900997057631434702,))}),
 '10305': ('69baa694c2a4445131661fed2aa6f725896034ad3bab03c04e88328d4064094f',
           1,
           {'9/0': (8419806639621526187, (829201077454951083,)),
            '9/1': (8346801959447063801, (497672931251809529,))}),
 '10310': ('9b80c5b171e447f0e1d45a72dad5842588f6ddca5fe1c89562d18bddc4ceed24',
           1,
           {'14/3': (3226803984281918209, (4497218182623156993,))}),
 '10316': ('2a515efdfc17644700f96a09bae1f805b76dd842b71aec850bf39734fa5c06cf',
           1,
           {'12/0': (8363513796371017479, (-3566989885017297145,)),
            '12/1': (2081106313611940717, (747528896406459245,)),
            '12/2': (-43780397818351559, (-2073177284760539079,))}),
 '10409': ('1d7e15fc90c6994cae1291ad134ad1c8f487c8815ef8e2c82c86a0ad304c3bb9',
           1,
           {'9/2': (-6130500956920780787, (3264087141919647757,))}),
 '10415': ('b0a507bc4ee4eff14759f493b52b1a58b607ea4f69f057770196b850ec921567',
           1,
           {'10/0': (-9166880764157478642, (2032119149513816334,))}),
 '10506': ('19036abffb31c92fceea5dbba87758a7eb55855c11cbccb6a0d62c2b5cc09608',
           1,
           {'9/0': (-8424300214122804954, (7406458827368401190,)),
            '9/1': (1621368507051026752, (2313592373427972416,)),
            '9/2': (8454821046213676449, (1646133956704996769,))}),
 '10515': ('89b6a2e8501143af9dc1037c2e1f66413004c1f69eadea9827996ef7a7e58bfe',
           1,
           {'9/2': (2448250327429568688, (7677281530823399600, -6791955136580396880))}),
 '10516': ('38c62cc45a6c1a6c4a9d4300b9ac3a480ce8c38b8fdae6ea7539080ff0321c59',
           1,
           {'9/0': (-6526506046274884311, (-5403606260530959063,))}),
 '10602': ('39532e0e6ee30d15cf006219ce3d2935138cadab3e3cdf541e55a34f4648cfba',
           1,
           {'8/0': (-127717328142376752, (-897962834596241200,)),
            '9/1': (-3535576714068675044, (-378556834856684004,))}),
 '10606': ('dd0f085f1a653acf0ec483c4ba2b00ba7707316d94713ae48ce1234fdf351a7d',
           1,
           {'8/0': (8125882113363886994, (2673931085528646546,)),
            '8/1': (547555155865474480, (8270597973354780080,)),
            '9/0': (224181574092791993, (-6149626678622674759,)),
            '9/1': (4163057118849352044, (5240440621211271532,)),
            '9/2': (631284151906345727, (4189092382464811775,))}),
 '10611': ('a2ad6a129afdb0c08aedf36c4a477434affbb3c3b0c1497baa80ae24b298d280',
           1,
           {'8/0': (557757585204103693, (4306949846667414029,)),
            '8/1': (1035371840169566155, (6739542674808102859,)),
            '8/2': (-4177221511207977535, (-6790040165810635327,)),
            '8/3': (1674203862489797129, (3874259111802409481,)),
            '9/2': (-6460738300624754910, (4297163191343130402,)),
            '9/3': (4929273509641254144, (-7108509818608028416,))}),
 '10614': ('c44e8c5403924a00c0927d00981e570e6600eceafecd9807f540bd851a8c9d01',
           1,
           {'8/1': (7399660068260211604, (-1674320869771449452,))}),
 '10702': ('3c64ae1d28a6f249b237012c8dfae854d0907a061e0ad097e132fb0f52417967',
           1,
           {'7/0': (2020466348429371653, (-5769059863661614843,)),
            '8/0': (594043954993798864, (7093191939057884880,)),
            '9/0': (4652041812911644970, (7467243365873869098,)),
            '9/1': (1603589018477354272, (-290516745114264288,))}),
 '10709': ('9b18676cb213a9ba00d3f258051f9b6836acf0359deac2b92cee9c60c7da58e6',
           1,
           {'9/0': (-5560583982263937967, (-8756033321142561711,)),
            '9/3': (-5247346134357964787, (-6712732286915901427,))}),
 '10711': ('9707578e8c1dbf7b53be8275f181fe733a2c8458d9b58e2b46892551307b5e89',
           1,
           {'7/1': (4436256987954741634, (-5958367674228866686,)),
            '7/2': (4436256987954741634, (-5958367674228866686,))}),
 '10712': ('155170dad07366a262bf68e88ce877ca30620aca18d73190c9919ab140a012b8',
           1,
           {'10/0': (-2692459616271655701, (-7789213104393413397,)),
            '7/0': (-2692459616271655701, (-7789213104393413397,)),
            '8/1': (4594631117549753274, (5020768800632427450,))}),
 '10715': ('8c456fb1f459edd35b6996b76f1c0b295dd509b6bfe4dc7e6ac928b7f3c61cd0',
           1,
           {'12/0': (5374897474408198031, (974880092874780559,)),
            '8/0': (7251844278208441076, (-8126758004739265804,)),
            '8/1': (6018524661389510114, (-2718465452225280542,)),
            '8/2': (-8522336432534940115, (6233335735070397997,)),
            '9/0': (5456438985407929806, (5136959365420490190,))}),
 '10717': ('742abc712fef7e0ed7b4acc51f1c82e01bdada7389d504eb0995bd8d97a8a606',
           1,
           {'10/0': (-8852430961362429572, (7648250693670115708,)),
            '10/1': (4128750604312634754, (4992107311182833026,)),
            '10/2': (4874132927224166238, (-993916131050047650,))}),
 '10803': ('58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38',
           1,
           {'8/0': (7565496252851557387, (-1338783694031023093,))}),
 '10808': ('ee15a5a7b4cebfc0beea13dbe6ebb859839b927aef53c66bfc5bd2ed2e47dddf',
           1,
           {'8/1': (6123119410805189818, (-4400413718540800838,))}),
 '10912': ('47692480445f282d9f4ce5612355f0e5c276e3054157271ed68d06c74ef456d1',
           1,
           {'7/0': (3591017969642798873, (-7074887026577080551,)),
            '8/0': (455430303600559562, (1223133923354232266,))}),
 '11017': ('e006326fab5d4fb32f55477b4bb668aa3a71c87d5269b37087923843cc8a53ad',
           1,
           {'12/0': (5872979311957387545, (-4589480167246780135,)),
            '12/1': (6045663009685050581, (-3976893723605527339,)),
            '12/2': (544552784070536306, (1135568868337544306,))}),
 '11105': ('cfd141a03d5128c50f9bb36681d97a2df8ad5e86b6e6f8c04e5209bd98fb7c62',
           1,
           {'9/0': (-9047578485368856359, (1907394020895776985,)),
            '9/1': (-7672679592363124531, (3952657619210639565,)),
            '9/2': (7000900881309854377, (-6759744650341487959,)),
            '9/3': (-3662830219690521188, (7223572517271096732,))}),
 '11106': ('6f349b78e9d44b69c2a2b4228c413a69a52be99573e49a04ae40fbf9d01b86c7',
           1,
           {'7/0': (8562462446889740559, (-5465781000061376241,))}),
 '11113': ('cd3f5ab328405ab90d1e874ac454eca822b94da6710fea5c68f2343116cc8604',
           1,
           {'9/2': (8242401099748729787, (140311954598323131,))}),
 '11116': ('ba8c06f2974705acc62b789cb9ae848df1c50f63ec1364f9a87c9b911c457616',
           1,
           {'11/0': (-9140161090870068988, (1588680194267265284,)),
            '11/1': (-3301763995660886820, (-6804438681612100388,)),
            '11/2': (-3821446913317776276, (-5800922563685690260,)),
            '12/0': (6849100601840346456, (-7842287486848293544,)),
            '12/1': (-3462819033667330090, (-4233730394141745194,)),
            '12/2': (-7504950498814225184, (-8451677586184104736,)),
            '16/0': (-840701755976206452, (-718888198341347444,)),
            '16/1': (5144879644341184911, (7547078282578373007,521504728635550095)),
            '16/2': (2312696856244410767, (7134022094818597263,))}),
 '11212': ('e1eac564bc320eeabead2d792389c75f3e84d50eb0293586aecc01ae02364ceb',
           1,
           {'8/2': (-1090418082061922025, (-6994227356312776425,))}),
 '11216': ('44d98413fa9c5a1c17f371c694879cbd449130fb47e4c2da0e78ad36d93db020',
           1,
           {'10/0': (-295219422824755582, (6503893116287782530,)),
            '10/2': (2572654805519905953, (-2356406113047595871,)),
            '10/3': (6617953647653334154, (2132677455557602442,)),
            '7/0': (-2151311460244566871, (-4092121660219831127,)),
            '7/1': (2958909998362171859, (4222425366316161491,)),
            '9/0': (-1066505033273059437, (-4054340597623236717,))})}
# Digest-bound exceptions for stock timelines with several performers, recorded
# body tracks, cuts, and shared references. Never infer the actor at runtime.
def pinned(owner,stage,slot):
    spec=WINDOWS.get(owner)
    return spec and spec[1]==stage and slot in spec[2]

def window(s,owner,stage,slot):
    digest,level,slots=WINDOWS[owner]
    tid,bodies=slots[slot]
    model=a.index()['phases'][owner][stage-1][0]
    digest=a.effective_window_digest(owner,digest,model)
    need(s.digest==digest and level==stage,'演出资源版本已变化，请重新核对')
    need(bodies,'此段由联动队友表演，无本体攻击轨道')
    need(model in s.apps and len(s.apps[model])==1,'演出模型或资源结构已变化')
    app,=s.apps[model]
    d,n=map(int,slot.split('/'))
    rows=[i for i,r in enumerate(app['motionList']) if r['_motiondetail']==d]
    if not rows:
        need(owner=='11116' and d==12 and not s.refs[tid] and
             local(s.trees[-4012863658168354872]['timelines'][n])==tid,'未定位特殊联动时间轴')
    else:
        need(len(rows)==1 and local(app['motionList'][rows[0]]['timelineAssets'][n])==tid,'本体动作槽已变化')
    need(s.trees[tid]['m_Name']==a.options(owner,stage)[slot][0],'时间轴名称已变化')
    for k in bodies:
        track=s.trees[k]
        need('m_InfiniteClip' in track and s.tracks[k]==1,'身体轨道重复')
        for _ in range(24):
            need(not track['m_Muted'],'身体轨道未启用')
            parent=local(track['m_Parent'])
            if parent==tid:break
            track=s.trees[parent]
        else:raise ValueError('演出层级不匹配')
    return model,tid,bodies,rows

def _take(s,owner,stage,pick):
    model=a.index()['phases'][owner][stage-1][0]
    if owner in ('10106','10702'):
        _,tid,(k,),_=window(s,owner,stage,pick)
        track=s.trees[k]
        if owner=='10106':
            clip=local(track['m_InfiniteClip'])
            need(not track['m_Clips'] and not s.objects[clip].read_typetree()['m_Events'],'录制片段不可借用')
            return tid,track,None
    else:
        if owner in ('11113','10912'):
            need(pick in (('7/0','8/0') if owner=='11113' else ('7/1','8/1')),'请选择已核实的攻击段')
            k,track,_,_=s.get(model,pick,a.options(owner,stage)[pick][0])
        else:k,track,_,_=s.get(model,pick,a.options(owner,stage)[pick][0],read_only=True,allow_holds=True)
        tid=local(track['m_Parent'])
    pieces=sorted(track['m_Clips'],key=lambda c:c['m_Start'])
    # Only the actual attack interval is a donor. Preserve holds and
    # changes in playback speed when projecting more than one cut.
    import re
    take=[]
    for piece in pieces:
        asset=s.trees[local(piece['m_Asset'])]
        clip=s.objects[local(asset['m_Clip'])].read_typetree()
        if re.search(r'_(Default|Move|Guard|Evade|Damaged?|Hit|Hurt|Disapear)(_|$)',clip['m_Name'],re.I):continue
        need(not clip['m_Events'] and piece['m_Duration']>0 and piece['m_TimeScale']>0
             and not piece['m_Recordable'],'来源须为无事件的独立身体片段')
        take.append(piece)
    need(take,'未找到独立攻击区间')
    if len(take)>1:
        from coin_battle import Source
        try:take=Source._continuous_take(take)
        except ValueError:pass
    return tid,track,take

def _active(s,owner,model,slot,body,new):
    import re
    active=[]
    for c in sorted(new['m_Clips'],key=lambda c:c['m_Start']):
        ref=s.trees[local(c['m_Asset'])]['m_Clip']
        if owner=='10912' and ref==dict(m_FileID=0,m_PathID=0) and c['m_Start']==0:continue
        if ref['m_FileID']:
            need(owner=='10715' and slot in ('8/0','8/1') and new['m_Name']=='Off','外部录制引用不符')
            from paired_tracks import external
            _,_,objects=external(s,model,ref['m_FileID'])
            obj=objects.get(ref['m_PathID'])
            need(obj and obj.type.name=='AnimationClip','未找到对应外部动画')
            data=obj.read_typetree()
            need(data['m_Name']==c['m_DisplayName'] and not data['m_Events'],'外部录制片段不符')
        else:data=s.objects[local(ref)].read_typetree()
        if re.search(r'_(Default|Move|Guard|Evade|Damaged?|Hit|Hurt)(_|$)',data.get('m_Name',''),re.I):continue
        if c['m_Recordable'] and owner!='10715':continue
        need(local(c['m_ParentTrack'])==body and not c['m_AnimationCurves']['m_PathID']
             and not c['m_ExposedParameterNames'],'保留额外曲线')
        active.append((c,data))
    need(active,'没有独立攻击窗口')
    return active

# These cuts belong to named allies. Only the timeline in the wearer's bundle is edited.
LINKED_ACTORS={
    '16/0':(('11216','Gregor_Salvador_','44d98413fa9c5a1c17f371c694879cbd449130fb47e4c2da0e78ad36d93db020'),),
    '16/1':(('10316','Donquixote_Wedge_','2a515efdfc17644700f96a09bae1f805b76dd842b71aec850bf39734fa5c06cf'),
            ('11017','Sinclair_Wedge_','e006326fab5d4fb32f55477b4bb668aa3a71c87d5269b37087923843cc8a53ad'))}

def linked_views(s,slot):
    from coin_battle import Source
    _,tid,bodies,_=window(s,'11116',1,slot)
    actors=LINKED_ACTORS[slot]
    need(s.refs[tid]==1 and len(bodies)==len(actors),'联动角色数量或引用不符')
    views=[]
    for body,(person,prefix,digest) in zip(bodies,actors):
        tr=s.trees[body]
        parent=s.trees[local(tr['m_Parent'])]
        need(parent['m_Name']=='UnitID_'+person and local(parent['m_Parent'])==tid and
             not tr['m_InfiniteClip']['m_PathID'] and tr['m_Clips'],'联动角色归属不符')
        model=a.index()['phases'][person][0][0]
        actor=Source(model)
        need(actor.digest==a.effective_model_sha(model,digest),'联动队友外观版本已变化')
        root,sign,_=actor._rig(model)
        actor_scale=actor._rig_scale(model)
        renderer=actor.objects[local(actor.apps[model][0]['sprenderer_charactermotion'])].read_typetree()
        need(renderer['m_Enabled'] and renderer['m_Color']['a']>0,'联动角色身体不可见')
        layers=set()
        for c in tr['m_Clips']:
            clip=s.objects[local(s.trees[local(c['m_Asset'])]['m_Clip'])].read_typetree()
            need(clip['m_Name'].startswith(prefix) and not clip['m_Events'] and not c['m_Recordable']
                 and local(c['m_ParentTrack'])==body,'联动身体区间不符')
            bindings=clip['m_ClipBindingConstant']['genericBindings']
            main=[g for g in bindings if g['path']==root]
            need(all(g['typeID']==212 and g['isPPtrCurve'] for g in main),'联动主身体绑定不符')
            if person=='11216':
                need(not renderer['m_Sprite']['m_PathID'],'联动分层主身体已变化')
                _,child=actor._layer_layout(model,[g for g in bindings if g['path']!=root and
                            not (g['typeID']==212 and g['attribute'] in (4197328169,2368279999))])
                need(not layers or child==layers,'联动分层不一致')
                layers=child
            else:need(len(main)==len(bindings)==1,'联动身体轨道不唯一')
        if not hasattr(s,'paired_files'):s.paired_files={}
        s.paired_files[person]=(actor.path,digest,None)
        if not hasattr(s,'linked_rigs'):s.linked_rigs={}
        s.linked_rigs[body]=(root,sign,layers)
        if not hasattr(s,'linked_scales'):s.linked_scales={}
        s.linked_scales[body]=actor_scale
        views.append((body,tr))
    return views

def dual_views(s,owner,stage,slot):
    model,tid,bodies,_=window(s,owner,stage,slot)
    views=[(k,s.trees[k]) for k in bodies]
    need((owner,stage,slot)==('10515',1,'9/2') and s.refs[tid]==1 and
         [tr['m_Name'] for _,tr in views]==['Off','On'],'双轨状态不符')
    root=s._rig(model)[0]
    times=[]
    for k,tr in views:
        active=_active(s,owner,model,slot,k,tr)
        need(not tr['m_InfiniteClip']['m_PathID'] and len(active)==len(tr['m_Clips'])==3,'双轨区间不完整')
        for _,clip in active:
            bindings=clip['m_ClipBindingConstant']['genericBindings']
            need(not clip['m_Events'] and len(bindings)==1 and bindings[0]['typeID']==212 and
                 bindings[0]['isPPtrCurve'] and bindings[0]['path']==root,'双轨身体绑定已变化')
        times.append([(c['m_Start'],c['m_Duration']) for c,_ in active])
    need(times[0]==times[1],'双轨时序不一致')
    return views

def transfer_target(s,owner,stage,slot,*,isolate=False):
    model,tid,bodies,_=window(s,owner,stage,slot)
    need(not (owner=='11116' and slot in ('16/0','16/1')),'此处仅有联动队友的演出，不能替换本人')
    need((s.refs[tid]<=1 or isolate) and len(bodies)==1,'该时间轴或身体轨道共用，需要先拆分')
    body,=bodies
    track=s.trees[body]
    if track['m_InfiniteClip']['m_PathID']:
        need(owner=='10106' and not track['m_Clips'] and not track['m_InfiniteClipTimeOffset']
             and s.refs[tid]==1,'录制身体轨道与原版不符')
        clip=s.objects[local(track['m_InfiniteClip'])].read_typetree()
        need(not clip['m_Events'] and not clip['m_MuscleClip']['m_LoopTime'] and
             0<clip['m_MuscleClip']['m_StopTime']<=s.trees[tid]['m_FixedDuration']+1e-6,'录制时长或事件已变化')
        return body,track
    active=_active(s,owner,model,slot,body,track)
    root=s._rig(model)[0]
    layouts=set()
    for c,data in active:
        need(all(e['objectReferenceParameter']==dict(m_FileID=0,m_PathID=0) for e in data['m_Events']),
             '原事件引用其他对象，保留原演出')
        bindings=data['m_ClipBindingConstant']['genericBindings']
        paths=[g['path'] for g in bindings if g['typeID']==212 and g['isPPtrCurve']]
        if owner=='10415' and len(paths)>1:
            # The two blue afterimages belong to this actor, not to a second unit.
            need(len(bindings)==3 and set(paths)=={root,21726012,407941757},'残影身体轨道已变化')
            s.keep_lanes=getattr(s,'keep_lanes',set())
            s.keep_lanes.add(body)
            layouts.add(None)
        elif paths.count(root)==1:
            # Keep the stock effect curves and callbacks on the verified actor.
            need(len(paths)==1 or owner in ('10113','10310','10506','10516','10602','10614','10711','10912','11212'),
                 '存在其他角色图层，已保留原演出')
            if len(paths)>1 or data['m_Events']:
                s.keep_lanes=getattr(s,'keep_lanes',set())
                s.keep_lanes.add(body)
            layouts.add(None)
        else:
            need(not data['m_Events'],'分层攻击包含回调，已保留原演出')
            if owner=='11216':
                # Width and height on the hidden sprite layers do not affect the replacement.
                bindings=[g for g in bindings if not (g['typeID']==212 and g['path'] in paths
                          and g['attribute'] in (4197328169,2368279999) and not g['isPPtrCurve'])]
            layouts.add(s._layer_layout(model,bindings))
    need(len(layouts)==1,'攻击窗口身体分层不一致')
    layout,=layouts
    if layout:s.layouts[body]=layout
    selected={id(c)for c,_ in active}
    s.preserved[body]=frozenset(i for i,c in enumerate(sorted(track['m_Clips'],key=lambda c:c['m_Start'])) if id(c) not in selected)
    return body,track

def project(s,owner,stage,slot,pick):
    import math
    model,tid,bodies,rows=window(s,owner,stage,slot)
    need(pick!=slot and pick in a.options(owner,stage),'请选择其他来源')
    if owner=='11116' and slot in ('16/0','16/1'):
        return _linked(s,slot,pick,bodies),None
    origin,source,take=_take(s,owner,stage,pick)
    need(source not in [s.trees[k] for k in bodies] and origin!=tid,'此来源与目标共用原动作')
    edited={}
    events=[]
    for body in bodies:
        raw=s.trees[body]
        new=deepcopy(raw)
        if take is None:
            stop=s.objects[local(source['m_InfiniteClip'])].read_typetree()['m_MuscleClip']['m_StopTime']
            need(not raw['m_Clips'] and s.trees[tid]['m_DurationMode']==1
                 and 0<stop<=s.trees[tid]['m_FixedDuration']+1e-6,'来源超过固定窗口')
            new['m_InfiniteClip']=source['m_InfiniteClip']
        else:
            piece=take[0]
            playable=local(piece['m_Asset'])
            ids={local(x['m_Asset']) for x in take}
            need(ids.isdisjoint(s.redirected),'来源绑定已变化')
            s.donors.update(ids)
            active=[(c,data.get('m_Events',[])) for c,data in _active(s,owner,model,slot,body,new)]
            if len(take)>1:
                from coin_battle import _project_cuts
                need(not any(e for c,e in active) and (len(active)==len(new['m_Clips']) or owner=='10912'),'请选择单段来源以保留事件与起手')
                held=[c for c in new['m_Clips'] if not any(c is a for a,_ in active)]
                new=_project_cuts(dict(new,m_Clips=[c for c,_ in active]),dict(source,m_Clips=take))
                new['m_Clips'].extend(held)
                if new!=raw:edited[body]=new
                continue
            total=sum(c['m_Duration'] for c,_ in active)
            need(total>0,'没有正时长的动作区间')
            rate=piece['m_Duration']*piece['m_TimeScale']/total
            need(math.isfinite(rate) and 0.001<=rate<=1000,'动画速率超出范围')
            cursor=piece['m_ClipIn']
            for c,callbacks in active:
                if callbacks:
                    # Preserve each event at its original timeline time; no
                    # callbacks from the donor may enter the destination.
                    kept=[]
                    for ev in callbacks:
                        offset=(ev['time']-c['m_ClipIn'])/c['m_TimeScale']
                        if 0<=offset<=c['m_Duration']:
                            import struct
                            instant=struct.unpack('<f',struct.pack('<f',cursor+offset*rate))[0]
                            kept.append(dict(ev,time=instant))
                    if kept:events.append((c,kept))
                c.update(m_Asset=piece['m_Asset'],m_ClipIn=cursor,m_TimeScale=rate,m_Recordable=0)
                cursor+=c['m_Duration']*rate
        if new!=raw:edited[body]=new
    need(len(edited)==len(bodies),'来源与原动作相同')
    if s.refs[tid]<=1 and not events:return edited,None
    need(len(bodies)==1 and rows,'此动作无法拆分')
    pid,=[k for k,v in s.trees.items() if v is s.apps[model][0]]
    d,n=map(int,slot.split('/'))
    plan=_build(s,owner,model,pid,rows[0],n,tid,(d,n),slot,stage,window_body=body)
    plan.update(window=edited,peers=[],extra=[])
    for j,(c,kept) in enumerate(events):
        donor=s.trees[playable]
        clip=local(donor['m_Clip'])
        anim=s.objects[clip].read_typetree()
        need(all(0<=v['time']<=anim['m_MuscleClip']['m_StopTime']+1e-6 for v in kept),'事件超出来源窗口')
        for key in (clip,playable):
            seed=f'MOS:window:{s.digest}:{slot}:{pick}:{j}:{key}'
            k=int.from_bytes(sha256(seed.encode()).digest()[:8],'little')&((1<<63)-1)
            need(k and k not in s.objects and k not in plan['ids'].values(),'事件引用冲突')
            if key==clip:
                record=dict(anim,m_Events=kept)
                ptr=dict(m_FileID=0,m_PathID=k)
            else:
                record=dict(donor,m_Clip=ptr)
                c['m_Asset']=dict(m_FileID=0,m_PathID=k)
            plan['extra'].append((k,key,record))
    return edited,plan

def _linked(s,slot,pick,bodies):
    # These two cuts contain no Outis attack. Match only the named
    # performers inside this linked timeline, never their other skills.
    from coin_battle import _project_cuts,binding
    choices={
        '16/0':{'16/2':(('Gregor_Salvador_',-829924821902599793),)},
        '16/1':{'11/1':(('Donquixote_Wedge_',-5415368850470183716),('Sinclair_Wedge_',4654881274960239836)),
                '11/2':(('Donquixote_Wedge_',-7223316332233272212),('Sinclair_Wedge_',-955832800318368660))}}
    need(pick in choices[slot],'请选择同一组联动角色的片段')
    origin=WINDOWS['11116'][2][pick][0]
    edited={}
    for body,(prefix,ref) in zip(bodies,choices[slot][pick]):
        target=s.trees[body]
        src=s.trees[ref]
        parent=local(src['m_Parent'])
        need(parent==origin or local(s.trees[parent]['m_Parent'])==origin,'联动角色来源不符')
        for c in target['m_Clips']+src['m_Clips']:
            asset=local(c['m_Asset'])
            play=s.trees[asset]
            clip=s.objects[local(play['m_Clip'])].read_typetree()
            need(clip['m_Name'].startswith(prefix) and not clip['m_Events']
                 and binding(play)==binding(s.trees[local(target['m_Clips'][0]['m_Asset'])])
                 and asset not in s.redirected,'联动角色或事件不匹配')
            s.donors.add(asset)
        edited[body]=_project_cuts(target,src)
    need(len(edited)==len(bodies),'联动角色数量不符')
    return edited

def borrowed(s,owner,stage,key,slot,independent):
    if pinned(owner,stage,slot):
        model,tid,bodies,rows=window(s,owner,stage,slot)
        dest=transfer_target(s,owner,stage,slot,isolate=True)
        if s.refs[tid]<=1:return dest,None
        need(rows and len(bodies)==1,'共享动作没有独立入口')
        pid,=[k for k,v in s.trees.items() if v is s.apps[model][0]]
        d,n=map(int,slot.split('/'))
        plan=_build(s,owner,model,pid,rows[0],n,tid,(d,n),slot,stage,window_body=dest[0])
        return dest,dict(plan,peers=[])
    if independent:
        pos=a.group_skills(owner,stage)[key]['slots'].index(slot)
        plan=prepare(s,owner,key,pos+1)
    else:plan=shared(s,owner,stage,key,slot)
    return (plan['dest'],plan) if plan else (s.target(owner,stage,slot),None)

def verify_borrowed(s,actual,expected,added,why):
    # Rebuild the private timelines from the stock graph. Only visual references
    # and their playback offsets may differ inside the selected attack window.
    pairs=[(model,k) for model,items in s.apps.items() for app in items for k in expected if s.trees.get(k) is app]
    if not pairs:return {},set(),[]
    need(len(pairs)==1,why)
    model,pid=pairs[0]
    owners=[(o,1) for o,ph in a.index()['phases'].items() if len(ph)==1 and ph[0][0]==model]
    if model=='11115_Outis_Middle_FatherAppearance':owners=[('11115',4)]
    need(len(owners)==1,why)
    owner,stage=owners[0]
    groups=a.group_skills(owner,stage)
    need(actual[pid].type_id==s.objects[pid].type_id,why)
    changed=actual[pid].read_typetree()
    rows=s.trees[pid]['motionList']
    need(len(rows)==len(changed['motionList']),why)
    for old,new in zip(rows,changed['motionList']):
        need(dict(new,timelineAssets=old['timelineAssets'])==old and
             len(new['timelineAssets'])==len(old['timelineAssets']),why)
    plans=[];used={};references=set();pending=[];tracks=[]
    for row in changed['motionList']:
        for i,ptr in enumerate(row['timelineAssets']):
            if ptr['m_FileID'] or ptr['m_PathID'] not in added:continue
            slot=f"{row['_motiondetail']}/{i}"
            keys=[k for k,v in groups.items() if slot in v['slots']]
            need(keys and (len(keys)==1 or pinned(owner,stage,slot)),why)
            independent=slot in a.INDEPENDENT_TRACKS.get(owner,())
            dest,plan=borrowed(s,owner,stage,keys[0],slot,independent)
            need(plan and plan['ids'][plan['timeline']]==ptr['m_PathID'] and not expected.keys() & plan['ids'].keys(),why)
            tid,stock=dest[:2]
            need(set(plan['ids'].values())<=added and
                 all(actual[v].type_id==s.objects[k].type_id for k,v in plan['ids'].items()),why)
            clone=actual[plan['ids'][tid]].read_typetree()
            raw=_map(clone,{v:k for k,v in plan['ids'].items()})
            need(dict(raw,m_Clips=stock['m_Clips'])==stock and len(raw['m_Clips'])==len(stock['m_Clips']),why)
            tracks.append((tid,raw))
            saved=s.preserved.get(tid,())
            order=sorted(range(len(stock['m_Clips'])),key=lambda j:stock['m_Clips'][j]['m_Start'])
            cursor=0.;tokens=set()
            for rank,j in enumerate(order):
                old=stock['m_Clips'][j];new=raw['m_Clips'][j]
                if rank in saved:
                    need(new==old,why)
                    continue
                asset=local(new['m_Asset'])
                need(asset in added and dict(new,m_Asset=old['m_Asset'],m_ClipIn=old['m_ClipIn'],m_TimeScale=old['m_TimeScale'])==old,why)
                if tid in getattr(s,'keep_lanes',()):
                    need(dict(new,m_Asset=old['m_Asset'])==old,why)
                else:need(new['m_TimeScale']==1 and new['m_ClipIn']==cursor,why)
                cursor+=old['m_Duration']
                from coin_transfer import PREFIX
                need(actual[asset].type_id==s.objects[local(old['m_Asset'])].type_id,why)
                play=actual[asset].read_typetree()
                need(play['m_Name'].startswith(PREFIX) and local(play['m_Clip']) in added and
                     actual[local(play['m_Clip'])].type.name=='AnimationClip',why)
                token=play['m_Name'][len(PREFIX):]
                a.unpack_choice(owner,stage,token)
                tokens.add(token)
                references.add(asset)
            need(len(tokens)==1 and cursor>0,why)
            plan['window']={tid:raw}
            records=emit(s,plan,None,plans=[])
            need(used.keys().isdisjoint(records),why)
            used.update(records)
            plans.append(plan)
            pending.append((keys,slot,tokens.pop(),plan))
    need(plans and used.keys()<=added and references.isdisjoint(used),why)
    records=emit(s,plans[0],None,plans=plans,imports=added-used.keys())
    used.update(records)
    need(used.keys()<=expected.keys() and all(actual[k].type_id==kind and actual[k].get_raw_data()==data for k,(kind,data) in used.items()),why)
    changed_slots={slot for _,slot,_,_ in pending}
    for keys,slot,token,plan in pending:
        for key in keys:
            pos=groups[key]['slots'].index(slot)
            s.split_applied[owner,stage,key,pos]=[token]
        for pair in plan.get('peers',(plan['peer'],)):
            peer='%d/%d'%pair
            if peer not in changed_slots:s.split_peers[owner,stage,peer]=(plan['timeline'],plan['body'])
    return used,references,tracks


_RESOURCE_STATIC=None
def apply_resource_overrides(doc=None):
    import copy,coin_actions as a
    global WINDOWS,LINKED_ACTORS,_RESOURCE_STATIC
    if _RESOURCE_STATIC is None:
        _RESOURCE_STATIC={'WINDOWS':copy.deepcopy(WINDOWS),'LINKED_ACTORS':copy.deepcopy(LINKED_ACTORS)}
    if doc is None:doc=a._read_resource_override_doc()
    models=doc.get('models',{});wins=doc.get('windows',{})
    WINDOWS={owner:(wins.get(owner,digest),level,copy.deepcopy(slots))
             for owner,(digest,level,slots) in _RESOURCE_STATIC['WINDOWS'].items()}
    linked={}
    for slot,rows in _RESOURCE_STATIC['LINKED_ACTORS'].items():
        out=[]
        for person,prefix,digest in rows:
            phases=a.index()['phases'].get(person) or []
            model=phases[0][0] if phases else person
            eff=models.get(a._canonical_resource_name(model))
            out.append((person,prefix,eff['sha'] if eff else digest))
        linked[slot]=tuple(out)
    LINKED_ACTORS=linked

import coin_actions as _coin_actions
_coin_actions.apply_resource_overrides()
