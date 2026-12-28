"""Per-look names for existing MOSUI1 skill rows. No changes to stock language files."""
import re
import time
from hashlib import sha256
import faust_dialogue as fd
from file_lock import FileLock
from skill_names import name_ok,edited_values
from skill_ui import _identifier, PNG_NAME, SUFFIX, STATUS
from dialogue_sync import doc,check

LIMIT=256*1024
LABEL='模组技能名.json'
ROLES={'attack1':'技能 1','attack2':'技能 2','attack3':'技能 3','defense':'防御','conditional':'条件技能','unknown':'作者技能'}

def parse(raw):
    check(raw and len(raw)<=LIMIT and raw.startswith(b'MOSUI1\n') and raw.endswith(b'\n'),'模组技能表格式无效')
    rows=[line.split('\t') for line in raw.decode().split('\n')[1:-1]]
    check(len(rows)<=512,'模组技能表过长')
    owner=None
    skills,seen,roles={},set(),{}
    tags=set()
    for r in rows:
        t=r[0]
        check(not any(re.search(r'[\x00-\x1f\x7f]',c) for c in r),'技能表包含无效字符')
        if t in ('S','R'):
            check(len(r)==6 and _identifier(r[1]) and r[2] in ROLES and re.fullmatch(r'0|[1-9][0-9]?',r[3])
                  and int(r[3])<=32 and (t!='R' or not r[4]) and (not r[5] or PNG_NAME.fullmatch(r[5])),
                  '技能行格式无效')
            slot=(r[1],r[3])
            check(slot not in seen and roles.setdefault(r[1],r[2])==r[2],'同一技能的用途冲突或等级重复')
            seen.add(slot)
            if t=='S':skills['-'.join(r[1:4])]=r
            continue
        if t=='T':
            check(len(r)==2 and _identifier(r[1]),'模组编号无效')
            owner=r[1]
        elif t=='P':check(len(r)==2 and PNG_NAME.fullmatch(r[1]),'头像无效')
        elif t=='A':check(len(r)==2 and re.fullmatch('[A-Za-z0-9_-]{1,127}',r[1]),'外观编号无效')
        elif t=='B':check(len(r)==3 and STATUS.fullmatch(r[1]) and PNG_NAME.fullmatch(r[2]),'状态图标无效')
        elif t=='D':check(len(r)==3 and _identifier(r[1]) and re.fullmatch('(?:CONDITIONAL_)?(?:GUARD|EVADE|COUNTER)|CONDITIONAL',r[2]),'防御分类无效')
        else:raise ValueError('无法识别该版本的技能表')
        tag=(t,r[1] if t in ('B','D') else '')
        check(tag not in tags,'技能表标记重复')
        tags.add(tag)
    check(all(roles.get(k)=='defense' for t,k in tags if t=='D'),'防御技能归属不符')
    return owner,rows,skills

def encode(rows):
    raw=('MOSUI1\n'+''.join('\t'.join(r)+'\n' for r in rows)).encode()
    check(len(raw)<=LIMIT,'名称过长，超出技能表容量')
    return raw

def scope(pkg,look,owner):
    check(re.fullmatch('[a-f0-9]{32}',pkg) and fd.LOOK.fullmatch(look) and _identifier(owner),'技能归属无效')
    return [pkg,look,owner]

def layer(root,ids):
    path=root/'SkillNames/Imported'/('-'.join(ids)+'.json')
    check(path.resolve()==path.absolute(),'个人技能目录无效')
    raw=fd.existing(path,2*1024*1024)
    return path,raw,validate(doc(raw),ids) if raw is not None else {}

def validate(data,ids):
    check(type(data) is dict and data.get('schema')==1 and data.get('scope')==ids and
          type(data.get('lines')) is dict,'个人技能归属不一致')
    for key,pair in data['lines'].items():
        check(re.fullmatch('[1-9][0-9]{0,9}-(attack[123]|defense|unknown|conditional)-[0-9]{1,2}',key)
              and type(pair) is list and len(pair)==2 and type(pair[0]) is str and
              not re.search(r'[\x00-\x1f\x7f\ud800-\udfff]',pair[0]) and name_ok(pair[1]),'个人技能记录无效')
    return data['lines']

