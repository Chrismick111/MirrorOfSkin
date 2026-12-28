"""Byte-preserving translation backups and content checks from G30."""
import hashlib, json, os, re, shutil, tempfile
from pathlib import Path

PACK='LLC_zh-CN'
def check(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p):
    check(p.is_file() and p.absolute()==p.resolve() and p.stat().st_nlink==1,'non-regular '+p.name)
    return p.read_bytes()
def unique(pairs):
    obj=dict(pairs)
    check(len(obj)==len(pairs),'duplicate JSON keys')
    return obj
def doc(b):return json.loads(b,object_pairs_hook=unique)
def out(obj):return json.dumps(obj,ensure_ascii=False,indent=4).encode()
def row(obj,key):
    rows=[x for x in obj['dataList'] if x.get('id')==key]
    check(len(rows)==1,'missing/ambiguous '+key)
    return rows[0]
def plain(text):return re.sub(r'</color>|<color=#[a-fA-F0-9]{6,8}>','',text)
def put(target,raw,expected,*,committed=None,mtime_ns=None):
    fd,tmp=tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(fd,'wb') as fp:
            fp.write(raw)
            fp.flush()
            os.fsync(fp.fileno())
        if mtime_ns is not None:
            # Rollback must restore mtime even if a later verification raises.
            os.utime(tmp,ns=(os.stat(tmp).st_atime_ns,mtime_ns))
        check(sha(read(target))==expected,'concurrent edit '+target.name)
        os.replace(tmp,target)
        if committed is not None:committed()
        check(sha(read(target))==sha(raw),'verify '+target.name)
    finally:Path(tmp).unlink(missing_ok=True)

VOICE=re.compile(r'PersonalityVoiceDlg/Voice_[^/\\:]+_([1-9][0-9]{2,7})[A-Za-z]?\.json')
BUBBLE=re.compile(r'BattleSpeechBubbleDlg(?:[-_][A-Za-z0-9_-]+)?\.json')
EVENT=re.compile(r'(?:[a-z][a-z0-9]*(?:-[0-9]+)*_)+([1-9][0-9]{2,7})(?:_[a-z0-9]+(?:-[0-9]+)*)*',re.I|re.ASCII)
def resolve(root,name):
    check(isinstance(name,str) and (VOICE.fullmatch(name) or BUBBLE.fullmatch(name)), '只允许人物语音字幕和战斗气泡')
    p=root/PACK/name
    check(p.resolve()==p.absolute() and p.is_relative_to(root/PACK),'路径异常')
    return p

