"""Resolve body sprite tracks from serialized dependencies and recorded clips.
Only yields display intervals. Caller still enforces the ordinary attack plan.
"""
import math,re,zlib
from pathlib import Path

def need(ok,msg):
    if not ok:raise ValueError(msg)

def hierarchy(actor,proof):
    owner=actor['go'];anim=actor['animator'];rid=actor['renderer']
    need(proof['rootOwner']==owner and proof['root']==[anim] and proof['director'] and
         len(proof['rootInfo'])==1 and proof['rootInfo'][0][:2]==[anim,owner] and proof['rootInfo'][0][2] in (0,1) and not proof['parts'] and
         proof['declared']==dict(m_FileID=0,m_PathID=anim),'animator')
    tree=proof['tree']
    root,=[k for k,v in tree.items() if v['path']=='']
    seen=set();paths={};renderers={}
    pending=[root]
    while pending:
        q=pending.pop()
        need(q not in seen and q in tree,'tree')
        seen.add(q)
        node=tree[q];path=node['path'];crc=node['crc']
        need(crc==zlib.crc32(path.encode()),'path checksum')
        if crc in paths:
            # Duplicate non-rendering transform names cannot bind a SpriteRenderer.
            need(not node['sprites'] and not paths[crc]['sprites'] and paths[crc]['path']==path,'ambiguous path')
        paths[crc]=node
        for child in node['children']:
            v=tree[str(child)]
            need(v['path'].rpartition('/')[0]==path and v['path'].rpartition('/')[2],'parent')
            pending.append(str(child))
        for i in node['sprites']:
            row=proof['renderers'][str(i)]
            need(i and str(i) not in renderers and row['path']==crc and row['full']==path,'renderer')
            renderers[str(i)]=row
    need(len(seen)==len(tree) and renderers==proof['renderers'],'incomplete hierarchy')
    primary=renderers[str(rid)]
    need(primary['active'] and primary['enabled'] and primary['path']==actor['path'] and
         primary['full'].endswith('/[SpRenderer]'),'body')
    return paths

def allowed(name,detail,count):
    root=Path(__file__).resolve().parent
    folder=(root.parent if root.name=='tools' else root/'native')/'story'
    mask=(1<<count)-1
    for p in ('wearer_masks.inc','stock_reserved.inc','stock_bound_slots.inc'):
        for line in (folder/p).read_text('utf8').splitlines():
            if '"'+name+'"' not in line:continue
            match=re.search(r',\s*(\d+),\s*(\d+),\s*UINT32_C\((\d+)\)',line)
            need(match,'unknown exclusion format')
            d,n,bits=map(int,match.groups())
            if d==detail:
                need(n==count,'slot count')
                mask&=bits
    return mask

def materialize(actor,paths,rec,dep,scheduled=None):
    main=actor['path'];rid=actor['renderer']
    if rec['file']:
        need(dep and rec['mode']=='scheduled' and rec['file']>0 and rec['cab']==dep['cab'],'external reference')
        src=dep['animations'][str(rec['pid'])]
        need(src['paths']==[[main,212,0]] and all(not x[3] for x in src['frames']),'external clip')
        values=[x[:3] for x in src['frames']]
        series={str(main):src['keys']}
        title=src['anim'];stop=src['stop']
        need(re.fullmatch(r'.+_S[1-9]\d*',title),'animation')
    else:
        clock=rec['clock']
        need(not dep and not rec['cab'] and clock['begin']==0 and not clock['loop'] and
             (scheduled is not None or re.fullmatch(r'Recorded(?: \(\d+\))?',rec['name'])),'recorded')
        stop=round(clock['end']*1e6)
        values=rec['values'];series=rec['keys'];title=rec['name']
        need(len(values)==rec['refs'] and sorted(rec['curves'])==sorted([int(k),212,0] for k in series),'curve bindings')
    need(values and all(not f and (bool(q)==bool(tag)) for f,q,tag in values),'sprite lookup')
    channels={}
    for crc,seq in series.items():
        need(seq and seq[0][0]==0 and all(type(t) is int and 0<=t<=stop and type(i) is int and
             0<=i<len(values) and (not j or seq[j-1][0]<t) for j,(t,i) in enumerate(seq)),'key clock')
        node=paths.get(int(crc))
        # A path absent from the entire transform tree has no local binding.
        if node is None:continue
        target,=node['sprites']
        if target!=rid:
            root=paths[main]['path']+'/'
            # A disabled GuideEffect is still an animated sprite channel. Keep
            # it in the observed layer set. Never enable it or use it as body.
            if scheduled and node['path']==root+'GuideEffect':
                child=scheduled['renderers'][str(target)]
                need(child['active'] and not child['enabled'] and child['name']=='GuideEffect'
                     and child['sprite']==dict(m_FileID=0,m_PathID=0),'guide ownership')
                channels[str(target)]=seq
                continue
            need(node['path'].startswith(root) and re.fullmatch(
                 r'Effect|\[Effect\]/Effect_\d+|\[SpEffect\]/Effect_\d+/Sprite|\[SpRenderer\]Effect',
                 node['path'][len(root):]),'unrelated renderer')
            proof=scheduled if scheduled is not None else actor['trackProof']['record']['proof']
            child=proof['renderers'][str(target)]
            need(child['enabled'] and not any(child['sprite'].values()),'effect')
        channels[str(target)]=seq
    need(str(rid) in channels and stop>0,'main curve')
    if rec['mode']=='infinite':
        need(not rec['file'] and clock['scheduled']==clock['m_InfiniteClipTimeOffset']==clock['mInfiniteClipLoop']==0,'track clock')
        timing=dict(start=0,duration=stop,offset=0,speed=1,enabled=True,startBlend=0,endBlend=0)
    else:
        need(rec['mode']=='scheduled','clip mode')
        timing={k:rec[k] for k in ('start','duration','offset','speed','enabled','startBlend','endBlend')}
        need(timing['enabled'] and timing['duration']>0 and timing['speed']==1 and
             max(timing['startBlend'],timing['endBlend'])<=0,'time or blend')
    clip=dict(**timing,track=rec['track'],binding=rec['binding'],aid=rec['pid'],stop=stop,anim=title,
              renderer=True,refs=len(values),frames=[x[2] or '' for x in values],
              spriteIds=[x[1] for x in values],keys=channels[str(rid)])
    if len(channels)>1:clip['channels']=channels
    return clip

