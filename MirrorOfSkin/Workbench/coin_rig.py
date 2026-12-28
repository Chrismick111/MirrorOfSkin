"""Sample local, actor-owned Unity sprite layers and Spine timelines as body frames."""
import bisect, json, math, re, struct, zlib
from functools import lru_cache
from PIL import Image,ImageDraw
from coin_transfer import check,MissingBody
from skin_motions import _object_id as oid
import mod_materials as mm

def matrix(x=0,y=0,r=0,sx=1,sy=1,shx=0,shy=0):
    a,b=math.radians(r+shx),math.radians(r+shy)
    return math.cos(a)*sx,-math.sin(b)*sy,x,math.sin(a)*sx,math.cos(b)*sy,y

def mul(m,n):
    a,b,x,c,d,y=m
    e,f,u,g,h,v=n
    return a*e+b*g,a*f+b*h,a*u+b*v+x,c*e+d*g,c*f+d*h,c*u+d*v+y

def point(m,x,y):
    return m[0]*x+m[1]*y+m[2],m[3]*x+m[4]*y+m[5]

def inverse(m):
    a,b,x,c,d,y=m
    det=a*d-b*c
    if abs(det)<1e-10:return None
    return d/det,-b/det,(b*y-d*x)/det,-c/det,a/det,(c*x-a*y)/det

def tri(p,q,r):
    return q[0]-p[0],r[0]-p[0],p[0],q[1]-p[1],r[1]-p[1],p[1]

def bounds(points):
    xs,ys=zip(*points)
    return math.floor(min(xs)),math.floor(min(ys)),math.ceil(max(xs)),math.ceil(max(ys))

def paint(layers):
    # All layers share world units. Keep the local origin even when cropping.
    check(layers and sum(len(v[3]) for v in layers)<90000,'没有有效身体层或网格过大')
    pts=[p for _,xy,_,_,_ in layers for p in xy]
    check(all(math.isfinite(x+y) and max(abs(x),abs(y))<10000 for x,y in pts),'身体网格越界')
    xs,ys=zip(*pts)
    ppu=min(120.,384/max(.01,max(xs)-min(xs),max(ys)-min(ys)))
    x,y,X,Y=bounds([(a*ppu,b*ppu)for a,b in pts])
    canvas=Image.new('RGBA',(max(1,X-x),max(1,Y-y)))
    for im,xy,uv,indices,alpha in layers:
        if alpha<=0:continue
        dst=[(a*ppu-x,Y-b*ppu) for a,b in xy]
        l,t,r,b=bounds(dst)
        if l>=r or t>=b:continue
        layer=Image.new('RGBA',(r-l,b-t))
        for j in range(0,len(indices),3):
            ids=indices[j:j+3]
            poly=[dst[k] for k in ids]
            inv=inverse(tri(*poly))
            if inv is None:continue
            a,c,d,e=bounds(poly)
            if a>=d or c>=e:continue
            coeff=mul(tri(*(uv[k] for k in ids)),mul(inv,matrix(a,c)))
            size=(d-a,e-c)
            tile=im.transform(size,Image.Transform.AFFINE,coeff,Image.Resampling.BILINEAR)
            mask=Image.new('L',size)
            ImageDraw.Draw(mask).polygon([(round(u-a),round(v-c)) for u,v in poly],fill=255)
            layer.paste(tile.convert('RGBA'),(a-l,c-t),mask)
        if alpha<1:layer.putalpha(layer.getchannel('A').point(lambda a:a*alpha))
        canvas.alpha_composite(layer,(l,t))
    box=canvas.getbbox()
    check(box,'该时刻的角色身体不可见')
    return canvas.crop(box),x+box[0],Y-box[3],ppu

def read(src,ref):
    check(not (ref or {}).get('m_FileID'),'角色动作引用外部资源')
    return src.read(oid(ref)) or {}

