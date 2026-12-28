"""Generate visual-only coincidences and keyed timeline cues from bound stock tracks."""
import json,re
from collections import defaultdict
from pathlib import Path

def check(value,message):
    if not value:raise ValueError(message)

def text(name):
    check(re.fullmatch(r'[a-zA-Z0-9_. -]{1,127}',name),name)
    return json.dumps(name)

def matches(a,b):
    def eligible(item):
        result=defaultdict(list)
        for d in item['accepted']:
            parts=item['observed'][str(d)]
            if len(parts)<2 or len(parts)>32:continue
            rows=[item['parts'][f'{d}/{i}'] for i in range(len(parts))]
            if any(t['scene'] or not t['visual'] or not t['hits'] for t in rows):continue
            signature=tuple((t['length'],tuple(map(tuple,t['hits']))) for t in rows)
            result[signature].append(d)
        return result
    x,y=eligible(a),eligible(b)
    for sig in sorted(x.keys()&y.keys()):
        if len(x[sig])==len(y[sig])==1:
            yield x[sig][0],y[sig][0]

def generate(records,aliases,profiles,voice,chapter):
    models={r['model']:r for r in records}
    check(len(models)==len(records),'ambiguous model')
    links=[];policy=[];dedicated=set();shared=[]
    for name,entry in models.items():
        for d in entry['accepted']:
            names=entry['observed'][str(d)]
            parts=[entry['parts'][f'{d}/{i}'] for i in range(len(names))]
            if not any(p['linked'] for p in parts):continue
            check(entry['sources'] and entry['binding'] and 0<len(parts)<=32,'missing shared clip proof')
            check(all(p['visual'] and not p['scene'] and p['timeline']==n and p['hits']
                      for p,n in zip(parts,names)),'incomplete shared clip set')
            shared.append(' {%s,%s,%d,%d,{%s}},'%(
                text(name),text(aliases[name]),d,len(names),','.join(map(text,names))))
    for profile in profiles['pairs']:
        x=profile['personality'];y=profile['appearance'].removeprefix('story_')
        if x not in models or y not in models:continue
        check(aliases[x]==str(profile['identity']) and profile['pool_id']==aliases[y],'mismatched pair')
        for left,right in ((x,y),(y,x)):
            a,b=models[left],models[right]
            for src,dst in matches(a,b):
                old,new=[m['observed'][str(k)] for m,k in ((a,src),(b,dst))]
                check(len(old)==len(new),'mismatched slots')
                ends=[(a['parts'][f'{src}/{i}']['end'],b['parts'][f'{dst}/{i}']['end']) for i in range(len(old))]
                policy.append(dict(source=left,target=right,detail=src,visual=dst,ends=ends))
                links.append(' {%s,%s,%s,%s,%d,%d,%d,{%s},{%s}},'%(
                    text(left),text(aliases[left]),text(right),text(aliases[right]),src,dst,len(old),
                    ','.join(map(text,old)),','.join(map(text,new))))
            # Foreign camera/grab participation requires the authored route.
            for d in a.get('authored',{}):
                dedicated.add(' {%s,%s,%s,%s,%d},'%(
                    text(left),text(aliases[left]),text(right),text(aliases[right]),int(d)))
    owners=dict(re.findall(r'^ \{"([^"]+)",(\d+)\},$',voice,re.M))
    labels=re.findall(r'^ \{"([^"]+)",.*?,([01]),([01])\},$',voice,re.M)
    members={(int(owner),labels[int(idx)][0]):labels[int(idx)][1:] for owner,idx in
             re.findall(r'^ \{(\d+),(\d+)\},$',voice,re.M)}
    existing={(name,int(d),int(i),timeline) for name,d,i,timeline in
              re.findall(r'^ \{\d+,"([^"]+)",(\d+),(\d+),"([^"]+)",',chapter,re.M)}
    cues=set();ignored=[];availability={}
    for name,a in models.items():
        owner=int(owners.get(name,0))
        for d,i,t,start,key in a['voice']:
            check(a['observed'][str(d)][i]==t and 0<=start<a['parts'][f'{d}/{i}']['length'],'bad slot')
            if (name,d,i,t) in existing:continue
            if not owner or not any(int(n) for n in members.get((owner,key),())):
                ignored.append((name,d,i,key));continue
            cues.add(' {%s,%s,%d,%d,%s,%s},'%(text(name),text(aliases[name]),d,i,text(t),text(key)))
            availability[name,key]=members[owner,key]
    check(links and dedicated and cues and shared,'no pairs, shared tracks or cues')
    body=['/* Generated. No battle timing, camera or hit-state replacement. */',
          'static const MosVisualPair linked_pairs[]={',*sorted(links),'};',
          'static const MosSpecialSource scene_sources[]={',*sorted(dedicated),'};',
          'static const MosBodyGroup shared_groups[]={',*sorted(shared),'};',
          'static const MosLinkedCue linked_cues[]={',*sorted(cues),'};']
    report=dict(visual=policy,scene_sources=len(dedicated),shared_groups=len(shared),cue_slots=len(cues),
                distinct_lines=len(availability),audio=sum(int(t[0]) for t in availability.values()),
                bubbles=sum(int(t[1]) for t in availability.values()),unconfirmed=ignored)
    return '\n'.join(body)+'\n',report

