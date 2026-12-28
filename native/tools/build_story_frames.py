"""Build body-only windows. No slot can authorize itself via its display name."""
import json,re,sys,math,zlib
from story_nodes import frame_table,node_binding
from pathlib import Path

def check(v,why):
    if not v:raise ValueError(why)

def ident(v):
    check(type(v) is int and v and -(1<<63)<v<1<<63,'local id')
    return str(v)+'LL'

def label(s):
    check(re.fullmatch(r'[A-Za-z0-9_. ,()-]{1,150}',s),s)
    return json.dumps(s)

def skill_name(value):
    # A frame can be shared by several attacks. Do not accept arbitrary suffixes.
    return all(re.fullmatch(r'skill_?\d+(?:[_~]\d+[a-z]?)?(?:[~,]\d+)*(?:_(?:e[0-9]*|b|f|front|back|v[0-9]+))?',name,re.I)
               for name in re.split(r',(?=skill)',value,flags=re.I))

def scheduled_skill_frame(value):
    """An ascending numeric range is one sprite reused for several attack poses."""
    match=re.fullmatch(r'skill_?[1-9]\d*_([1-9]\d*)-([1-9]\d*)',value,re.I)
    return bool(match and int(match[1])<int(match[2]))

def check_parts(actor,c):
    # An empty primary renderer is legal only when all declared local parts
    # are accounted for, including those that are currently transparent.
    proof=actor['pieces']
    main=actor['renderer']
    check(proof['digest']==actor['digest'] and proof['renderer']==main and
          proof['anim']==actor['animator'] and len(proof['directors'])==1 and proof['directors'][0][0],'parts owner')
    renderer=proof['renderers'][str(main)]
    check(renderer[0]==actor['path'] and all(renderer[2:4]) and
          renderer[4]=={'m_FileID':0,'m_PathID':0},'primary not empty')
    record=proof['records'][str(c['aid'])]
    declared=proof['declared']
    channels=c['channels']
    check(2<=len(channels)<=63 and sorted(map(int,channels))==declared and
          main not in declared and len(set(declared))==len(declared) and
          channels==record['outputs'] and not record['keys'] and not c['keys'],'declared channels')
    paths=[]
    for pid in declared:
        row=proof['renderers'][str(pid)]
        check(pid and all(row[2:4]) and row[0]!=actor['path'],'inactive layer')
        paths.append(row[0])
    check(len(paths)==len(set(paths)) and sorted(record['curves'])==sorted([p,0,212] for p in paths),'layer path')
    check(all(not cab and bool(sp)==bool(tag) for cab,sp,tag in record['refs']) and
          c['frames']==[x[2] or '' for x in record['refs']] and
          c['spriteIds']==[x[1] for x in record['refs']] and c['stop']==record['stop'],'piece references')
    assigned=proof['assignments'].get(str(c['track']),[])
    check((c['binding']==c['track']!=0 and assigned==[actor['animator']]) or
          (not c['binding'] and not assigned and actor['unassigned']['director']==proof['directors'][0][0]),'piece actor')

def piece_pose(c,active):
    numbers=[]
    for idx in active.values():
        if not c['spriteIds'][idx]:continue
        match=re.fullmatch(r's[1-9]\d*_f[1-9]\d*_l([1-9]\d*)_(?:b|p[1-9]\d*)(?:_nd?)?',c['frames'][idx])
        if not match:return False
        numbers.append(int(match[1]))
    # Authored frames can reuse individual pieces from other skill frames.
    return len(numbers)>=2 and sorted(numbers)==list(range(1,len(numbers)+1))