def tracks(src,tl):
    # Some prefabs leave _playableDirector null but bind a director on their root.
    app=src.app
    if not hasattr(src,'rig_links'):
        directors=[src.read(i) for i,o in src.objects.items() if o.type.name=='PlayableDirector'
                   and src.read(i)['m_GameObject']==app['m_GameObject']]
        links={}
        for d in directors:
            for row in d.get('m_SceneBindings',[]):
                if oid(row['value']):links.setdefault(oid(row['key']),set()).add(oid(row['value']))
        src.rig_links=links
    seen=set()
    # Identical root references may repeat (e.g. camera zoom). Keep
    # rejecting shared children and cycles below the root.
    roots={(r['m_FileID'],r['m_PathID']):r for r in tl['m_Tracks']}
    todo=[(r,None)for r in roots.values()]
    while todo:
        ref,bind=todo.pop()
        tid=oid(ref)
        if not tid:continue
        check(tid not in seen and len(seen)<1024,'动作轨道重复')
        seen.add(tid)
        track=read(src,ref)
        if track.get('m_Muted') or track.get('m_Enabled')==0:continue
        bind=src.rig_links.get(tid,bind)
        todo.extend((r,bind)for r in track.get('m_Children',[]))
        yield tid,track,bind

def root_anim(src):
    a=src.app
    if oid(a['_anim']):return oid(a['_anim'])
    go=read(src,a['m_GameObject'])
    ids=[oid(r['component']) for r in go['m_Component'] if src.kind(oid(r['component']))=='Animator']
    check(len(ids)==1,'未找到唯一角色动画组件')
    return ids[0]

def paths(src):
    if hasattr(src,'rig_paths'):return src.rig_paths
    anim=root_anim(src)
    app=src.app
    result={}
    for ref in [app['sprenderer_charactermotion']]+list(app.get('_sprenderer_charactermotion_Parts') or []):
        rid=oid(ref)
        if src.kind(rid)!='SpriteRenderer':continue
        renderer=src.read(rid)
        go=read(src,renderer['m_GameObject'])
        chain=[]
        for _ in range(64):
            ids=[oid(r['component']) for r in go['m_Component']]
            if anim in ids:break
            tr,=[src.read(i)for i in ids if src.kind(i)=='Transform']
            chain.append(go['m_Name'])
            parent=read(src,tr['m_Father'])
            if not parent:break
            go=read(src,parent['m_GameObject'])
        if anim not in ids:continue
        crc=zlib.crc32('/'.join(reversed(chain)).encode())
        check(crc not in result or result[crc]==rid,'角色身体绑定不唯一')
        result[crc]=rid
    src.rig_paths=result
    return result

def curves(anim):
    # Unity streamed curves store cubic coefficients relative to their own key.
    data=anim['m_MuscleClip']['m_Clip']['data']
    stream=data['m_StreamedClip']
    buf=stream['data']
    check(len(buf)<2000000,'动画关键帧过多')
    floats=struct.unpack('<%df'%len(buf),struct.pack('<%dI'%len(buf),*buf))
    channels={};i=0
    while i<len(buf):
        t,n=floats[i],buf[i+1];i+=2
        check(i+5*n<=len(buf),'动画曲线截断')
        for j in range(i,i+5*n,5):
            channels.setdefault(buf[j],[]).append((t,floats[j+1:j+5]))
        i+=5*n
    lanes={};offset=0
    for v in anim['m_ClipBindingConstant']['genericBindings']:
        if v['isPPtrCurve'] or v.get('isIntCurve'):continue
        width={1:3,2:4,3:3,4:3}.get(v['attribute'],1) if v['typeID']==4 else 1
        lanes[v['path'],v['typeID'],v['attribute']]=range(offset,offset+width)
        offset+=width
    dense=data['m_DenseClip'];const=data['m_ConstantClip']['data']
    check(offset==stream['curveCount']+dense['m_CurveCount']+len(const),'分层动画曲线数量不一致')
    def sample(i,t):
        if i>=stream['curveCount']:
            i-=stream['curveCount']
            if i>=dense['m_CurveCount']:return const[i-dense['m_CurveCount']]
            frame=min(dense['m_FrameCount']-1,max(0,round((t-dense['m_BeginTime'])*dense['m_SampleRate'])))
            return dense['m_SampleArray'][frame*dense['m_CurveCount']+i]
        keys=channels[i]
        u,(a,b,c,d)=next((row for row in reversed(keys) if row[0]<=t+1e-7),keys[0])
        dt=max(0,t-u) if u>-1e30 else 0
        return ((a*dt+b)*dt+c)*dt+d
    def get(path,kind,attr,t,default):
        rng=lanes.get((path,kind,attr))
        return [sample(i,t)for i in rng] if rng else default
    return get

