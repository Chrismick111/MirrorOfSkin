"""Index body sprite intervals. Extra source clocks never grant attack slots."""
import json,sys,re
from collections import Counter
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
# Exported sheets use alternate numbering and a few historical spellings.
# Never match a substring inside an effect name, pose, layer or movement.
_numbered=r'(?:_?[0-9]+_)?(?:skill?|sklill)(?:[0-9]+(?:[,-][0-9]+)*)?(?:_off|_on)?_[0-9]+(?:[,~][0-9]+)*(?:_[0-9]+(?:-[0-9]+)?|_[bd]| [0-9]+)?'
def skill_sprite(label):
    return re.fullmatch(_numbered+r'(?:,'+_numbered+r')*',label or '',re.I) is not None
def require(ok,why):
    if not ok:raise ValueError(why)
def composite(seq):
    # Curves have to describe one synchronous picture, including empty layers.
    streams=sorted((int(k),v) for k,v in seq.items())
    require(1<len(streams)<=64 and len({tuple(x[0] for x in v) for _,v in streams})==1,'layer clock')
    result=[]
    for i,(us,_,_) in enumerate(streams[0][1]):
        parts=[(k,s[i][1],s[i][2]) for k,s in streams]
        names=[name for _,sid,name in parts if sid]
        bodies=[sid for _,sid,name in parts if sid and name.endswith('_b')]
        match=[re.fullmatch(r'(s\d+_f\d+)_l\d+_(?:b|p\d+)',label) for label in names]
        if len(bodies)==1 and len(names)>1 and all(match) and len({m[1] for m in match})==1:
            result.append((us,bodies[0],'',tuple((k,sid) for k,sid,_ in parts)))
        else:result.append((us,0,'',()))
    return result
def original_parts(records,frames,review):
    # These parts have no transferable impact time. Their own animation can
    # still drive a body-only sample while the original director owns playback.
    held={(n,d,j,t) for n,d,j,t,reason in read(review)['restrictions'] if reason=='unconfirmed'}
    result=set()
    for name,proof in records.items():
        r=frames[name]
        require((name,r['digest'],r['animator'],r['renderer'])==
                (proof['model'],proof['sha'],proof['animator'],proof['renderer']),name)
        for part in proof['slots']:
            d,j,t=part['detail'],part['part'],part['name']
            if d not in (7,8,9) or (name,d,j,t) not in held:continue
            rows=[items for detail,items in r['rows'] if detail==d]
            require(len(rows)==1 and len(rows[0])==part['count'] and 0<=j<len(rows[0]),name)
            item=rows[0][j]
            require(item['name']==t and item['asset']==part['asset'],t)
            if not item['body']:continue
            markers=part['markers']
            # Real impacts sometimes coexist with camera and movement events.
            # Keep all of these under the original director's control. Accept
            # only independently captured cuts of this actor, never a grab.
            if proof.get('evidence')=='actor_cuts':
                if not any(isinstance(m[3],(int,float)) and m[3]>=0 and
                           set(m[-1])=={'ratios','sturnInfo'} for m in markers):continue
                if any('grab' in x.casefold() for x in part['tracks']):continue
                if len(part['clips'])!=len(item['body']) or len({x[1] for x in item['body']})!=1:continue
            else:
                if len(markers)!=1:continue
                info=markers[0][-1]
                if set(info)!={'hitCheakerInfo'} or info['hitCheakerInfo'].get('isCanNextMotion')!=1:continue
            for bind,track,aid,start,duration,scale,offset in item['body']:
                cuts=[c for c in part['clips'] if c[:2]==[track,aid] and round(c[2]*1e6)==start]
                require(len(cuts)==1,t)
                c=cuts[0]
                require((round(c[3]*1e6),round(c[4]*1e6),c[5])==(duration,offset,scale),t)
                require(c[6]<=0 and c[7]<=0,t)
            result.add((name,d,j))
    return result