def plan(root,source,layer,originals=None):
    check(doc(read(root/'config.json'))['lang']==PACK,'当前游戏语言不匹配')
    raw=read(layer)
    check(layer.name=='changes_MirrorOfSkin.json' and len(raw)<=16*1024*1024,'请选择 MirrorOfSkin 汉化记录')
    edits=doc(raw)
    check(isinstance(edits,dict) and edits,'没有个人台词修改')
    files={}
    events=[]
    used=set()
    from faust_dialogue import _STORY_EVENTS,misplaced_events,_SHARED_LINES,shared_caption
    expected={}
    for rel,patch in sorted(edits.items()):
        check(rel.startswith(PACK+'/'),'不支持其他语言记录')
        name=rel[len(PACK)+1:]
        path=resolve(root,name)
        check(name.casefold() not in used,'重复目标')
        used.add(name.casefold())
        unedited=doc(read(resolve(source,name)))
        prior=originals[name] if originals and name in originals else read(path)
        target=doc(prior)
        check(type(patch) is dict and set(patch)=={'dataList'} and isinstance(patch['dataList'],list),'需要按事件 ID 的台词修改')
        seen=set()
        updates={}
        for change in patch['dataList']:
            check(isinstance(change,dict) and set(change)=={'id','changes','action'} and change['action']=='modified',
                  '仅支持修改已有台词')
            key=change['id']
            speaker=EVENT.fullmatch(key) if isinstance(key,str) and len(key)<=191 else None
            voice=VOICE.fullmatch(name)
            if type(key) is str and not voice and key in _SHARED_LINES:
                check(shared_caption(rel,key),'共用气泡文件不匹配，请核对汉化来源')
            if type(key) is str and (rel,key) in _STORY_EVENTS:
                expected[key]=name
            check((speaker and (voice[1]==speaker[1] if voice else key.lower().startswith(('battle_','battleentry_'))))
                  or (not voice and type(key) is str and (rel,key) in _STORY_EVENTS),
                  '人物或事件不匹配')
            check(key not in seen,'重复事件')
            seen.add(key)
            fields=change['changes']
            check(type(fields) is dict and set(fields)=={'dlg'},'仅允许修改 dlg')
            val=fields['dlg']
            check(type(val) is str and '\x00' not in val and len(val.encode())<=65536,'台词无效')
            record=row(target,key)
            before=record['dlg']
            default=row(unedited,key)['dlg']
            check(type(before) is str and type(default) is str,'缺少原文')
            if before!=val:
                check(plain(default)==plain(before),'检测到已有改词，请先恢复或处理冲突 · '+key)
                updates[id(record),'dlg']=val
            events.append(dict(file=name,event=key,changed=before!=val))
        if updates:
            files[name]=(prior,splice_strings(prior,target,updates))
    if expected:
        check(not misplaced_events(source,expected) and not misplaced_events(root,expected),
              '剧情气泡事件在多个文件出现，未同步')
    return files,events,sha(raw)

def checked_root(p):
    p=Path(p).absolute()
    check(p.resolve()==p and p.name=='Lang' and p.parent.name=='LimbusCompany_Data','请指定游戏的 LimbusCompany_Data/Lang 目录')
    return p

def text_fields(before,after,skills):
    """A compact inverse patch, coupled to the before and after hashes."""
    a,b=doc(before)['dataList'],doc(after)['dataList']
    check(len(a)==len(b),'同步不能增加或删除条目')
    fields=[]
    for left,right in zip(a,b):
        if left==right:continue
        if skills=='enemy':
            fields.append([left['id'],None,right['name']])
        elif skills:
            for x,y in zip(left['levelList'],right['levelList']):
                if x!=y:fields.append([left['id'],x['level'],y['name']])
        else:fields.append([left['id'],None,right['dlg']])
    check(fields,'缺少文字修改记录')
    replay_fields(before,fields,skills,sha(after))
    return fields

def field_ref(obj,key,level,skills):
    if skills=='enemy':
        from battle_studio import _enemy_row
        check(type(key) is int and level is None,'敌人名称记录异常')
        return _enemy_row(obj,key),'name'
    if not skills:
        check(type(key) is str and level is None,'台词修改记录异常')
        return row(obj,key),'dlg'
    from skill_names import levels
    check(type(key) is int and type(level) is int,'技能修改记录异常')
    choices=[v for v in levels(obj,key) if v['level']==level]
    check(len(choices)==1,'技能等级已变化，请保留备份 · '+str(key))
    return choices[0],'name'

def replay_fields(before,fields,skills,expected):
    base=doc(before)
    seen=set()
    inverse=[]
    patches={}
    targets=[]
    for key,level,value in fields:
        obj,field=field_ref(base,key,level,skills)
        old=obj[field]
        check((key,level) not in seen and type(old) is type(value) is str and old!=value,'文字修改记录异常')
        seen.add((key,level))
        patches[id(obj),field]=value
        targets.append((obj,field,value))
        inverse.append((key,level,old,value))
    # Match current token-preserving writes or an older full-document receipt.
    exact=splice_strings(before,base,patches)
    for obj,field,value in targets:obj[field]=value
    check(seen and doc(exact)==base and (sha(exact)==expected or sha(out(base))==expected),
          '无法核对同步记录，已保留所有文件')
    return inverse

