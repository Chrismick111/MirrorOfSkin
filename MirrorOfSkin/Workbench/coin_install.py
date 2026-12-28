"""Install only MOS-owned track data. Faust applies/restores it on the next launch."""
import shutil,os,tempfile,json,re,zipfile,uuid
from pathlib import Path
import coin_actions as a

NAME='MOS-CoinActions'
def location(store):
    base=store.addon_root
    root=base.parent.parent
    a.check(base.name=='MirrorOfSkin' and base.parent.name=='addons' and
            (root/'FaustLauncher.exe').is_file() and (root/'mods').is_dir() and
            (root/'mods').resolve()==root/'mods','请从浮士德已安装的镜像幻化打开')
    return root

def owned(path,*,layer=NAME):
    if not os.path.lexists(path):return None
    a.check(path.is_dir() and path.resolve()==path,'模组目录异常')
    manifest=path/'mod_info.json'
    a.check(manifest.resolve()==manifest and manifest.stat().st_size<65536,'模组说明异常')
    info=json.loads(manifest.read_bytes())
    digest=info.get('mos_coin_sha256')
    a.check(info.get('name')==layer and info.get('authors')=={'MirrorOfSkin':''} and
            isinstance(digest,str) and re.fullmatch('[a-f0-9]{64}',digest) and
            info.get('file_names') in (['coins.carra2'],['coins-'+digest[:20]+'.carra2']),
            '同名模组来源不明，已保留')
    filename=info['file_names'][0]
    p=path/filename
    a.check({x.name for x in path.iterdir()}=={'mod_info.json',filename} and p.resolve()==p
            and a._resource_sha(p)==digest,'已有模组被修改，已保留')
    return info

def idle():
    from battle_studio import _bg_task_names
    a.check(not {'limbuscompany.exe','yisangmodloader.exe'}.intersection(_bg_task_names().values()),'请先退出游戏并等待资源加载器关闭')

def deployed():
    return Path(os.environ['APPDATA'])/'LimbusCompanyMods'

def _retired_prefix(filename):
    return 'MOS-retired-'+a.sha(filename.encode('utf8'))[:16]+'-'

def retired(layer=NAME):
    """Find proof of a still-loaded layer, never the item queued for the next launch."""
    folder=deployed()
    manifest=folder/'launcher_manifest.json'
    try:
        if not (manifest.resolve()==manifest and manifest.is_file() and manifest.stat().st_size<=8388608):return None
        names=json.loads(manifest.read_bytes())['__loader__']['files']
        if not isinstance(names,list) or not all(type(n)is str for n in names):return None
        matches=[n for n in names if n.casefold().startswith(layer.casefold()+'_')]
        if len(matches)!=1:return None
        name=matches[0]
        m=re.fullmatch(re.escape(layer)+r'_coins(?:-([a-f0-9]{20}))?[.]carra2',name)
        if not m or any(folder.glob(layer+'_*.carra2')):return None
        prefix=_retired_prefix(name)
        records={}
        for p in folder.glob(prefix+'*.bak'):
            match=re.fullmatch(prefix+r'([a-f0-9]{64})-[a-f0-9]{32}[.]bak',p.name)
            if not match or (m[1] and not match[1].startswith(m[1])):return None
            records[match[1]]=p
        if len(records)!=1:return None
        digest,path=records.popitem()
        if path.resolve()==path and path.is_file() and a._resource_sha(path)==digest:
            return path
    except (OSError,ValueError,TypeError,KeyError,RuntimeError):
        return None

def handoff(previous,*,layer=NAME):
    """Only accept the last published MOS file. Never edit the loader's manifest."""
    if not previous:return None
    path=deployed()/(layer+'_'+previous['file_names'][0])
    if not os.path.lexists(path):return None
    why='无法核对上次投放，请恢复原动作后通过浮士德启动一次并退出'
    a.check(path.resolve()==path and path.is_file(),why)
    a.check(a._resource_sha(path)==previous['mos_coin_sha256'],why)
    manifest=deployed()/'launcher_manifest.json'
    a.check(manifest.resolve()==manifest and manifest.is_file() and manifest.stat().st_size<=8388608,why)
    names=json.loads(manifest.read_bytes()).get('__loader__',{}).get('files',[])
    a.check(isinstance(names,list) and all(isinstance(n,str) for n in names)
            and [n for n in names if n.casefold().startswith(layer.casefold()+'_')]==[path.name],why)
    return path