def resolve_layers(actor,p,c):
    """Check direct actor provenance and the full roster for sparse sprite curves."""
    proof=actor['localProof']
    owner=actor['go'];animator=actor['animator'];primary=actor['renderer']
    check(proof['digest']==actor['digest'] and proof['director'] and
          owner==proof['rootOwner'] and proof['root']==[animator] and
          proof['rootInfo']==[[animator,owner,True]],'unique enabled root')
    declared=proof['declared']
    check(not declared['m_FileID'] and declared['m_PathID'] in (0,animator),'animator')
    assignments=proof['targets'].get(str(c['track']),[])
    if c['binding']:
        check(c['track']==c['binding'] and assignments==[[0,animator]],'director assignment')
    else:
        check(declared['m_PathID']==animator and not assignments and
              actor['unassigned']['director']==proof['director'],'unassigned track')
    root=proof['roots'][str(c['track'])]
    check(root['timeline']==p['timeline'] and root['live'].count([c['aid'],c['start'],c['duration']])==1,'root clip')
    local=proof['clips'][str(c['aid'])]
    check(local['refs']==[[0,j,k or None] for j,k in zip(c['spriteIds'],c['frames'])] and
          all(bool(tag)==bool(sprite) for _,sprite,tag in local['refs']) and
          local['stop']==c['stop'],'sprite origin')
    channels=local['channels']
    check(channels[str(primary)]==c['keys'] and (len(channels)==1 or c['channels']==channels),'body clock')
    checks=set(map(int,channels))
    parts=set(proof['parts'])
    check(len(parts)==len(proof['parts']) and len(parts|checks)<=64 and primary not in parts,'parts roster')
    table=proof['renderers']
    base=table[str(primary)]['full']
    check(table[str(primary)]['path']==actor['path'] and base.endswith('/[SpRenderer]'),'primary')
    pivot=base.rsplit('/',1)[0]+'/[Transform]DefaultEffectPivot/'
    paths=[];fixed=[];appendages={}
    for target in sorted(parts|checks):
        row=table[str(target)]
        path=row['full']
        check(target and row['active'] and row['enabled'] and row['name']==path.split('/')[-1] and
              row['path']==zlib.crc32(path.encode()) and
              sum(v['path']==row['path'] for v in table.values())==1,'layer path')
        if target in checks:paths.append(row['path'])
        if target==primary:continue
        if target in parts:
            check(path.startswith(pivot),'unrelated declared part')
            if target not in checks:
                ref=row['sprite'];value=ref['m_PathID']
                check(not ref['m_FileID'] and bool(value)==bool(row['label']) and
                      not re.search(r'idle|default|guard|move|evade|damage',row['label'] or '',re.I),'default reference')
                fixed.append((target,value))
        else:
            # Animated attachments must be children of the verified body.
            check(path.startswith(base+'/') and not any(row['sprite'].values()) and
                  re.fullmatch('[a-zA-Z]+',row['name']) and
                  not re.search(r'idle|default|guard|move|evade|damage',row['name'],re.I),'body attachment')
            appendages[target]=row['name']
    check(len(paths)==local['all_curves'] and sorted(paths)==sorted(local['paths']),'full curve set')
    return fixed,appendages

def pose_intervals(c,renderer,fixed=(),appendages=None):
    # Use the union of change times. An empty layer is also a required observation.
    curves=sorted((int(k),v) for k,v in c.get('channels',{}).items())
    split=c.get('parts_only')
    if not curves:
        check(not split,'missing parts')
        for i,(t,k) in enumerate(c['keys']):
            yield t,c['keys'][i+1][0] if i+1<len(c['keys']) else c['stop'],k,()
        return
    if not split:check(1<len(curves)<=64 and dict(curves).get(renderer)==c['keys'],'body channel')
    changes={}
    for target,keys in curves:
        check(target and keys and keys[0][0]==0,'layer onset')
        prev=-1
        for t,k in keys:
            check(prev<t<=c['stop'] and 0<=k<c['refs'],'layer clock')
            changes.setdefault(t,{})[target]=k
            prev=t
    active={}
    times=sorted(changes)
    for j,t in enumerate(times):
        active.update(changes[t])
        end=times[j+1] if j+1<len(times) else c['stop']
        if t==end:continue
        check(len(active)==len(curves),'layer roster')
        if split:
            if piece_pose(c,active):
                stack={target:c['spriteIds'][x] for target,x in active.items()}
                stack[renderer]=0
                yield t,end,None,tuple(sorted(stack.items()))
            continue
        if any(c['spriteIds'][x] and not skill_name(c['frames'][x]) and not
               (appendages and target in appendages and
                re.fullmatch(re.escape(appendages[target])+r'\d+',c['frames'][x],re.I))
               for target,x in active.items() if target!=renderer):continue
        stack=[(target,c['spriteIds'][x]) for target,x in active.items()]
        yield t,end,active[renderer],tuple(sorted(stack+list(fixed)))