def splice_strings(raw,obj,updates):
    """Walk validated JSON string tokens in source order. Do not reserialize third-party edits."""
    if not updates:return raw
    text=raw.decode('utf8')
    parts=[]
    cursor=kept=count=0
    def string(value,replacement=None):
        nonlocal cursor,kept,count
        left=text.find('"',cursor)
        check(left>=0,'找不到对应文字')
        parsed,cursor=json.decoder.scanstring(text,left+1)
        check(parsed==value,'文字位置校验失败')
        if replacement is not None:
            token=text[left:cursor]
            parts.extend([text[kept:left],json.dumps(replacement,ensure_ascii=token.isascii() and '\\u' in token)])
            kept=cursor
            count+=1
    def walk(item):
        if type(item) is list:
            for entry in item:walk(entry)
        elif type(item) is dict:
            for k,v in item.items():
                string(k)
                if type(v) is str:string(v,updates.get((id(item),k)))
                else:walk(v)
        elif type(item) is str:string(item)
    walk(obj)
    check(count==len(updates),'未定位全部文字')
    parts.append(text[kept:])
    return ''.join(parts).encode('utf8')

def recovery_plan(root,folder,raw,skills,resolver):
    info=doc(raw)
    records=info['files']
    check(type(info['schema']) is int and info['schema']==1 and info['root']==str(root),'备份目录不匹配')
    check(type(records) is dict and records and len({k.casefold() for k in records})==len(records),'文件记录异常')
    current={}
    for name,r in records.items():
        check(all(re.fullmatch('[0-9a-f]{64}',r[k]) for k in ('before','after')),'无效的备份摘要')
        path=resolver(root,name)
        current[name]=path,read(path)
    if all(sha(buf) in (records[n]['before'],records[n]['after']) for n,(_,buf) in current.items()):
        return dict(mode='restore',token=sha(raw),message=f'已保留 {len(records)} 个文件的备份。再次同步前请先恢复，个人修改会保留。'),None
    pending=kept=0
    steps=[]
    for name,(path,buf) in current.items():
        r=records[name]
        original=read(folder/(r['before']+'.bin'))
        check(sha(original)==r['before'],'备份校验失败')
        check(r.get('fields'),'旧版备份缺少逐条记录，文件已更新，请保留原件并手动核对 · '+name)
        fields=replay_fields(original,r['fields'],skills,r['after'])
        if sha(buf)==r['after']:
            pending+=len(fields)
            result=original
        elif sha(buf)==r['before']:
            result=buf
        else:
            obj=doc(buf)
            updates={}
            for key,level,old,sent in fields:
                target,k=field_ref(obj,key,level,skills)
                check(type(target[k]) is str,'当前文字格式已变，无法撤回')
                if target[k]==sent:
                    updates[id(target),k]=old
                    pending+=1
                elif target[k]!=old:kept+=1
            result=splice_strings(buf,obj,updates)
            for key,level,old,sent in fields:
                target,k=field_ref(obj,key,level,skills)
                if target[k]==sent:target[k]=old
            check(doc(result)==obj,'撤回预览与预期不一致')
        steps.append((name,path,buf,result,path.stat().st_mtime_ns))
    signature=sha(out(['merge',sha(raw),[(n,sha(b),sha(a)) for n,p,b,a,t in steps]]))
    message=f'同步后语言包有更新。可撤回 {pending} 处文字，保留 {kept} 处后来修改的文字和其他更新。'
    if not pending:message='同步的文字均已改变或还原。只归档备份，游戏文件保持原样。'
    return dict(mode='merge',pending=pending,kept=kept,token=signature,message=message),(raw,steps)

def rollback_files(written,cause):
    unresolved=[]
    for path,before,after,mtime in reversed(written):
        try:
            current=read(path)
            if current==before:continue
            check(current==after,'撤回后文件再次变化')
            try:
                put(path,before,sha(after),mtime_ns=mtime)
            except (ValueError,OSError):
                # A post-replace error can occur after the undo has committed.
                # The original operation still fails. Never retry over a third-party edit.
                if read(path)!=before or path.stat().st_mtime_ns!=mtime:
                    raise
        except (ValueError,OSError):
            unresolved.append(path.name)
    if unresolved:
        raise ValueError('部分文件无法回退，已保留备份，请核对 · '+', '.join(unresolved)) from cause