def packed(ids,lines):
    info=dict(schema=1,scope=ids,lines=lines)
    validate(info,ids)
    raw=fd.encode(info)
    check(len(raw)<=2*1024*1024,'个人技能记录过大')
    return raw

def restore_defaults(skills,lines):
    for k in skills.keys() & lines.keys():
        author,value=lines[k]
        check(skills[k][4]==value,'模组技能名已被其他工具改动，请重新导入作者包')
        skills[k][4]=author

def files_for(store,identity,lang):
    check(isinstance(identity,str) and identity.startswith('story_') and fd.LOOK.fullmatch(identity[6:]),'请选择已导入外观')
    look=identity[6:]
    entry=store.catalog_snapshot()[0].get(identity)
    check(entry and entry.get('appearance_name')==look and not entry.get('missing_package_source'),'未找到该模组模型')
    voice,model=fd.owned_model(store.root,store.addon_root,look)
    target=voice.parent/(look+SUFFIX)
    raw=fd.existing(target,LIMIT)
    owner,rows,skills=parse(raw)
    declared=(entry.get('private_declaration') or {}).get('personality')
    check(owner and skills and (not declared or owner==str(declared)),'作者未提供可确认归属的技能')
    ids=scope(model[1],look,owner)
    path,prior,lines=layer(store.root,ids)
    restore_defaults(skills,lines)
    docs={}
    current={}
    for key,r in skills.items():
        level='基础' if r[3]=='0' else '等级 '+r[3]+' 起'
        docs[key]=dict(id=key,desc=f'{ROLES[r[2]]} · {r[1]} · {level}',dlg=r[4])
        if key in lines:current[LABEL,key]=lines[key][1]
    return target,raw,{LABEL:docs},(model,ids,path,prior),current,{}

def commit(store,identity,before,editor):
    target,raw,docs,extra,current,_=before
    model,ids,path,prior=extra
    values=edited_values(editor,docs,LABEL)
    changed=[k for k in current.keys()|values.keys() if current.get(k)!=values.get(k)]
    if not changed:return dict(count=0,message='模组技能名没有变化')
    with FileLock(store.root/'workbench-save.lock'):
        check(files_for(store,identity,None)==before,'编辑期间模组或技能名已变化，请重新打开')
        lines=validate(doc(prior),ids) if prior is not None else {}
        _,rows,skills=parse(raw)
        for field in changed:
            key=field[1]
            author=docs[LABEL][key]['dlg']
            value=values.get(field,author)
            if value==author:lines.pop(key,None)
            else:lines[key]=[author,value]
            skills[key][4]=value
        updated=encode(rows)
        new=packed(ids,lines)
        history=store.root/'SkillNames/History'
        check(history.resolve()==history,'备份目录无效')
        history.mkdir(parents=True,exist_ok=True)
        backup=dict(scope=ids,model=model,previous=raw.decode(),personal=doc(prior) if prior else None,
                    written=sha256(updated).hexdigest())
        with (history/(str(time.time_ns())+'.json')).open('xb') as f:f.write(fd.encode(backup))
        check(fd.existing(target,LIMIT)==raw,'写入前模组技能名发生变化')
        fd.write_pair(target,updated,path,prior,new,expected=raw,label='技能名')
    return dict(count=len(changed),message=f'已保存当前模组的 {len(changed)} 个技能名。请在设置中启用技能名并重新启动游戏。')

