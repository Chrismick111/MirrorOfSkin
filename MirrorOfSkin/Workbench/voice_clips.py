"""Bind a WAV to one imported look's existing battle event. Never modify stock banks."""
from pathlib import Path
from contextlib import nullcontext
import mod_materials
import base64,hashlib,json,os,re,tempfile
import faust_dialogue as fd
import framepack_dialogue as fp
from file_lock import FileLock
from game_process_list import processes

check=fd.require
def sha(b):
    return hashlib.sha256(b).hexdigest()

def wave(path):
    data=fd.existing(path,fp.MAX_WAV)
    check(data and sha(data)+'.wav'==path.name and fp._valid_wav(data,require_signal=True),
          '录音缺失或校验失败，请先核对外观资料')
    return data

def keep(path,data,*,archive=False):
    """Create only content-addressed files. Never replace an existing asset."""
    if os.path.lexists(path):
        check(wave(path)==data,'录音文件名冲突')
        return False
    check(path.resolve()==path and fp._plain_directory(path.parent),'录音目录不可用')
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        check(sha(tmp.read_bytes())+'.wav'==path.name,'录音暂存失败')
        # On Windows rename fails if another writer already created this name.
        stamp=tmp.stat()
        try:
            tmp.rename(path)
            check(fp.plain_file(path) and os.path.samestat(stamp,path.stat()) and wave(path)==data,
                  '录音写入后发生变化，请重新检查')
        except BaseException:
            # A late filesystem failure may follow a successful rename. Never remove
            # a concurrent writer's file, an archived original or a new reference.
            if not archive and not os.path.lexists(tmp):
                cleanup(path.parent,path.name,stamp)
            raise
    finally:
        tmp.unlink(missing_ok=True)
    return stamp

def load_state(root,scope,created):
    path=root/'VoiceEdits'/sha(fd.encode(scope))/'state.json'
    check(path.resolve()==path,'配音保存位置异常')
    old=fd.existing(path)
    state=json.loads(old) if old is not None else dict(schema=1,scope=scope,items={},created=created)
    check(type(state) is dict and state.get('schema')==1 and state.get('scope')==scope
          and type(state.get('items')) is dict and type(state.get('created')) is bool,'个人配音记录与模型不匹配')
    for key,item in state['items'].items():
        check(fd._framepack_owner(key)==scope[-1] and len(key)<192 and type(item) is dict
              and set(item)=={'original','current'} and type(item['current']) is str
              and fp.WAV_NAME.fullmatch(item['current']) and type(item['original']) is str
              and (item['original']=='' or fp.WAV_NAME.fullmatch(item['original'])),'个人配音记录异常')
    check(type(state.get('parked',False)) is bool,'个人配音状态异常')
    return path,old,state

