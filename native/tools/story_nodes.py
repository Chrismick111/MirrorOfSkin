"""Resolve discrete activation curves under the actual animator/body hierarchy."""
import math,re,struct,zlib

def require(ok,reason):
    if not ok:raise ValueError(reason)

def fl(x):return struct.unpack('<f',struct.pack('<I',x))[0]

def switches(asset,aux=None):
    """Decode streamed GameObject switches. Do not infer a pose from clip names."""
    stream=asset['stream']
    columns={};n=0
    for b in asset['bindings']:
        if aux is not None and b['typeID']==212 and b['path']==aux:
            require((b['attribute'],b['customType'],b['isPPtrCurve']) in
                    ((555744692,0,0),(0,23,1)),'auxiliary curve')
            n+=1
            continue
        require(not b['isPPtrCurve'] and (not b['customType'] or (b['typeID'],b['attribute'],b['customType'])==(4,4,4)),'mixed channel')
        if b['typeID']==4:
            n+={1:3,2:4,3:3,4:3}[b['attribute']]
            continue
        require(b['typeID']==1 and b['attribute']==zlib.crc32(b'm_IsActive'),'other property')
        columns[n]=b['path'];n+=1
    require(columns and len(set(columns.values()))==len(columns) and
            n==stream['curveCount']+int(aux is not None) and (stream.get('discreteCurveCount') or 0)==int(aux is not None) and
            not asset['dense']['m_CurveCount'] and not asset['constants']['data'],'ambiguous columns')
    u=stream['data'];i=0;prior=-math.inf;state={};samples=[]
    while i<len(u):
        require(i+2<=len(u),'stream header')
        t,count=fl(u[i]),u[i+1];i+=2
        require(prior<t and count<=n and i+count*5<=len(u),'stream bounds')
        prior=t
        if t==math.inf:
            require(not count and i==len(u),'end')
            break
        seen=set()
        for j in range(i,i+count*5,5):
            q=u[j]
            require(q<n and q not in seen,'curve index')
            seen.add(q)
            if q not in columns:continue
            v=fl(u[j+4])
            require(v in (0,1) and u[j+1:j+4]==[0,0,0],'non-discrete switch')
            state[columns[q]]=int(v)
        i+=count*5
        if t<0:
            require(t<-1e30 and not samples,'negative key')
            continue
        at=round(t*1e6)
        require(len(state)==len(columns) and (at>samples[-1][0] if samples else at==0),'incomplete frame')
        samples.append((at,dict(state)))
    end=round(asset['stop']*1e6)
    require(prior==math.inf and samples and samples[-1][0]<=end,'stream end')
    for ix,(start,row) in enumerate(samples):
        stop=samples[ix+1][0] if ix+1<len(samples) else end
        if start<stop:yield start,stop,row