def layer_frame(src,v,t):
    layers=[]
    fn,keys=v
    for path,frames in keys.items():
        pid=next((p for time,p in reversed(frames) if time<=t+1e-6),0)
        if not pid:continue
        image=src.rig_image(pid)
        if image is None:continue
        img,x,y,units=image
        dx,dy,dz=fn(path,4,1,t,(0,0,0))
        rx,ry,rz=fn(path,4,4,t,(0,0,0))
        sx,sy,_=fn(path,4,3,t,(1,1,1))
        order=fn(path,212,3762991556,t,(0,))[0]
        if abs(sx*sy)<1e-8:continue
        w,h=img.size
        mat=matrix(dx,dy,rz,sx,sy)
        uv=[(0,0),(w,0),(w,h),(0,h)]
        xy=[point(mat,(x+u)/units,(y+h-v)/units)for u,v in uv]
        layers.append(((order,-dz), (img,xy,uv,[0,1,2,0,2,3],1)))
    return paint([v for _,v in sorted(layers,key=lambda r:r[0])])

def schedule(rows):
    # A hold ends as soon as the next clip starts. For authored overlaps, switch
    # the discrete image at the cross-fade midpoint. Never merge unrelated actors.
    rows.sort(key=lambda r:(r[0],r[1]))
    check(rows and len(rows)<=128,'没有可核对的身体曲线')
    spans=[]
    for i,(start,end,clip,anim) in enumerate(rows):
        check(0<=start<end<120,'技能时间超出范围')
        if i:
            prev=spans[-1]
            # Two clips can share their first tick when the short outgoing
            # clip's entire duration is the incoming clip's authored blend.
            tie=(start==prev[0] and end>prev[1] and
                 abs(clip.get('m_BlendInDuration',-1)-(prev[1]-start))<1e-6 and
                 abs(prev[2].get('m_BlendOutDuration',-1)-(prev[1]-start))<1e-6)
            check((start>prev[0]+1e-6 or tie) and end>=prev[1]-1e-5,'并行身体轨道无法区分')
            if start<prev[1]:
                start=prev[1]=(start+prev[1])/2
        spans.append([start,end,clip,anim])
    return spans

def clock(c,t):
    return c['m_ClipIn']+max(0,t-c['m_Start'])*c['m_TimeScale']

def pack(src,slot,seq,start,end,kind='rig'):
    check(seq and 0<end-start<120 and len(seq)<=256,'未找到角色动作')
    src.rig_frames=getattr(src,'rig_frames',{})
    out=[]
    for t,image in seq:
        if callable(image):
            pid=(kind,slot,len(out))
            src.rig_frames[pid]=image
        else:pid=image
        if not out or out[-1][1]!=pid:out.append((0 if not out and abs(t-start)<1e-6 else (t-start)/(end-start),pid))
    return out,end-start

def sample_times(spans):
    start,end=spans[0][0],spans[-1][1]
    count=min(24,max(2,math.ceil((end-start)*20)))
    for i in range(count):
        t=start+(end-start)*i/count
        left,right,c,v=next(r for r in reversed(spans) if r[0]<=t)
        yield t,clock(c,min(t,right-1e-7)),v

def base_variant(src,tl,groups):
    # A numbered group is a variant only if every clip matches its base
    # counterpart and group suffix. Never choose by traversal order.
    number={}
    roots={oid(v) for v in tl['m_Tracks']}
    for tid in groups:
        parent=src.read(tid).get('m_Parent')
        if not oid(parent) or oid(parent) not in roots:return None
        group=read(src,parent)
        label=group.get('m_Name','')
        if label in number or not any(oid(v)==tid for v in group.get('m_Children',())):return None
        number[label]=tid
    if set(number)!={str(i) for i in range(len(groups))}:return None
    def names(tid):return sorted(row[3][0]['m_Name'] for row in groups[tid])
    base=names(number['0'])
    prefix=re.sub(r'^\d+_','',read(src,src.app['m_GameObject'])['m_Name']).removesuffix('Appearance')
    prefix=prefix.replace('_','').casefold()
    if not prefix or not all(re.split(r'_(?:S[0-9]+|Guard)(?:_|$)',n)[0].replace('_','').casefold()==prefix
                             for n in [tl['m_Name']]+base):return None
    for label,tid in number.items():
        if label=='0':continue
        if not any(names(tid)==sorted(n+sep+label for n in base) for sep in ('_',' ')):return None
    return number['0']

