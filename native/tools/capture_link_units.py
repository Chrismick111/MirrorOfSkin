"""Read explicit UnitID parent tracks on an already inventoried local timeline."""
import gc,hashlib,json,re,sys,math
from pathlib import Path

def check(v,context):
    if not v:raise ValueError(context)

def read(p):return json.loads(p.read_bytes())

def extract(go,record):
    file=go.assetsfile
    cache={}
    def obj(pid):
        if pid not in cache:cache[pid]=file.objects[pid].read_typetree()
        val=cache[pid]
        check(val.get('m_Enabled',1) and not val.get('m_Muted'),pid)
        return val
    def local(r):
        return r.get('m_PathID') if r and not r.get('m_FileID') else None
    check(record['go']==go.path_id,'appearance changed')
    app,=[t for x in obj(go.path_id)['m_Component'] if (t:=obj(local(x['component']))).get('motionList')]
    result=[]
    for c in record['slots']:
        if '_Link' not in c['timeline']:continue
        motion,=[x for x in app['motionList'] if x['_motiondetail']==c['detail']]
        tid=local(motion['timelineAssets'][c['part']])
        timeline=obj(tid)
        check(tid==c['asset'] and timeline['m_Name']==c['timeline'],c['key'])
        track=obj(c['track'])
        gid=local(track.get('m_Parent'))
        group=obj(gid)
        check(local(group['m_Parent'])==tid and sum(local(x)==gid for x in timeline['m_Tracks'])==1 and
              sum(local(x)==c['track'] for x in group['m_Children'])==1,c['key'])
        matches=[]
        for clip in track['m_Clips']:
            if round(clip['m_Start']*1e6)!=c['start']:continue
            pid=local(clip.get('m_Asset'))
            if not pid:continue
            payload=obj(pid)
            guids=set()
            for layer in (payload,payload.get('Template') or {}):
                raw=(layer.get('EventReference') or {}).get('Guid')
                if raw:
                    guid=tuple(raw['Data'+str(i)]&0xffffffff for i in range(1,5))
                    if any(guid):guids.add(guid)
            if guids!={tuple(c['guid'])}:continue
            check(math.isfinite(clip['m_Duration']) and clip['m_Duration']>0 and
                  clip.get('m_DisplayName')==c['key'],c['key'])
            matches.append(pid)
        asset,=matches
        result.append(dict(c,group=gid,unitTrack=group['m_Name'],channel=track['m_Name'],playable=asset))
    return result

def collect(base,wb):
    sys.path.insert(0,str(wb))
    import _module_paths,resource_catalog,UnityPy
    UnityPy.config.FALLBACK_UNITY_VERSION='6000.3.0f1'
    root=resource_catalog.resolve_roots()['resource_root']
    meta=read(base/'inventory.json')['models']
    groups={}
    for model,m in meta.items():
        pair=tuple(m['pair'])
        check(len(pair)==2 and all(re.fullmatch('[0-9a-f]{32}',x) for x in pair),model)
        groups.setdefault(pair,[]).append(model)
    result={}
    def collect_file(pair,names):
        p=root.joinpath(*pair,'__data')
        scan=read(base/'scans'/(pair[1]+'.json'))
        check(set(names)==set(scan),'changed scan roster')
        h=hashlib.sha256()
        with p.open('rb') as f:
            for block in iter(lambda:f.read(1048576),b''):h.update(block)
        digest=h.hexdigest()
        check(all(scan[k]['sha256']==digest for k in names),'changed bundle')
        env=UnityPy.load(str(p))
        for m in names:
            go,=[v for k,v in env.container.items() if k==meta[m]['internal'] and v.type.name=='GameObject']
            result[m]=dict(digest=digest,rows=extract(go,scan[m]))
    for pair,names in groups.items():
        collect_file(pair,names)
        gc.collect()
    return result

if __name__=='__main__':
    base,wb,out=map(Path,sys.argv[1:])
    units=collect(base,wb)
    with out.open('x',encoding='utf8') as f:json.dump(units,f,indent=1,sort_keys=True)
    print(len(units),'models',sum(len(v['rows']) for v in units.values()),'linked tracks')
