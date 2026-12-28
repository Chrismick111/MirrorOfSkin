"""Only borrow a body sample. Never transfer the linked scene, clock or partner tracks."""
from pathlib import Path
import sys,json,re,collections
from build_form_cues import build,require

def read(path):return json.loads(path.read_bytes())
def q(s):
    require(re.fullmatch(r'[A-Za-z0-9_. -]{1,127}',s),s)
    return json.dumps(s)

def skill(c):
    return (c['enabled'] and c['renderer'] and len(c['frames'])==len(c['spriteIds'])==c['refs']
            and all(c['spriteIds']) and len(set(c['spriteIds']))>1 and
            any(re.match(r'(?i)^skill[0-9]+_',s) for s in c['frames']))

def owners(actor):
    # A foreign character can have the same renderer path or even a direct
    # director binding. Require the *same local clip* in a solo skill as well.
    return {c['aid'] for k,p in actor['parts'].items()
            if k.split('/')[0] in ('7','8','9') and '_Link' not in p['name']
            for c in p['clips'] if c['binding'] and skill(c)}

def owned(actor,p):
    local=owners(actor)
    return [c for c in p['clips'] if c['aid'] in local and skill(c)
            and c['duration']>0 and min(c['start'],c['offset'])>=0 and c['speed']==1 and
            max(c['startBlend'],c['endBlend'])<1e-9]

def align(a,b):
    if not (a['visual'] and b['visual'] and a['hits'] and b['hits']):return
    x,y=[[round(t*1e6) for t,_ in p['hits']] for p in (a,b)]
    if len(x)!=len(y):return
    if len(x)==1:return y[0]-x[0]
    if x==y:return 0

def windows(wb,base,out):
    actors=read(base/'actors.json')
    body={r['model']:r for r in read(base/'body.json')}
    meta=read(base/'inventory.json')['models']
    voices={m:r for p in (base/'scans').glob('*.json') for m,r in read(p).items()}
    require(actors.keys()==body.keys()==meta.keys()==voices.keys(),'incomplete records')
    for m,a in actors.items():
        require(body[m]['bundle_sha256']==a['digest']==voices[m]['sha256'] and
                body[m]['revision']==meta[m]['pair'][1] and a['go']==voices[m]['go'] and
                a['path'] and a['animator'] and not body[m]['link_errors'],m)
    table=[];audit=[];seen=set()
    for pair in read(wb/'data/appearance_pairs.json')['pairs']:
        player=pair['personality'];story=pair['appearance'].removeprefix('story_')
        if player not in actors or story not in actors:continue
        require(meta[player]['identity']==str(pair['identity']) and meta[story]['identity']==pair['pool_id'],player)
        for src,dst in [(player,story),(story,player)]:
            a,b=actors[src],actors[dst]
            for k,original in a['parts'].items():
                if '_Link' not in original['name']:continue
                d,part=map(int,k.split('/'));target=b['parts'].get(k)
                if not target or '_Link' not in target['name']:continue
                left,right=body[src],body[dst]
                if len(left['observed'][str(d)])!=len(right['observed'][str(d)]):continue
                require(d in left['accepted'] and d in right['accepted'] and
                        original['name']==left['parts'][k]['timeline'] and target['name']==right['parts'][k]['timeline'],k)
                delta=align(left['parts'][k],right['parts'][k])
                src_clips,dst_clips=owned(a,original),owned(b,target)
                # Matching complete body windows outrank a shifted impact cue.
                def signature(clips):
                    return sorted((c['start'],c['duration'],c['offset'],c['anim'].rsplit('_',1)[-1]) for c in clips)
                if delta and src_clips and signature(src_clips)==signature(dst_clips):delta=0
                report=dict(source=src,target=dst,part=k,shift=delta,source_clips=len(src_clips),target_clips=len(dst_clips),used=0)
                audit.append(report)
                if delta is None:continue
                # The source actor's observed track and clip authorize the sample.
                # The target clock is used for body imagery only, never gameplay.
                for s in src_clips:
                    for t in dst_clips:
                        begin=max(s['start'],t['start']-delta)
                        end=min(s['start']+s['duration'],t['start']+t['duration']-delta)
                        if end-begin<=1:continue
                        if re.search(r'_S\d+$',s['anim']) is None or s['anim'].rsplit('_',1)[-1]!=t['anim'].rsplit('_',1)[-1]:continue
                        # Overlapping candidate tracks are ambiguous even with a similar name.
                        if any(o is not t and min(end+delta,o['start']+o['duration'])-max(begin+delta,o['start'])>1 for o in dst_clips):continue
                        def args(row,clip,p):
                            return [str(v)+'LL' for v in (row['animator'],p['timeline'],clip['track'],clip['aid'])]
                        fields=list(map(q,(src,dst,meta[dst]['identity'],a['digest'],b['digest'],original['name'],target['name'],s['anim'],t['anim'])))
                        fields+=list(map(str,(d,part,begin,end,t['offset']+begin+delta-t['start'])))
                        fields+=args(a,s,original)+args(b,t,target)
                        valid=sorted({pid for pid,label in zip(t['spriteIds'],t['frames']) if re.match(r'(?i)^skill[0-9]+_',label)})
                        require(0<len(valid)<=32,'sprite mapping')
                        fields.extend([str(len(valid)),'{'+','.join(str(v)+'LL' for v in valid)+'}'])
                        row=' {'+','.join(fields)+'},'
                        require(row not in seen,'duplicate route')
                        seen.add(row);table.append(row)
                        report['used']+=1
    require(table,'no supported linked windows')
    with (out/'stock_link_windows.inc').open('xb') as f:f.write(('\n'.join(table)+'\n').encode('ascii'))
    with (out/'alignment.json').open('x') as f:json.dump(audit,f,indent=1)
    print('directed parts',len(audit),'with windows',sum(bool(r['used']) for r in audit),'sample windows',len(table))