def child_layers(src,tl,bind):
    # A child animator can represent the actor itself. Require an explicit
    # prefab field, a matching timeline and unique direct sprite paths.
    if len(bind)!=1:return {}
    animator=next(iter(bind))
    if src.kind(animator)!='Animator':return {}
    go=oid(src.read(animator)['m_GameObject'])
    if not go or not any(isinstance(v,dict) and oid(v)==go for v in src.app.values()):return {}
    name=re.sub(r'^\d+_','',read(src,src.app['m_GameObject'])['m_Name'])
    if not name or not tl['m_Name'].startswith(name+'_'):return {}
    ids=[oid(c['component']) for c in src.read(go)['m_Component']]
    if animator not in ids:return {}
    roots=[src.read(i) for i in ids if src.kind(i)=='Transform']
    if len(roots)!=1:return {}
    root=parent=roots[0]
    for _ in range(64):
        parent=read(src,parent.get('m_Father'))
        if not parent:return {}
        if parent['m_GameObject']==src.app['m_GameObject']:break
    else:return {}
    parts={}
    for ref in root['m_Children']:
        node=read(src,read(src,ref)['m_GameObject'])
        for c in node['m_Component']:
            rid=oid(c['component'])
            if src.kind(rid)!='SpriteRenderer':continue
            path=zlib.crc32(node['m_Name'].encode())
            if path in parts:return {}
            parts[path]=rid
    return parts

