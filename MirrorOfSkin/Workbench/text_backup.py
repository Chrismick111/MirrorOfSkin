"""Portable personal text. A backup never supplies a target path or author defaults."""
import hashlib, json, re, tempfile
from pathlib import Path
import faust_dialogue as fd
import skill_names as stock
import mod_skill_names as mod
from dialogue_sync import check, doc, sha
from file_lock import FileLock
from skill_ui import _identifier

FORMAT='MOS.personal-text.v1'
MAX_FILE=8*1024*1024
def model_digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()+'.bundle'
CAPTION='外观战斗语音与气泡.json'
LEDGER=re.compile(r'([a-f0-9]{32})-(WBImp_[a-f0-9]{24})-([1-9][0-9]{0,9})\.json')
def valid_owner(kind,pkg,owner):
    return _identifier(owner) if kind=='skill' and pkg else fd.OWNER.fullmatch(owner)
def packed(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def personal(store):
    groups={}
    def add(kind,identity,owner,pkg,bundle,file,key,text,source=''):
        groups.setdefault((kind,identity,owner,pkg,bundle),[]).append([file,key,text,source])
    layer=store.addon_root.parents[1]/'lang'/fd.LAYER
    patch=doc(fd.existing(layer) or b'{}')
    check(type(patch) is dict,'浮士德个人台词格式异常')
    for file,entry in patch.items():
        check(type(entry) is dict and set(entry)=={'dataList'} and type(entry['dataList']) is list,'请先在浮士德中核对个人台词')
        for row in entry['dataList']:
            check(type(row) is dict and set(row)=={'id','action','changes'} and row['action']=='modified'
                  and type(row['changes']) is dict and set(row['changes'])=={'dlg'},'个人汉化层包含其他修改，未导出')
            identity,owner=fd.stock_reference(file,row['id'])
            add('dialogue',identity,owner,'','',file,row['id'],row['changes']['dlg'])
    for owner,items in stock.personal(store)[2].items():
        for sid,item in items.items():
            add('skill',owner,owner,'','',stock.LABEL,sid,item['name'],item['source'])
    for kind,folder in [('dialogue','DialogueHistory/Overrides'),('skill','SkillNames/Imported')]:
        base=store.root/folder
        check(base.resolve()==base,'个人记录目录异常')
        if not base.exists():continue
        check(fd._plain_directory(base),'个人记录目录无效')
        for path in sorted(base.glob('*.json')):
            match=LEDGER.fullmatch(path.name)
            check(match,'个人记录文件名异常')
            pkg,look,owner=match.groups()
            check(valid_owner(kind,pkg,owner),'个人记录归属无效')
            raw=fd.existing(path,8*1024*1024)
            lines=(fd.personal_values(raw,pkg,look,owner) if kind=='dialogue' else
                   mod.validate(doc(raw),[pkg,look,owner]))
            if not lines:continue
            bundle=''
            try:
                _,model=fd.owned_model(store.root,store.addon_root,look)
                if model[1]==pkg:bundle=model[2]
            except (OSError,ValueError):
                pass  # Missing models can still be restored to the original package.
            for key,item in lines.items():
                name,text=(CAPTION,item) if kind=='dialogue' else (mod.LABEL,item[1])
                add(kind,'story_'+look,owner,pkg,bundle,name,key,text)
    return [[*k,sorted(lines)] for k,lines in sorted(groups.items())]

def validate(groups):
    check(type(groups) is list and len(groups)<=1024,'备份分组无效或过多')
    seen=set()
    count=0
    for group in groups:
        check(type(group) is list and len(group)==6 and all(type(s) is str for s in group[:5]),'备份分组格式无效')
        kind,identity,owner,pkg,bundle,lines=group
        check(kind in ('dialogue','skill') and valid_owner(kind,pkg,owner),'人物编号无效')
        check(type(lines) is list and lines,'空白文字组')
        if pkg:
            check(re.fullmatch('[a-f0-9]{32}',pkg) and identity.startswith('story_') and fd.LOOK.fullmatch(identity[6:])
                  and (not bundle or fd.BUNDLE_NAME.fullmatch(bundle)),'模组归属无效')
        else:check((identity==owner or (kind=='dialogue' and identity in fd._STORY_INDEX['looks'])) and not bundle,'原版人物归属无效')
        check(tuple(group[:4]) not in seen,'备份中有重复的外观')
        seen.add(tuple(group[:4]))
        keys=set()
        for row in lines:
            check(type(row) is list and len(row)==4 and all(type(s) is str for s in row),'文字记录无效')
            name,key,text,source=row
            check((name,key) not in keys and len(name)<=256 and len(key)<=191,'重复或无效的文字编号')
            keys.add((name,key))
            if kind=='skill':
                check(name==(mod.LABEL if pkg else stock.LABEL) and stock.name_ok(text)
                      and ((not source) if pkg else re.fullmatch('[a-f0-9]{64}',source)),'技能名或原文摘要无效')
            else:
                check(not source and fd.EVENT.fullmatch(key) and '\0' not in text and len(text.encode())<=65536,'台词格式无效')
                if pkg:
                    check(name==CAPTION and fd._framepack_owner(key)==owner and (not text or fd._battle_line(text)==text),'模组台词格式无效')
                else:
                    check(fd.stock_reference(name,key)==(identity,owner) and name.startswith('LLC_zh-CN/') and '..' not in name and '\\' not in name,'台词归属无效')
        count+=len(lines)
        check(count<=32768,'备份条目过多')
    return count

def read_backup(raw):
    check(type(raw) is str and len(raw.encode())<=MAX_FILE,'请使用 8 MB 以内的个人文字备份')
    payload=doc(raw)
    check(type(payload) is dict and set(payload)=={'format','groups','sha256'} and payload['format']==FORMAT,'请选择 MOS 个人文字备份')
    groups=payload['groups']
    check(validate(groups) and payload['sha256']==sha(packed(groups)),'备份为空或校验不符')
    return groups

def resolve_group(store,group):
    kind,identity,owner,pkg,bundle,lines=group
    service=fd if kind=='dialogue' else mod if pkg else stock
    lang=store.addon_root.parents[1]/'lang'
    before=service.files_for(store,identity,lang)
    target,raw,docs,extra,current,conflicts=before[:6]
    if pkg:
        model=extra[3] if service is fd else extra[0]
        actual=extra[0] if service is fd else extra[1][2]
        check(actual==owner and (model[1]==pkg or
              (bundle and model[2]==bundle and model_digest(target.parent/model[2])==bundle)),'外观模型与备份不符')
    elif service is stock:
        requested={}
        for file,ids in stock.CATALOG[identity].items():
            for key in ids:
                if any(str(key)==r[1] for r in lines):
                    requested.setdefault('LLC_zh-CN/'+file,{})[key]=True
        stock.conflicts(lang,requested)
    accept={}
    kept=0
    for name,key,text,source in lines:
        field=name,key
        if field in current:
            kept+=1
            continue
        if key not in docs.get(name,{}) or field in conflicts:continue
        if service is stock and source!=before[6][key]:continue
        if service is mod and text==docs[name][key]['dlg']:
            kept+=1
            continue
        accept[field]=text
    return service,before,accept,kept

def preview(store,groups):
    from types import SimpleNamespace
    snapshot=store.catalog_snapshot()
    store=SimpleNamespace(root=store.root,addon_root=store.addon_root,catalog_snapshot=lambda:snapshot)
    plan=[]
    counts=dict(dialogue=0,skill=0,kept=0,skipped=0)
    targets=set()
    for i,group in enumerate(groups):
        kind,identity,owner,pkg,bundle,lines=group
        try:
            service,before,accept,kept=resolve_group(store,group)
        except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError):
            counts['skipped']+=len(lines)
            continue
        counts['kept']+=kept
        counts['skipped']+=len(lines)-kept-len(accept)
        if not accept:continue
        token=(kind,identity,owner) if not pkg and identity in fd._STORY_INDEX['looks'] else (kind,identity)
        check(token not in targets,'多个来源指向同一外观，请先核对备份')
        targets.add(token)
        counts[kind]+=len(accept)
        stamp=[sha(before[1]) if before[1] is not None else None,
               [[name,k,sha(before[2][name][k]['dlg'].encode())] for name,k in sorted(accept)]]
        if pkg:stamp.append(before[3][3] if service is fd else before[3][0])
        plan.append((i,accept,stamp))
    signature=sha(packed([groups,counts,[[i,s] for i,_,s in plan]]))
    return dict(**counts,token=signature),plan