def selective_restore(folder,raw,steps):
    # Save the external update before touching any destination, including retry cases.
    archive=Path(tempfile.mkdtemp(prefix='before-merge-',dir=folder))
    changes={}
    for name,path,before,after,mtime in steps:
        if before==after:continue
        filename=sha(before)+'.bin'
        backup=archive/filename
        if not backup.exists():backup.write_bytes(before)
        check(read(backup)==before,'无法备份更新后的文件')
        changes[name]=dict(before=sha(before),after=sha(after),mtime=mtime)
    (archive/'files.json').write_bytes(out(changes))
    check(read(folder/'receipt.json')==raw,'备份已变化，请刷新')
    check(all(read(p)==b for _,p,b,_,_ in steps),'文件已变化，请刷新')
    written=[]
    try:
        for name,path,before,after,mtime in steps:
            if before==after:continue
            # Register exactly when replacement succeeds, before put verifies it.
            undo=(path,before,after,mtime)
            put(path,after,sha(before),committed=lambda entry=undo:written.append(entry))
        check(all(read(p)==a for _,p,_,a,_ in steps),'撤回时文件发生变化，请刷新')
    except BaseException as cause:
        rollback_files(written,cause)
        raise
    return len(changes)


def restore(root,folder,resolver=resolve,*,expected_receipt=None):
    """Verify the whole batch, then compensate committed writes on an interrupted restore."""
    folder=Path(folder).absolute()
    raw=read(folder/'receipt.json')
    if expected_receipt is not None:
        check(sha(raw)==expected_receipt,'备份已变化，请重新确认')
    info=doc(raw)
    check(type(info['schema']) is int and info['schema']==1 and info['root']==str(root) and folder.resolve()==folder,'备份目录不匹配')
    records=info['files']
    check(isinstance(records,dict) and records and len({n.casefold() for n in records})==len(records),'文件记录异常')
    pending=[]
    final=[]
    for name,rec in records.items():
        target=resolver(root,name)
        current=read(target)
        backup=read(folder/(rec['before']+'.bin')) if re.fullmatch('[0-9a-f]{64}',rec['before']) else None
        check(backup is not None and sha(backup)==rec['before'],'备份校验失败')
        check(sha(current) in (rec['before'],rec['after']),'保存后文件已变化，保留当前内容 · '+name)
        final.append((target,rec['before']))
        if current!=backup:
            pending.append((target,current,backup,target.stat().st_mtime_ns,rec['mtime']))
    check(read(folder/'receipt.json')==raw,'备份已变化，请重新确认')
    done=[]
    try:
        for target,current,backup,mtime,original_time in pending:
            undo=(target,current,backup,mtime)
            put(target,backup,sha(current),mtime_ns=original_time,committed=lambda item=undo:done.append(item))
        check(all(sha(read(p))==h for p,h in final),'撤回期间文件已变化，请重新核对')
        check(read(folder/'receipt.json')==raw,'撤回期间备份已变化，请重新核对')
    except BaseException as cause:
        rollback_files(done,cause)
        raise
    return len(pending)