def solo_recordings(base,catalog,meta,proof,a,fd):
    """Scope recorded speech to one independently animated solo performer.
    No filename prefix, team, family relation or neighboring number is evidence."""
    actors=read(base/'actors.json')
    bodies={row['model']:row for row in read(base/'body.json')}
    declared=collections.defaultdict(set)
    rejected=set()
    for model,record in catalog.items():
        actor=actors[model]
        body=bodies[model]
        require(record['sha256']==actor['digest']==body['bundle_sha256'] and
                record['go']==actor['go'] and actor['animator'] and actor['path'] and
                body['revision']==meta[model]['pair'][1] and not body['link_errors'],model)
        for cue in record['slots']:
            key=cue['key']
            if '_Link' in cue['timeline']:continue
            # A conflict on another ordinary skill is significant even if its
            # actor binding is not yet resolved. Parrying cannot establish ownership.
            slot='%d/%d'%(cue['detail'],cue['part'])
            if cue['detail'] not in range(7,17):continue
            part=actor['parts'].get(slot)
            if not part or part['timeline']!=cue['asset'] or part['name']!=cue['timeline']:
                rejected.add(key);continue
            clips=[c for c in part['clips'] if c['enabled'] and c['renderer']]
            if (not re.search(r'_S[0-9]+_Timeline(?:_|$)',part['name'],re.I)
                    or not any(skill(c) and c['binding'] and c['duration']>0 for c in clips)
                    or any(not c['binding'] for c in clips) or key in a._GUEST or key in fd._SHARED_LINES):
                rejected.add(key);continue
            declared[key].add((model,tuple(cue['guid'])))
    solo={}
    for key,claims in declared.items():
        if len(claims)!=1 or key in rejected:continue
        model,guid=next(iter(claims))
        if not meta[model]['identity'].startswith('story_'):continue
        if proof['bundles'].get(model)!=actors[model]['digest']:continue
        bank=a.INDEX['banks'].get(key)
        if not bank or any(not proof['pins'].get(name) or proof['pins'][name]!=a.INDEX['pins'].get(name)
                           for name in ('Master.bank','Master.assets.bank','Master.strings.bank',bank,bank[:-5]+'.assets.bank')):continue
        if proof['verified'].get(key)==list(guid):solo[key,guid]=model
    return solo

def unit_cast(catalog,meta,proof,a,fd):
    """Resolve an emitted key only on its original and uniquely owned voice track."""
    cast={}
    known=set(a._PROFILES) | {r[3] for stage in fd._STORY_INDEX['looks'].values() for r in stage}
    by_key={}
    for model,record in catalog.items():
        data=proof.get('unit_tracks',{}).get(model)
        if not data:continue
        ident=meta[model]['identity']
        if ident.isdigit():owner=ident
        else:
            owners={r[3] for stage in fd._STORY_INDEX['looks'].values() for r in stage
                    if r[0]==ident and r[1]==model}
            require(len(owners)==1,'ambiguous model owner')
            owner=next(iter(owners))
        require(data['digest']==record['sha256']==proof['bundles'].get(model),'track bundle')
        selected=[c for c in record['slots'] if '_Link' in c['timeline']]
        require(len(selected)==len(data['rows']),'incomplete unit evidence')
        for c,x in zip(selected,data['rows']):
            require(all(x.get(k)==v for k,v in c.items()) and all(
                type(x.get(k)) is int and x[k] for k in ('track','group','asset','playable')) and
                len({x[k] for k in ('track','group','asset','playable')})==4,'changed track or event')
            match=re.fullmatch(r'UnitID_([1-9][0-9]{2,7})',x['unitTrack'])
            if not match or not re.fullmatch(r'FMOD Custom Track_Voice(?: \([0-9]+\))?|RandomVoice_[0-9]+',x['channel']):continue
            unit=match.group(1)
            require(unit in known,'unregistered speaker')
            key=c['key']
            ids=re.findall(r'(?:^|_)(1\d{4})(?=_|$)',key)
            require(not ids or ids==[unit],'embedded speaker conflict')
            require(by_key.setdefault(key,(unit,c['guid']))==(unit,c['guid']),'ambiguous speaker')
            guest=a._GUEST.get(key)
            if guest and guest[1] and (ident,c['detail']) in guest[2]:
                require(guest[1].removeprefix('story_').split('_')[0]==unit,'guest conflict')
            # Existing bindings keep their original evidence. New assignments
            # additionally need a measured recording in the exact bank set.
            bank=a.INDEX['banks'].get(key)
            measured=bool(bank and proof['verified'].get(key)==c['guid'] and
                          all(proof['pins'].get(n) and proof['pins'][n]==a.INDEX['pins'].get(n)
                              for n in ('Master.bank','Master.assets.bank','Master.strings.bank',bank,bank[:-5]+'.assets.bank')))
            token=(model,c['asset'],c['track'],c['part'],c['detail'],c['start'],key)
            require(token not in cast,'duplicate event')
            cast[token]=unit,owner,measured
    return cast

