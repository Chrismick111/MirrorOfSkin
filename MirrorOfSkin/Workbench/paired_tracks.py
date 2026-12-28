"""Resolve paired On/Off sprite channels from verified single-model resources."""
import re
from copy import copy
import coin_actions as a
from coin_battle import need,local,binding,cd,_cut_windows,_protected_cuts,_project_cuts

def tracks(s,model,slot):
    app,=s.apps[model]
    d,n=map(int,slot.split('/'))
    row,=(v for v in app['motionList'] if v['_motiondetail']==d)
    need(not any(row.get(k) for k in ('isSpineAnim','motionObjects','damageObj')),'动作组不是独立时间轴')
    timeline=local(row['timelineAssets'][n])
    keys=[local(v) for v in s.trees[timeline]['m_Tracks']]
    return timeline,[(k,s.trees[k]) for k in keys if s.trees[k]['m_Name'] in ('On','Off')]

def external(s,model,index):
    if not hasattr(s,'paired_files'):s.paired_files={}
    if index in s.paired_files:return s.paired_files[index]
    from addressable_materials import _cab
    rows=cd.references()['models'].get(model,{})
    need(s.digest==rows.get('sha') and 0<index<=len(s.env.assets[0].externals),'外部动作版本变化')
    name=_cab(s.env.assets[0].externals[index-1].path)
    matches={(tuple(v['pair']),v['sha']) for items in rows['links'].values() for v in items if v['cab'].casefold()==name}
    need(name and len(matches)==1,'找不到唯一的外部动作记录')
    pair,digest=matches.pop()
    need(len(pair)==2 and all(re.fullmatch('[0-9a-f]{32}',v) for v in pair),'外部资源目录无效')
    path=s.path.parents[2].joinpath(*pair,'__data')
    need(path.resolve()==path and path.is_file() and not path.with_name('__original').exists()
         and path.stat().st_size<=96*1024*1024,'外部资源不可用或存在其他替换')
    data=path.read_bytes()
    from hashlib import sha256
    need(sha256(data).hexdigest()==digest,'外部资源校验失败')
    env=cd.ps.unity().load(data)
    need(len(env.assets)==1 and env.assets[0].name.casefold()==name,'外部资源标识不一致')
    s.paired_files[index]=(path,digest,{obj.path_id:obj for obj in env.objects})
    return s.paired_files[index]