def publish(root,folder,files,layer_hash,resolver=resolve,*,field_kind=None):
    if not files:return {}
    folder=Path(folder).absolute()
    check(folder.resolve()==folder and root not in folder.parents and not folder.exists(),'请指定新的备份目录')
    destination=folder
    destination.parent.mkdir(parents=True,exist_ok=True)
    # The UI treats the active directory as a commitment to restore. Publish
    # only a complete recovery set, before any change to a language file.
    folder=Path(tempfile.mkdtemp(prefix='preparing-',dir=destination.parent))
    records={}
    for name,(raw,after) in files.items():
        p=resolver(root,name)
        check(read(p)==raw,'准备时文件已变化')
        key=sha(raw)
        backup=folder/(key+'.bin')
        if not backup.exists():shutil.copy2(p,backup)
        check(read(backup)==raw,'备份失败')
        records[name]=dict(before=key,after=sha(after),mtime=p.stat().st_mtime_ns,
                           fields=text_fields(raw,after,field_kind if field_kind is not None else resolver is not resolve))
    state=dict(schema=1,publication_id=os.urandom(16).hex(),root=str(root),layer=layer_hash,files=records)
    with (folder/'receipt.json').open('xb') as fp:
        fp.write(out(state))
        fp.flush()
        os.fsync(fp.fileno())
    check(doc(read(folder/'receipt.json'))==state,'备份记录校验失败')
    folder.rename(destination)
    done=[]
    try:
        for name,(raw,after) in files.items():
            check(doc(read(root/'config.json'))['lang']==PACK,'当前语言已切换')
            path=resolver(root,name)
            undo=(path,raw,after,records[name]['mtime'])
            put(path,after,sha(raw),committed=lambda entry=undo:done.append(entry))
        check(doc(read(root/'config.json'))['lang']==PACK,'同步期间语言已切换')
        check(all(read(path)==after for path,_,after,_ in done),'同步期间文件已被改动')
        check(doc(read(destination/'receipt.json'))==state,'备份记录发生变化，请核对')
    except BaseException as cause:
        rollback_files(done,cause)
        raise
    return records

from faust_dialogue import stock_texts, LAYER
from file_lock import FileLock
from game_process_list import processes
import time

def prepare(store, skills=False):
    launcher=store.addon_root.parent.parent
    game=Path(doc(read(launcher/'config/settings.json'))['game_path']['value'])
    check(game.is_absolute() and (game/'LimbusCompany.exe').is_file(),'请在浮士德中设置游戏安装目录')
    root=checked_root(game/'LimbusCompany_Data/Lang')
    folder=store.root/('SkillNames' if skills else 'DialogueHistory')/'SteamSync/active'
    check(folder.resolve()==folder and root not in folder.parents,'备份位置异常')
    if os.path.lexists(folder):
        raw=read(folder/'receipt.json')
        resolver=resolve
        if skills:
            from skill_names import resolve as resolver
        result,steps=recovery_plan(root,folder,raw,skills,resolver)
        if result['mode']=='restore':
            try:
                steps=offer_update(store,root,folder,skills,resolver,raw,result)
            except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError):
                result.pop('update_token',None)
                result['message']='无法核对新的个人修改或备份。请先核对汉化层、原文和备份。恢复时将单独校验备份。'
        elif result['mode']=='merge':
            try:
                renewed=offer_reapply(store,root,folder,skills,resolver,raw,result,steps)
                if renewed:steps=renewed
            except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError):
                result.pop('reapply_token',None)
                result['message']+=' 个人修改、语言包或备份未能核对，暂不可重新同步。'
        return result,root,folder,steps
    return prepare_edits(store,root,folder,skills)

def prepare_edits(store,root,folder,skills,originals=None):
    if skills:
        import skill_names
        return skill_names.prepare(store,root,folder,originals)
    launcher=store.addon_root.parent.parent
    source=launcher/'lang'
    layer=source/LAYER
    def idle(msg):return dict(mode='idle',message=msg),root,folder,None
    if not os.path.lexists(layer) or doc(read(layer))=={}:
        return idle('暂无原版改词。请在外观详情中打开「语音与气泡」，用浮士德保存修改。')
    files,events,digest=plan(root,source,layer,originals)
    docs={}
    for ev in events:
        docs.setdefault(PACK+'/'+ev['file'],{})[ev['event']]={'id':ev['event'],'dlg':''}
    if not events:return idle('没有可同步的台词。')
    updated,conflicts=stock_texts(source,docs,doc(read(layer)))
    check(not conflicts and len(updated)==len(events),'其他汉化层也改了这些台词，请先在浮士德中处理冲突')
    check(sha(read(layer))==digest,'个人台词已变化，请刷新')
    if not files:return idle('当前语言包与个人改词一致，无需写入。')
    token=sha(out([str(root),digest,[(k,sha(a),sha(b)) for k,(a,b) in files.items()]]))
    count=sum(ev['changed'] for ev in events)
    return dict(mode='apply',token=token,message=f'待同步 {count} 条台词，涉及 {len(files)} 个文件。同步前会自动备份。'),root,folder,(files,digest)

