"""Select a saved visual override for a confirmed defense skill coin, never a reaction."""
from types import MappingProxyType
from guard_copy import rows, restore
from stock_coin_import import require

KINDS=('GUARD','EVADE','COUNTER')

def compile_defense(catalog,tiers,owner,stage,document):
    drafts=restore(catalog,tiers,owner,stage,document)
    data=rows(catalog,tiers,owner,stage,drafts)
    result={}
    for row in data['defense']:
        key=(owner,stage,data['model'],row['skillId'],row['skillTier'],row['gaksungLevel'],
             row['defType'],len(row['coins']))
        require(key not in result,'重复的守备配置')
        result[key]=tuple(MappingProxyType(dict(c)) if c else None for c in row['coins'])
    return MappingProxyType(result)

def select(table,*,event,owner,stage,model,skill,tier,level,kind,count,coin):
    if event!='defense_coin' or kind not in KINDS:return None
    if any(type(v) is not int for v in (stage,skill,tier,level,count,coin)):return None
    if type(owner) is not str or type(model) is not str or not 1<=coin<=count:return None
    slots=table.get((owner,stage,model,skill,tier,level,kind,count))
    return slots[coin-1] if slots is not None else None
