"""Defense copy data only. Never rewrite the original motion group."""
import coin_actions as a
from guard_rules import binding,edit as _edit
from stock_coin_import import ATTACK_DETAILS,require
import json

def source(owner, stage, choice):
    src,n,slot=a.unpack_choice(owner,stage,choice)
    detail,part=map(int,slot.split('/'))
    require(detail in ATTACK_DETAILS and 0<=part<128,'请选择明确的动作片段')
    model=a.index()['phases'][src][n-1][0]
    return dict(owner=src,stage=n,model=model,slot=slot,timeline=a.options(src,n)[slot][0])

def change(catalog,drafts,owner,stage,sid,level,pos,choice):
    phases=a.index()['phases'][owner]
    require(type(stage)is int and 1<=stage<=len(phases),'形态无效')
    prefix=(owner,stage,phases[stage-1][0])
    require(all(key[:3]==prefix for key in drafts),'请先切换到对应形态的副本')
    updated=_edit(catalog,{k[3:]:v for k,v in drafts.items()},owner,sid,level,pos,choice,
                  lambda c:bool(source(owner,stage,c)))
    return {prefix+k:v for k,v in updated.items()}

def rows(catalog,tiers,owner,stage,drafts):
    phases=a.index()['phases'][owner]
    require(type(stage)is int and 1<=stage<=len(phases),'形态无效')
    result=[]
    for key,slots in sorted(drafts.items()):
        require(key[:3]==(owner,stage,phases[stage-1][0]),'草稿形态不匹配')
        digest,person,sid,level,kind,count=key[3:]
        row=binding(catalog,owner,sid,level)
        require(digest==catalog['digest'] and person==owner and row['kind']==kind
                and count==len(row['coins'])==len(slots) and any(slots),'守备记录已变化')
        tier=tiers[owner,sid]
        require(type(tier)is int and tier in (1,2,3),'守备技能阶未知')
        coins=[source(owner,stage,s) if s is not None else None for s in slots]
        result.append(dict(skillId=int(sid),skillTier=tier,gaksungLevel=level,defType=kind,
                           original=row['motion'],choices=list(slots),coins=coins))
    return dict(schema=1,stock=catalog['digest'],owner=owner,stage=stage,model=phases[stage-1][0],defense=result)

def restore(catalog,tiers,owner,stage,raw):
    obj=json.loads(raw)
    drafts={}
    for record in obj['defense']:
        for pos,choice in enumerate(record['choices'],1):
            drafts=change(catalog,drafts,owner,stage,str(record['skillId']),record['gaksungLevel'],pos,choice)
    require(json.dumps(rows(catalog,tiers,owner,stage,drafts),sort_keys=True)==json.dumps(obj,sort_keys=True),
            '守备配置、来源或形态发生变化')
    return drafts