def offer_reapply(store,root,folder,skills,resolver,raw,status,recovery):
    """Plan against the updated files with only our old substitutions undone."""
    if status.get('kept'):
        status['message']+=' 同一句还有其他修改，未提供重新同步。'
        return None
    originals={}
    current={}
    if recovery is not None:
        _,steps=recovery
        for name,path,buf,clean,mtime in steps:
            originals[name]=clean
            current[name]=buf
    else:
        steps=[]
        for name,r in doc(raw)['files'].items():
            path=resolver(root,name)
            buf=read(path)
            check(sha(buf) in (r['before'],r['after']),'语言文件已变化，请刷新')
            original=read(folder/(r['before']+'.bin'))
            check(sha(original)==r['before'],'备份校验失败')
            originals[name]=original
            current[name]=buf
            steps.append((name,path,buf,original,path.stat().st_mtime_ns))
    plan,_,_,prepared=prepare_edits(store,root,folder,skills,originals)
    if plan['mode']!='apply':
        return None
    files,digest=prepared
    names=sorted(set(current)|set(files))
    check(len(names)==len({name.casefold() for name in names}),'存在重名文件')
    changes=sum((files[n][1] if n in files else originals[n]) !=
                (current[n] if n in current else files[n][0]) for n in names)
    if not changes:
        status['message']='当前个人文字仍然有效。可只撤回同步文字，保留语言包的后续更新。'
        return None
    signature=sha(out(['reapply',str(root),skills,sha(raw),status['token'],plan['token'],digest,
                      [[n,sha(current[n]),sha(originals[n])] for n in sorted(current)]]))
    status['reapply_token']=signature
    status['message']+=f' 可在保留更新的同时重新同步个人文字，最终改变 {changes} 个文件。'
    return raw,plan['token'],current,steps


def offer_update(store,root,folder,skills,resolver,raw,status):
    """Compute against verified originals without changing the language pack."""
    info=doc(raw)
    originals={}
    previous={}
    for name,record in info['files'].items():
        data=read(resolver(root,name))
        if sha(data)!=record['after']:
            status['message']='检测到上次同步的文件已部分或全部还原。'
            return offer_reapply(store,root,folder,skills,resolver,raw,status,None)
        base=read(folder/(record['before']+'.bin'))
        check(sha(base)==record['before'],'备份校验失败')
        originals[name]=base
        previous[name]=data
    status['message']=f"已同步 {len(previous)} 个文件。恢复原文件会保留个人修改。"
    plan,_,_,work=prepare_edits(store,root,folder,skills,originals)
    if plan['mode']!='apply':
        status['message']='当前没有待应用的个人修改。如需撤销上次同步，请恢复原文件。'
        return None
    files,_=work
    names=sorted(set(previous)|set(files))
    check(len(names)==len({s.casefold() for s in names}),'文件名大小写冲突')
    # Prior writers normalized the whole document. Ignore only that exact representation.
    changed=sum(n not in previous or n not in files or
                (previous[n]!=files[n][1] and previous[n]!=out(doc(files[n][1]))) for n in names)
    if not changed:return None
    status['update_token']=sha(out(['update',sha(raw),plan['token'],skills]))
    status['message']=f'个人修改与上次同步不同，更新将改动 {changed} 个文件。也可以只恢复原文件。'
    return raw,plan['token'],previous