def grouped_track(actor,token,p,info):
    """A parent index alone is not a form. Check all sibling skill tracks."""
    groups=actor.get('groups')
    if not groups or groups['go']!=actor['go'] or groups['digest']!=actor['digest']:return None
    data=groups['slots'].get(token)
    if not data or data['timeline']!=p['timeline']:return None
    (track,child,assign),(root,label,parent_assign)=info['chain']
    if assign or parent_assign or not root or label not in ('0','1','2'):return None
    rows=data['tracks']
    byid={x[1]:x for x in rows}
    if len(byid)!=len(rows) or len({tuple(x[0]) for x in rows})!=len(rows):return None
    if root not in byid or track not in byid:return None
    parent=byid[root];leaf=byid[track]
    if (not parent[3] or not leaf[3] or len(parent[0])!=1 or len(leaf[0])!=2 or
        leaf[0][:-1]!=parent[0] or parent[2]!=label or leaf[2]!=child):return None
    spans=[[a,start,length] for a,name,start,length,on in leaf[4] if on]
    if spans!=info['live']:return None
    for c in p['clips']:
        if c['track']==track and c['enabled']:
            if [c['aid'],c['anim'],c['start'],c['duration'],1] not in leaf[4]:return None
    # A second unmuted actor could compete even when it has no local sprite curve.
    for path,q,name,active,clips in rows:
        if active and q!=track and any(on and not re.fullmatch(r'Recorded(?: \(\d+\))?',anim)
                                     for _,anim,_,_,on in clips):return None
    phases={}
    for path,q,name,active,clips in rows:
        for _,anim,_,_,on in clips:
            match=re.fullmatch(r'(.+)_Phase(\d+)_S\d+',anim)
            if not on or not match:continue
            if len(path)!=2:return None
            ix=int(match[2])-1
            if not any(a==path[:-1] and b==str(ix) for a,_,b,_,_ in rows):return None
            key=(match[1],ix)
            if phases.setdefault(key,q)!=q:return None
    if phases:
        families={family for family,_ in phases}
        if len(families)!=1 or {ix for _,ix in phases}!={0,1,2}:return None
        family,=families
        if phases[family,int(label)]!=track:return None
        if not p['name'].startswith(family+'_Phase'):return None
        return dict(info,form=int(label),phase_prefix=family+'_Phase'+str(int(label)+1)+'_')
    if '_Phase' in p['name'] or any('_Phase' in x[1] for x in leaf[4]):return None
    return dict(info,form=0)


def conditional_track(actor,token,p,part):
    """Only an isolated body track, still requiring a live binding at draw."""
    record=actor.get('unassigned')
    if not record or token not in record['slots']:return None
    check(record['director'] and all(record[k]==actor[k] for k in ('go','renderer','animator','digest')),'director identity')
    info=record['slots'][token]
    check(info['timeline']==p['timeline'],'unassigned timeline')
    if len(info['chain']) not in (1,2) or part['scene_tracks'] or '_Link' in p['name']:return None
    if len(info['chain'])==2:
        info=grouped_track(actor,token,p,info)
        if not info:return None
    track,name,bindings=info['chain'][0]
    if not track or bindings or not re.fullmatch(r'Animation ?Track(?: \(\d+\))?',name):return None
    if {c['track'] for c in p['clips'] if c['renderer'] and (c['keys'] or c.get('parts_only'))}!={track}:return None
    if any(c['binding'] for c in p['clips'] if c['track']==track):return None
    if 'trackProof' in actor and token in actor['trackProof']['tokens']:
        records=actor['trackProof']['record']['parts'][token]['records']
        if len(records)==1 and records[0]['mode']=='infinite':
            r=records[0]
            stop=round(r['clock']['end']*1e6)
            check(track==r['track'] and info['live']==[[r['pid'],0,stop]],'live clock')
            return dict(info,recorded=(r['pid'],r['name']))
    if actor.get('legacy_visual') is True:
        return dict(info,numbered_model=actor['owner_model'])
    return info

def observed_only(info,c):
    if not info or c['track']!=info['chain'][0][0]:return False
    numbered=info.get('numbered_model') and numbered_body(info['numbered_model'],c)
    if info.get('recorded') and info['recorded']!=(c['aid'],c['anim']):return False
    if not info.get('recorded') and not numbered and not re.search(r'(?:^|_)S\d+(?=$|[_ ])',c['anim'],re.I):return False
    if re.search(r'(?i)(?:^|_)(idle|default|guard|defense|move|evade|damaged|special|duel|parrying|summon|start|end|ready|link|reload)(?:$|[_ ])',c['anim']):return False
    if 'phase_prefix' in info and not c['anim'].startswith(info['phase_prefix']):return False
    spans=info['live']
    current=[c['aid'],c['start'],c['duration']]
    if spans.count(current)!=1:return False
    for other in spans:
        animation,start,length=other
        if not animation or length<=0:return False
        if other!=current and min(start+length,c['start']+c['duration'])>max(start,c['start']):return False
    return True

