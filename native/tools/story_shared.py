"""Read only direct dependencies of a selected appearance. No directory scan."""
from pathlib import Path
import re,hashlib

def require(ok,msg):
    if not ok:raise ValueError(msg)

def direct_bundle(row,files,root,reader,headers,unity,cab,pids):
    require(re.fullmatch(r'cab-[0-9a-f]{32}',cab) and pids,'sprite IDs')
    deps=set()
    for path in files:
        if not path.is_file():continue
        db=reader(path)
        for key,lst in db.iter_keys():
            if key!=row['asset']:continue
            for loc in db.offset_array(lst):
                if db.string(db.u32(loc+4),'/')!=row['internal']:continue
                pairs=[]
                for dep in db.offset_array(db.u32(loc+12)):
                    opts=db._bundle_options(db.u32(dep+20))
                    if not opts:continue
                    outer=opts['bundle_name']
                    internal=db.string(db.u32(dep+4),'/')
                    match=re.search('[0-9a-f]{32}',Path(internal).name,re.I)
                    if match and re.fullmatch('[0-9a-f]{32}',outer):
                        pairs.append((outer,match[0].lower()))
                if pairs and list(pairs[0])==row['pair']:deps.update(pairs[1:])
    root=root.resolve()
    candidates=[]
    for pair in sorted(deps):
        f=root.joinpath(*pair,'__data')
        require(f.resolve()==f and f.is_relative_to(root),'dependency path')
        if f.is_file() and cab in headers(f):candidates.append(f)
    require(len(candidates)==1,'unique direct dependency')
    path=candidates[0]
    raw=path.read_bytes()
    env=unity.load(raw)
    bundle,=[f for f in env.assets if f.name.casefold()==cab]
    return bundle,dict(cab=cab,path=path.relative_to(root).as_posix(),revision=path.parent.name,
                       sha256=hashlib.sha256(raw).hexdigest())

def resolve_shared(row,files,root,reader,headers,unity,cab,pids):
    bundle,meta=direct_bundle(row,files,root,reader,headers,unity,cab,pids)
    result={}
    for q in sorted(pids):
        item=bundle.objects.get(q)
        require(item and item.type.name=='Sprite' and item.peek_name(),'missing sprite')
        result[str(q)]=item.peek_name()
    return dict(meta,sprites=result)

def attach(actor,proof,shared):
    require(actor['digest']==proof['digest'] and actor['renderer'] and
            proof['rootOwner']==actor['go'] and proof['rootInfo']==[[actor['animator'],actor['go'],True]] and
            proof['declared']==dict(m_FileID=0,m_PathID=actor['animator']) and not proof['parts'] and
            proof['director'],'actor')
    require(re.fullmatch(r'[a-f0-9]{64}',shared['sha256']) and shared['sha256']!=actor['digest'] and
            re.fullmatch(r'cab-[0-9a-f]{32}',shared['cab']) and
            re.fullmatch(r'[a-f0-9]{32}/[a-f0-9]{32}/__data',shared['path']) and
            shared['path'].split('/')[1]==shared['revision'],'shared dependency')
    main=str(actor['renderer'])
    require(proof['renderers'][main]['path']==actor['path'],'body path')
    used=set();updates=[]
    for token,p in actor['parts'].items():
        for c in p['clips']:
            if not c['refs']:continue
            a=proof['clips'][str(c['aid'])]
            require(a['all_curves']==1 and a['paths']==[actor['path']] and
                    set(a['channels'])=={main} and a['channels'][main] and
                    len(a['refs'])==len(a['cabs'])==c['refs'] and set(a['cabs'])=={shared['cab']},'external body')
            require(c['binding']==c['track']!=0 and proof['targets'][str(c['track'])]==[[0,actor['animator']]],'binding')
            root=proof['tracks'][str(c['track'])]
            require(all(not proof['targets'].get(str(q)) for q in root['parents']),'competing parent assignment')
            require(root['timeline']==p['timeline'] and root['live'].count([c['aid'],c['start'],c['duration']])==1,'clip')
            require(all(idx>0 and pid and name is None for idx,pid,name in a['refs']),'mixed local and external')
            ids=[v[1] for v in a['refs']]
            used.update(map(str,ids))
            updates.append((c,dict(spriteIds=ids,frames=[shared['sprites'][str(q)] for q in ids],
                                   keys=a['channels'][main],renderer=True,stop=a['stop'])))
    require(used and used==set(shared['sprites']),'unused or absent mapping')
    for c,v in updates:c.update(v)
    actor['sharedProof']=dict(source=proof,dependency=shared)
