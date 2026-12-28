"""Resolve presentation only. Never synthesize hits, timing events or gameplay."""
import re,zlib
from story_nodes import require,frame_table,fl

def sprite_keys(asset):
    # One trailing discrete sprite column after all streamed numeric channels.
    stream=asset['stream']
    col=stream['curveCount']
    require(stream['discreteCurveCount']==1 and not asset['dense']['m_CurveCount']
            and not asset['constants']['data'],'sprite stream')
    raw=stream['data'];i=0;prev=-float('inf');keys=[]
    while i<len(raw):
        t=fl(raw[i]);n=raw[i+1];i+=2
        require(prev<t and n<=col+1 and i+n*5<=len(raw),'key bounds')
        prev=t;seen=set()
        for j in range(i,i+n*5,5):
            q=raw[j]
            require(q<=col and q not in seen,'channel')
            seen.add(q)
            if q!=col:continue
            v=fl(raw[j+4]);at=round(max(t,0)*1e6)
            require(v.is_integer() and 0<=v<len(asset['refs']) and
                    (t>=0 or (t<-1e30 and not keys)) and
                    (not keys or keys[-1][0]<at) and at<asset['stop'],'sprite index')
            keys.append([at,int(v)])
        i+=5*n
    require(keys and keys[0][0]==0 and prev==float('inf'),'key sequence')
    return keys

def motion(actor,a,aux,channel):
    p=actor['proof'];tree=p['tree'];renderers=p['renderers']
    primary=actor['renderer']
    meta={k:actor[k] for k in ('digest','animator','renderer')}
    nodes={}
    for key,row in tree.items():
        components=[]
        for rid in row['sprites']:
            r=renderers[str(rid)]
            require(r['full']==row['path'] and r['path']==row['crc'],'tree renderer')
            components.append([rid,'SpriteRenderer',dict(m_Enabled=r['enabled'] and r['active'],
                                  m_Sprite=r['sprite'],spriteName=r['label'])])
        nodes[key]=dict(path=row['path'],hash=row['crc'],components=components,
                        active=all(renderers[str(x)]['active'] for x in row['sprites']))
    root,=[int(k) for k,n in nodes.items() if not n['path']]
    data=dict(**meta,nodes=nodes,root=root,assets={str(a['aid']):dict(a,stop=a['stop']/1e6)})
    witness=dict(**meta,go=actor['go'],director=p['director'])
    poses=frame_table(dict(**witness,path=actor['path'],switches=data,node_tracks=witness),aux)[a['aid']]
    require(poses and len({k[0] for _,_,k,_ in poses})>1,'no frame transition')
    extra=int(channel)
    result=[]
    for lo,hi,(frame,mask,options),layers in poses:
        require(extra not in dict(layers) and all(r==primary or r in p['parts'] for r,_ in layers),'unowned body')
        j=sum(r<extra for r,_ in layers)
        def shift(v):return (v&((1<<j)-1))|((v>>j)<<(j+1))
        require(len(layers)<64,'full roster')
        matches=[idx for t,idx in a['channels'][channel] if t<=lo]
        sprite=a['refs'][matches[-1]][1]
        # The moving secondary sprite is verified but cannot count as a body.
        result.append((lo,hi,(frame,shift(mask),list(map(shift,options))),
                       layers[:j]+((extra,sprite),)+layers[j:]))
    return result