def conflicts(root,families,previous=None,retire=None,*,layer=NAME):
    config=json.loads((root/'config/settings.json').read_bytes())
    a.check(config['enable_mods']['value'] is True,'请先开启浮士德的视觉 Mod 功能')
    def inspect(p):
        if p.suffix.lower() not in ('.carra','.carra2','.zip'):return
        try:
            with zipfile.ZipFile(p) as z:
                a.check(not any(families.intersection(n.lower().replace(chr(92),'/').split('/')) for n in z.namelist()),
                        '另一模组使用同一角色资源包，请先停用冲突模组')
        except zipfile.BadZipFile as exc:raise ValueError('不能确认其他模组是否冲突') from exc
    for mod in (root/'mods').iterdir():
        info=mod/'mod_info.json'
        if mod.name==layer or not info.is_file():continue
        d=json.loads(info.read_bytes())
        if d.get('settings',{}).get('enable'):
            for n in d.get('file_names',[]):
                a.check(Path(n).name==n,'其他模组路径不明')
                inspect(mod/n)
    for p in deployed().glob('*'):
        if not p.is_file():continue
        if retire is not None and p==retire:continue
        # Faust keeps all exported names with a still-live mod prefix.
        # Never let an older applied copy coexist with the next one.
        a.check(not (p.name.casefold().startswith(layer.casefold()+'_') and p.suffix.lower() in ('.carra','.carra2')),
                '浮士德仍保留上次投放。请先恢复原动作，用浮士德启动一次游戏并退出，再切换副本。')
        inspect(p)

def publish(root,previous,info,blob,retire=None,*,layer=NAME):
    backups=root/'plugin-backups'
    a.check(backups.resolve()==backups,'备份路径异常')
    backups.mkdir(exist_ok=True)
    mod=root/'mods'/layer
    backup=backups/(layer+'-'+uuid.uuid4().hex)
    with tempfile.TemporaryDirectory(dir=backups) as tmp:
        stage=Path(tmp)/layer
        if info:
            stage.mkdir()
            target=stage/info['file_names'][0]
            if isinstance(blob,Path):shutil.copyfile(blob,target)
            else:target.write_bytes(blob)
            (stage/'mod_info.json').write_bytes(json.dumps(info,ensure_ascii=False,indent=2).encode())
            a.check(owned(stage,layer=layer)==info,'写入模组失败')
        idle()
        a.check(owned(mod,layer=layer)==previous,'模组已变化，请重试')
        saved=None
        if retire is not None:
            a.check(info and handoff(previous,layer=layer)==retire,'逐币投放状态已变化')
            if info['file_names']!=previous['file_names']:
                saved=retire.with_name(_retired_prefix(retire.name)+previous['mos_coin_sha256']+'-'+uuid.uuid4().hex+'.bak')
            else:a.check(info['mos_coin_sha256']==previous['mos_coin_sha256'],'同名逐币文件摘要冲突')
        try:
            if saved is not None:
                retire.rename(saved)
                a.check(a._resource_sha(saved)==previous['mos_coin_sha256'],'投放内容变化，停止切换')
            if previous:
                mod.rename(backup)
                a.check(owned(backup,layer=layer)==previous,'备份内容变化，停止切换')
            if info:stage.rename(mod)
            if saved is not None:
                a.check(not os.path.lexists(retire),'浮士德正在重新投放，请在加载完成后重试')
            a.check(owned(mod,layer=layer)==info,'无法确认安装结果')
        except BaseException:
            # A move may have committed before the caller saw an error.
            try:
                if info and not os.path.lexists(stage) and owned(mod,layer=layer)==info:
                    mod.rename(backups/(layer+'-incomplete-'+uuid.uuid4().hex))
            finally:
                # Recheck disk even after an error moving the failed publication aside.
                try:
                    if previous and not os.path.lexists(mod) and os.path.lexists(backup):
                        backup.rename(mod)
                finally:
                    if saved is not None and saved.is_file() and not os.path.lexists(retire):
                        saved.rename(retire)
            raise