def snapshot(store,identity,*,context=None):
    check(type(identity) is str and identity.startswith('story_') and fp.LOOK.fullmatch(identity[6:]),
          '只能为导入的独立外观设置配音')
    check(fp.supported(store.addon_root),'当前插件不支持独立 WAV 录音')
    before=fd.files_for(store,identity,store.addon_root.parents[1]/'lang')
    target,raw,docs,extra,personal,_=before
    owner,_,_,model,links=extra
    check(not links,'此外观已绑定语音包，请先在原工作台解除绑定')
    record=fd.personal_file(store.root,model[1],identity[6:],owner)
    original=fd.existing(record)
    check(not personal or original is not None,'请先在「语音与气泡」保存旧版台词以完成迁移')
    if original is not None:
        check(json.loads(original).get('defaults_source')=='model','请先在「语音与气泡」保存当前台词以完成迁移')
    scope=[*model,identity,owner]
    check(fp.content_hash(target.parent/model[2])==model[2][:-7],'外观模型摘要不符')
    path,old,state=load_state(store.root,scope,raw is None)
    rows=fp.parse_manifest(raw or b'')
    bindings={key:name for s,key,name,_ in rows if name}
    label,events=next(iter(docs.items()))
    items=[]
    for key,row in events.items():
        if fd._framepack_owner(key)!=owner or len(key)>=192:continue
        # An unnumbered skill template is a caption fallback, not an audio trigger.
        if re.fullmatch(r'battle_s\d+_'+owner,key) and key not in bindings:continue
        applied=not state.get('parked') and key in state['items'] and state['items'][key]['current']==bindings.get(key)
        caption=personal.get((label,key),fd.published_default(row))
        items.append(dict(key=key,description=row['desc'][:150],text=caption[:220],
                          caption=caption,personalCaption=(label,key) in personal,
                          audio=bool(bindings.get(key)),custom=applied))
    check(items,'没有可定位的战斗语音事件')
    choices,digest,warning=[],None,''
    if (store.root/'Assets/ImportedSkins'/(identity[6:]+'.materials')).is_file():
        try:
            choices,digest=mod_materials.clip_choices(store,identity)
        except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,RecursionError):
            warning='无法核对模组资料，请重新导入。仍可使用独立 WAV。'
    if context is not None:
        context.update(before=before,digest=digest)
    token=sha(fd.encode([scope,sha(raw) if raw is not None else None,sha(old) if old else None,
                         sha(original) if original else None,items,digest,choices]))
    return dict(items=items,token=token,owner=owner,materials=choices,warning=warning),target,raw,path,old,state,bindings

def update_map(raw,owner,key,name):
    lines=(raw or b'').splitlines(keepends=True)
    prefix=(owner+'\t'+key+'\t').encode('ascii')
    for i,line in enumerate(lines):
        if line.startswith(prefix):
            end=b'\r\n' if line.endswith(b'\r\n') else b'\n'
            caption=line[len(prefix):].rstrip(b'\r\n').split(b'\t',1)[1]
            lines[i]=prefix+name.encode()+b'\t'+caption+end if name or caption else b''
            break
    else:
        check(bool(name),'未找到要恢复的录音')
        if lines and not lines[-1].endswith(b'\n'):lines[-1]+=b'\n'
        lines.append(prefix+name.encode()+b'\t\n')
    result=b''.join(lines)
    updated=fp.parse_manifest(result)
    check(all(len(l)<4608 and l.endswith(b'\n') for l in result.splitlines(keepends=True)) and
          {k:w for _,k,w,_ in updated}.get(key,'')==name,'配音表格式不可用')
    return result

