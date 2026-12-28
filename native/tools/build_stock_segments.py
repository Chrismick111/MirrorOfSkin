"""Build a subtractive exact-name index from matching AP10, stock, local and current catalog data."""
from pathlib import Path
import sys,hashlib,json,re,zipfile,collections
wb,addon,data,game,cache,baseline,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(wb))
import _module_paths,catalog_index as ci,resource_catalog
def check(ok,m):
    if not ok:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pool(root):
    src=root/'Assets/runtime/all_sinners_pools.json'
    rows={}
    fields=('identity_id','asset_key','story_metadata','story_timeline_names')
    for group in json.loads(src.read_bytes()).values():
        for r in group['entries']:
            if not r.get('story_metadata') or r.get('import_source'):continue
            key=r['appearance_name']
            info={f:r.get(f) for f in fields}
            if key in rows and rows[key]!=info:rows[key]=None
            else:rows[key]=info
    return rows
check(sha(baseline)=='a8360a10704fd4e52f7e2f81691b435bdb0ee292946f492c91621b15c0673ac2','AP10')
with zipfile.ZipFile(baseline) as z:old=json.loads(z.read('priority.json'))
a,b=pool(addon),pool(data)
addresses={};mapping=ci.internal_map(game,cache,ci.RELEVANT_PATTERNS,addresses=addresses)
root=resource_catalog.resolve_roots()['resource_root']
assets=collections.defaultdict(set)
for path,key in addresses.items():
    if path.endswith('.prefab') and key:assets[path.split('/')[-1][:-7]].add((key,tuple(mapping[path])))
rows=[];counts=collections.Counter();manifest={}
for name,r in sorted(old.items()):
    s=a.get(name);ident=r['id']
    if not (s and s==b.get(name) and ident==s['identity_id']=='story_'+name and r['same_in_local'] and
            r['covered'] and not r['review'] and not r['legacy']):
        counts['outside']+=1;continue
    if len(assets[name])!=1:counts['unresolved']+=1;continue
    (key,pair),=assets[name]
    if key!=s['asset_key'] or pair[1]!=r['indexed_revision'] or not ci.cache_paths([root],[pair]):
        counts['revision_or_cache']+=1;continue
    check(re.fullmatch('[A-Za-z0-9_]+',name),name)
    motion=s['story_metadata']['motionList']
    for detail,g in sorted(r['groups'].items(),key=lambda p:int(p[0])):
        d=int(detail);clips=g['names'];n=len(clips)
        matching=[m['motionTimelineDatas'] for m in motion if m['motionDetail']==d]
        if not (g.get('aligned') and 1<=n<=32 and g['count']==n and
                clips==s['story_timeline_names'].get(detail) and len(matching)==1 and
                len(matching[0])==n and [part['motionIndex'] for part in matching[0]]==list(range(n))):
            counts['skipped_group']+=1;continue
        check(all(re.fullmatch('[A-Za-z0-9_. -]+',t) for t in clips),name)
        manifest.setdefault(name,dict(pair=pair,key=key,groups={} ))['groups'][detail]=clips
        rows.append(' {"%s","%s",%d,%d,{%s}},'%(name,ident,d,n,','.join(map(json.dumps,clips))))
        counts['groups']+=1;counts['segments']+=n
counts['models']=len(manifest)
print(dict(counts))
check(counts['models']>0,'empty')
with out.open('xb') as f:f.write(('/* Ordered by physical model then numeric detail. Never grants a segment. */\n'+'\n'.join(rows)+'\n').encode('ascii'))
with out.with_suffix('.json').open('x') as f:json.dump(dict(counts=counts,catalog=ci.signature(ci.catalog_paths(game)),models=manifest),f,indent=1)