def frame_table(actor,aux=None):
    source=actor['switches'];witness=actor['node_tracks']
    require(witness['director'] and all(witness[k]==actor[k] for k in ('go','digest','animator','renderer')) and
            all(source[k]==actor[k] for k in ('digest','animator','renderer')),'owner')
    paths={};ids={};children={};primary=[]
    for key,row in source['nodes'].items():
        path=row['path'];h=row['hash']
        require(h==zlib.crc32(path.encode()) and h not in ids,'path collision')
        paths[h]=path;ids[h]=int(key)
        if path:children.setdefault(path.rsplit('/',1)[0],[]).append(row)
        for c,kind,fields in row['components']:
            if c!=actor['renderer']:continue
            require(kind=='SpriteRenderer' and fields['m_Enabled'] and not any(fields['m_Sprite'].values()),'primary')
            primary.append(path)
    require(ids[0]==source['root'] and primary==[paths[actor['path']]],'body root')
    prefix=primary[0]+'/'
    result={}
    for aid,a in source['assets'].items():
        if not any(x['typeID']==1 for x in a['bindings']):continue
        poses=[]
        for lo,hi,state in switches(a,aux):
            active=[h for h,v in state.items() if v]
            leaves=[h for h in active if not any(paths[t].startswith(paths[h]+'/') for t in active)]
            if len(leaves)!=1:continue
            h=leaves[0];path=paths[h]
            if not path.startswith(prefix):continue
            relative=path[len(prefix):]
            if aux is not None:
                relative=re.sub(r'^(Motions?/)(?:hide|show)/',r'\1',relative)
            match=re.fullmatch(r'Motions?/(?:pivot/)?s(?:kill)?([1-9]\d*)/s(?:kill)?\1_f\d+(?:[,~]\d+)*',relative,re.I)
            if not match or any(not v and path.startswith(paths[p]+'/') for p,v in state.items()):continue
            # All assigned child sprites are checked even if a damage variant is hidden.
            layers={actor['renderer']:0};body=set();variants={}
            for child in children.get(path,[]):
                require(child['active'] and not children.get(child['path']),'nested frame')
                sprites=[c for c in child['components'] if c[1]=='SpriteRenderer']
                require(len(sprites)==1,'renderer')
                renderer,_,fields=sprites[0]
                ref=fields['m_Sprite'];sprite=ref['m_PathID']
                require(fields['m_Enabled'] and not ref['m_FileID'] and renderer and renderer not in layers,'sprite reference')
                if sprite:
                    name=fields['spriteName']
                    require(name and not re.search(r'(idle|default|evade|miss|move|damaged)',name,re.I),'non-skill sprite')
                    # Secondary effects or abbreviated names can corroborate a
                    # complete frame but can never count as its body.
                    if (re.fullmatch(r's(?:kill)?\d+_f[\d,~]+_l\d+(?:_[a-z\d]+)*',name,re.I)
                        and not re.search(r'_e\d+(?:_|$)',name,re.I)):
                        body.add(renderer)
                        token=re.search(r'_p(\d+)_(n|d)(?:_\d+)?$',child['path'],re.I)
                        if token:variants[renderer]=(int(token[1]),token[2].lower())
                layers[renderer]=sprite
            require(2<=len(body) and len(layers)<=64,'body roster')
            stack=tuple(sorted(layers.items()))
            mask=sum(1<<i for i,(r,_) in enumerate(stack) if r in body)
            # Enumerate candidate visibility masks independently for each part.
            # Never infer health, damage, or current visibility from these labels.
            choices={}
            for i,(renderer,_) in enumerate(stack):
                if renderer not in variants:continue
                part,side=variants[renderer]
                choices.setdefault(part,[0,0])[int(side=='d')]|=1<<i
            require(len(choices)<=8,'variant count')
            sets={mask}
            for normal,damaged in choices.values():
                sets={x & ~omit for x in sets for omit in (normal,damaged)}
            allowed=sorted(x for x in sets if x.bit_count()>=2)
            if allowed:poses.append((lo,hi,(ids[h],mask,allowed),stack))
        result[int(aid)]=poses
    return result

def node_binding(actor,token,p,c,*,live=False):
    info=actor['node_tracks']['slots'][token]
    require(info['timeline']==p['timeline'] and actor['switches']['slots'][token]==[x['aid'] for x in p['clips']],'timeline')
    if len(info['chain'])!=1:return False
    track,label,assign=info['chain'][0]
    if not track or track!=c['track'] or not re.fullmatch(r'Animation ?Track(?: \(\d+\))?',label):return False
    if live:
        raw=actor['nodeProof']
        pr=raw['proof'];slot=raw['parts'][token]
        if assign!=[[0,0]] or c['binding'] or any(actor[k]!=raw[k] for k in ('go','animator','renderer','digest')):return False
        if (pr['director']!=actor['node_tracks']['director'] or not pr['director'] or
            pr['rootInfo']!=[[actor['animator'],actor['go'],True]] or pr['rootOwner']!=actor['go'] or
            pr['targets'].get(str(track))!=assign or slot['timeline']!=p['timeline'] or
            pr['roots'].get(str(track))!=dict(timeline=p['timeline'],name=label,live=info['live'])):return False
        recs=[r for r in slot['records'] if (r['track'],r['pid'],r.get('start'))==(track,c['aid'],c['start'])]
        if len(recs)!=1:return False
        r=recs[0]
        if (r['parent']!=p['timeline'] or r['file'] or r['mode']!='scheduled' or
            r['binding'] or r['clock']['loop'] or r['clock']['begin'] or r['name']!=c['anim'] or
            any(r[k]!=c[k] for k in ('offset','duration','speed','enabled'))):return False
    elif c['binding']:
        if c['binding']!=track or assign!=[[0,actor['animator']]]:return False
    elif assign:return False
    spans=info['live']
    current=[c['aid'],c['start'],c['duration']]
    return spans.count(current)==1 and all(a and length>0 and
        ([a,t,length]==current or min(t+length,c['start']+c['duration'])<=max(t,c['start']))
        for a,t,length in spans)
