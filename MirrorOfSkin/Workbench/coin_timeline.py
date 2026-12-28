"""Per-coin whole-timeline swap inside one appearance bundle (AP246 prototype).
Replaces a motionList timelineAssets reference, so body, camera, sound, voice
and effect tracks all follow the donor timeline. No new records are created."""
from copy import deepcopy
import coin_battle as b
need=b.need;local=b.local

def _app(s,model):
    need(len(s.apps.get(model,()))==1,'动作表不唯一')
    pid,=[k for k,v in s.trees.items() if v is s.apps[model][0]]
    return pid,s.trees[pid]

def donor_of(s,model,slot):
    pid,app=_app(s,model);d,i=map(int,slot.split('/'))
    rows=[r for r in app['motionList'] if r['_motiondetail']==d]
    need(len(rows)==1 and i<len(rows[0]['timelineAssets']),'来源动作位置无效')
    return local(rows[0]['timelineAssets'][i])

def swap(s,model,picks):
    """picks: {dest_slot: donor_slot}. Returns [(member_name, bytes)]."""
    pid,app=_app(s,model);new=deepcopy(app)
    for dest,src in picks.items():
        d,i=map(int,dest.split('/'))
        rows=[r for r in new['motionList'] if r['_motiondetail']==d]
        need(len(rows)==1 and i<len(rows[0]['timelineAssets']),'目标动作位置无效')
        tid=donor_of(s,model,src)
        need(tid in s.refs and s.trees[tid].get('m_Name'),'来源时间轴无效')
        need(local(rows[0]['timelineAssets'][i])!=tid,'来源与目标相同')
        rows[0]['timelineAssets'][i]=dict(m_FileID=0,m_PathID=tid)
    obj=s.objects[pid];raw=obj.get_raw_data()
    need(obj.save_typetree(app)==raw,'动作表不能无损往返')
    return [(f'{s.family}/{pid}.{obj.type_id}',obj.save_typetree(new))]

def verify(s,model,actual_tree,picks):
    """Only the declared timelineAssets positions may differ, each to a stock timeline."""
    pid,app=_app(s,model)
    need(len(actual_tree['motionList'])==len(app['motionList']),'动作表长度变化')
    want={tuple(map(int,k.split('/'))):donor_of(s,model,v) for k,v in picks.items()}
    seen=set()
    for old,new in zip(app['motionList'],actual_tree['motionList']):
        need(dict(new,timelineAssets=old['timelineAssets'])==old and len(new['timelineAssets'])==len(old['timelineAssets']),'动作表含未授权改动')
        for i,(x,y) in enumerate(zip(old['timelineAssets'],new['timelineAssets'])):
            if x!=y:
                key=(old['_motiondetail'],i);need(want.get(key)==local(y) and not y['m_FileID'],'时间轴引用不符');seen.add(key)
    need(seen==set(want),'声明的替换缺失')
    rest={k:v for k,v in actual_tree.items() if k!='motionList'}
    need(rest=={k:v for k,v in app.items() if k!='motionList'},'动作表其他字段被改动')
    return True

def applied_swaps(s,model):
    """Read back validated whole-timeline swaps from s.applied as {dest_slot: [donor_slots]}.

    A cross-appearance clone returns its canonical source token instead.
    """
    if len(s.apps.get(model,()))!=1:return {}
    pid,app=_app(s,model)
    actual=s.applied.get(pid)
    if actual is None:return {}
    need(len(actual['motionList'])==len(app['motionList']),'动作表长度变化')
    rest={k:v for k,v in actual.items() if k!='motionList'}
    need(rest=={k:v for k,v in app.items() if k!='motionList'},'动作表其他字段被改动')
    by_tid={}
    for row in app['motionList']:
        d=row['_motiondetail']
        for i,ref in enumerate(row['timelineAssets']):
            tid=local(ref)
            if tid:by_tid.setdefault(tid,[]).append(f'{d}/{i}')
    clones=getattr(s,'fx_clones',{}).get(model,{}).get('swaps',{})
    swaps={}
    for old,new in zip(app['motionList'],actual['motionList']):
        need(dict(new,timelineAssets=old['timelineAssets'])==old
             and len(new['timelineAssets'])==len(old['timelineAssets']),'动作表含未授权改动')
        for i,(x,y) in enumerate(zip(old['timelineAssets'],new['timelineAssets'])):
            if x!=y:
                need(not y.get('m_FileID'),'时间轴引用不符')
                tid=local(y)
                slot=f"{old['_motiondetail']}/{i}"
                if tid in by_tid:
                    need(tid in s.refs,'时间轴引用不符')
                    swaps[slot]=list(by_tid[tid])
                else:
                    info=clones.get(slot)
                    need(info and info.get('timeline')==tid,'时间轴引用不符')
                    swaps[slot]=[info['choice']]
    return swaps