def project(base):
    load=lambda f:json.loads((base/f).read_bytes())
    baseline=load('previous-source.json');current=load('previous-policy.json')
    new={x['model']:x for x in load('verified.json')}
    for i,(p,r) in enumerate(zip(baseline,current)):
        check(p['model']==r['model'],'order')
        model=p['model']
        if model not in new:continue
        actual=new[model]
        for key in ('bundle_sha256','revision','observed'):
            check(p[key]==actual[key],model+' drift '+key)
        check(not actual['link_errors'],'unexpected lookup error')
        if not actual['sources']:
            check(r.get('contract_hash')==actual.get('contract_hash'),model+' unrelated change')
            continue
        check(set(r['accepted'])<=set(actual['accepted']),model+' lost working group')
        for d in r['accepted']:
            check(r['motion'][str(d)]==actual['motion'][str(d)],'changed timing')
        # Extend the comparison universe with new externally proven slots.
        # Preserve the raw AP05 snapshots separately, including the missing rows.
        for key,parts in actual['observed'].items():
            if int(key) not in p['accepted']:
                p['accepted'].append(int(key))
                if int(key) in actual['accepted']:
                    p['motion'][key]=actual['motion'][key]
                else:
                    check(any(not actual['parts'][f'{key}/{j}']['visual'] for j in range(len(parts))),
                          'unexplained disabled group')
                    actual['authored'][key]=['unbound']
                    actual['ordinary'][key]=0
        p['accepted'].sort(key=lambda d:list(actual['observed']).index(str(d)))
        current[i]=actual
    return baseline,current

if __name__=='__main__':
    import sys
    root=Path(__file__).resolve().parents[1]
    base=Path(sys.argv[1])
    old,new=project(base)
    if (base/'scene-input.json').exists():
        sys.path.insert(0,str(root.parent/'MirrorOfSkin/Workbench/scan'))
        import build_stock_scenes
        new,_=build_stock_scenes.project(base,new,(root/'voice/appearance_voice_catalog.h').read_text(encoding='utf8'))
    for key,data in [('baseline',old),('after',new)]:
        (base/(key+'.json')).write_bytes(json.dumps(data,ensure_ascii=False,indent=2).encode())
    source,report=generate(json.loads((base/'verified.json').read_bytes()),json.loads((base/'aliases.json').read_bytes()),
        json.loads((root.parent/'MirrorOfSkin/Workbench/data/appearance_pairs.json').read_bytes()),
        (root/'voice/appearance_voice_catalog.h').read_text(encoding='utf8'),
        (root/'story/chapter_cues.inc').read_text(encoding='utf8'))
    (root/'story/stock_links.inc').write_bytes(source.encode('ascii'))
    (base/'alignment.json').write_bytes(json.dumps(report,indent=2).encode())
    print({k:v if k!='unconfirmed' else len(v) for k,v in report.items() if k!='visual'},len(report['visual']))
