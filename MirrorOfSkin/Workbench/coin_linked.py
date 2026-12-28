"""Read the wearing actor's own animation tracks from an attached link profile."""
def read_profile(ex,env,scripts,model,person,detail):
    attached=[]
    bodies=[]
    for obj in env.objects:
        if obj.type.name!='MonoBehaviour':continue
        try:
            node=obj.read()
            root=node.m_GameObject.deref()
        except (ValueError,IndexError,KeyError,AttributeError,TypeError,FileNotFoundError):
            continue
        if root.peek_name()!=model:continue
        identity=(root.assets_file.name,root.path_id)
        if hasattr(node,'motionList'):
            bodies.append((identity,ex._character_body_binding(node)))
        for ptr in getattr(node,'_profiles',None) or ():
            if not ptr.path_id:continue
            profile=ptr.read()
            if getattr(profile,'motion',None)==detail:
                attached.append((identity,profile))
    if len(attached)!=1 or len(bodies)!=1 or attached[0][0]!=bodies[0][0]:
        raise ValueError('未确认唯一的同一角色联动配置')
    body=bodies[0][1]
    if not body or body.get('name')!=model or body.get('actorLayerPath') is None:
        raise ValueError('缺少联动角色身体层')
    parts=[]
    for pos,ref in enumerate(attached[0][1].timelines):
        timeline=ref.read()
        tracks=ex.tracks(timeline,scripts)
        own=[t for t in tracks if len(t.get('track_path',[]))==1 and
             t.get('name')=='UnitID_'+person and not t.get('muted') and
             (t.get('script') or {}).get('class')=='GroupTrack']
        if len(own)!=1:raise ValueError('未确认唯一的本人联动轨道')
        prefix=own[0]['track_path']
        # Only direct children are actor tracks. Nested tracks can drive grab helpers.
        motion=[t for t in tracks if t.get('track_path',[])[:-1]==prefix and
                t.get('name') in ('AnimationTrack','Animation Track') and
                not t.get('muted') and (t.get('script') or {}).get('class')=='AnimationTrack' and t.get('clips')]
        if len(motion)!=1 or not all((c.get('animation_clip') or {}).get('type')=='AnimationClip' for c in motion[0]['clips']):
            raise ValueError('联动动作轨不唯一或素材缺失')
        # Keep the original hierarchy. Exclude all other actors and effect tracks.
        leaf=motion[0]['track_path']
        parents=[t for t in tracks if (path:=t.get('track_path')) and path==leaf[:len(path)]]
        if any(t.get('muted') for t in parents):raise ValueError('联动动作轨道已静音')
        parts.append(dict(index=pos,name=timeline.m_Name,source=ex.object_source(ref),
                          duration_mode=getattr(timeline,'m_DurationMode',None),
                          fixed_duration=getattr(timeline,'m_FixedDuration',None),tracks=parents,
                          status='resolved',actor_path=prefix))
    return dict(body_binding=body,motions=[dict(detail=detail,parts=parts)])
