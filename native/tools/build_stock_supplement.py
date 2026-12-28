"""Reconcile stock models absent from the ordinary exact-name index.
Input catalog is the existing addressables mapping, versioned by signature.
Only local, unambiguous references may add a final *rejection* predicate.
"""
from pathlib import Path
import hashlib,sys,json,collections,gc,re
wb,addon,data,game,mapping,source,dest,report=map(Path,sys.argv[1:9])
sys.path.insert(0,str(wb))
import _module_paths,catalog_index as ci,resource_catalog,UnityPy
UnityPy.config.FALLBACK_UNITY_VERSION='6000.3.0f1'
cache=resource_catalog.resolve_roots()['resource_root']
sig=ci.signature(ci.catalog_paths(game))
if not mapping.name.startswith('catalog-map-'+sig[:16]+'-'):raise ValueError('catalog changed')
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pool(folder):
    meta={}
    for group in read(folder/'Assets/runtime/all_sinners_pools.json').values():
        for item in group['entries']:
            name=item['appearance_name']
            v={k:item.get(k) for k in ('identity_id','asset_key','story_metadata','story_timeline_names','import_source','no_attack')}
            if meta.setdefault(name,v)!=v:meta[name]=None
    return meta
a,b=pool(addon),pool(data)
catalog=read(mapping)
paths=collections.defaultdict(list)
for k,pair in catalog['pairs'].items():
    if k.endswith('.prefab'):paths[Path(k).stem].append((k,tuple(pair)))
refs=read(source)
prior=set()
for file in ['stock_segments.inc','stock_bound_names.inc','stock_bound_slots.inc']:
    prior.update(re.findall(r'^ \{"([^"]+)"',(Path(__file__).resolve().parents[1]/'story'/file).read_text('utf8'),re.M))
bundles=collections.defaultdict(list)
for model,row in a.items():
    if model in prior or not row or b.get(model)!=row or row['identity_id']!='story_'+model:continue
    if not row['story_timeline_names'] or not row['story_metadata'] or row['import_source'] or row['no_attack']:continue
    if len(paths[model])!=1:continue
    key,pair=paths[model][0]
    if pair[1] not in refs or catalog['addresses'].get(key)!=row['asset_key']:continue
    bundles[pair].append((key,model,row))
def resolve(go,ref):
    if ref and ref['m_FileID']==0 and ref['m_PathID'] in go.assetsfile.objects:
        return go.assetsfile.objects[ref['m_PathID']].read_typetree()
    return {}
def scan(file,pair):
    env=UnityPy.load(str(file))
    for key,model,row in bundles[pair]:
        if not re.fullmatch('[a-zA-Z0-9_]+',model) or len(model)>57:continue
        objects=[go for k,go in env.container.items() if k==key and go.type.name=='GameObject']
        if len(objects)!=1:continue
        go,=objects
        tree=go.read_typetree()
        if tree['m_Name']!=model:continue
        actors=[t for c in tree['m_Component'] for t in [resolve(go,c['component'])]
                if t.get('motionList') and t.get('m_Enabled',1) and t.get('m_GameObject')=={'m_FileID':0,'m_PathID':go.path_id}]
        if len(actors)!=1:continue
        for tag,clips in row['story_timeline_names'].items():
            d=int(tag)
            if not 0<d<128 or not 0<len(clips)<=32:continue
            matches=[m.get('timelineAssets',[]) for m in actors[0]['motionList'] if m['_motiondetail']==d]
            timings=[m['motionTimelineDatas'] for m in row['story_metadata']['motionList'] if m['motionDetail']==d]
            if len(matches)!=1 or len(timings)!=1:continue
            actual=[resolve(go,p).get('m_Name') for p in matches[0]]
            if actual!=clips or [e['motionIndex'] for e in timings[0]]!=list(range(len(clips))):continue
            if not all(isinstance(t,str) and re.fullmatch('[A-Za-z0-9_. -]+',t) for t in clips):continue
            groups[model,d]=clips
            proof.setdefault(model,dict(pair=pair,internal=key,asset=row['asset_key'],groups={} ))['groups'][d]=[p['m_PathID'] for p in matches[0]]
groups={};proof={}
for pair in sorted(bundles):
    file,=ci.cache_paths([cache],[pair])
    if sha(file)!=refs[pair[1]]:raise ValueError('bundle changed')
    scan(file,pair)
    gc.collect()
if not groups:raise ValueError('empty index')
rows=['/* Verified physical group order. Never grants an attack. */']
for (model,d),clips in sorted(groups.items()):
    rows.append(' {"%s","story_%s",%d,%d,{%s}},'%(model,model,d,len(clips),','.join(map(json.dumps,clips))))
blob=('\n'.join(rows)+'\n').encode()
with dest.open('xb') as f:f.write(blob)
with report.open('x',encoding='utf8') as f:json.dump(dict(sig=sig,bundles=refs,proof=proof,sha256=hashlib.sha256(blob).hexdigest()),f,indent=2)
print(len(proof),len(groups),sum(map(len,groups.values())),sorted(proof))