def index(inventory,scans,review,out,supplement,origins=None):
    manifest=read(inventory)['models']
    blocked={(name,d,j) for name,d,j,*_ in read(review)['restrictions']}
    frames={};windows=[];points=[];players=[];speeds=[];stats=Counter()
    for path in sorted(scans.glob('*.json')):
        for name,model in read(path).items():
            m=manifest[name]
            require(name==model['model'] and name not in frames and m['sha256']==model['digest'] and path.stem==m['pair'][1],name)
            require(re.fullmatch(r'[0-9a-f]{64}',model['digest']),name)
            frames[name]=model
    require(set(frames)==set(manifest),'incomplete body data')
    layers=[];layouts={}
    for path in sorted(supplement.glob('*.json')):
        for name,r in read(path).items():
            old=frames[name]
            require(path.stem==manifest[name]['pair'][1] and all(old[k]==r[k] for k in ('digest','model','go','renderer','tracks')),name)
            if r.get('derived'):
                require(not old['animator'] and not old['tracks'] and not old['clips'] and r['animator']==r['derived'],name)
            else:require((r['animator'],r['path'])==(old['animator'],old['path']),name)
            if r.get('shared'):require(re.fullmatch('[0-9a-f]{64}',r['shared']),name)
            if not old['clips'] or r.get('shared') or r.get('poses') or r.get('overlayProof'):frames[name]=r
    observed=original_parts(read(origins),frames,review) if origins else None
    owners={}
    for name in frames:
        label=name.split('_')[1].casefold()
        require(owners.setdefault(label,name[:3])==name[:3],label)
    for name,r in sorted(frames.items()):
        first=len(windows)
        if not (r['renderer'] and r['animator'] and r['path'] is not None):
            require(not r['clips'] and not any(e and e['body'] for _,row in r['rows'] for e in row),name)
            stats['no_actor_binding']+=1
        got=set()
        for d,row in sorted(r['rows'],key=lambda pair:pair[0]):
            for j,e in enumerate(row):
                if not e or not e['asset'] or e.get('invalid'):continue
                original_only=observed is not None and (name,d,j) in observed
                if (name,d,j) in blocked and not original_only:continue
                if origins and d not in (7,8,9):continue
                if (d,j) in got:continue
                got.add((d,j))
                if re.search(r'(?i)(?:^|_)(?:ready|summon|fail|link|duel|reload|special|parrying|start|end)(?:_|$)',e['name']):continue
                # On old prefabs with no serialized binding, allow only a single
                # body track, conditional on an observed direct live binding.
                dynamic=any(not b[0] for b in e['body'])
                if dynamic and d not in (7,8,9):continue
                if dynamic and len({(b[0],b[1]) for b in e['body']})!=1:
                    # Accept only exact duplicate cuts. A physical binding
                    # observation is still mandatory for either track.
                    if any(b[0] for b in e['body']) or len({tuple(b[2:]) for b in e['body']})!=1:continue
                count=len(windows)
                candidates=[]
                for bind,track,aid,start,dur,speed,offset in e['body']:
                    if (not bind and not dynamic) or not track or not aid or min(start,offset)<0 or dur<=0:continue
                    if speed!=1 and not (origins and speed==1.5 and len(e['body'])==1):continue
                    anim,keys,stop=r['clips'][str(aid)]
                    if owners.get((anim or '').split('_')[0].casefold(),name[:3])!=name[:3]:
                        stats['foreign_clips']+=1
                        continue
                    seq=r.get('layered',{}).get(str(aid))
                    if seq:keys=composite(seq)
                    if not stop or not keys:continue
                    until=min(offset+int(dur*speed),round(stop*1e6))
                    require(all(x[0]<y[0] for x,y in zip(keys,keys[1:])),anim)
                    active=[]
                    for k,(t,sid,label,stack) in enumerate(keys):
                        lo=max(t,offset)
                        hi=min(until,keys[k+1][0] if k+1<len(keys) else until)
                        if lo>=hi:continue
                        numeric=(bind and len(r.get('poses',()))>=5 and re.search(r'_S[1-3]$',anim or '') and
                                 all(re.fullmatch('[0-9]+',x[2] or '') for x in keys))
                        poses=r.get('poseExclusions') or r.get('poses',())
                        numeric=numeric or (len(poses)>=3 and re.search(r'_S[1-3]$',anim or '') and sid not in poses
                                 and all(x[1] and (x[1] in poses or re.fullmatch('[0-9]+(?:,[0-9]+)*',x[2] or '')) for x in keys))
                        if not sid or sid in r.get('poses',()) or (not seq and not numeric and not skill_sprite(label)):
                            stats['ignored_keys']+=1
                            if (label or '').lower()=='idle':stats['idle_intervals']+=1
                            continue
                        active.append((lo,hi,sid,stack if seq else ()))
                    if not active:continue
                    require(start+dur<2**31 and offset+int(dur*speed)<2**31,anim)
                    candidates.append((bind,track,aid,start,dur,offset,active))
                # Split animations may hold a single attack sprite per cut.
                # Require motion across the same bound track in this one part.
                moving={c[:3] for c in candidates if len({k[2] for b,t,a,_,_,_,seq in candidates if (b,t,a)==c[:3] for k in seq})>=2}
                scaled=len(e['body'])==1 and e['body'][0][5]==1.5
                if origins and not original_only and moving and not scaled:continue
                for bind,track,aid,start,dur,offset,active in candidates:
                    if not origins and (bind,track,aid) not in moving:continue
                    speeds.append(3 if scaled else 2)
                    windows.append((d,j,start,start+dur,offset,len(points),len(active),e['asset'],bind,track,aid))
                    for lo,hi,sid,stack in active:
                        if stack not in layouts:
                            layouts[stack]=len(layers)
                            layers.extend(stack)
                        points.append((lo,hi,sid,layouts[stack],len(stack)))
                        if stack:stats['layer_intervals']+=1
                if len(windows)>count:stats['conditional_slots' if dynamic else 'indexed_slots']+=1
        if len(windows)>first:stats['indexed_models' if all(w[8] for w in windows[first:]) else 'conditional_models']+=1
        players.append(' {"%s","%s",%dLL,%dLL,%d,%d,"%s"},'%(name,r['digest'],r['animator'],r['renderer'],first,len(windows)-first,r.get('shared','')))
    def array(kind,name,rows):
        return 'static const '+kind+' '+name+'[]={\n'+'\n'.join(rows)+'\n};\n'
    require(windows and points,'empty frame map')
    text='/* Generated by build_player_frames.py. Intervals exclude the right endpoint. */\n'
    text+=array('MosBodyModel','body_models',players)
    text+=array('MosBodyWindow','body_windows',(' {%d,%d,%d,%d,%d,%d,%d,%dLL,%dLL,%dLL,%dLL},'%w for w in windows))
    text+=array('MosBodyKey','body_keys',(' {%d,%d,%dLL,%d,%d},'%p for p in points))
    if origins:
        text=text.replace(' body_',' origin_')
        text+=array('MosBodyLayer','origin_layers',(' {%dLL,%dLL},'%p for p in layers or [(0,0)]))
        text+='static const unsigned char origin_half_rates[]={'+','.join(map(str,speeds))+'};\n'
    else:
        require(layers,'missing composite proofs')
        text+=array('MosBodyLayer','body_layers',(' {%dLL,%dLL},'%p for p in layers))
    with out.open('xb') as f:f.write(text.encode('ascii'))
    print(dict(stats,models=len(players),windows=len(windows),intervals=len(points)))
if __name__=='__main__':index(*map(Path,sys.argv[1:]))