def sprites(src,slot,tl,tracks):
    from coin_transfer import pixels
    allowed=paths(src)
    body=oid(src.app['sprenderer_charactermotion'])
    anim=root_anim(src)
    groups={}
    for tid,tr,bind in tracks:
        nested=bool(bind and anim not in bind)
        targets=child_layers(src,tl,bind) if nested else allowed
        if not targets:continue
        for c in tr.get('m_Clips',[]):
            play=read(src,c['m_Asset'])
            p=play.get('m_Clip')
            if src.kind(oid(p))!='AnimationClip':continue
            cl=read(src,p)
            bc=cl['m_ClipBindingConstant']
            names={v['path']for v in bc['genericBindings'] if v['isPPtrCurve'] and v['typeID']==212}
            valid=names & targets.keys()
            if nested:
                if not valid or valid!=names or len(valid)<2:continue
                owner=re.sub(r'^\d+_','',read(src,src.app['m_GameObject'])['m_Name'])
                if not cl['m_Name'].startswith(owner+'_'):continue
            if not valid:
                if not switches(src,cl):continue
                if hasattr(src,'single_body') and bind!={anim}:continue
            start=c['m_Start'];end=start+c['m_Duration']
            groups.setdefault(tid,[]).append((start,end,c,(cl,valid,bind,play)))
    if len(groups)>1:
        # An unbound link can contain both participants' clips. Require the
        # timeline and the root prefab to agree with the selected actor name.
        name=read(src,src.app['m_GameObject'])['m_Name']
        prefix=re.sub(r'^\d+_','',name).removesuffix('Appearance')+'_'
        direct=[k for k,rows in groups.items() if all(r[3][2]=={anim} for r in rows)]
        owned=[k for k,rows in groups.items() if tl['m_Name'].startswith(prefix) and all(r[3][0]['m_Name'].startswith(prefix) for r in rows)]
        if len(direct)==1:groups={direct[0]:groups[direct[0]]}
        elif len(owned)==1:groups={owned[0]:groups[owned[0]]}
        else:
            phase=re.match(re.escape(prefix)+r'Phase\d+_',tl['m_Name'])
            phased=[k for k in direct if phase and all(v[3][0]['m_Name'].startswith(phase[0]) for v in groups[k])]
            pick=phased[0] if len(phased)==1 else base_variant(src,tl,groups)
            if pick is not None:groups={pick:groups[pick]}
    if not groups:
        has_clip=any(oid(tr.get('m_InfiniteClip')) or any(
            (read(src,c['m_Asset']).get('m_Clip') or {}).get('m_PathID') for c in tr.get('m_Clips',[]))
            for _,tr,_ in tracks)
        if not has_clip:raise MissingBody('本片段未找到独立的身体动画，请选择同一动作组的其他片段')
        raise MissingBody('本片段未找到可绑定到该角色的身体帧，请更换片段')
    check(len(groups)==1,'多条身体轨道没有唯一的本人动作，请选择其他片段')
    spans=schedule(next(iter(groups.values())))
    start,end=spans[0][0],spans[-1][1]
    if all(len(v[1])==1 and allowed.get(next(iter(v[1])))==body for _,_,_,v in spans):
        seq=[]
        for a,b,c,(cl,valid,bind,play) in spans:
            intervals=mm._sprite_intervals(c,play,cl,next(iter(valid)),b)
            for l,r,p,_ in intervals:
                if p and max(l,a)<min(r,b)-1e-6:seq.append((max(l,a),p))
        check(seq and seq[0][0]-start<1e-5,'没有有效的角色起始帧')
        return pack(src,slot,seq,start,end)
    src.rig_image=lru_cache(12)(lambda p:pixels(src,p,layer=True))
    if all(not r[3][1] for r in spans):
        seq=[];last=None
        for row in spans:row[3]=switches(src,row[3][0])
        for t,u,visible in sample_times(spans):
            layers=visible(u)
            if layers and last!=layers:
                seq.append((t,lambda layers=layers:compose(src,layers)))
                last=layers
        if not seq:raise MissingBody('身体部件没有可见帧')
        seq[0]=(start,seq[0][1])
        return pack(src,slot,seq,start,end)
    child=all(row[3][2] and anim not in row[3][2] for row in spans)
    cache={}
    for row in spans:
        cl,valid,bind,play=row[3]
        if id(cl) not in cache:
            keys={p:mm._sprite_keys(cl,p) for p in sorted(valid)}
            check(all(keys.values()) and len(keys)<=64,'分层角色缺少图像曲线')
            cache[id(cl)]=curves(cl),keys
        row[3]=cache[id(cl)]
    seq=[]
    for t,u,v in sample_times(spans):
        # Child animation clips sometimes begin with all sprite slots unset.
        # Trim only the empty lead-in. Empty frames after motion starts fail.
        if child and not seq:
            if not any(next((p for time,p in reversed(keys) if time<=u+1e-6),0) for keys in v[1].values()):continue
            start=t
        seq.append((t,lambda v=v,u=u:layer_frame(src,v,u)))
    return pack(src,slot,seq,start,end)

def resolve(src,slot,tl):
    rows=list(tracks(src,tl))
    if any('SpineAnimationStateClip' in read(src,c['m_Asset']).get('m_Name','')
           for _,tr,_ in rows for c in tr.get('m_Clips',[])):
        from coin_spine import render
        return render(src,slot,rows)
    return sprites(src,slot,tl,rows)