def apply(store,groups,plan):
    saved=0
    for index,expected,stamp in plan:
        group=groups[index]
        try:
            service,before,accept,_=resolve_group(store,group)
            check(accept==expected,'目标发生变化')
            for name,key,digest in stamp[1]:
                check(sha(before[2][name][key]['dlg'].encode())==digest,'原文已变化')
            if group[3]:
                check(stamp[2]==(before[3][3] if service is fd else before[3][0]),'模型已变化')
            with tempfile.TemporaryDirectory(prefix='MOS-Text-') as tmp:
                editor=Path(tmp)
                (editor/'lang').mkdir()
                (editor/'lang/changes.json').write_bytes(fd.encode(fd.edits({**before[4],**accept})))
                result=service.commit(store,group[1],before,editor)
                check(result['count']==len(accept),'保存条数变化')
                saved+=result['count']
        except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError) as exc:
            raise ValueError(f'已保存 {saved} 条，后续未完成。请核对 {group[1]} 后重新预览，已保存的文字会保留。') from exc
    return saved

def handle(store,body):
    op=body.get('operation') if type(body) is dict else None
    fields={'export':{'operation'},'preview':{'operation','raw'},'restore':{'operation','raw','token'}}
    check(type(op) is str and op in fields and set(body)==fields[op],'个人文字请求无效')
    try:
        with FileLock(store.root/'mos-dialogue.lock',timeout=.3):
            with FileLock(store.root/'workbench-save.lock',timeout=.5):
                if op=='export':
                    groups=personal(store)
                    count=validate(groups)
                    if not count:return dict(count=0)
                    payload=dict(format=FORMAT,groups=groups,sha256=sha(packed(groups)))
                    check(len(fd.encode(payload))<=MAX_FILE,'个人文字备份超过 8 MB')
                    return dict(count=count,backup=payload)
                groups=read_backup(body['raw'])
                summary,plan=preview(store,groups)
                if op=='preview':return summary
                check(plan and summary['token']==body['token'],'备份或本机文字已变化，请重新预览')
            return dict(saved=apply(store,groups,plan))
    except (OSError,KeyError,TypeError,AttributeError,IndexError,RecursionError) as exc:
        raise ValueError('个人文字不可用，请检查备份和外观，或关闭其他编辑窗口。') from exc
