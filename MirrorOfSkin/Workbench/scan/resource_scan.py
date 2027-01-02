# -*- coding: utf-8 -*-
"""Restore workbench images from the local game's cached Unity bundles."""
import argparse,json,os,pathlib,sys
from collections import defaultdict
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import _module_paths
from file_lock import FileLock

# 外观 prefab 的容器路径前缀；catalog_index.PREFAB_PREFIX 与之相同。
_PREFAB_PREFIX='Assets/Resources_moved/Prefab/SD/'

_EMIT_HOOK = None

def emit(stage,done=0,total=0,message='',**extra):
    data=dict(stage=stage,done=done,total=total,message=message,**extra)
    if _EMIT_HOOK is not None:
        _EMIT_HOOK(data)
        return
    print(json.dumps(data,ensure_ascii=False),flush=True)

def read(path):
    try:
        value=json.loads(path.read_text(encoding='utf-8-sig'))
        return value if isinstance(value,dict) else {}
    except (OSError,ValueError):return {}

def safe_name(name):
    return isinstance(name,str) and bool(name) and pathlib.PurePosixPath(name).name==name and pathlib.PureWindowsPath(name).name==name and name.lower().endswith('.png')

def _fingerprint(bundle):
    """bundle 内容没变就可以直接复用上次的索引，不必再次 UnityPy.load。"""
    try:
        # bundle 已经是 __data 文件本身，再拼一次 __data 会让指纹恒为空串，
        # 于是缓存永远命中、游戏更新后也不再重扫。这里直接 stat 文件。
        stat=bundle.stat()
        return '%d:%d'%(stat.st_mtime_ns,stat.st_size)
    except OSError:
        return ''


def _targeted_bundles(game,cache,full_walk):
    """Bundles the catalog says can hold art, or every cached bundle.

    The catalog maps each sprite's internal path to the bundle that stores it, so
    the art pass opens only the bundles that can contribute instead of the whole
    download cache. Anything unexpected keeps the full walk.
    """
    if not game:return full_walk
    try:
        import catalog_index,resource_catalog
        index_dir=resource_catalog.resolve_roots(game_dir=game)['index_dir']
        paths=catalog_index.bundle_paths_for(game,[cache],index_dir,catalog_index.RELEVANT_PATTERNS)
    except Exception:
        return full_walk
    # An implausibly small set means the bundle naming moved; walk everything.
    if not paths or len(paths)<10:return full_walk
    return paths

def _catalog_sources(game,cache):
    """{internal asset path: cache __data path} for everything the workbench uses.

    The catalog names the bundle each asset lives in, so discovery no longer needs
    to open bundles and enumerate their containers to learn the same thing.
    """
    if not game:return None
    try:
        import catalog_index,resource_catalog
        index_dir=resource_catalog.resolve_roots(game_dir=game)['index_dir']
        mapping=catalog_index.internal_map(game,index_dir,catalog_index.RELEVANT_PATTERNS)
    except Exception:
        return None
    if not mapping:return None
    found={}
    for internal,(outer,inner) in mapping.items():
        candidate=pathlib.Path(cache)/outer/inner/'__data'
        if candidate.is_file():found[internal]=str(candidate)
    return found or None


def _fill_destinations(target_map,chapter_targets,sources,unity):
    """Save the exact assets existing manifest rows point at, without a scan.

    A row whose file went missing is restored by decoding that one key from the
    bundle the catalog named, instead of walking the whole cache for it.
    """
    import auto_artwork
    saved=0
    for key,path in sources.items():
        low=key.lower().replace('\\','/')
        dests=list(target_map.get(low,()))
        if '/sprite/chapter/' in low:
            basename=low.rsplit('/',1)[-1]
            if basename in chapter_targets:dests.append(chapter_targets[basename])
        if not dests:continue
        try:
            image=auto_artwork.load_env(unity,path).container[key].read().image
        except Exception:
            continue
        for dest in dests:
            target=pathlib.Path(dest)
            if target.is_file():continue
            try:
                target.parent.mkdir(parents=True,exist_ok=True)
                tmp=target.with_name(target.name+'.resource-tmp')
                image.save(tmp,format='PNG');os.replace(tmp,target)
                saved+=1
            except Exception:
                pass
    return saved


