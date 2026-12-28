"""Derive narrow, event-only authorizations from verified stock controllers."""
from pathlib import Path
import json,re,sys
from copy import deepcopy
if __name__=='__main__':
    wb=Path(__file__).resolve().parents[2]/'MirrorOfSkin/Workbench'
    sys.path[:0]=[str(wb),str(wb/'scan')]
from stock_scenes import front_changes,scene_controls,voice_segment

def check(ok,reason):
    if not ok:raise ValueError(reason)

def quote(s):
    check(re.fullmatch(r'[a-zA-Z0-9_. ()-]{1,127}',s),'unsafe name')
    return '"'+s+'"'

def project(base,records,catalog):
    read=lambda n:json.loads((base/n).read_bytes())
    result=deepcopy(records)
    prior={r['model']:r for r in result}
    aliases=read('aliases.json')
    inputs=read('scene-input.json')
    scans=read('scan-final.json')
    motion=read('motion-input.json')
    roots=read('roots-final.json')
    bank=read('full-bank.json')
    check(bank['bank']==read('bank.json')['bank'],'bank revision')
    paths={tuple(g):p for g,p in bank['paths']}
    labels=re.findall(r'^ \{"([^"]+)",.*?,([01]),([01])\},$',catalog,re.M)
    check(set(inputs)==set(scans),'incomplete rescan')
    voices=[]; changes=[]; seen=set()
    for model,item in sorted(inputs.items()):
        row=prior[model]
        scan=scans[model]
        check(item['sha256']==row['bundle_sha256']==scan['digest'] and
              item['revision']==row['revision']==scan['revision'],'bundle changed')
        identity=aliases[model]
        seen_slots=set()
        signals={}
        for m in item['motions']:
            detail=m['detail'];d=str(detail);i=m['part'];slot=f'{d}/{i}'
            check(slot not in seen_slots and row['observed'][d][i]==m['name'],'ambiguous scene')
            seen_slots.add(slot)
            controls=scene_controls(e for tr in m['clips'] for e in tr['events'])
            if not controls:continue
            signals[slot]=[m['name'],controls]
            authored=row.setdefault('authored',{})
            authored[d]=sorted(set(authored.get(d,[]))|set(controls))
            if row.get('ordinary') is not None:row['ordinary'][d]=0
            if detail in row['accepted']:
                row['accepted'].remove(detail)
                for field in ('motion','active'):row[field].pop(d,None)
                for field in ('legacy_hash','contract_hash'):row.pop(field,None)
            for position,(t,index,name) in enumerate(front_changes(item,m)):
                changes.append([model,identity,detail,i,m['name'],position,index,name,round(t*1000000)])
        check(signals==scan['controls'] and row['accepted']==scan['accepted'],'scan disagrees')
        if not row['accepted']:row['rejected']=scan['reason']
        check(roots[model]['sha256']==item['sha256'],'voice root revision')
        timeline_refs=[(field,0,0,tl) for field,tl in sorted(item['controls'].items())]
        if model in motion:
            check(motion[model]['sha256']==item['sha256'],'motion revision')
            for tl in motion[model]['motions']:
                d,i=tl['detail'],tl['part']
                check(type(d) is int and type(i) is int and d>0 and i>=0 and
                      row['observed'][str(d)][i]==tl['name'],'unbound motion')
                timeline_refs.append(('motionList',d,i,tl))
        for field,d,i,tl in timeline_refs:
            for tr in tl['clips']:
                if 'asset' not in tr:continue
                pair=voice_segment(tr,paths)
                check(pair,'unresolved controller voice')
                key,guid=pair
                check(tl['mode']==0 or tr['clip']['m_Start']<tl['duration'],'inactive')
                sig=(model,field,d,i,tl['name'],tr['ordinal'])
                check(sig not in seen and type(tr['ordinal']) is int and tr['ordinal']>=0,'duplicate cue')
                seen.add(sig)
                matches=[(a,b) for k,a,b in labels if k==key]
                check(len(matches)==1 and '1' in matches[0],'unavailable label')
                voices.append([model,identity,field,tl['name'],tr['ordinal'],key,guid,*matches[0],d,i])
        found=[v for v in voices if v[0]==model]
        check(sorted(paths[v[6]] for v in found if v[2]!='motionList')==roots[model]['added'],'missing controller voice')
        check(len(set(v[6] for v in found))==roots[model]['final'],'missing root cue')
    check(voices and changes,'missing events')
    lines=['/* Generated. Only applies to the observed controller of this model. */',
           'static const MosControllerRow controller_rows[]={']
    for model,identity,field,tl,slot,key,guid,a,b,d,i in voices:
        lines.append(' {'+','.join(map(quote,[model,identity,field,tl,key]))+
                     ',%d,{%s},%s,%s,%d,%d},'%(slot,','.join(map(str,guid)),a,b,d,i))
    lines+=['};','static const MosFrontRow front_rows[]={']
    for model,identity,d,i,tl,pos,index,name,time in changes:
        lines.append(' {'+','.join(map(quote,[model,identity,tl,name]))+
                     ',%d,%d,%d,%d,%d},'%(d,i,pos,index,time))
    return result,'\n'.join(lines+['};',''])

if __name__=='__main__':
    import build_stock_links as links
    import build_wearer_masks as masks
    from skin_motions import has_body_motion
    root=Path(__file__).resolve().parents[1]
    base=Path(sys.argv[1])
    before,prior=links.project(base)
    after,inc=project(base,prior,(root/'voice/appearance_voice_catalog.h').read_text(encoding='utf8'))
    aliases=json.loads((base/'aliases.json').read_bytes())
    before=masks.installed_inputs(base,root.parent/'MirrorOfSkin/Workbench',before,after,aliases,has_body_motion)
    rules=masks.emit(before,after,aliases,has_body_motion)
    (base/'after.json').write_bytes(json.dumps(after,indent=2).encode())
    (root/'story/stock_scenes.inc').write_bytes(inc.encode('ascii'))
    (root/'story/wearer_masks.inc').write_bytes(rules.encode('ascii'))