def resolve(actor,origin):
    evidence=actor['trackProof']
    raw=evidence['record'];pr=raw['proof'];dep=evidence['dependency']
    need(all(raw[k]==actor[k] for k in ('go','renderer','animator','path','digest')) and
         raw['digest']==origin['current'],'appearance')
    paths=hierarchy(actor,pr)
    if dep:
        need(re.fullmatch('[0-9a-f]{64}',dep['sha256']) and dep['sha256']!=actor['digest'] and
             re.fullmatch('cab-[0-9a-f]{32}',dep['cab']) and re.fullmatch('[0-9a-f]{32}/[0-9a-f]{32}/__data',dep['path'])
             and dep['path'].split('/')[1]==dep['revision'],'dependency')
    out={}
    for token in sorted(evidence['tokens'],key=lambda k:tuple(map(int,k.split('/')))):
        d,j=token.split('/')
        group=origin['sections'][d];part=group[int(j)]
        p=raw['parts'][token];records=p['records']
        need(p['timeline']==part['asset'] and p['name']==part['name'] and not part['scene_tracks'] and
             not part['controller_events'] and '_Link' not in p['name'] and part['hits'] and
             part['damage_count']==len(part['hits']) and
             all(0<=t<=part['duration'] and math.isfinite(delay) and delay>=0 for t,delay in part['hits']),'timing')
        if not (allowed(origin['model'],int(d),len(group))&(1<<int(j))):continue
        track,={r['track'] for r in records}
        root=pr['roots'][str(track)]
        need(track and root['timeline']==p['timeline'] and root['name']=='Animation Track' and
             all(r['parent']==p['timeline'] and r['role']==root['name'] for r in records),'root track')
        assignments=pr['targets'].get(str(track),[])
        clips=[]
        for rec in records:
            if rec['binding']:
                need(rec['binding']==track and assignments==[[0,actor['animator']]],'assignment')
            else:
                need(not assignments and len(records)==1 and rec['mode']=='infinite','unassigned')
            c=materialize(actor,paths,rec,dep)
            if rec['mode']=='scheduled' and not rec['file']:
                need(root['live'].count([c['aid'],c['start'],c['duration']])==1,'scheduled')
            else:need(not root['live'],'extra animation')
            clips.append(c)
        need(len({(c['aid'],c['start']) for c in clips})==len(clips),'duplicate clip')
        out[token]=clips
    return out