def scan(root,cache,unity,game=None):
    wb=root/'Workbench'; targets={}; chapters={}
    import auto_artwork
    local_manifest=read(wb/'local_portraits/local_portraits.json')
    pools=read(root/'Assets/runtime/all_sinners_pools.json')
    curated=read(wb/'portrait_manifest.json')
    candidates=auto_artwork.candidates(pools,curated,local_manifest,root=root)
    appearance_names={str(e.get('appearance_name','')) for p in pools.values() for e in p.get('entries',[])
                      if str(e.get('identity_id','')).startswith('story_') and not str(e.get('identity_id','')).startswith('story_WBImp_')}
    def file_present(manifest,identity,folder):
        row=manifest.get(identity,{})
        name=row.get('file','') if isinstance(row,dict) else ''
        return safe_name(name) and (wb/folder/name).is_file()
    from custom_portraits import get as custom_image
    def missing_looks(local):
        missing=set()
        for group in pools.values():
            for entry in group.get('entries',[]):
                identity=str(entry.get('identity_id',''))
                if not identity:continue
                if identity=='story_BRolandBaseAppearance' and not (root/'Assets/Roland/BRoland.bundle').is_file():continue
                if not file_present(curated,identity,'portraits') and not file_present(local,identity,'local_portraits') and custom_image(root,identity) is None:
                    missing.add(identity)
        return missing
    needs_prefabs=any(not file_present(curated,str(e.get('identity_id','')),'portraits') and
                      not file_present(local_manifest,str(e.get('identity_id','')),'local_portraits') and
                      custom_image(root,str(e.get('identity_id',''))) is None
                      for p in pools.values() for e in p.get('entries',[])
                      if str(e.get('identity_id','')).startswith('story_') and
                      not str(e.get('identity_id','')).startswith('story_WBImp_') and
                      e.get('identity_id')!='story_BRolandBaseAppearance')
    needs_discovery=bool(candidates) or needs_prefabs
    import chapter_cards
    def missing_chapters():
        folder,entries=chapter_cards._entries(root)
        return {key for key,row in entries.items() if not row.get('image') or not (folder/row['image']).is_file()}
    needs_chapters=bool(missing_chapters())
    needs_art_scan=needs_discovery or needs_chapters
    known_sources=set()
    for value in auto_artwork.load_source_paths(root).values():
        if isinstance(value,str) and value.startswith('Assets/'):
            known_sources.add(value.lower().replace('\\','/'))
    for folder,manifest_name in (('portraits','portrait_manifest.json'),('local_portraits','local_portraits/local_portraits.json')):
        for row in read(wb/manifest_name).values():
            if not isinstance(row,dict):continue
            source=row.get('source')
            if isinstance(source,str) and source.startswith('Assets/'):
                known_sources.add(source.lower().replace('\\','/'))
            name=row.get('file')
            if not safe_name(name) or not isinstance(source,str) or (wb/folder/name).is_file():continue
            targets.setdefault(source.lower().replace('\\','/'),set()).add(wb/folder/name)
    for row in read(wb/'chapter_art/chapters.json').values():
        if not isinstance(row,dict):continue
        name=row.get('image')
        if safe_name(name) and not (wb/'chapter_art'/name).is_file():
            chapters[name.lower()]=wb/'chapter_art'/name
    for name,row in read(wb/'chapter_art/discovered-assets.json').items():
        if not isinstance(row,dict):continue
        destname,source=row.get('file'),row.get('source')
        if safe_name(destname) and isinstance(source,str) and not (wb/'chapter_art'/destname).is_file():
            targets.setdefault(source.lower().replace('\\','/'),set()).add(wb/'chapter_art'/destname)
    total_missing=len(missing_looks(local_manifest))+len(missing_chapters())
    full_walk=[pathlib.Path(d)/'__data' for d,_,files in os.walk(cache) if '__data' in files]
    sources=_catalog_sources(game,cache)
    # 有 catalog 时只需扫艺术相关的包：外观 prefab 的索引由 catalog 直接给出，
    # 那 326 个包不必为了建索引而打开。艺术包仍要扫，因为提取阶段需要
    # cab_keys 才能 O(1) 解析外部贴图 CAB。
    art_bundles=(sorted({pathlib.Path(path) for key,path in sources.items()
                         if not key.startswith(_PREFAB_PREFIX)})
                 if sources is not None else None)
    bundles=art_bundles or _targeted_bundles(game,cache,full_walk)
    index_path=wb/'bundle-index.json'
    cached=read(index_path)
    cached_bundles=cached.get('bundles',{}) if isinstance(cached.get('bundles'),dict) else {}
    aliases=cached.get('aliases',{}) if isinstance(cached.get('aliases'),dict) else {}
    # 从已有索引起步：本轮没扫到的包保留上次的 art_keys，提取阶段仍能命中。
    art_index={rel:dict(row) for rel,row in cached_bundles.items() if isinstance(row,dict)}
    changed=[]
    for bundle in bundles:
        rel=str(bundle.relative_to(cache));mark=_fingerprint(bundle)
        row=cached_bundles.get(rel)
        if isinstance(row,dict) and row.get('fingerprint')==mark:continue
        changed.append((bundle,rel,mark))
    if not targets and not chapters and not candidates and not changed:
        emit('done',0,0,'图片已完整，无需重新扫描',count=0,missing=0,errors=0,added=0,revision='0')
        return {'count':0,'missing':0,'errors':0}
    emit('scanning',0,len(bundles),'正在检索本地游戏资源',missing=total_missing,added=0,revision='0')
    target_map={key:[str(p) for p in dests] for key,dests in targets.items()}
    chapter_targets={name:str(dest) for name,dest in chapters.items()}
    saved=0;failed=0
    def merge(result,payload):
        nonlocal saved,failed,aliases
        rel=payload['rel']
        if rel:art_index[rel]=result['row']
        saved+=result['saved'];failed+=result['failed']
        for key,values in result['aliases'].items():
            existing=aliases.setdefault(key,[])
            for value in values:
                if value not in existing:existing.append(value)
    payloads=[]
    for bundle,rel,mark in changed:
        payloads.append(dict(rel=rel,bundle=str(bundle),fingerprint=mark,
                             targets=target_map,chapter_targets=chapter_targets,
                             known_sources=sorted(known_sources),
                             appearance_names=sorted(appearance_names),
                             needs_discovery=needs_discovery,needs_art_scan=needs_art_scan))
    if payloads:
        import types
        real_unity=isinstance(unity,types.ModuleType) and getattr(unity,'__name__','')=='UnityPy'
        try:
            if not real_unity:raise RuntimeError('test or injected Unity loader; use sequential path')
            from concurrent.futures import ProcessPoolExecutor,as_completed
            workers=min(4,os.cpu_count() or 1)
            with ProcessPoolExecutor(max_workers=workers) as pool:
                futures={pool.submit(auto_artwork.scan_bundle_worker,p):p for p in payloads}
                for position,future in enumerate(as_completed(futures),1):
                    try:merge(future.result(),futures[future])
                    except Exception:failed+=1
                    emit('scanning',position,len(payloads),'正在检索本地游戏资源',
                         saved=saved,missing=total_missing,added=saved,revision=str(saved))
        except Exception:
            for position,payload in enumerate(payloads,1):
                try:merge(auto_artwork.scan_bundle(payload,unity),payload)
                except Exception:failed+=1
                emit('scanning',position,len(payloads),'正在检索本地游戏资源',
                     saved=saved,missing=total_missing,added=saved,revision=str(saved))
    emit('scanning',len(bundles),len(bundles),'正在提取外观和章节图片',
         saved=saved,missing=total_missing,added=saved,revision=str(saved))
    if needs_art_scan:
        def progress(stage,done,total,message='',**extra):
            emit(stage,done,total,message,**extra)
        artwork=auto_artwork.extract(root,cache,unity,index=art_index,sources=sources,
                                     game=game,aliases=aliases,portraits=needs_discovery,
                                     progress=progress,
                                     search_bundles=None if bundles is full_walk else full_walk)
        saved+=len(artwork['added'])
        saved+=len(artwork['chapter_extracted'])
        failed+=len(artwork['errors'])
    try:
        auto_artwork.atomic_write(index_path,json.dumps({'bundles':art_index,'aliases':aliases},
                                                       ensure_ascii=False,indent=2)+'\n')
    except OSError:pass
    remaining=len(missing_looks(local_manifest))+len(missing_chapters())
    emit('done',saved,total_missing,'已从本地游戏资源恢复 %d 张图片，%d 张未找到'%(saved,remaining),
         count=saved,missing=remaining,errors=failed,added=saved,revision=str(saved))
    return {'count':saved,'missing':remaining,'errors':failed}