def reimport(root,addon,package,rec,model,path,data,audio,pending,*,bank=False):
    """Called under the import save lock. Only the importer commits mutable files."""
    from appearance_dialogue import _bound_looks
    look=rec['look']
    entry=rec['entry']
    identity=entry['identity_id']
    rows=fp.parse_manifest(data)
    owner=rows[0][0] if rows else str((entry.get('private_declaration') or {}).get('personality',''))
    prior=fp.parse_manifest(fd.existing(path,fp.MAX_MANIFEST) or b'')
    library=fd.read_library(addon)
    check(library and identity=='story_'+look and path.name==look+'.voice.tsv'
          and path.parent.name==package['directory'] and fd._marked_package(path.parent,package['id']),
          '个人配音的外观库归属异常')
    def scope(bundle,speaker):
        return [library,package['id'],bundle,identity,speaker]
    dest=scope(model,owner)
    bound=_bound_looks(root)
    eligible=bool(fd.OWNER.fullmatch(owner) and not bank and bound is not None and look not in bound
                  and not (rec.get('policy') or {}).get('voice') and not rec.get('_held_waves'))
    def stage(record,state):
        state['revision']=os.urandom(16).hex()
        blob=fd.encode(state)
        check(len(blob)<=16*1024**2,'个人配音记录过大')
        pending[record]=blob
    def archive(record,name,blob):
        check(sha(blob)+'.wav'==name and fp._valid_wav(blob,require_signal=True),'无法备份模组原配，请核对录音')
        # Immutable backups may safely survive an aborted import. No publication
        # of the new bindings or state until the import transaction commits.
        keep(record.parent/name,blob,archive=True)
    active=None
    if prior:
        loc=root/'Assets/ImportedSkins'/(look+'.loc')
        old_model=(fd.existing(loc,4096) or b'').decode().split('/')[-1]
        if fp.BUNDLE_NAME.fullmatch(old_model):
            source=scope(old_model,prior[0][0])
            record,_,state=load_state(root,source,False)
            if state['items'] and not state.get('parked'):
                verified,old=fd.owned_model(root,addon,look)
                check(verified==path and list(old)==source[:3] and fp.content_hash(path.parent/old_model)==old_model[:-7],
                      '个人配音的原模型已变化，请先核对外观库')
                previous={k:w for _,k,w,_ in prior}
                for key,item in state['items'].items():
                    name=item['current']
                    check(previous.get(key)==name,'个人配音映射已变化，请先核对或还原这句')
                    recording=wave(path.parent/name)
                    if not eligible or source!=dest:
                        archive(record,name,recording)
                if eligible and source==dest:
                    active=(record,state)
                else:
                    state['parked']=True
                    stage(record,state)
                    rec['voice_warning']='；'.join(filter(None,(rec.get('voice_warning'),
                        '模型、说话人或语音包已变化，个人配音已保留，未套用到新外观')))
    if not eligible:return data,audio
    if active:
        record,state=active
    else:
        record,_,state=load_state(root,dest,False)
        if not state['items']:return data,audio
        check(state.get('parked'),'个人配音与现有模型或语音表不一致，请先恢复模型备份')
    authored={k:w for _,k,w,_ in rows}
    sources=dict(audio)
    state['created']=not data
    parked=state.pop('parked',False)
    for key,item in list(state['items'].items()):
        name=item['current']
        original=authored.get(key,'')
        if name==original:
            # The author now supplies this recording. No override is needed.
            del state['items'][key]
            continue
        if original:
            check(original in audio,'模组原配缺少音频来源，导入已取消')
            with audio[original].open('rb') as f:
                archive(record,original,f.read(fp.MAX_WAV+1))
        if parked:
            stored=record.parent/name
            wave(stored)
            sources[name]=stored
        item['original']=original
        data=update_map(data,owner,key,name)
    stage(record,state)
    used={w for _,_,w,_ in fp.parse_manifest(data) if w}
    return data,{n:s for n,s in sources.items() if n in used}

def cleanup(folder,name,stamp=None):
    if name:
        for p in fp.obsolete_audio(folder,{name}):
            if stamp is None or (stamp.st_ino and os.path.samestat(stamp,p.lstat())):
                p.unlink()