def annotate(store,catalog):
    # A visibility hint only. The editor verifies the full library/locator/model chain.
    for key,entry in catalog.items():
        entry.pop('mod_name_count',None)
        entry.pop('mod_icon_count',None)
        if not key.startswith('story_') or not fd.LOOK.fullmatch(key[6:]) or entry.get('missing_package_source'):continue
        try:
            look=key[6:]
            loc=store.root/'Assets/ImportedSkins'/(look+'.loc')
            parts=(fd.existing(loc,4096) or b'').decode().split('/')
            if len(parts)!=3 or parts[0]!=fd.DIRECTORY or not fd._safe_name(parts[1]) or not fd.BUNDLE_NAME.fullmatch(parts[2]):continue
            folder=store.addon_root/parts[0]/parts[1]
            if folder.resolve()!=folder or not fd.plain_file(folder/parts[2]):continue
            raw=fd.existing(folder/(look+SUFFIX),LIMIT)
            if raw:
                owner,_,skills=parse(raw)
                declared=(entry.get('private_declaration') or {}).get('personality')
                if owner and skills and (not declared or str(declared)==owner):
                    entry['mod_name_count']=len(skills)
                    icons=[r[5] for r in skills.values() if r[5]]
                    if len(icons)>1 and (len(set(icons))>1 or any((store.root/'SkillNames/Imported/Icons').glob(f'*-{look}-{owner}.json'))):
                        entry['mod_icon_count']=len(icons)
        except (OSError,ValueError,TypeError,AttributeError):
            continue

def _reapply_names(root,pkg,entry,raw,pending,saved=None):
    """Overlay names only on existing S rows with identical owner, skill, role and level."""
    look=entry['appearance_name']
    check(fd.LOOK.fullmatch(look) and entry['identity_id']=='story_'+look,'模组编号不匹配')
    if not saved and not any((root/'SkillNames/Imported').glob(f'{pkg}-{look}-*.json')):return raw
    owner,rows,skills=parse(raw)
    if not owner and not saved:return raw
    ids=scope(pkg,look,owner)
    declared=(entry.get('private_declaration') or {}).get('personality')
    check(not declared or str(declared)==owner,'模组技能归属已变化')
    if saved is not None:
        restore_defaults(skills,validate(saved,ids))
    path,prior,lines=layer(root,ids)
    if not lines and not saved:return raw
    for k in skills.keys() & lines.keys():
        lines[k][0]=skills[k][4]
        skills[k][4]=lines[k][1]
    if lines:
        current=packed(ids,lines)
        if current!=prior:pending[path]=current
    return encode(rows)

def backup_names(root,folder,pkg):
    saved={}
    for identity in pkg['identities']:
        look=identity[6:]
        if not fd.LOOK.fullmatch(look):continue
        personal=root/'SkillNames/Imported'
        if not any(any(d.glob(f"{pkg['id']}-{look}-*.json")) for d in (personal,personal/'Icons')):continue
        raw=fd.existing(folder/(look+SUFFIX),LIMIT)
        if not raw:continue
        owner,_,skills=parse(raw)
        if not owner:continue
        ids=scope(pkg['id'],look,owner)
        _,prior,lines=layer(root,ids)
        if lines:
            restore_defaults(skills,lines)
            saved[look]=doc(prior)
        _,icons_raw,order,original=icon_layer(root,ids)
        if original:
            layout=doc(icons_raw)
            unmap_icons(skills,ids,layout)
            saved.setdefault(look,dict(schema=1,scope=ids,lines={}))['icon_layout']=layout
    return saved

def restored(root,stage,pkg,entries,hashes,saved):
    from import_packages import encode_index
    pending={}
    remaining=set(saved)
    for identity in pkg['identities']:
        look=identity[6:]
        if not identity.startswith('story_') or not fd.LOOK.fullmatch(look):continue
        file=stage/(look+SUFFIX)
        if file.name not in hashes:continue
        check(entries[identity].get('appearance_name')==look,'模型与备份不匹配')
        prior=fd.existing(file,LIMIT)
        if look in saved:check(type(saved[look]) is dict,'备份技能记录无效')
        updated=reapply(root,pkg['id'],entries[identity],prior,pending,saved.get(look))
        remaining.discard(look)
        if updated!=prior:
            fd.write(file,updated)
            hashes[file.name]=sha256(updated).hexdigest()
    check(not remaining,'备份中的技能表缺失')
    return sha256(encode_index(hashes)).hexdigest(),pending

