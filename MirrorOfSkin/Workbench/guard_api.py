"""Per-identity and form defense drafts kept separate from attack copy rules."""
from pathlib import Path
from functools import lru_cache
import hashlib,json
import coin_actions as a
from guard_copy import binding,change,rows,restore
from defense_selector import compile_defense

@lru_cache(1)
def catalog():
    cat=json.loads(Path(__file__).with_name('guard_catalog.json').read_bytes())
    return cat,{(o,sid):cat['tiers'][sid] for o,skills in cat['people'].items() for sid in skills}

def choices(cat,owner):
    result=[]
    for sid in cat['people'][owner]:
        for level in range(1,5):
            try:r=binding(cat,owner,sid,level)
            except ValueError:continue
            result.append(dict(skill=sid,level=level,kind=r['kind'],count=len(r['coins']),motion=r['motion']))
    return result

def handle(store,body):
    from guard_bridge import decorate
    saving=body['op']=='saveDefense'
    fields={'op','identity','stage'}
    if saving:fields.update(('skill','level','slots','revision'))
    a.check(set(body)==fields,'守备请求不完整')
    owner,n=body['identity'],body['stage']
    cat,tiers=catalog()
    a.check(type(owner)is str and owner.isascii() and owner.isdigit() and owner in cat['people']
            and type(n)is int and 1<=n<=len(a.index()['phases'].get(owner,[])),'守备人格或形态无效')
    path=store.root/f'guard_draft_{owner}_{n}.json'
    digest=lambda data:hashlib.sha256(data).hexdigest()
    with store.lock:
        a.check(not path.is_symlink() and path.resolve().parent==store.root.resolve(),'无效的守备草稿路径')
        raw=path.read_bytes() if path.exists() else None
        rev=digest(raw or b'')
        if raw is not None:
            try:drafts=restore(cat,tiers,owner,n,raw)
            except (KeyError,TypeError,ValueError,IndexError,AttributeError) as exc:
                raise ValueError('守备草稿无法核对，已保留原文件') from exc
        else:drafts={}
        if saving:
            a.check(body['revision']==rev,'守备草稿已更新，请重新打开')
            sid,level,slots=body['skill'],body['level'],body['slots']
            row=binding(cat,owner,sid,level)
            a.check(type(slots)is list and len(slots)==len(row['coins']),'请按实际硬币数选择动作')
            for pos,choice in enumerate(slots,1):
                drafts=change(cat,drafts,owner,n,sid,level,pos,choice)
        doc=rows(cat,tiers,owner,n,drafts)
        if saving:
            data=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
            compile_defense(cat,tiers,owner,n,data)
            a.put(path,data)
            rev=digest(data)
        return dict(revision=rev,skills=decorate(cat,owner,n,choices(cat,owner)),draft=doc)