def isolated_span(c,clips,stop):
    # Keep the original clip clock. Round blend exclusions outwards and
    # exclude the union of the overlapping starts/ends of sibling clips.
    start=c['start']
    low=start+max(0,math.ceil(c['startBlend']*1e6))
    high=min(stop,start+c['duration']-max(0,math.ceil(c['endBlend']*1e6)))
    for x in clips:
        if x is c or not x['enabled'] or not (x['renderer'] or x['track']==c['track']):continue
        a=x['start'];b=a+x['duration']
        if b<=start or a>=stop:continue
        if a<=start:low=max(low,b)
        elif b>=stop:high=min(high,a)
        else:return start,start
    return low,high


def visual_slots(name,origin,entry,actor):
    """Pre-registration stock. Bind all three attack lists without changing battle events."""
    identity=entry['identity_id']
    if identity!='story_'+name:
        base=Path(__file__).resolve().parent
        aliases=(base.parent if base.name=='tools' else base/'native')/'story/stock_appearance_aliases.inc'
        pairs=re.findall(r'\{"([^"]+)","([^"]+)"\}',aliases.read_text('utf8'))
        check([v for k,v in pairs if k==identity]==[name],'pool alias')
    check(actor['owner_model']==name and 'verified_attack_details' not in entry and origin['identity']==identity and
          isinstance(entry.get('excluded_actions'),list) and set(entry['excluded_actions'])<={'evade'} and re.fullmatch('[0-9a-f]{64}',origin['binary']) and
          origin['paths'] and origin['paths'][-1][1]==origin['pair'] and actor['localProof']['digest']==origin['current'],
          'legacy origin')
    check(set(origin['slots'])=={'7','8','9'},'legacy list')
    for d,names in origin['slots'].items():
        check(names and names==entry['story_timeline_names'][d]==[p['name'] for p in origin['sections'][d]],'legacy order')
    return (7,8,9)

def legacy_hit(part):
    return (part['damage_count']==len(part['hits'])>0 and not part['scene_tracks'] and
            not part['controller_events'] and all(0<=t<=part['duration'] and math.isfinite(lag) and lag>=0
                                                  for t,lag in part['hits']))

def numbered_body(name,c):
    stem=name.partition('_')[2].removesuffix('Appearance')
    return bool(stem and re.fullmatch(re.escape(stem)+r'_[1-9]\d*',c['anim']) and
            c['frames'] and all(re.fullmatch(r's[1-9]\d*_[1-9]\d*',x) for x in c['frames']))

def continuation_clips(actor,d,j,group,p):
    """A negative event delay never grants a hit. Only use a final visual cut
    when the same bound animation has already appeared in this skill."""
    part=group[j]
    if (not j or j!=len(group)-1 or part['attack'] or not part['visual'] or not part['body']
        or not part['hits'] or part['damage_count']!=len(part['hits']) or p['other']
        or part['scene_tracks'] or part['controller_events']
        or not all(lag==-1 and 0<=t<=part['duration'] for t,lag in part['hits'])):return []
    match=re.fullmatch(r'(.+_S[1-9]\d*)_Timeline_(\d+)',p['name'])
    if not match or int(match[2])!=j+1:return []
    name=match[1]
    def bound(c):
        return (c['enabled'] and c['binding']==c['track']!=0 and c['renderer'] and
                c['anim']==name and c['speed']==1 and c['offset']>=0 and c['duration']>0 and
                c['start']>=0 and max(c['startBlend'],c['endBlend'])<=0)
    def pose(c):
        return {k:v for k,v in c.items() if k not in ('start','duration','offset','track','binding','startBlend','endBlend')}
    previous=[]
    for index,earlier in enumerate(group[:j]):
        src=actor['parts'][f'{d}/{index}']
        if (src['name']!=earlier['name'] or src['timeline']!=earlier['asset']
            or earlier['name']!=f'{name}_Timeline_{index+1}' or not earlier['attack']
            or not earlier['body'] or not earlier['visual'] or not legacy_hit(earlier)):return []
        matches=[pose(c) for c in src['clips'] if bound(c)]
        if not matches:return []
        previous.extend(matches)
    chosen=[]
    for c in p['clips']:
        if not bound(c):
            if (not c['renderer'] and not c['stop'] and c['anim']==name.rsplit('_S',1)[0]+'_Move'):continue
            return []
        if c['anim'] not in part['animation_names'] or any(pose(c)!=ref for ref in previous):return []
        chosen.append(c)
    if len({c['track'] for c in chosen})!=1:return []
    intervals=sorted((c['start'],c['start']+c['duration']) for c in p['clips'])
    if any(a[1]>b[0] for a,b in zip(intervals,intervals[1:])):return []
    return chosen