def grouped_continuation(actor,raw,token,rows,prior):
    """Only follow the same branch and the same animation as the unique
    earlier actor. Confirmation still requires a single live actor output."""
    if len(rows)!=2 or 'groups' not in actor:return None
    d,j=map(int,token.split('/'))
    start=f'{d}/0'
    if not j or start not in prior or not prior[start]:return None
    proof=raw['proof'];layout=actor['groups']
    if layout['go']!=actor['go'] or layout['digest']!=actor['digest']:return None
    p=raw['parts'][token];schema=layout['slots'].get(token)
    if not schema or schema['timeline']!=p['timeline']:return None
    tree={t[1]:t for t in schema['tracks']}
    if len(tree)!=len(schema['tracks']) or len({tuple(t[0]) for t in tree.values()})!=len(tree):return None
    src=raw['parts'][start]
    earlier=[r for r in src['records'] if str(actor['path']) in r['keys']]
    if len({(r['parent'],r['track'],r['pid']) for r in earlier})!=1:return None
    prev=earlier[0]
    parent=proof['roots'].get(str(prev['parent']))
    if not parent or parent['timeline']!=src['timeline'] or parent['name'] not in ('0','1'):return None
    if not all(c['ordinary'] and c['aid']==prev['pid'] for c in prior[start]):return None
    variants={}
    for r in rows:
        group=tree.get(r['parent']);leaf=tree.get(r['track'])
        if not group or not leaf or not group[3] or not leaf[3] or group[4]:return None
        if len(group[0])!=1 or leaf[0][:-1]!=group[0] or leaf[2]!=r['role']:return None
        if leaf[4]!=[[r['pid'],r['name'],r['start'],r['duration'],1]]:return None
        if proof['roots'].get(str(r['parent']))!=dict(name=group[2],timeline=p['timeline'],live=[]):return None
        if any(proof['targets'].get(str(q)) for q in (r['track'],r['parent'])):return None
        if r['binding'] or r['mode']!='scheduled' or r['clock']['scheduled']!=1 or r['clock']['loop']:return None
        variants[group[2]]=r
    if set(variants)!={'0','1'}:return None
    selected=variants[parent['name']]
    other=next(r for r in rows if r is not selected)
    if selected['pid']==other['pid'] or any(selected[x]!=other[x] for x in
        ('start','duration','offset','speed','enabled','startBlend','endBlend')):return None
    if any(selected[x]!=prev[x] for x in ('pid','values','keys','curves','name','refs')):return None
    if selected['clock']['end']!=prev['clock']['end']:return None
    return selected

def scheduled_body(actor,origin):
    """Recover direct body curves only. A live director sample remains mandatory."""
    evidence=actor['scheduledProof']
    raw=evidence['record'];proof=raw['proof']
    need(all(actor[k]==raw[k] for k in ('go','renderer','animator','path','digest')) and
         raw['digest']==origin['current'],'scheduled identity')
    paths=hierarchy(actor,proof)
    out={}
    for token in sorted(evidence['tokens'],key=lambda k:tuple(map(int,k.split('/')))):
        d,j=token.split('/')
        group=origin['sections'][d];part=group[int(j)]
        p=raw['parts'][token]
        need(p['timeline']==part['asset'] and p['name']==part['name'] and
             part['body'] and part['hits'] and part['attack'] and part['visual'] and
             not part['scene_tracks'] and not part['controller_events'] and '_Link' not in p['name'] and
             all(0<=t<=part['duration'] and math.isfinite(lag) and lag>=0 for t,lag in part['hits']),'motion proof')
        if not allowed(origin['model'],int(d),len(group))&(1<<int(j)):continue
        match=re.fullmatch(r'(.+)_S[1-9]\d*_Timeline(?:[_ ]\d+)*',p['name'])
        if not match:continue
        family=match[1]
        records=p['records']
        need(all(not r['file'] for r in records),'external sibling')
        rows=[r for r in records if str(actor['path']) in r['keys']]
        if not rows:continue
        if len({r['track'] for r in rows})!=1:
            selected=grouped_continuation(actor,raw,token,rows,out)
            if not selected:continue
            records=[r for r in records if r not in rows or r is selected]
            rows=[selected]
        track=rows[0]['track'];parent=rows[0]['parent']
        if any(r['track']==track and r not in rows for r in records):continue
        if any(r['track']!=track and not re.fullmatch(r'Recorded(?: \(\d+\))?',r['name']) for r in records):continue
        if parent==p['timeline']:
            root=proof['roots'][str(track)]
            need(root['timeline']==parent and root['name']==rows[0]['role'] and
                 root['live']==[[r['pid'],r['start'],r['duration']] for r in rows],'direct clip list')
        else:
            root=proof['roots'][str(parent)]
            need(root['timeline']==p['timeline'] and root['name'] in ('0','1','2') and
                 not root['live'] and not proof['targets'].get(str(parent)),'group parent')
        targets=proof['targets'].get(str(track),[])
        need(targets in ([],[[0,0]],[[0,actor['animator']]]),'other actor')
        clips=[]
        for r in rows:
            need(track and r['mode']=='scheduled' and r['parent']==parent and
                 r['clock']['scheduled']==len(rows) and r['binding']==(track if targets==[[0,actor['animator']]] else 0)
                 and re.fullmatch(r'Animation ?Track(?: \(\d+\))?',r['role']),'track assignment')
            c=materialize(actor,paths,r,None,proof)
            need(c['anim'] in part['animation_names'] and any(
                 all(c[k]==old[k] for k in ('aid','anim','binding','track','start','offset','duration','speed','spriteIds'))
                 for old in p['clips']),'animation identity')
            c['ordinary']=bool(re.fullmatch(re.escape(family)+r'_S?[1-9]\d*',c['anim']))
            clips.append(c)
        need(len({(c['aid'],c['start']) for c in clips})==len(clips),'duplicate')
        out[token]=clips
    return out
