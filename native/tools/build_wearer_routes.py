"""Generate presentation routes from exact workbench skills and archived stock assets."""
import hashlib,json,mmap,re,sys
from collections import Counter
from pathlib import Path

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def project(report,forms,profiles,variants,archive):
    base=json.loads(report.read_bytes())
    stage=json.loads(forms.read_bytes())
    if base['forms']!=sha(forms) or stage['archive']!=base['archive']:
        raise ValueError('stale form registry')
    rows=base['bindings']
    plate={(r['pool'],r['skill']):r for r in stage['rows']}
    names={(p['pool_id'],p['identity']):p['personality'] for p in json.loads(profiles.read_bytes())['pairs']}
    ids={r[k] for r in rows for k in ('skill','donor')}
    skills={}
    for x in json.loads(variants.read_bytes()):
        if x['id'] in ids and x['variant']==0:
            item=(x['role'],x['motion'],len(x['coins'] or []))
            if skills.setdefault(x['id'],item)!=item:raise ValueError('variant conflict')
    def detail(name):
        if name in ('Default','Evade','Guard'):return {'Default':0,'Evade':2,'Guard':3}[name]
        tier=int(name.removeprefix('S'))
        if not 1<=tier<=21:raise ValueError(name)
        return tier+(6 if tier<=10 else 13)
    plans=[]
    with archive.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as blob:
        if hashlib.sha256(blob).hexdigest()!=base['archive']:raise ValueError('stale resource archive')
        prefabs={}
        def slots(model,slot):
            if model not in prefabs:
                token=b'"AppearanceId": "'+model.encode()+b'"'
                i=blob.find(token)
                if i<0 or blob.find(token,i+len(token))>=0:raise ValueError(model)
                item=json.loads(blob[blob.rfind(b'{',0,i):blob.find(b'\n  }',i)+4])
                if item['AppearanceId']!=model:raise ValueError(model)
                prefabs[model]=item
            groups=[m['parts'] for m in prefabs[model]['Motions'] if m['detail']==slot]
            if len(groups)!=1:return []
            result=[]
            for i,p in enumerate(groups[0]):
                if p['index']!=i or not p.get('name') or not int(p['ref'][1]):return []
                tracks=p['tracks']
                hits=[m for t in tracks for m in t['marks'] if t['name'].startswith('Skill Give Timing')]
                anim=[c[0] for t in tracks if t['type']=='UnityEngine.Timeline.AnimationTrack'
                      for c in t['clips'] if c[0] and c[2]>0 and not c[0].startswith('Recorded')]
                if not hits or not anim or any(re.search(r'(^|_)(Idle|Standby|Default|Reload|Wait|Stand)\d*(_|$)',n,re.I) for n in anim):
                    return []
                result.append(p['name'])
            return result
        for row in rows:
            s,t,pool=row['skill'],row['donor'],row['pool']
            role,sm,coins=skills[s]
            other,tm,enemy_coins=skills[t]
            if role!=other or role not in ('ATTACK','COUNTER','GUARD','EVADE'):raise ValueError(s)
            a,b=detail(sm),detail(tm)
            if row['detail'] not in (None,a) or row['target'] not in (None,b):raise ValueError('motion group drift')
            name=plate.get((pool,s),{}).get('source') or names.get((pool,s//100))
            if not name or not name.startswith(str(s//100)+'_'):raise ValueError((pool,s))
            use='NATIVE_DEFENSE'
            original=worn=[]
            if role in ('ATTACK','COUNTER'):
                if row['status'] in ('GROUP_MATCH','FORM_MATCH'):
                    if name!=row['source'] or row['variant'] or row['coins']!=coins:raise ValueError('skill identity drift')
                    use='BOUND'
                else:
                    original,worn=slots(name,a),slots(pool[6:],b)
                    if not original or not worn:use='KEEP'
                    elif len(original)==len(worn):use='SLOT'
                    else:use='FIT'
            plans.append(dict(pool=pool,source=name,skill=s,donor=t,role=role,detail=a,target=b,coins=coins,
                              donor_coins=enemy_coins,use=use,original=original,worn=worn))
    return dict(registry=sha(report),profiles=sha(profiles),variants=sha(variants),archive=base['archive'],
                roles=Counter(r['role'] for r in plans),routes=Counter(r['use'] for r in plans),plans=plans)

def reconcile(projection,active,chapter):
    """Compare alternate group candidates only when an archived anchor conflicts.
    A visual match never transfers the donor's gameplay delay or event order."""
    import math
    anchors={}
    pattern=r'\{"([^"]+)","([^"]+)",(\d+),(\d+),(\d+),(\d+),(\d+)\}'
    for source,target,detail,_,group,_,count in re.findall(pattern,chapter.read_text('utf8')):
        key=source,target,int(detail)
        value=int(group),int(count)
        if anchors.setdefault(key,value)!=value:raise ValueError('inconsistent clip anchors')
    if not anchors:raise ValueError('no clip evidence')
    observed={r['model']:r for r in json.loads(active.read_bytes())}
    for r in projection['plans']:
        dst=r['pool'][6:]
        anchor=anchors.get((r['source'],dst,r['detail']))
        if not anchor or anchor[0]==r['target'] or r['use'] not in ('FIT','SLOT'):continue
        r.update(text_detail=r['target'],use='KEEP',anchor_detail=anchor[0])
        src,tgt=observed.get(r['source']),observed.get(dst)
        if not src or not tgt:continue
        a,b=str(r['detail']),str(anchor[0])
        if a not in src['active'] or b not in tgt['active']:continue
        left,right=src['active'][a],tgt['active'][b]
        visual=tgt['observed'][b]
        if not (len(left)==len(right)==len(visual)==anchor[1]==len(r['original'])):continue
        if src['observed'][a]!=r['original']:continue
        def close(x,y):return math.isclose(x,y,abs_tol=1e-5,rel_tol=0)
        if not all(x.endswith(y) and close(src['motion'][a][i][0],tgt['motion'][b][i][0])
                   and len(left[i])==len(right[i])>0 and
                   all(close(u[0],v[0]) for u,v in zip(left[i],right[i]))
                   for i,(x,y) in enumerate(zip(r['original'],visual))):continue
        r.update(target=anchor[0],worn=visual,use='SLOT',visual_evidence='active markers and duration')
    projection.update(routes=Counter(r['use'] for r in projection['plans']),
                      active=sha(active),anchors=sha(chapter))
    return projection

def verify_tracks(projection,report,logs):
    """Do not treat a populated timeline list as proof of an active hit."""
    scanned={}
    for log in logs:
        for r in json.loads(log.read_bytes()):
            old=scanned.get(r['model'])
            if old and old['bundle_sha256']!=r['bundle_sha256']:raise ValueError('mixed revisions')
            scanned[r['model']]=r
    metadata={(p['pool'],p['skill']):p for p in json.loads(report.read_bytes())['bindings']}
    for p in projection['plans']:
        if p['use']=='NATIVE_DEFENSE':continue
        if p['use']=='KEEP':
            p['reason']='ARCHIVE_ANCHOR_CONFLICT'
            continue
        b=metadata[p['pool'],p['skill']]
        for model,d,names,side in [(p['source'],p['detail'],p['original'] or b['source_clips'],'SOURCE'),
                                    (p['pool'][6:],p['target'],p['worn'] or b['target_clips'],'TARGET')]:
            scan=scanned.get(model)
            if not scan or d not in scan['accepted'] or scan['observed'].get(str(d))!=names:
                p.update(use='KEEP',reason=side+'_UNVERIFIED_TRACK')
                break
    projection.update(routes=Counter(p['use'] for p in projection['plans']),scans={p.name:sha(p) for p in logs},
                      model_count=len(scanned),bundle_count=len({v['bundle_sha256'] for v in scanned.values()}))
    return projection

def emit(projection):
    def label(s):
        if not re.fullmatch(r'[A-Za-z0-9_. ()-]+',s):raise ValueError('invalid name')
        return json.dumps(s)
    seen=set()
    lines=['/* Generated from stock skill roles and actual form slots. */','static const MosSkillRoleRow mos_roles[]={']
    for r in projection['plans']:
        identity=r['source'],r['pool'],r['skill']
        if identity in seen:raise ValueError('duplicate role')
        seen.add(identity)
        fields=[label(r['source']),label(r['pool']),str(r['skill']),str(r['donor']),'MOS_'+r['role'],
                str(r['detail']),str(r['target']),str(r['coins']),'MOS_ROUTE_'+r['use']]
        for k in ('original','worn'):
            slots=r[k]
            if len(slots)>32:raise ValueError('too many slots')
            fields.extend([str(len(slots)),'{'+(','.join(map(label,slots)) or 'NULL')+'}'])
        lines.append(' {'+','.join(fields)+'},')
    return '\n'.join(lines+['};',''])

if __name__=='__main__':
    projection=reconcile(project(*map(Path,sys.argv[1:6])),Path(sys.argv[6]),Path(sys.argv[7]))
    projection=verify_tracks(projection,Path(sys.argv[1]),[Path(sys.argv[6]),*map(Path,sys.argv[10:])])
    content=emit(projection)
    with open(sys.argv[8],'x',encoding='utf8') as f:json.dump(projection,f,indent=2)
    with open(sys.argv[9],'xb') as f:f.write(content.encode('ascii'))
    print(projection['routes'],projection['roles'])