def replay_windows(actor,origin,entry,index,clock,window_ids):
    """Resolve a visual slice from the same animation for an unusable cut.
    No replacement timeline is executed and no synthetic frame is added."""
    raw=actor.get('nodeProof') or actor.get('scheduledProof',{}).get('record')
    if not raw or any(raw[k]!=actor[k] for k in ('go','digest','animator','renderer','path')):return
    proof=raw['proof']
    if not proof['director'] or proof['rootOwner']!=actor['go'] or proof['root']!=[actor['animator']]:return
    def clip_record(slot,c):
        body=raw['parts'].get(slot)
        local=actor['parts'][slot]
        if not body or body['timeline']!=local['timeline'] or body['name']!=local['name']:return
        records=[r for r in body['records'] if r['pid']==c['aid'] and r['track']==c['track'] and
                 r['mode']=='scheduled' and r['start']==c['start']]
        if len(records)!=1:return
        r=records[0]
        if (not r['pid'] or r['file'] or r['name']!=c['anim'] or r['parent']!=body['timeline'] or
            not r['enabled'] or r['speed']!=1 or r['duration']<=0 or r['offset']<0 or
            max(r['startBlend'],r['endBlend'])>0 or r['clock']['begin']!=0 or r['clock']['loop'] or
            not r['track'] or any(r[k]!=c[k] for k in ('duration','offset','speed','binding','enabled','startBlend','endBlend')) or
            round(r['clock']['end']*1e6)!=c['stop'] or not c['stop']):return
        targets=proof['targets'].get(str(r['track']),[])
        if targets not in ([],[[0,0]],[[0,actor['animator']]]):return
        if c['binding']!=(c['track'] if targets==[[0,actor['animator']]] else 0):return
        return r
    for token,p in sorted(actor['parts'].items()):
        d,j=map(int,token.split('/'))
        if d not in (7,8,9) or (index,d,j) in clock or d not in entry.get('verified_attack_details',[]):continue
        group=origin['sections'][str(d)]
        if not 2<=len(group)<=32 or [g['name'] for g in group]!=entry['story_timeline_names'][str(d)]:continue
        if not all(g['attack'] and g['visual'] and g['body'] and legacy_hit(g) and
                   g['asset']==actor['parts'][f'{d}/{n}']['timeline'] and
                   g['name']==actor['parts'][f'{d}/{n}']['name'] for n,g in enumerate(group)):continue
        # Only numbered cuts of one skill. Never infer attack eligibility from a filename.
        titles=[re.fullmatch(r'(.+_S[1-9]\d*_Timeline)[_ ](\d+)(_\d+)?',g['name']) for g in group]
        if not all(titles) or len({(t[1],t[3]) for t in titles})!=1 or any(int(t[2])!=n+1 for n,t in enumerate(titles)):continue
        clips=[c for c in p['clips'] if not re.fullmatch(r'Recorded(?: \(\d+\))?',c['anim'])]
        if len(clips)!=1:continue
        c=clips[0];rec=clip_record(token,c)
        if not rec or c['anim'] not in group[j]['animation_names']:continue
        if any(x!=rec and (x['file'] or x['curves'] or not re.fullmatch(r'Recorded(?: \(\d+\))?',x['name']))
               for x in raw['parts'][token]['records']):continue
        if c['offset']<c['stop']:
            # The cut ends exactly when the first attack sprite starts.
            if not (c['renderer'] and len(c['keys'])>=2 and c['offset']==0 and
                    c['keys'][0][0]==0 and c['keys'][1][0]==c['duration'] and
                    c['frames'][c['keys'][0][1]].lower()=='idle' and
                    skill_name(c['frames'][c['keys'][1][1]]) and
                    rec['keys'].get(str(actor['path']))==c['keys']):continue
        choices=[]
        for donor in range(len(group)):
            spans=clock.get((index,d,donor))
            if not spans:continue
            slot=f'{d}/{donor}'
            at=0;start=None;end=0
            for lo,hi,w,_,_ in sorted(spans):
                ref=window_ids[w]
                if ref['aid']==c['aid']:
                    other=clip_record(slot,ref)
                    if (not other or ref['anim']!=c['anim'] or ref['anim'] not in group[donor]['animation_names'] or
                        any(other[key]!=rec[key] for key in ('curves','keys','values')) or
                        (start is not None and at!=end)):
                        start=None;break
                    if start is None:start=at
                    end=at+hi-lo
                at+=hi-lo
            if start is not None and end>start:
                choices.append((end-start,-abs(j-donor),-donor,start))
        if choices:
            duration,_,negative,start=max(choices)
            yield (index,d,j,-negative,start,duration,c['aid'],proof['director'],p['name'])

