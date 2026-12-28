"""Match the owner's sprite channel only. Never copy camera, grab or event tracks."""
from pathlib import Path
import re,json
from story_tracks import hierarchy,need

def read(p):
    return json.loads(Path(p).read_bytes())

def track(actor,part,clip,dynamic=False):
    pr=actor['proof']
    track=clip['track']
    targets=pr['targets'].get(str(track),[])
    need(track and clip['parent']==part['timeline'] and clip['mode']=='scheduled' and
         clip['enabled'] and clip['speed']==1 and max(clip['startBlend'],clip['endBlend'])<=0 and
         min(clip['offset'],clip['start'])>=0 and clip['duration']>0,'timing')
    root=pr['roots'][str(track)]
    need(root['name']==clip['role'] and root['timeline']==part['timeline'],'root track')
    need((targets==[[0,actor['animator']]] and clip['binding']==track) or
         (dynamic and not targets and not clip['binding']),'assignment')

def curve(rec,actor,files,cab):
    clock=rec['clock']
    need(not rec['file'] and not clock['loop'] and clock['begin']==0 and
         rec['curves']==[[actor['path'],212,0]] and rec['refs']==len(rec['values']),'body clock')
    ids=[]
    for f,v,_ in rec['values']:
        need(v and (files['files'][str(f)] if f else files['cab'])==cab,'sprite source')
        ids.append(v)
    return (rec['keys'][str(actor['path'])],ids,round(1e6*clock['end']))

def checked(c,labels):
    keys,ids,stop=c
    need(keys and keys[0][0]==0 and stop>0 and all(re.fullmatch(r'skill\d+_\d+',labels[str(v)],re.I) for v in ids),'nonattack')
    need(all(0<=i<len(ids) and 0<=t<stop and (not j or t>keys[j-1][0])
             for j,(t,i) in enumerate(keys)),'bad key')
    return c

def at(c,local):
    keys,ids,stop=c
    need(local>=0,'negative local')
    return ids[next(i for t,i in reversed(keys) if t<=local)]