def hierarchy(src):
    if hasattr(src,'parts'):return src.parts
    anim=root_anim(src)
    body=oid(read(src,src.app['sprenderer_charactermotion'])['m_GameObject'])
    declared=set(paths(src).values())
    check(oid(src.app['sprenderer_charactermotion']) in declared,'主身体不属于当前动画组件')
    # Some prefabs omit the part list. Only discover unlisted renderers in
    # Motion folders below this body's renderer, stopping at nested actors.
    def transform(go):
        ids=[oid(c['component']) for c in src.read(go)['m_Component']]
        tr,=[src.read(i) for i in ids if src.kind(i)=='Transform']
        return ids,tr
    _,root=transform(body)
    parent=oid(root['m_Father'])
    renderers=declared.copy()
    if len(declared)==1:
        todo=[(v,False) for v in root['m_Children']]
        seen=set();single=[]
        while todo:
            ref,inside=todo.pop()
            child=read(src,ref)
            check(oid(ref) not in seen and len(seen)<8192,'身体层级重复或过大')
            seen.add(oid(ref))
            go=oid(child['m_GameObject'])
            ids,tr=transform(go)
            if any(src.kind(i)=='Animator' for i in ids):continue
            single.extend(i for i in ids if src.kind(i)=='SpriteRenderer' and oid(src.read(i)['m_Sprite']))
            inside=inside or src.read(go)['m_Name'] in ('Motion','Motions')
            if inside:renderers.update(i for i in ids if src.kind(i)=='SpriteRenderer')
            todo.extend((v,inside) for v in tr['m_Children'])
        if len(single)==1 and not oid(src.read(next(iter(declared)))['m_Sprite']):
            renderers.add(single[0])
            src.single_body=single[0]
    nodes={}
    for rid in renderers:
        renderer=src.read(rid)
        if not oid(renderer['m_Sprite']):continue
        if not renderer['m_Enabled'] and rid!=getattr(src,'single_body',None):continue
        go=oid(renderer['m_GameObject']);chain=[]
        for _ in range(64):
            node=src.read(go)
            ids,tr=transform(go)
            if anim in ids:break
            if any(src.kind(i)=='Animator' for i in ids):break
            chain.append((go,node,tr))
            go=oid(read(src,tr['m_Father'])['m_GameObject'])
        if anim not in ids:continue
        path=[];inside=False;steps=[]
        for go,node,tr in reversed(chain):
            path.append(node['m_Name'])
            if go==body:inside=True;continue
            # Declared skill layers may be siblings of the default body.
            if not inside and parent and oid(tr['m_Father'])==parent and rid in declared:
                inside=True
            if not inside:continue
            q=tr['m_LocalRotation'];p=tr['m_LocalPosition'];s=tr['m_LocalScale']
            angle=math.degrees(2*math.atan2(q['z'],q['w']))
            steps.append((zlib.crc32('/'.join(path).encode()),node['m_IsActive'],(p['x'],p['y'],angle,s['x'],s['y'])))
        if steps:nodes[rid]=(steps,renderer)
    src.parts=nodes
    return nodes

def switches(src,cl):
    enabled={r['path'] for r in cl['m_ClipBindingConstant']['genericBindings'] if r['typeID']==1 and r['attribute']==2086281974}
    if not enabled:
        # Some actors move a single fixed sprite with transform keys only.
        animated={v['path'] for v in cl['m_ClipBindingConstant']['genericBindings']
                  if v['typeID']==4 and v['attribute'] in (1,3,4)}
        if not animated:return
        parts=hierarchy(src)
        if len(parts)!=1 or getattr(src,'single_body',None) not in parts:return
        steps,_=next(iter(parts.values()))
        if len(steps)!=1 or steps[0][0] not in animated:return
        enabled={steps[0][0]}
    nodes=[(steps,r)for steps,r in hierarchy(src).values() if any(p in enabled for p,_,_ in steps)]
    if not nodes:return
    # A timeline may activate a shared pose container outside this clip.
    # Only open a common ancestor above all keyed poses, never a hidden part.
    containers=set()
    for level in zip(*(steps for steps,_ in nodes)):
        path,on,_=level[0]
        if path in enabled or any(step[0]!=path for step in level):break
        if not on:containers.add(path)
    fn=curves(cl)
    def visible(t):
        layers=[]
        for steps,r in nodes:
            mat=matrix()
            for path,on,(x,y,rot,sx,sy) in steps:
                if path not in containers and fn(path,1,2086281974,t,[on])[0]<.5:break
                x,y,_=fn(path,4,1,t,(x,y,0))
                _,_,rot=fn(path,4,4,t,(0,0,rot))
                sx,sy,_=fn(path,4,3,t,(sx,sy,1))
                mat=mul(mat,matrix(x,y,rot,sx,sy))
            else:
                layers.append((r['m_SortingOrder'],oid(r['m_Sprite']),mul(mat,matrix(sx=-1 if r['m_FlipX'] else 1,sy=-1 if r['m_FlipY'] else 1))))
        return tuple(sorted(layers))
    return visible

def compose(src,layers):
    rows=[]
    for order,pid,mat in layers:
        image=src.rig_image(pid)
        if image is None:continue
        im,x,y,ppu=image
        w,h=im.size
        uv=[(0,0),(w,0),(w,h),(0,h)]
        xy=[point(mat,(x+u)/ppu,(y+h-v)/ppu)for u,v in uv]
        rows.append((im,xy,uv,[0,1,2,0,2,3],1))
    return paint(rows)
