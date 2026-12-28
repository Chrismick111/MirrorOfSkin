"""Metadata checks for exact same-model internal phases."""
from stock_coin_import import require
from stock_appearance_composite import ATTACK_DETAILS
import coin_actions as a
import re

# Identity of the verified stock model. A change requires new evidence.
MODELS={'11115_Outis_Middle_FatherAppearance':('30eb3442d5f6162767be5ed53dcf5529cb2601f539286a4a139b88365f234559',
                                             {11:(-3041676790356944431,),12:(-3041676790356944431,),13:(-3041676790356944431,)})}

def shared(owner):
    phases=a.index()['phases'].get(owner,())
    return len(phases)>1 and all(row==[phases[0][0],i] for i,row in enumerate(phases))

def template_map(model,app,objects):
    expected=MODELS[model][1]
    mapping={}
    for m in app['motionList']:
        d=m['_motiondetail']
        if d not in ATTACK_DETAILS:continue
        require(d not in mapping,'同一动作槽有多个来源')
        refs=tuple(p['m_PathID'] for p in m['motionObjects'])
        require(refs==expected.get(d,()) and not m['damageObj'] and not m['isSpineAnim'],'附属动作不匹配')
        for p in m['motionObjects']:
            obj=objects.get(p['m_PathID'])
            require(not p['m_FileID'] and obj and obj.type.name=='GameObject','附属动作不属于当前模型')
        mapping[d]=m
    require(expected.keys()<=mapping.keys(),'缺少已核对的附属动作')
    return mapping

def validate(model,app,objects,groups):
    table=template_map(model,app,objects)
    result={}
    for dest,parts in groups.items():
        require(dest not in table and dest in ATTACK_DETAILS and parts,'目标槽无效')
        first=None
        for src,d,p in parts:
            require(src==model and d in table,'不允许跨模型借用附属对象')
            row=table[d]
            require(0<=p<len(row['timelineAssets']),'来源片段越界')
            if first is None:first=row
            require(first['motionObjects']==row['motionObjects'],'同一技能的附属对象不同，请选用相同状态的片段')
        result[dest]=first
    return result

def check_sequences(model,sequences):
    owner=model.partition('_')[0]
    require(shared(owner) and a.index()['phases'][owner][0][0]==model,'共享形态归属不符')
    groups=[a.group_skills(owner,j+1) for j in range(len(a.index()['phases'][owner]))]
    links=a.linked_groups(owner,groups)
    stages=set()
    for skill,parts in sequences:
        sid=str(skill['skillId'])
        matches=[j for j,t in enumerate(links,1) for info in t.values() for row in info['matches']
                 if row['skill']==sid and row['owner']==owner]
        require(len(matches)==1 and sid in groups[matches[0]-1],'共享模型技能不唯一')
        stage=matches[0]
        stages.add(stage)
        rec=a.index()['people'][owner]['skills'][sid]
        tier=a._attack_tiers.get(sid) or a._declared_tiers.get((owner,sid,rec['detail'],len(parts)))
        require(tier==skill['skillTier'] and len(parts)==len(rec['parts']) and skill['role']=='attack','技能阶或币序不符')
        options=a.options(owner,stage)
        for src,d,p in parts:
            key=f'{d}/{p}'
            require(src==model and key in options and re.search(r'(?i)_Phase_?'+str(stage)+'_',options[key][0]),'来源形态不符')
        attachments=MODELS[model][1]
        require(all(attachments.get(d,())==attachments.get(rec['detail'],()) for _,d,_ in parts),
                '来源附属对象与目标技能不一致')
    require(len(stages)==1,'请分别导出各形态')

"""Verify a single model's per-skill routes without representing internal states as alternate prefabs."""
import re
import coin_actions as a

def internal_recipe(item):
    owner=item['identity']
    db=a.index()
    phases=db['phases'][owner]
    base=phases[0][0]
    require(owner in db['people'] and len(phases)>1 and all(p==[base,n] for n,p in enumerate(phases)), '不是共用模型的内部形态')
    groups=[a.group_skills(owner,n+1) for n in range(len(phases))]
    links=a.linked_groups(owner,groups)
    require(links and item['rules'],'未指定内部形态技能')
    skills=[]
    origins={base:base}
    for key in sorted(item['rules']):
        label,sid=key.split('|')
        require(label in {str(n) for n in range(1,len(groups)+1)}, '形态编号无效')
        stage=int(label)
        matching=[j for j,table in enumerate(links,1) for info in table.values()
                  for row in info['matches'] if row['skill']==sid]
        require(matching==[stage] and sid in groups[stage-1],'技能在形态间不唯一')
        group=groups[stage-1][sid]
        require(group['kind']=='skill' and not links[stage-1][sid]['issues'] and set(group)=={'name','kind','slots'},'特殊演出需要单独核对')
        record=db['people'][owner]['skills'][sid]
        original=group['slots']
        require(original==[f"{record['detail']}/{p-1}" for p in record['parts']], '硬币与原片段无法逐一对应')
        tier=a._attack_tiers.get(sid) or a._declared_tiers.get((owner,sid,record['detail'],len(original)))
        require(tier in (1,2,3),'技能阶未知')
        options=a.options(owner,stage)
        sequence=a.resolve_copy(item,stage,sid)
        require(any(r['origin']=='choice' for r in sequence),'没有实际修改')
        coins=[]
        for old,r in zip(original,sequence):
            require(r['identity']==owner and r['stage']==stage,'内部武器状态不一致')
            for slot in (old,r['slot']):
                require(slot in options and re.search(r'(?i)(?:^|_)Phase_?'+label+r'(?=_|$)',options[slot][0]), '没有明确的内部形态标志')
            d,p=map(int,r['slot'].split('/'))
            from stock_appearance_composite import ATTACK_DETAILS
            require(d in ATTACK_DETAILS and 0<=p<128,'不可用的动作片段')
            coins.append(dict(appearance=base,motion='S'+str(d-(6 if d<=16 else 13)),fragment=p+1,
                              coinIndex=r['coin'],timeline=r['timeline'],origin=r['origin']))
        skills.append(dict(skillId=int(sid),skillTier=tier,role='attack',levels=[dict(gaksungLevel=1,coins=coins)]))
    return dict(appearance=base,skills=skills,issues=[]),origins


_RESOURCE_STATIC=None
def apply_resource_overrides(doc=None):
    global MODELS,_RESOURCE_STATIC
    if _RESOURCE_STATIC is None:_RESOURCE_STATIC=dict(MODELS)
    if doc is None:doc=a._read_resource_override_doc()
    models=doc.get('models',{})
    MODELS={model:(models.get(a._canonical_resource_name(model),{}).get('sha',value[0]),value[1])
            for model,value in _RESOURCE_STATIC.items()}

import coin_actions as _coin_actions
_coin_actions.apply_resource_overrides()