def dialogue(wb,base,out,proof=None):
    sys.path.insert(0,str(wb))
    import _module_paths
    import faust_dialogue as fd,stock_audition as a
    timing={};unresolved=[]
    meta=read(base/'inventory.json')['models']
    catalog={m:r for f in (base/'scans').glob('*.json') for m,r in read(f).items()}
    if proof is None:proof=read(Path(__file__).with_name('link_speech_proof.json'))
    solo=solo_recordings(base,catalog,meta,proof,a,fd)
    cast=unit_cast(catalog,meta,proof,a,fd)
    declared=collections.defaultdict(set)
    for model,record in catalog.items():
        owner=meta[model]['identity']
        for cue in record['slots']:
            key=cue['key']
            if owner.isdigit() and re.findall(r'(?:^|_)(1\d{4})(?=_|$)',key)==[owner]:
                declared[owner,key].add(tuple(cue['guid']))
    def eligible(index,model,ident,cue,caption):
        tl,key,d=cue['timeline'],cue['key'],cue['detail']
        performer=None
        people=re.findall(r'(?:^|_)(1\d{4})(?=_|$)',key)
        if ident.startswith('story_'):
            performer=solo.get((key,tuple(cue['guid'])))
            ok=(caption or performer==model) and key not in fd._SHARED_LINES
            if performer and performer!=model:
                require(not caption,'conflicting speaker and caption')
                ok=False
        else:
            # The stock guest registry and exact embedded identity must agree.
            ok=people==[ident] and key not in a._GUEST and key not in fd._SHARED_LINES
        if '_Link' in tl:
            guest=a._GUEST.get(key)
            shared_recording=bool(ident.startswith('story_') and performer and performer!=model)
            if ident.isdigit() and len(people)==1 and people[0]!=ident:
                guids={tuple(c['guid']) for c in catalog[model]['slots'] if c['detail']==d and c['key']==key}
                shared_recording=len(guids)==1 and guids==declared[people[0],key]
            who=('self' if ok else 'shared' if key in fd._SHARED_LINES else
                 'guest' if shared_recording or (guest and (ident,d) in guest[2] and guest[1] and guest[1]!=ident)
                 else 'unknown')
            binding=cast.get((model,cue['asset'],cue['track'],cue['part'],d,cue['start'],key))
            if binding:
                unit,owner,measured=binding
                role='self' if unit==owner else 'guest'
                if who in ('self','guest'):require(who==role,'conflicting unit assignment')
                elif measured:
                    # A shared text reference remains shared for editing. It
                    # never transfers another unit's speech in a linked action.
                    if key in fd._SHARED_LINES:
                        require(unit in fd._SHARED_LINES[key]['owners'] and caption,'shared caption conflict')
                    who=role
                    ok=who=='self'
                if who==role:
                    speakers=index.setdefault('units',{}).setdefault(str(d),{})
                    require(speakers.setdefault(key,unit)==unit,'unit changed in the same action')
                    if (ok and measured and ident.isdigit() and guest and not guest[1] and
                            (ident,d) in guest[2] and key not in fd._SHARED_LINES and
                            not fd._event_owner(key) and (guest[0],key) not in fd._STORY_EVENTS):
                        index.setdefault('ownedCaptions',{})[key]=[d,guest[0],unit]
            roles=index.setdefault('linked',{}).setdefault(str(d),{})
            require(roles.setdefault(key,who)==who,'conflicting speaker')
        if not ok:unresolved.append([model,tl,key])
        return ok
    lines=build(wb,base/'inventory.json',base/'scans',timing,select=eligible)
    with (out/'stock_link_cues.inc').open('xb') as f:f.write(lines.encode('ascii'))
    with (out/'retain.json').open('x') as f:json.dump(unresolved,f,indent=1)
    with (out/'stock_link_times.json').open('xb') as f:
        f.write((json.dumps(timing,sort_keys=True,separators=(',',':'))+'\n').encode('ascii'))
    print('eligible lines',len(lines.splitlines()),'leave original',len(unresolved))
if __name__=='__main__':
    if len(sys.argv)==6 and sys.argv[1]=='--dialogue-only':
        wb,base,out,proof=map(Path,sys.argv[2:])
        dialogue(wb,base,out,read(proof))
        raise SystemExit()
    wb,base,out=map(Path,sys.argv[1:])
    windows(wb,base,out)
    dialogue(wb,base,out)
