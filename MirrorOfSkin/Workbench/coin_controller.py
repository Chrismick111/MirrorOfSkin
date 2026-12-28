"""Local Animator state reference for a skill with no authored timeline.
A matching state is not evidence of per-coin dispatch. Never make it assignable.
"""
def resolve(model,detail,binding,objects):
    from UnityPy.classes import PPtr
    if not binding or binding.get('name')!=model or binding.get('actorLayerPath') is None:
        raise ValueError('缺少本人身体定位')
    anim=objects[binding['cab'],binding['path_id']]
    controller=anim.read().m_Controller.deref()
    tree=controller.read_typetree()
    names=dict(tree['m_TOS'])
    data=tree['m_Controller']
    if not (7<=detail<=16 or 24<=detail<=34):raise ValueError('动作组不支持')
    tag='S'+str(detail-(6 if detail<=16 else 13))
    allowed={tag,model.partition('_')[2].removesuffix('Appearance')+'_'+tag}
    hits=[]
    for layer in data['m_LayerArray']:
        machine=data['m_StateMachineArray'][layer['data']['m_StateMachineIndex']]['data']
        for row in machine['m_StateConstantArray']:
            state=row['data']
            label=names.get(state['m_NameID'])
            if label in allowed:hits.append((label,state))
    if len(hits)!=1:raise ValueError('未确认本人唯一同名动画状态')
    label,state=hits[0]
    ids=[node['data']['m_ClipID']for blend in state['m_BlendTreeConstantArray']for node in blend['data']['m_NodeArray']]
    if len(ids)!=1 or type(ids[0])is not int or not 0<=ids[0]<len(tree['m_AnimationClips']):
        raise ValueError('不能确认状态对应的单一动画')
    ptr=PPtr(**tree['m_AnimationClips'][ids[0]],assetsfile=controller.assets_file)
    clip=ptr.deref()
    if clip.type.name!='AnimationClip' or clip.peek_name()!=label or (clip.assets_file.name,str(clip.path_id)) not in objects:
        raise ValueError('本人动画控制器与片段不匹配')
    return clip,label