def build(profile,graphs,files):
    src,base,ref=[profile[k] for k in ('source','base','reference')]
    d,other=profile['detail'],profile['reference_detail']
    actors={m:z['record'] for m,z in graphs.items()}
    for m,v in actors.items():
        pr=v['proof']
        hierarchy(v,pr)
        need(pr['director'] and pr['rootInfo'][0][2] and files[m]['sha']==v['digest'] and
             v['digest']==graphs[m]['source']['current'],'actor')
    dep=files['dependency']
    donor=files[base]['cab']
    left=actors[src]
    need(dep['paths']==[[left['path'],212,0]] and dep['start']==0 and not dep['loop'],'dependency')
    shared=checked((dep['keys'],dep['values'],round(1e6*dep['stop'])),dep['sprites'])
    names={}
    ordinary={}
    for t in profile['solo']:
        part=actors[base]['parts'][t]
        cut,=[r for r in part['records'] if r.get('keys')]
        track(actors[base],part,cut)
        names.update({str(v):tag for _,v,tag in cut['values']})
        regular=checked(curve(cut,actors[base],files[base],donor),names)
        need(re.fullmatch(r'.+_S\d+',cut['name']),'not solo')
        alt=actors[ref]['parts'][t]
        same,=[r for r in alt['records'] if r['file']]
        track(actors[ref],alt,same)
        need(same['pid']==cut['pid'] and same['cab']==files[ref]['files'][str(same['file'])]==donor and
             all(same[k]==cut[k] for k in ('offset','duration','start')),'unshared')
        ordinary[t]=(cut,regular)
    out=[]
    bound=False
    need(set(profile['solo'])==set(profile['parts']) and
         len(set(profile['parts']))==len(profile['parts']),'ambiguous solo')
    group=graphs[src]['source']['sections'][str(d)]
    reference=graphs[ref]['source']['sections'][str(other)]
    need(len(group)==len(reference)==len(profile['parts']),'stage count')
    for j,solo in enumerate(profile['parts']):
        part=left['parts'][f'{d}/{j}']
        dest=actors[ref]['parts'][f'{other}/{j}']
        for info,p in ((group[j],part),(reference[j],dest)):
            need(info['asset']==p['timeline'] and info['name']==p['name'] and info['hits'] and
                 info['visual'] and any(r['role']=='Grab' for r in p['records']),'authored scene')
        cuts=sorted([r for r in part['records'] if r['role']==profile['body_role']],key=lambda c:c['start'])
        need(cuts and len({r['track'] for r in cuts})==1 and
             all(r in cuts or (not r['file'] and not r.get('curves')) for r in part['records']),'ambiguous actor')
        prev=0
        for c in cuts:
            track(left,part,c,True)
            begin=c['start'];off=c['offset'];end=begin+c['duration']
            need(prev<=begin<end<=round(group[j]['duration']*1e6),'overlap')
            prev=end
            anchor,regular=ordinary[solo]
            if c['file']:
                need(c['cab']==files[src]['files'][str(c['file'])]==dep['cab'] and c['pid']==dep['pid'],'dependency drift')
                bound|=bool(c['binding'])
                start_curve=shared
                match,=[r for r in dest['records'] if r['file'] and r['pid']==anchor['pid']]
                track(actors[ref],dest,match)
                need(match['cab']==files[ref]['files'][str(match['file'])]==donor and
                     match['offset']<=off and off+c['duration']<=match['offset']+match['duration'] and
                     start_curve[2]==regular[2],'scene coverage')
                target_curve=regular
            else:
                start_curve=checked(curve(c,left,files[src],dep['cab']),dep['sprites'])
                need(c['binding'],'local cut not bound')
                if c['name'].startswith('Recorded'):
                    match,=[r for r in dest['records'] if r.get('keys') and
                            r['offset']==off and r['duration']==c['duration']]
                    track(actors[ref],dest,match)
                    target_curve=checked(curve(match,actors[ref],files[ref],donor),names)
                    need(set(target_curve[1])<=set(regular[1]) and start_curve[2]==target_curve[2],
                         'story pose is not local to both forms')
                else:
                    # Prove the final short cut against a separately paired solo.
                    own=left['parts'][profile['source_solo']]
                    parent,=[r for r in own['records'] if r['pid']==c['pid'] and r.get('offset')==off]
                    track(left,own,parent)
                    need(parent['duration']>=c['duration'] and all(c[k]==parent[k] for k in ('keys','values','name'))
                         and re.fullmatch(r'.+_S(\d+)(?:_\d+)?',c['name'])[1]==anchor['name'].rsplit('_S',1)[1],
                         'unpaired finish')
                    target_curve=regular
            # Recorded cuts have their own clock. Their sprites, not clip
            # offsets, must be in the shared ordinary animation.
            if target_curve is regular:need(anchor['offset']<=off and off+c['duration']<=anchor['offset']+anchor['duration'],'outside ordinary slot')
            points={begin,end}
            for cv in (start_curve,target_curve):
                points.update(begin+t-off for t,_ in cv[0] if off<t<off+c['duration'])
                if off<cv[2]<off+c['duration']:points.add(begin+cv[2]-off)
            points=sorted(points)
            for lo,hi in zip(points,points[1:]):
                # Adding independently rounded endpoints can produce a one
                # microsecond sliver. Never show a new pose on that basis.
                if hi-lo<=1:continue
                local=lo-begin+off
                old=at(start_curve,local)
                sprite=at(target_curve,local)
                need(sprite in regular[1] and old and sprite,'missing body')
                out.append((j,part['name'],part['timeline'],c['track'],c['pid'],begin,off,
                            start_curve[2],lo,hi,old,sprite))
    need(bound and out,'no bound source')
    return out

def emit(profile,graphs,files):
    rows=build(profile,graphs,files)
    src=profile['source']
    left=graphs[src]['record']
    def q(s):
        need(re.fullmatch(r'[a-zA-Z0-9_ .-]+',s),'bad literal')
        return json.dumps(s)
    def i(n):
        need(type(n) is int and n and -(1<<63)<n<1<<63,'bad asset')
        return str(n)+'LL'
    lines=['static const MosSceneSlice scene_slices[]={']
    for j,name,tl,tr,anim,beg,off,stop,lo,hi,old,new in rows:
        lines.append(' {%d,%s,%s,%s,%s,%d,%d,%d,%d,%d,%s,%s},'%(j,q(name),i(tl),i(tr),i(anim),beg,off,stop,lo,hi,i(old),i(new)))
    lines+=['};','static const MosScenePair scene_pairs[]={']
    for m in (profile['base'],profile['reference']):
        a=graphs[m]['record']
        shared='' if m==profile['base'] else files[profile['base']]['sha']
        lines.append(' {%s,%s,%s,%s,%s,%s,%d,%s,0,%d},'%(q(src),q(left['digest']),q(files['dependency']['sha']),
                     q(m),q(a['digest']),json.dumps(shared),profile['detail'],i(left['proof']['director']),len(rows)))
    return '\n'.join(lines+['};',''])

def inputs(folder):
    models={}
    for sub in ['captured','target']:
        for p in (folder/sub).glob('*.json'):
            row=read(p)
            need(not models.keys()&row.keys(),'duplicate actor')
            models.update(row)
    return read(folder/'profile.json'),models,read(folder/'deps.json')
if __name__=='__main__':
    import sys
    with open(sys.argv[2],'x',encoding='ascii',newline='\n') as f:f.write(emit(*inputs(Path(sys.argv[1]))))