def publish_stage(stage,folder,pending,*,root=None):
    # Only pre-existing personal files can be rebased. The model backup lock is held.
    previous={path:fd.existing(path) for path in pending}
    check(all(raw is not None for raw in previous.values()),'个人技能记录已变化')
    if root is not None:
        history=root/'SkillNames/History'
        check(history.resolve()==history,'备份目录无效')
        history.mkdir(parents=True,exist_ok=True)
        with (history/(str(time.time_ns())+'-restore.json')).open('xb') as f:
            f.write(fd.encode({path.name:doc(raw) for path,raw in previous.items()}))
    done=[]
    try:
        for path,new in pending.items():
            old=previous[path]
            check(fd.existing(path)==old,'个人技能记录已变化')
            fd.write(path,new)
            done.append((path,old,new))
        check(all(fd.existing(p)==v for p,v in pending.items()),'恢复中个人技能名发生变化')
        stage.rename(folder)
    except BaseException as cause:
        unresolved=[]
        for path,old,new in reversed(done):
            try:
                current=fd.existing(path)
                if current==old:continue
                check(current==new,'个人技能记录已被外部修改')
                fd.write(path,old)
            except (ValueError,OSError):
                unresolved.append(path.name)
        if unresolved:
            raise ValueError('部分个人技能名无法回退，已保留恢复记录，请核对 · '+', '.join(unresolved)) from cause
        raise

# Icon changes only permute pre-existing S-row resources within this look.
# The package still references the same PNGs, including those shared by other looks.
ICON_KEY=re.compile(r'[1-9][0-9]{0,9}-(?:attack[123]|defense|conditional|unknown)-(?:0|[1-9]|[12][0-9]|3[0-2])')
def icon_record(ids,order,original):
    return dict(schema=1,scope=ids,order=order,original=original)

def checked_icons(data,ids):
    check(type(data) is dict and set(data)=={'schema','scope','order','original'} and
          type(data['schema']) is int and data['schema']==1 and data['scope']==ids,'图标记录与当前外观不符')
    order,original=data['order'],data['original']
    check(type(order) is dict and type(original) is dict and len(order)<=512 and
          all(ICON_KEY.fullmatch(k) and type(v) is str and v!=k for k,v in order.items()) and
          set(order)==set(order.values()),'图标排列无效')
    check(not original or (original.keys()==order.keys() and
          all(type(s) is str and PNG_NAME.fullmatch(s) for s in original.values())),'原配图标记录不完整')
    return order,original

def icon_layer(root,ids):
    path=root/'SkillNames/Imported/Icons'/('-'.join(ids)+'.json')
    check(path.resolve()==path.absolute(),'图标记录目录无效')
    raw=fd.existing(path,LIMIT)
    order,original=checked_icons(doc(raw),ids) if raw is not None else ({},{})
    return path,raw,order,original

def unmap_icons(skills,ids,data):
    order,original=checked_icons(data,ids)
    for k in original:
        check(k in skills and skills[k][5]==original[order[k]],'图标已被其他工具改动，未覆盖。请核对模组版本')
    for k,source in original.items():skills[k][5]=source

def reapply(root,pkg,entry,raw,pending,saved=None):
    raw=_reapply_names(root,pkg,entry,raw,pending,saved)
    look=entry['appearance_name']
    backup=(saved or {}).get('icon_layout')
    if backup is None and not any((root/'SkillNames/Imported/Icons').glob(f'{pkg}-{look}-*.json')):return raw
    owner,rows,skills=parse(raw)
    if not owner and backup is None:return raw
    ids=scope(pkg,look,owner)
    declared=(entry.get('private_declaration') or {}).get('personality')
    check(not declared or str(declared)==owner,'技能图标归属已改变')
    if backup is not None:unmap_icons(skills,ids,backup)
    path,prior,order,_=icon_layer(root,ids)
    if not order and backup is None:return raw
    original={}
    # A removed role or level suspends the whole permutation, never a subset.
    if order and all(k in skills and skills[k][5] for k in order):
        original={k:skills[k][5] for k in order}
        for k,src in order.items():skills[k][5]=original[src]
    if order:
        updated=fd.encode(icon_record(ids,order,original))
        if prior!=updated:pending[path]=updated
    return encode(rows)