def targeted(root,cache,unity,ids,*,max_newest=400,game=None):
    """Find portraits only for identities that are known but still have no art.

    Bundles are walked newest-first and the loop stops as soon as every target
    has a candidate key. CAB dependencies are resolved lazily from the remaining
    bundles by auto_artwork, so a sprite in an older bundle can still be decoded
    when its CAB arrived with a newer update.
    """
    import re
    import auto_artwork
    root=pathlib.Path(root);wb=root/'Workbench'
    pools=read(root/'Assets/runtime/all_sinners_pools.json')
    source_paths=auto_artwork.load_source_paths(root)
    if not isinstance(source_paths,dict):source_paths={}
    explicit={str(k).lower().replace('\\','/'):str(v) for k,v in source_paths.items() if isinstance(v,str)}
    wanted=set(map(str,ids))
    target={};prefixes={}
    for sinner,pool in pools.items():
        rows=[]
        for entry in pool.get('entries',[]):
            identity=str(entry.get('identity_id',''))
            if identity not in wanted:continue
            rows.append(entry)
            m=re.match(r'^(\d+)_',str(entry.get('appearance_name','')))
            if m:prefixes[identity]=m.group(1)
        if rows:target[sinner]={'entries':rows}
    missing=wanted-set(prefixes)
    if missing:emit('verify',0,0,'部分目标缺少可用外观名：'+','.join(sorted(missing)))
    if not target:
        emit('done',0,0,'没有需要定向获取的外观')
        return {'added':[],'unresolved':sorted(wanted),'errors':[],'scanned':0}
    bundles=[pathlib.Path(d)/'__data' for d,_,files in os.walk(cache) if '__data' in files]
    bundles.sort(key=lambda p:p.stat().st_mtime,reverse=True)
    index={};matches=defaultdict(set);scanned=0
    for n,bundle in enumerate(bundles,1):
        try:env=unity.load(str(bundle))
        except Exception:continue
        art_keys=[];prefab_keys=[]
        for key in env.container.keys():
            text=str(key);low=text.lower().replace('\\','/')
            hit=auto_artwork.classify_asset(text)
            if hit:
                art_keys.append(text);matches[hit[1]].add(low)
            elif low in explicit:
                art_keys.append(text);matches[explicit[low]].add(low)
            if '/prefab/sd/' in low and low.endswith('.prefab'):prefab_keys.append(text)
        index[str(bundle.relative_to(cache))]={'art_keys':art_keys,'prefab_keys':prefab_keys,
                                                'cab_keys':list(getattr(env,'cabs',{})),'fingerprint':None}
        scanned=n
        if n%20==0 or all(prefix in matches for prefix in prefixes.values()):
            emit('scanning',n,len(bundles),'正在定向检索 %d 个外观'%len(wanted),saved=0,missing=len(wanted))
        if all(prefix in matches for prefix in prefixes.values()) and n>=min(max_newest,len(bundles)):
            break
    emit('scanning',scanned,len(bundles),'正在提取定向外观图片')
    artwork=auto_artwork.extract(root,cache,unity,index=index,game=game,aliases=None,
                                 portraits=True,images=False,search_bundles=bundles,pools=target)
    added=artwork.get('added',[])
    unresolved=sorted(wanted-set(added))
    if unresolved:
        emit('warning',0,0,'仍未取得图片：'+','.join(unresolved))
    emit('done',len(added),len(wanted),'定向获取 %d/%d 个外观图片，扫描 %d/%d 个资源包'%
         (len(added),len(wanted),scanned,len(bundles)),count=len(added),missing=len(unresolved))
    return dict(artwork,scanned=scanned,total_bundles=len(bundles),unresolved_targets=unresolved)

