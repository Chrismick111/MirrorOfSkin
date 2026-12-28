"""Independent per-coin defense drafts. No writes to global reactions or combat data."""
def binding(catalog, owner, skill, level):
    if not (isinstance(owner,str) and isinstance(skill,str) and skill.isascii() and skill.isdecimal()
            and 1<=len(skill)<=10 and type(level) is int and 1<=level<=4):
        raise ValueError('需要明确的人格、守备技能和阶级')
    if any(row[:2]==[owner,int(skill)] and (len(row)<4 or row[3]<=level)
           for row in catalog['issues']):
        raise ValueError('该阶守备币序有缺失，不能沿用低阶动作')
    rows=catalog['people'].get(owner,{}).get(skill,())
    row=max((r for r in rows if r['level']<=level),key=lambda r:r['level'],default=None)
    if not row or row['kind'] not in ('GUARD','EVADE','COUNTER') or not row['coins']:
        raise ValueError('没有明确的守备硬币')
    return row

def edit(catalog, drafts, owner, skill, level, coin, choice, validate_source):
    row=binding(catalog,owner,skill,level)
    count=len(row['coins'])
    if type(coin) is not int or not 1<=coin<=count:
        raise ValueError('守备币序超出范围')
    key=(catalog['digest'],owner,skill,level,row['kind'],count)
    slots=list(drafts.get(key,[None]*count))
    if len(slots)!=count:raise ValueError('守备技能币数已变化')
    if choice is not None and (not isinstance(choice,str) or not choice or not validate_source(choice)):
        raise ValueError('未确认的外观动作片段')
    slots[coin-1]=choice
    updated=dict(drafts)
    if any(slots):updated[key]=tuple(slots)
    else:updated.pop(key,None)
    return updated