def icon_snapshot(store,identity):
    import base64
    from io import BytesIO
    try:from PIL import Image
    except ImportError as exc:raise ValueError('当前运行环境缺少图像组件，请用浮士德启动工作台') from exc
    target,raw,_,(model,ids,_,_),_,_=files_for(store,identity,None)
    _,rows,skills=parse(raw)
    path,prior,order,original=icon_layer(store.root,ids)
    if original:unmap_icons(skills,ids,icon_record(ids,order,original))
    available={k:r for k,r in skills.items() if r[5]}
    check(2<=len(available)<=512,'这个外观需要至少两个带图标的技能')
    images={}
    items=[]
    total=0
    for k,row in available.items():
        filename=row[5]
        if filename not in images:
            buf=fd.existing(target.parent/filename,2*1024**2)
            check(buf and sha256(buf).hexdigest()+'.png'==filename,'技能图标缺失或已变化，请重新导入外观')
            total+=len(buf)
            check(total<=32*1024**2,'技能图标总体积超过限制')
            try:decoded=Image.open(BytesIO(buf),formats=['PNG'])
            except (OSError,Image.DecompressionBombError) as exc:
                raise ValueError('模组技能图标无法解码，请重新导入外观') from exc
            with decoded as img:
                check(max(img.size)<=512 and not getattr(img,'is_animated',False),'图标尺寸或格式无效')
                try:img.load()
                except OSError as exc:raise ValueError('图标文件不完整，请重新导入外观') from exc
                thumb=img.convert('RGBA')
                thumb.thumbnail((104,104),Image.Resampling.LANCZOS)
                stream=BytesIO()
                thumb.save(stream,'PNG')
            images[filename]='data:image/png;base64,'+base64.b64encode(stream.getvalue()).decode('ascii')
        items.append(dict(key=k,label=row[4] or row[1],role=ROLES[row[2]],level=int(row[3]),skill=row[1],
                          icon=filename,source=order.get(k,k) if original else k))
    check(len(images)>1 or order,'这个外观的技能使用同一图标')
    token=sha256(fd.encode([identity,model,ids,sha256(raw).hexdigest(),
                          sha256(prior).hexdigest() if prior is not None else None])).hexdigest()
    state=dict(token=token,items=items,images=images,suspended=bool(order and not original))
    return state,(target,raw,ids,path,prior,rows,available)

def commit_icon_files(target,raw,output,path,prior,new):
    fd.write_pair(target,output,path,prior,new,expected=raw,label='图标')


def handle_icons(store,body):
    from game_process_list import processes
    check(type(body) is dict and type(body.get('identity_id')) is str,'请选择一个已导入外观')
    identity=body['identity_id']
    saving='order' in body
    check(set(body)==({'identity_id','order','token'} if saving else {'identity_id'}),'图标请求不完整')
    with FileLock(store.root/'mos-dialogue.lock',timeout=.3),FileLock(store.root/'workbench-save.lock',timeout=.5):
        state,work=icon_snapshot(store,identity)
        if not saving:return state
        target,raw,ids,path,prior,rows,skills=work
        check(body['token']==state['token'],'外观或技能已更新。请关闭后重新打开')
        order=body['order']
        check(type(order) is list and len(order)==len(skills) and all(type(k) is str for k in order)
              and set(order)==set(skills),'只能互换本外观已有的技能图标')
        mapping={k:v for k,v in zip(skills,order) if k!=v}
        original={k:skills[k][5] for k in mapping}
        data=icon_record(ids,mapping,original)
        checked_icons(data,ids)
        for k,source in mapping.items():skills[k][5]=original[source]
        output=encode(rows)
        new=fd.encode(data)
        if output==raw and (new==prior or (prior is None and not mapping)):
            return dict(count=0,message='图标没有变化')
        check(not processes()['pids'],'请先退出游戏再保存图标')
        history=store.root/'SkillNames/History'
        check(history.resolve()==history,'历史目录无效')
        history.mkdir(parents=True,exist_ok=True)
        with (history/(str(time.time_ns())+'-icons.json')).open('xb') as f:
            f.write(fd.encode(dict(scope=ids,previous=raw.decode(),personal=doc(prior) if prior else None,
                                   written=sha256(output).hexdigest())))
        check(not processes()['pids'],'游戏已启动，未保存图标')
        commit_icon_files(target,raw,output,path,prior,new)
    return dict(count=len(mapping),message=('已保存图标排列' if mapping else '已恢复作者图标')+'。请在设置中启用「技能图标」。')