def presentation(name,origin,entry,actor):
    p=actor['proof'];main=actor['renderer'];anim=actor['animator']
    require(p['rootOwner']==actor['go'] and p['root']==[anim] and p['director'] and
            p['rootInfo']==[[anim,actor['go'],True]] and p['declared']==dict(m_FileID=0,m_PathID=anim),'actor root')
    r=p['renderers'][str(main)]
    require(r['enabled'] and r['active'] and actor['path']==r['path']==zlib.crc32(r['full'].encode()),'primary')
    require(origin['identity']==entry['identity_id'] and origin['paths'] and
            all(x[1:]==[origin['pair'],origin['internal']] for x in origin['paths']) and
            origin['internal'].endswith('/'+name+'.prefab'),'catalog')
    groups=entry.get('story_timeline_names') or origin['supplement']
    result={}
    for token,part in actor['parts'].items():
        d,j=token.split('/')
        require(d in ('7','8','9') and j=='0' and groups[d]==[part['name']],'slot')
        src,=origin['sections'][d]
        require(src['name']==part['name'] and src['asset']==part['timeline'] and
                re.fullmatch(r'.+_S[1-9]\d*_Timeline(?:_\d+)?',part['name']) and
                src['visual'] and src['body'] and not src['controller_events'] and not src['scene_tracks'],'timeline')
        eligible=[]
        for rec in part['records']:
            target=p['targets'].get(str(rec['track']))
            if target:
                require(len(target)==1 and target[0][0]==0 and target[0][1] and target[0][1]!=anim and
                        not any(x[0] in {v['crc'] for v in p['tree'].values()} for x in rec['curves']),'ambiguous actor')
                continue
            eligible.append(rec)
        raw,=eligible
        c,=[x for x in part['clips'] if x['track']==raw['track']]
        require(not raw['file'] and not c['binding'] and raw['mode']=='scheduled' and
                raw['parent']==part['timeline'] and raw['pid']==c['aid'] and
                raw['name']==c['anim'] and c['anim'] in src['animation_names'] and
                all(raw[k]==c[k] for k in ('duration','start','offset','speed','enabled','startBlend','endBlend')) and
                c['speed']==1 and c['enabled'] and max(c['startBlend'],c['endBlend'])<=0 and
                c['start']==c['offset']==0 and c['duration']>0,'clip')
        root=p['roots'][str(c['track'])]
        require(root['timeline']==part['timeline'] and root['live']==[[c['aid'],0,c['duration']]] and
                re.fullmatch(r'Animation Track(?: \(\d+\))?',root['name']),'track')
        a=p['clips'][str(c['aid'])]
        channel,=a['channels'];path,=a['paths']
        require(a['all_curves']==1 and a['refs']==raw['values'] and
                all(not f and i and label and not re.search('idle|evade|move|damaged',label,re.I) for f,i,label in a['refs'])
                and c['spriteIds']==[x[1] for x in a['refs']] and a['stop']==round(raw['clock']['end']*1e6)
                and a['stop']>0 and a['channels'][channel]==sprite_keys(a)==raw['keys'][str(path)],'sprite keys')
        require(a['bindings'][-1]['path']==path==p['renderers'][channel]['path'] and
                a['bindings'][-1]['isPPtrCurve'] and a['bindings'][-1]['typeID']==212 and
                a['bindings'][-1]['attribute']==0,'body path')
        poses=None
        if int(channel)==main:
            # Timelines without hit markers remain strictly visual.
            require(not src['hits'] and not src['damage_count'] and not src['attack'] and
                    not entry.get('verified_attack_details') and len(part['records'])==1 and
                    not a['stream']['curveCount'] and len(a['bindings'])==1 and c['renderer'] and
                    c['keys']==a['channels'][channel] and c['stop']==a['stop'] and
                    c['frames']==[x[2] for x in a['refs']] and
                    all(re.fullmatch(r'skill\d+(?:_\d+)?',x,re.I) for x in c['frames']),'visual pose')
        else:
            child=p['renderers'][channel]
            require(src['hits'] and src['attack'] and int(d) in entry['verified_attack_details'] and
                    not any(r['sprite'].values()) and child['enabled'] and child['active'] and
                    child['full'].startswith(r['full']+'/') and int(channel) in p['parts'] and
                    not c['renderer'] and not c['keys'] and
                    [b['attribute'] for b in a['bindings'] if b['typeID']==212]==[555744692,0],'child curve')
            poses=motion(actor,dict(a,aid=c['aid']),path,channel)
        result[token]=(dict(c,stop=a['stop']),poses)
    return result
