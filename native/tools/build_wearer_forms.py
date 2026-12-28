"""Project the stock archive onto explicitly paired native forms. No game process."""
import csv,hashlib,json,mmap,re,sys
from collections import defaultdict
from pathlib import Path

def project(data,coverage,archive):
    def document(name):
        return json.loads((data/(name+'.json')).read_text('utf-8-sig'))
    registry=document('parent_child_skill_bindings')
    pairs=document('appearance_pairs')['pairs']
    profiles=document('chapter_nine_profiles')
    primary={}
    for p in profiles:
        for group in (p['stages'],p.get('alternate_stages') or []):
            if len(group)!=2 or group[1].get('conditions')!=[{'metric':'native','op':'gte','value':1}]:continue
            for slot,stage in enumerate(group):
                pool=stage['identity_id']
                sources={(r['personality'],*r['aliases']) for r in pairs
                         if r['identity']==int(p['identity']) and r['pool_id']==pool}
                if len(sources)!=1:continue
                names=sources.pop()
                if len(names)!=2:continue
                value=(names[slot],names[0],group[0]['identity_id'][6:],slot)
                if primary.setdefault(pool,value)!=value:raise ValueError('ambiguous stage')
    ids={x[k] for pool in primary for x in registry[pool] for k in ('source_id','donor_id')}
    rows=defaultdict(set)
    with coverage.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            if not r['SkillId'].isdigit() or int(r['SkillId']) not in ids or not r['MotionDetail']:continue
            rows[int(r['SkillId']),int(r['MotionDetail'])].add((r['AppearanceId'],int(r['Variant']),int(r['CoinCount'])))
    result=[]
    with archive.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as blob:
        digest=hashlib.sha256(blob).hexdigest()
        cache={}
        def model(name):
            if name not in cache:
                key=b'"AppearanceId": "'+name.encode('ascii')+b'"'
                start=blob.find(key)
                if start<0 or blob.find(key,start+len(key))>=0:raise ValueError('missing or duplicate '+name)
                end=blob.find(b'\n  }',start)
                if end<0:raise ValueError('archive format')
                entry=json.loads(blob[blob.rfind(b'{',0,start):end+4])
                if entry['AppearanceId']!=name or not entry['AppearanceRevision']:raise ValueError('model identity')
                cache[name]=entry
            return cache[name]
        def group(name,d):
            entry=model(name)
            matches=[m['parts'] for m in entry['Motions'] if m['detail']==d]
            if len(matches)!=1:return []
            out=[]
            for i,p in enumerate(matches[0]):
                if p.get('index')!=i or not p.get('name') or not int(p['ref'][1]):return []
                tracks=p.get('tracks',[])
                anim={c[0] for t in tracks if t['type']=='UnityEngine.Timeline.AnimationTrack' for c in t['clips']
                      if c[0] and c[2]>0 and not re.match(r'^Recorded(?: |$)',c[0])}
                marks=[k for t in tracks if t['name'].startswith('Skill Give Timing') for k in t['marks']]
                if not marks or not anim or any(re.search(r'(^|_)(Idle|Standby|Default|Reload|Wait|Stand)\d*(_|$)',a,re.I) for a in anim):return []
                out.append(dict(index=i,timeline=p['name'],ref=p['ref'],animations=sorted(anim),timings=len(marks)))
            return out
        for pool,(src,base,canonical,stage) in primary.items():
            for row in registry[pool]:
                if 'source_detail' not in row or 'donor_detail' not in row:continue
                a,b=row['source_detail'],row['donor_detail']
                skill,donor=row['source_id'],row['donor_id']
                if not src.startswith(str(skill//100)+'_'):raise ValueError('parent')
                sc={n for look,v,n in rows[skill,a] if look in (src,base) and v==0}
                dc={n for look,v,n in rows[donor,b] if look in (canonical,pool[6:]) and v==0}
                coins=next(iter(sc)) if len(sc)==1 and sc==dc else 0
                first,last=group(src,a),group(pool[6:],b)
                status=('COIN_COUNT' if not coins else 'MISSING_TRACK' if not first or not last else
                        'LENGTH_MISMATCH' if len(first)!=len(last) or len(first)!=coins else 'FORM_MATCH')
                result.append(dict(skill=skill,donor=donor,pool=pool,source=src,detail=a,target=b,
                                   stage=stage,variant=0,coins=coins,first=first,last=last,status=status))
        return dict(archive=digest,models={k:v['AppearanceRevision'] for k,v in cache.items()},
                    registry=hashlib.sha256((data/'parent_child_skill_bindings.json').read_bytes()).hexdigest(),
                    coverage=hashlib.sha256(coverage.read_bytes()).hexdigest(),rows=result)

if __name__=='__main__':
    out=project(*map(Path,sys.argv[1:4]))
    with Path(sys.argv[4]).open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
    for r in out['rows']:
        print(r['skill'],r['pool'][6:10],r['stage'],r['status'],r['coins'],len(r['first']),len(r['last']))
