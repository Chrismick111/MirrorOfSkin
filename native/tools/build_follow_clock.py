"""Compress observable body intervals without borrowing the actor's director or clock."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys
from build_player_frames import require,read

def tables(path,prefix):
    raw=path.read_text('ascii')
    def rows(name):
        content=raw.split(prefix+'_'+name+'[]={\n',1)[1].split('};',1)[0]
        return [json.loads('['+x.strip()[1:-2].replace('LL,',',').removesuffix('LL')+']') for x in content.splitlines()]
    return rows('models'),rows('windows'),rows('keys')

def intervals(parts):
    # Split at all real boundaries. An interval with more than one owner
    # remains with the original even if both tracks show the same sprite.
    ticks=sorted({t for a,b,_,_ in parts for t in (a,b)})
    for a,b in zip(ticks,ticks[1:]):
        active=[(w,k) for start,end,w,k in parts if start<=a and end>=b]
        if len(active)==1:yield (a,b,*active[0])

def parallel_cuts(ranges,windows,points):
    # Two different rendered forms may share the exact same source clock.
    # Never guess the visible form and never offer this clock to a target.
    tracks=defaultdict(set)
    for _,_,wi,_ in ranges:
        w=windows[wi]
        if not w[8] or w[8]!=w[9]:return []
        tracks[w[9]].add(wi)
    if len(tracks)!=2:return []
    left,right=[sorted(ws,key=lambda i:windows[i][2]) for ws in tracks.values()]
    if len(left)!=len(right):return []
    pairs=[];end=-1
    for a,b in zip(left,right):
        u,v=windows[a],windows[b]
        if u[:5]!=v[:5] or u[6:8]!=v[6:8] or u[10]==v[10] or u[2]<end:return []
        for j in range(u[6]):
            k,l=points[u[5]+j],points[v[5]+j]
            if k[:2]!=l[:2] or k[2]==l[2] or k[4] or l[4]:return []
        end=u[3];pairs.append((a,b))
    return pairs

def generate(story,frames,supplement,out):
    models={name:r for p in frames.glob('*.json') for name,r in read(p).items()}
    for path in supplement.glob('*.json'):
        for n,r in read(path).items():
            if not models[n]['clips'] or r.get('shared') or r.get('poses') or r.get('overlayProof'):models[n]=r
    # Persona prefix comes from the verified stock roster itself. Other actors
    # in a solo or linked director may also have valid body bindings.
    owners={}
    for name in models:
        key=name.split('_')[1].casefold()
        require(owners.setdefault(key,name[:3])==name[:3],key)
    records={};spans=[];stats=Counter();foreign=set();ambiguous=[];twins=[];branches=[]
    for extra,path,prefix in [(0,'player_frames.inc','body'),(1,'player_origin_frames.inc','origin')]:
        roster,windows,points=tables(story/path,prefix)
        require([m[0] for m in roster]==sorted(models),'roster order')
        for i,(name,digest,actor,renderer,begin,count,shared) in enumerate(roster):
            r=models[name]
            require((digest,actor,renderer,shared)==(r['digest'],r['animator'],r['renderer'],r.get('shared','')),name)
            parts=defaultdict(list);cuts={}
            for wi in range(begin,begin+count):
                d,j,start,end,offset,first,num,tid,bind,track,aid=windows[wi]
                rows=[row[j] for detail,row in r['rows'] if detail==d and len(row)>j and row[j] and row[j]['asset']==tid]
                rate=1
                if extra and rows and len(rows[0]['body'])==1:rate=rows[0]['body'][0][5]
                require(rate in (1,1.5) and rows and all([bind,track,aid,start,end-start,rate,offset] in e['body'] for e in rows),name)
                anim=r['clips'][str(aid)][0] or ''
                person=owners.get(anim.split('_')[0].casefold())
                if person and person!=name[:3]:
                    foreign.add((name,d,j,anim));stats['foreign_windows']+=1
                    continue
                if not bind and not extra:
                    identity=(d,j,start,end,offset,tid,aid)
                    previous=cuts.setdefault(identity,wi)
                    if previous!=wi:
                        prior=windows[previous]
                        require(prior[9]!=track and points[prior[5]:prior[5]+prior[6]]==points[first:first+num],name)
                        twins.append((previous,wi))
                        continue
                for ki in range(first,first+num):
                    a,b,sid,_,_=points[ki]
                    require(sid and offset<=a<b<=int((end-start)*rate)+offset,'key extent')
                    den=int(rate*2)
                    lo=start+((a-offset)*2+den-1)//den
                    hi=start+((b-offset)*2+den-1)//den
                    if lo<hi:parts[d,j].append((lo,hi,wi,ki))
            for (d,j),ranges in sorted(parts.items()):
                key=i,d,j
                require(key not in records,'source and target role conflict')
                first=len(spans);elapsed=0
                role=extra
                pairs=parallel_cuts(ranges,windows,points) if not extra and d in (7,8,9) else []
                if pairs:
                    branches.extend(pairs)
                    primary={a for a,b in pairs}
                    ranges=[v for v in ranges if v[2] in primary]
                    role=2
                for a,b,w,k in intervals(ranges):
                    spans.append((a,b,w,k,elapsed))
                    elapsed+=b-a
                if not elapsed:
                    ambiguous.append([name,d,j]);continue
                # Two different sprites must each last at least a 60 Hz tick.
                # Ignore tiny tails produced by rounding cut boundaries.
                if role==0 and len({points[k][2] for a,b,w,k,_ in spans[first:] if b-a>=1000000//60})<2:
                    role=3
                require(elapsed<2**31,'span overflow')
                records[key]=(role,first,len(spans)-first,elapsed)
                stats[('regular','original_only','parallel_source','short_source')[role]]+=1
    def arr(kind,key,rows):
        return ('static const '+kind+' '+key+'[]={\n'+''.join(' {'+','.join(map(str,row))+'},\n' for row in rows)+'};\n')
    text='/* Generated by build_follow_clock.py. Active body time only. */\n'
    text+=arr('MosFollowSlot','follow_slots',(k+records[k] for k in sorted(records)))
    text+=arr('MosFollowSpan','follow_spans',spans)
    text+=arr('MosFollowTwin','follow_twins',twins+[(-1,-1)])
    text+=arr('MosFollowTwin','follow_branches',branches+[(-1,-1)])
    with out.open('xb') as f:f.write(text.encode('ascii'))
    print(json.dumps(dict(stats=stats,spans=len(spans),ambiguous=ambiguous,twins=twins,excluded=sorted(foreign))))
if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