def update_sync(store,root,folder,skills,resolver,work):
    """Complete a recoverable restore first. Re-plan before starting a normal publication."""
    raw,expected,previous=work[:3]
    renewing=len(work)==4
    steps=work[3] if renewing else None
    check(read(folder/'receipt.json')==raw and all(read(resolver(root,n))==b for n,b in previous.items()),
          '同步文件发生变化，请刷新')
    check(doc(read(root/'config.json'))['lang']==PACK,'当前游戏语言不匹配')
    try:
        if not renewing:
            restore(root,folder,resolver=resolver)
        else:
            selective_restore(folder,raw,steps)
        folder.rename(folder.with_name('restored-'+str(time.time_ns())))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        if isinstance(exc,ValueError) and str(exc).startswith('部分文件无法回退'):
            raise
        raise ValueError('未完成原文件恢复。备份已保留，刷新后请先完成恢复。') from exc
    try:
        status,current,dest,prepared=prepare(store,skills)
        check(current==root and dest==folder and status['mode']=='apply' and status['token']==expected,
              '原文件、个人修改或配置发生变化')
        check(not processes()['pids'],'游戏已启动')
        saved=publish(root,folder,*prepared,resolver=resolver)
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        detail=str(exc) if isinstance(exc,ValueError) and str(exc).startswith('部分文件无法回退') else ''
        raise ValueError('已撤回上次同步，新同步未完成。请刷新，若有活动备份请先恢复。'+detail) from exc
    if renewing:
        return dict(mode='restore',token=sha(read(folder/'receipt.json')),
                    message=f'已重新同步 {len(saved)} 个文件。恢复时会保留这次语言包更新。')
    return dict(mode='restore',token=sha(read(folder/'receipt.json')),
                message=f'已更新同步，共 {len(saved)} 个文件。恢复时会还原到首次同步前。')


def handle(store,body, *, skills=False):
    resolver=resolve
    if skills:
        from skill_names import resolve as resolver
    op=body.get('operation') if type(body) is dict else None
    check(op in ('status','apply','restore','merge','update','reapply') and set(body)==({'operation'} if op=='status' else {'operation','token'}),'无效的同步请求')
    try:
        with FileLock(store.root/'mos-dialogue.lock',timeout=.3),FileLock(store.root/'workbench-save.lock',timeout=.5):
            status,root,folder,work=prepare(store,skills)
            # Bind interactive confirmations to a publication cycle. Internal update
            # planning still compares content tokens across its own restore step.
            if status['mode']=='apply':
                cycles=sorted(p.name for p in folder.parent.glob('restored-*'))
                status['token']=sha(out([status['token'],cycles]))
            if op=='status':return status
            if op in ('update','reapply'):
                check(type(body['token']) is str and body['token'] and status.get(op+'_token')==body['token'],
                      '同步内容已变化，请刷新后重新确认')
                check(not processes()['pids'],'游戏正在运行，请退出游戏后重试')
                return update_sync(store,root,folder,skills,resolver,work)
            if op=='merge' and 'reapply_token' in status:
                work=(work[0],work[3])
            check(op==status['mode'] and status['token']==body['token'],'内容或备份已变化，请刷新后重新确认')
            check(not processes()['pids'],'游戏正在运行，请退出游戏后重试')
            if op=='merge':
                count=selective_restore(folder,*work)
                folder.rename(folder.with_name('restored-'+str(time.time_ns())))
                message=(f"已撤回 {status['pending']} 处文字，保留了后续更新。" if count else "已归档备份，游戏文件未改动。")
                return dict(mode='idle',message=message)
            if op=='restore':
                n=restore(root,folder,resolver=resolver)
                folder.rename(folder.with_name('restored-'+str(time.time_ns())))
                return dict(mode='idle',message=f'已恢复 {n} 个文件。个人修改已保留。')
            records=publish(root,folder,*work,resolver=resolver)
            return dict(mode='restore',token=sha(read(folder/'receipt.json')),
                        message=f'已同步 {len(records)} 个文件。可从 Steam 启动游戏，退出后可在此恢复。')
    except (OSError,KeyError,TypeError,AttributeError,json.JSONDecodeError) as exc:
        raise ValueError('无法读取或保存语言包和备份。请确认游戏目录、文件权限和浮士德设置，再刷新检查。') from exc