def run(store,body):
    op=body.get('operation')
    expected={'identity_id','operation'}
    if op!='status':expected.update(('token','key'))
    if op=='save':expected.add('wav')
    if op in ('bindMaterial','previewMaterial'):expected.add('clip')
    if op=='setCaption':expected.add('text')
    check(op in ('status','read','save','reset','previewMaterial','bindMaterial','setCaption','resetCaption')
          and set(body)==expected,'配音请求无效')
    identity=body['identity_id']
    context={}
    info,target,raw,path,old,state,bindings=snapshot(store,identity,context=context)
    if op=='status':return info
    check(info['token']==body['token'],'配音或外观已变化，请关闭并重新打开')
    key=body['key']
    item=next((x for x in info['items'] if x['key']==key),None)
    check(item is not None,'请选择当前外观的战斗事件')
    current=bindings.get(key,'')
    if op=='read':
        check(current,'这句还没有独立录音')
        return dict(wav=base64.b64encode(wave(target.parent/current)).decode())
    data=None
    if op in ('previewMaterial','bindMaterial'):
        i=body['clip']
        check(type(i) is int and 0<=i<len(info['materials']) and info['materials'][i]['playable'],
              '请选择此外观中可播放的录音')
        data=mod_materials.selected_wave(store,identity,i,context['digest'])
        if op=='previewMaterial':return dict(wav=base64.b64encode(data).decode('ascii'))
        op='save'
    check(not processes()['pids'],'请退出游戏后再修改配音或气泡')
    check(not state.get('parked'),'该模型的配音已保留，请解除语音包绑定后重新导入原模组')
    if op in ('setCaption','resetCaption'):
        before=context['before']
        label,=before[2]
        values=dict(before[4])
        if op=='resetCaption':
            check(item['personalCaption'],'这句没有个人气泡')
            del values[label,key]
        else:
            text=body['text']
            check(type(text) is str and text.strip() and text==fd._battle_line(text),'气泡须为有效的单行文本，最多 4095 字节')
            check(text!=item['caption'],'与当前气泡相同，未作修改')
            values[label,key]=text
        check(not processes()['pids'],'游戏已启动，未写入气泡')
        # handle already owns both editor and save locks.
        result=fd._commit_values(store,identity,before,values,nullcontext())
        return dict(message=result['message'])
    if current and op=='save':previous=wave(target.parent/current)
    if op=='save':
        if data is None:
            encoded=body['wav']
            check(type(encoded) is str and len(encoded)<=4*((fp.MAX_WAV+2)//3),'请选择不超过 16 MiB 的 WAV 文件')
            try:data=base64.b64decode(encoded,validate=True)
            except ValueError:raise ValueError('录音编码无效')
        data=fp._checked_wav(data,require_signal=True,normalize=True)
        check(data and fp._valid_wav(data,require_signal=True),'请选择有效且非静音的单声道或双声道 WAV 录音')
        name=sha(data)+'.wav'
        check(name!=current,'与当前录音相同，未改变配音')
        default=state['items'][key]['original'] if item['custom'] else current
        check(name!=default,'该录音是原配，请使用还原')
        state['items'][key]=dict(original=default,current=name)
    else:
        check(item['custom'],'当前录音已变化，不能覆盖')
        name=state['items'].pop(key)['original']
        data=wave(path.parent/name) if name else None
    content=update_map(raw,info['owner'],key,name)
    if raw is None:state['created']=True
    state['revision']=os.urandom(16).hex()
    layer=fd.encode(state)
    check(len(layer)<=16*1024**2,'配音记录过大')
    path.parent.mkdir(exist_ok=True,parents=True)
    check(path.resolve()==path and fp._plain_directory(path.parent),'配音记录目录异常')
    if current and op=='save' and not item['custom']:
        keep(path.parent/current,previous,archive=True)
    check(snapshot(store,identity)[0]['token']==info['token'],'配音或外观已变化，请重新打开')
    check(not processes()['pids'],'游戏已启动，未写入配音')
    made=False
    try:
        if name:made=keep(target.parent/name,data)
        fd.write_pair(target,content,path,old,layer,expected=raw,label='配音')
    except fd._PairCommitted:
        cleanup(target.parent,current)
        raise
    except BaseException:
        if made:cleanup(target.parent,name,made)
        raise
    message='已还原这句配音' if op=='reset' else '已保存这句配音'
    try:
        if not content and state['created'] and fd.existing(target)==b'':
            target.unlink()
        cleanup(target.parent,current)
    except (ValueError,OSError):
        message+='。旧文件未清理，请核对外观目录'
    return dict(message=message)

def handle(store,body):
    check(type(body) is dict,'配音请求无效')
    try:
        with FileLock(store.root/'mos-dialogue.lock',timeout=.3),FileLock(store.root/'workbench-save.lock',timeout=.5):
            return run(store,body)
    except (OSError,KeyError,TypeError,AttributeError,IndexError,json.JSONDecodeError) as e:
        raise ValueError('无法核对模型、独立录音或个人记录，请先检查资料并关闭汉化窗口') from e