def read(s,owner,slot):
    model=a.index()['phases'][owner][0][0]
    tid,rows=tracks(s,model,slot)
    need(s.refs[tid]==1 and s.trees[tid]['m_Name']==a.options(owner,1)[slot][0]
         and sorted(v['m_Name'] for _,v in rows)==['Off','On'],'双状态时间轴不唯一')
    app=s.apps[model][0]
    rig=s._rig(model)[0]
    if not hasattr(s,'paired_directors'):
        s.paired_directors=[o.read_typetree()['m_SceneBindings'] for o in s.objects.values() if o.type.name=='PlayableDirector']
    result={}
    for k,t in rows:
        mode=t['m_Name']
        need(s._script_is(s.objects[k],t['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationTrack'),'状态轨道类型不符')
        need([x['value'] for links in s.paired_directors for x in links if x['key']==dict(m_PathID=k,m_FileID=0)]==[app['_anim']]
            and s.tracks[k]==1 and local(t['m_Parent'])==tid and not t['m_Children']
            and not t['m_InfiniteClip']['m_PathID'] and not t['m_Markers']['m_Objects']
            and not t['m_AvatarMask']['m_PathID'] and not t['m_Curves']['m_PathID'],'状态轨道有附加绑定')
        _,cuts=_cut_windows(t)
        parts=[]
        for _,_,_,c in cuts:
            need(local(c['m_ParentTrack'])==k and not c['m_AnimationCurves']['m_PathID'] and not c['m_ExposedParameterNames'],'身体片段存在附加曲线')
            pid=local(c['m_Asset'])
            play=s.trees[pid]
            need(s._script_is(s.objects[pid],play['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationPlayableAsset'),'状态动作类型不符')
            ref=play['m_Clip']
            objs=external(s,model,ref['m_FileID'])[2] if ref['m_FileID'] else s.objects
            obj=objs.get(ref['m_PathID'])
            need(obj and obj.type.name=='AnimationClip','外部动作类型不符')
            anim=obj.read_typetree()
            links=anim['m_ClipBindingConstant']['genericBindings']
            kinds={(v['path'],v['typeID'],v['attribute'],v['isPPtrCurve']) for v in links}
            body=(rig,212,0,1)
            center=(3920210823,4,1,0)
            need(not anim['m_Events'] and len(kinds)==len(links) and kinds in ({body},{body,center})
                and all(not v.get('isSerializeReferenceCurve') and not v['isIntCurve']
                        and v['script']==dict(m_FileID=0,m_PathID=0) for v in links),'动作绑定超出身体或中心点')
            if center in kinds:
                nodes=s._effect_nodes(model,center[0])
                need(len(nodes)==1 and nodes[0][0].endswith('/[Transform]CharacterCenterPoint')
                     and nodes[0][1]==['Transform'],'角色中心点不唯一')
            name=anim['m_Name']
            if mode=='Off':
                need(name.endswith('_1'),'缺少对应的另一状态')
                name=name[:-2]
            parts.append((name,center in kinds,binding(play),tuple(c[x] for x in ('m_Start','m_Duration','m_ClipIn','m_TimeScale'))))
        result[mode]=(k,t,parts)
    need(result['On'][1]['m_Muted']!=result['Off'][1]['m_Muted'] and result['On'][2]==result['Off'][2],'两状态的来源、位置或时序不对应')
    return result

def selected(s,owner,n,key,slot):
    if n!=1 or not key.startswith('g') or len(a.index()['phases'][owner])!=1:return False
    model,form=a.index()['phases'][owner][0]
    if form or len(s.apps.get(model,()))!=1:return False
    d,j=map(int,slot.split('/'))
    rows=[x for x in s.apps[model][0]['motionList'] if x['_motiondetail']==d]
    if len(rows)!=1 or j>=len(rows[0]['timelineAssets']):return False
    import guard_bridge
    if key!='g'+str(d) or not guard_bridge.table_binding(owner,n,key):return False
    if not tracks(s,model,slot)[1]:return False
    return True

def project(s,owner,slot,pick):
    need(any(g['kind']=='skill' and pick in g['slots'] for g in a.group_skills(owner,1).values()),'请选择同一人格的攻击动作')
    dst=read(s,owner,slot)
    src=read(s,owner,pick)
    result={}
    for mode in ('On','Off'):
        k,t,parts=dst[mode]
        other,donor,samples=src[mode]
        need(other!=k and len({v[0] for v in samples})==1 and re.fullmatch(r'.+_S[0-9]+',samples[0][0]),'请选择单一攻击来源')
        need(all(re.fullmatch(r'.+_(?:Move|S[0-9]+)',p[0])for p in parts),'本币含未知保留动作')
        keep={i for i,p in enumerate(parts) if p[0].endswith('_Move') or p[1]!=samples[0][1]}
        need(all(p[1:3]==samples[0][1:3] for p in samples) and
             all(p[2]==samples[0][2] for i,p in enumerate(parts) if i not in keep),'状态片段的身体绑定不符')
        need(len(keep)<len(parts),'动作与原币的中心点绑定不匹配')
        projected=_protected_cuts(t,donor,keep) if keep else _project_cuts(t,donor)
        need(projected!=t,'所选动作与原动作相同')
        result[k]=projected
    return result

def write(s,owner,slot,pick):
    projected=project(s,owner,slot,pick)
    trial=copy(s)
    trial.objects=s.objects.copy()
    out=[]
    for k,t in projected.items():
        trial.objects[k]=copy(s.objects[k])
        out.extend(trial._write_track(k,s.trees[k],t))
    return out

def inspect(s,owner,slot):
    ids={v[0] for v in read(s,owner,slot).values()}
    if ids.isdisjoint(s.applied):return dict(label='原动作',choice=None,known=True)
    need(ids<=s.applied.keys(),'双状态投放不完整')
    matches={}
    for g in a.group_skills(owner,1).values():
        if g['kind']!='skill':continue
        for i,x in enumerate(g['slots'],1):
            try:expected=project(s,owner,slot,x)
            except (ValueError,KeyError,IndexError):continue
            if all(s.applied[k]==t for k,t in expected.items()):
                matches[x]=g['name']+' · 第 '+str(i)+' 币'
    need(matches,'无法还原双状态来源')
    if len(matches)==1:return dict(label=next(iter(matches.values())),choice=next(iter(matches)),known=True,identity=owner)
    return dict(label='共用动作 · '+' / '.join(matches.values()),known=False,equivalent=list(matches),identity=owner)