def inspect(store,body):
    """Cheap manifest state on open. Inspect actual cache only on explicit request."""
    try:
        root=location(store)
        info=owned(root/'mods'/NAME)
        if not info:return dict(state='absent',message='未安装逐币模组')
        exported=handoff(info)
        if not info.get('settings',{}).get('enable'):
            return dict(state='disabled',message='已停用，下次从浮士德启动恢复原动作')
        if not json.loads((root/'config/settings.json').read_bytes())['enable_mods']['value']:
            return dict(state='disabled',message='浮士德的视觉模组已关闭')
        if not exported:return dict(state='pending',message='已安装，等待浮士德启动投放')
        if body is None:return dict(state='exported',message='已有投放，可核对本招各币')
        from coin_battle import inspect_skill
        a.check(set(body)=={'op','identity','stage','skill'},'核对参数无效')
        rows=inspect_skill(body['identity'],body['stage'],body['skill'],exported)
        a.check(info==owned(root/'mods'/NAME) and handoff(info)==exported,'投放已变化，请重新核对')
        return dict(state='verified',message='已核对缓存，战斗播放以游戏为准',rows=rows)
    except Exception as error:
        # A failed status check must not mask a successful save or block editing.
        message='投放信息无法核对，请查看浮士德的模组状态'
        if type(error) is ValueError and len(str(error))<80 and not any(s in str(error) for s in ('/','\\',':')):
            message=str(error) or message
        return dict(state='unknown',message=message)

def handle(store,body):
    root=location(store)
    mod=root/'mods'/NAME
    idle()
    with store.lock:
        previous=owned(mod)
        if body['op']=='removeCoinMod':
            a.check(set(body)=={'op'})
            if previous:
                filename=previous['file_names'][0]
                exported=deployed()/(NAME+'_'+filename)
                if os.path.lexists(exported):
                    a.check(exported.resolve()==exported and
                            a._resource_sha(exported)==previous['mos_coin_sha256'],'已投放文件有变化，请在浮士德中核对')
                    # Keep the disabled manifest so ModManager can retire its exact file.
                    if previous.get('settings',{}).get('enable') is not False:
                        publish(root,previous,dict(previous,settings={'enable':False}),mod/filename)
                else:publish(root,previous,None,None)
            return dict(message='已撤下逐币模组。下次从浮士德启动恢复，外观池未改动。')
    a.check(set(body)-{'sharedDefense','sharedSkills','branchSkills','windowSkills','mirrorSlots'}=={'op','revision','uid','identity'} and body['op']=='applyCoinMod')
    if 'mirrorSlots' in body:
        a.check(type(body['mirrorSlots'])is list and body['mirrorSlots'] and all(type(k)is str for k in body['mirrorSlots']))
    if 'windowSkills' in body:
        a.check(type(body['windowSkills'])is list and body['windowSkills'] and all(type(k)is str for k in body['windowSkills']))
    if 'branchSkills' in body:
        a.check(type(body['branchSkills'])is list and body['branchSkills'] and all(type(k)is str for k in body['branchSkills']))
    if 'sharedSkills' in body:
        a.check(type(body['sharedSkills'])is list and body['sharedSkills'] and all(type(k)is str for k in body['sharedSkills']))
    if 'sharedDefense' in body:a.check(type(body['sharedDefense'])is str and body['sharedDefense'])
    from coin_battle import generate
    uid=body['uid'];ident=body['identity'];rev=body['revision']
    a.check(all(type(x)is str and x for x in (uid,ident,rev)))
    retire=handoff(previous)
    blob,edits,sources,tag=generate(store,uid,ident,rev,retire=retire,shared_defense=body.get('sharedDefense'),shared_skills=body.get('sharedSkills'),branch_skills=body.get('branchSkills'),window_skills=body.get('windowSkills'),mirror_slots=body.get('mirrorSlots'))
    digest=a.sha(blob)
    with store.lock:
        version,doc=a.read_copies(store.root/a.COPIES)
        a.check(rev==version,'编辑期间副本已变化')
        name=doc['copies'][uid]['name']
        info=dict(name=NAME,version=a.WORKBENCH_VERSION,authors={'MirrorOfSkin':''},
                  file_names=['coins-'+digest[:20]+'.carra2'],single_file=True,settings={'enable':True},
                  mos_coin_sha256=digest,desc=f'「{name}」共 {len(edits)} 处动作。同一模型共用。恢复时禁用此项并重新通过浮士德启动。更新游戏前禁用。')
        conflicts(root,{s.family for s in sources.values()},previous,retire)
        for s in sources.values():s.check()
        publish(root,previous,info,blob,retire)
    return dict(message=f'已安装「{name}」的 {len(edits)} 处动作。请从浮士德启动并使用对应外观。',sha256=digest,table=tag)