def main(argv=None, emit_hook=None):
    global _EMIT_HOOK
    _EMIT_HOOK = emit_hook
    parser=argparse.ArgumentParser();parser.add_argument('--addon',required=True);parser.add_argument('--cache');parser.add_argument('--game')
    parser.add_argument('--targeted',action='store_true',help='only restore portraits for --ids')
    parser.add_argument('--ids',default='',help='comma-separated identity ids for targeted restore')
    parser.add_argument('--max-newest',type=int,default=400,help='index at most this many newest bundles first')
    args=parser.parse_args(argv);root=pathlib.Path(args.addon)
    try:
        import scan_units
        from resource_tools import unity
        game=args.game or scan_units.find_game_dir()
        cache=scan_units.cache_root(game,args.cache)
        if cache is None:raise RuntimeError('未找到本地游戏资源，请先启动一次游戏')
        # The startup scan can hold this lock for minutes; a 15 s default timeout
        # used to fail the whole restore before it wrote a single portrait.
        emit('verify',0,0,'等待资源扫描结束')
        with FileLock(root/'Workbench/image_resources.lock',timeout=1800):
            (root/'Workbench/images_disabled.flag').unlink(missing_ok=True)
            UnityPy=unity()
            UnityPy.config.FALLBACK_UNITY_VERSION='6000.3.0f1'
            if args.targeted:
                ids=[item.strip() for item in args.ids.split(',') if item.strip()]
                if not ids:raise RuntimeError('定向获取需要 --ids')
                targeted(root,cache,UnityPy,ids,max_newest=args.max_newest,game=game)
            else:
                scan(root,cache,UnityPy,game=game)
        return 0
    except Exception as exc:
        emit('error',message='本地资源读取失败：'+str(exc));return 1
if __name__=='__main__':sys.exit(main())