def build(roster,stock,items):
    replay=[];window_ids=[]
    clock={}
    models=[];windows=[];keys=[];slots=[];layers=[];lookup={};node_frames=[];node_masks=[]
    for name,actor in sorted(stock.items()):
        origin=roster[name]
        entry=items[name]
        legacy=actor.get('legacy_visual') is True
        details=visual_slots(name,origin,entry,actor) if legacy else entry.get('verified_attack_details',[])
        check(name==origin['model']==entry['appearance_name'] and (legacy or 'story_'+name==entry['identity_id']) and
              entry['asset_key']==origin['asset'] and actor['digest']==origin['current'] and
              re.fullmatch('[a-f0-9]{64}',actor['digest']),name)
        visual={}
        if actor.get('visual_tracks'):
            from story_visual import presentation
            check(not legacy and not set(actor).intersection(('trackProof','switches','scheduledProof','dynamic','sharedProof')),'mixed source')
            visual=presentation(name,origin,entry,actor)
            details=(7,8,9)
        shared=''
        if 'sharedProof' in actor:
            from story_shared import attach
            from copy import deepcopy
            checked=deepcopy(actor)
            attach(checked,actor['sharedProof']['source'],actor['sharedProof']['dependency'])
            check(checked==actor,'shared frame drift')
            shared=actor['sharedProof']['dependency']['sha256']
        resolved={}
        if 'trackProof' in actor:
            from story_tracks import resolve
            check(not shared and not legacy and not actor.get('dynamic'),'mixed evidence')
            resolved=resolve(actor,origin)
            dep=actor['trackProof']['dependency']
            if dep:shared=dep['sha256']
            for token,clips in resolved.items():
                check(actor['parts'][token]['clips']==clips,'derived clip drift')
        scheduled={}
        if 'scheduledProof' in actor:
            from story_tracks import scheduled_body
            check(not shared and not legacy and not resolved and 'switches' not in actor,'scheduled conflict')
            scheduled=scheduled_body(actor,origin)
            for token,clips in scheduled.items():
                check(actor['parts'][token]['clips']==clips,'scheduled clip drift')
        dynamic=actor.get('dynamic')
        if dynamic:
            check(dynamic['serialized']==0 and dynamic['director'] and
                  all(dynamic[k]==actor[k] for k in ('animator','renderer','go','digest')) and
                  not any(c['binding'] for p in actor['parts'].values() for c in p['clips']),name)
        frames=frame_table(actor) if 'switches' in actor else {}
        begin=len(windows)
        for token,p in sorted(actor['parts'].items(),key=lambda k:tuple(map(int,k[0].split('/')))):
            d,j=map(int,token.split('/'))
            if d not in details:continue
            if d not in (7,8,9):
                # Additional attack groups must be completely traceable to
                # one scheduled body track per part, with no implicit slots.
                if not (10<=d<=19 and token in scheduled):continue
                seq=entry['story_timeline_names'][str(d)]
                check(len(seq)<=32 and all(f'{d}/{i}' in scheduled for i in range(len(seq))),
                      'incomplete extended group')
                check(actor['scheduledProof']['record']['proof']['director'] and
                      (not dynamic or dynamic['director']==actor['scheduledProof']['record']['proof']['director']),
                      'extended director')
            group=origin['sections'][str(d)]
            part=group[j]
            if legacy and not legacy_hit(part):continue
            cuts=None
            if token not in visual and token not in resolved and not all((part['hits'],part['visual'],part['attack'],part['body'])):
                if legacy or dynamic or frames or token in scheduled:continue
                cuts=continuation_clips(actor,d,j,group,p)
                if not cuts:continue
            check(part['asset']==p['timeline'] and part['name']==p['name'] and
                  (token in visual or (entry['story_timeline_names'][str(d)]==[x['name'] for x in group] and
                  part['hits'])),token)
            # An unbound director requires the observed track and its live actor.
            single=dynamic and len(p['clips'])==1 and not part['scene_tracks'] and '_Link' not in p['name']
            conditional=conditional_track(actor,token,p,part) if token not in scheduled and token not in visual else None
            for c in ([visual[token][0]] if token in visual else cuts or p['clips']):
                if token in scheduled and not c['ordinary']:continue
                numbered=legacy and numbered_body(name,c)
                if legacy and (not c['renderer'] or not c['keys'] or c.get('parts_only') or single or frames):continue
                nodes=frames.get(c['aid'])
                live_node=nodes is not None and 'nodeProof' in actor and token in actor['nodeTokens']
                if token in visual:
                    nodes=visual[token][1]
                elif nodes is not None:
                    if not (c['enabled'] and c['speed']==1 and c['startBlend']<=0 and c['endBlend']<=0 and
                            not part['scene_tracks'] and '_Link' not in p['name'] and
                            c['anim']==actor['switches']['assets'][str(c['aid'])]['name'] and
                            c['anim'] in part['animation_names'] and node_binding(actor,token,p,c,live=live_node)):continue
                    check(not c['refs'] and not c['keys'] and not c.get('parts_only') and
                          c['stop']==round(actor['switches']['assets'][str(c['aid'])]['stop']*1e6),'node clock')
                elif not (c['enabled'] and (c['binding'] or single or token in scheduled or observed_only(conditional,c)) and c['renderer'] and (c['keys'] or c.get('parts_only')) and
                        c['speed']==1 and ((c.get('parts_only') and c['binding']) or
                        (c['startBlend']<=0 and c['endBlend']<=0)) and
                        (token in resolved or c['anim'] in part['animation_names'])):continue
                split=c.get('parts_only')
                if split:
                    check_parts(actor,c)
                    if not re.fullmatch(r'.+_S[1-9]\d*',c['anim']):continue
                t,base=c['start'],c['offset']
                if min(t,base)<0:continue
                stop=min(t+c['duration'],t+c['stop']-base,round(part['duration']*1e6))
                if stop<=t:continue
                # Overlapping body clips or blends do not prove the active pose.
                low=t
                if (split and c['binding']) or token in scheduled:
                    low,stop=isolated_span(c,p['clips'],stop)
                    if low>=stop:continue
                elif any(x is not c and x['enabled'] and x['binding'] and x['renderer'] and
                       min(stop,x['start']+x['duration'])>max(t,x['start']) for x in p['clips']):continue
                seq=c['keys']
                check((nodes is not None or split or seq[0][0]==0) and (token in visual or len(c['frames'])==len(c['spriteIds'])==c['refs']),token)
                fixed,attachments=resolve_layers(actor,p,c) if legacy or c.get('local_layers') else ((),None)
                first=len(keys)
                for a,b,k,stack in (nodes if nodes is not None else pose_intervals(c,actor['renderer'],fixed,attachments)):
                    check(0<=a<=b<=c['stop'],token)
                    if nodes is not None:
                        check(k[0] and k[1] and (actor['renderer'],0) in stack,'motion frame')
                    elif split:
                        check(k is None and stack and (actor['renderer'],0) in stack,'empty primary')
                    else:
                        check(0<=k<len(c['frames']),token)
                        if not c['spriteIds'][k] or not (numbered or skill_name(c['frames'][k]) or
                                (token in scheduled and scheduled_skill_frame(c['frames'][k]))):continue
                    lo,hi=max(a,base+low-t),min(b,base+stop-t)
                    if lo>=hi:continue
                    if stack and stack not in lookup:
                        lookup[stack]=len(layers)
                        layers.extend(' {%s,%s},'%(ident(r),ident(v) if v else '0LL') for r,v in stack)
                    if nodes is not None:
                        node_frames.append(' {%s,%dULL,%d,%d},'%(ident(k[0]),k[1],len(node_masks),len(k[2])))
                        node_masks.extend(' %dULL,'%bits for bits in k[2])
                    else:node_frames.append(' {0,0,0,0},')
                    clock.setdefault((len(models),d,j),[]).append((t+lo-base,t+hi-base,len(windows),len(keys),bool(c['binding'])))
                    keys.append(' {%d,%d,%s,%d,%d},'%(lo,hi,'0LL' if split or nodes is not None else ident(c['spriteIds'][k]),lookup.get(stack,0),len(stack)))
                if first==len(keys):continue
                form=(conditional or {}).get('form',0)
                if form:check(not single and not c['binding'] and 'phase_prefix' in conditional,'form evidence')
                # A track including a serialized-disabled animator is never authorized by the legacy draw API.
                director=actor['trackProof']['record']['proof']['director'] if token in resolved else 0
                if token in visual:director=actor['proof']['director']
                if live_node:director=actor['node_tracks']['director']
                if token in scheduled:director=actor['scheduledProof']['record']['proof']['director']
                slots.append(' {%s,%d,%d,%s},'%(label(p['name']),len(group),form,ident(director) if director else '0LL'))
                window_ids.append(c)
                windows.append(' {%d,%d,%d,%d,%d,%d,%d,%s,%s,%s,%s},'%(
                    d,j,t,stop,base,first,len(keys)-first,ident(p['timeline']),ident(c['binding']) if c['binding'] else '0LL',
                    ident(c['track']),ident(c['aid'])))
        for token in scheduled:
            d,j=map(int,token.split('/'))
            if d>9:
                check((len(models),d,j) in clock,'extended group missing attack frames '+token)
        if len(windows)>begin:
            for i,d,j,donor,at,length,aid,director,title in replay_windows(actor,origin,entry,len(models),clock,window_ids):
                replay.append(' {%d,%d,%d,%d,%d,%d,%s,%s,%s},'%(i,d,j,donor,at,length,ident(aid),ident(director),label(title)))
            models.append(' {%s,%s,%s,%s,%d,%d,%s},'%(label(name),label(actor['digest']),
                          ident(actor['animator']),ident(actor['renderer']),begin,len(windows)-begin,json.dumps(shared)))
    check(models,'no verified frames')
    # Unity track enumeration is not chronological. Concatenate only validated
    # attack intervals in timeline order. Gaps never become drawable poses.
    ranges=[];samples=[]
    for (model,d,j),spans in sorted(clock.items()):
        first=len(samples);duration=0;last=0
        check(len({slots[w] for _,_,w,_,_ in spans})==1,'mixed slot contract')
        for start,end,w,k,bound in sorted(spans):
            check(last<=start<end<=2147483647,'overlapping attack intervals')
            samples.append(' {%d,%d,%d},'%(w,k,duration))
            duration+=end-start
            last=end
        ranges.append(' {%d,%d,%d,%d,%d,%d,%d},'%(model,d,j,first,len(spans),duration,
                      int(any(not bound for _,_,_,_,bound in spans))))
    check(len(samples)==len(keys),'incomplete clock')
    print('models',len(models),'windows',len(windows),'keys',len(keys))
    return ''.join('static const '+decl+'[]={\n'+'\n'.join(rows)+'\n};\n' for decl,rows in [
        ('MosBodyModel story_models',models),('MosBodyWindow story_windows',windows),
        ('MosBodyKey story_keys',keys),('struct {const char *name;int count,form;int64_t liveDirector;} story_slots',slots),
        ('MosBodyLayer story_layers',layers or [' {0,0},']),
        ('struct {int64_t frame;uint64_t body;int begin,count;} story_node_frames',node_frames),
        ('uint64_t story_node_masks',node_masks or [' 0ULL,']),
        ('struct {int model,detail,part,first,count,total,dynamic;} story_ranges',ranges),
        ('struct {int window,key,elapsed;} story_samples',samples),
        ('struct {int model,detail,part,donor,start,length;int64_t animation,director;const char *title;} story_replays',replay+[' {-1},'])])

if __name__=='__main__':
    refs,frames,entries,out=map(Path,sys.argv[1:])
    def read(p):return json.loads(p.read_bytes())
    content=build(read(refs)['models'],read(frames),read(entries))
    with out.open('xb') as f:f.write(content.encode('ascii'))
