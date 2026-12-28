"""Bake authored Spine 4 body poses using the workbench atlas and mesh readers."""
from coin_rig import read,oid,mm,matrix,mul,point,paint,schedule,sample_times,pack,check
import json,math,re
from functools import lru_cache
from PIL import Image

def keys(rows,t):
    prev=None
    for row in rows:
        if row.get('time',0)>t:
            if not prev:break
            a=prev.get('time',0)
            return prev,row,0 if prev.get('curve')=='stepped' else (t-a)/(row['time']-a)
        prev=row
    return prev or {},prev or {},0

def interpolate(a,b,w,t,start,end,index):
    controls=a.get('curve')
    if not w or not isinstance(controls,list):return (1-w)*start+w*end
    values=controls[index*4:index*4+4]
    check(len(values)==4 and all(type(v) in (int,float) and math.isfinite(v) for v in values),'骨骼曲线控制点不完整')
    x1,y1,x2,y2=values
    x0=a.get('time',0)
    # Ten spans in authored order keep overshooting time handles deterministic.
    px,py=x0,start
    for i in range(1,11):
        u=i/10
        v=1-u
        x=v**3*x0+3*v*v*u*x1+3*v*u*u*x2+u**3*b['time']
        y=v**3*start+3*v*v*u*y1+3*v*u*u*y2+u**3*end
        if x>=t:return py+(y-py)*(t-px)/(x-px)
        px,py=x,y
    raise ValueError('骨骼曲线超出时间区间')

def axis(lanes,name,t,default=0,fields=('x','y')):
    a,b,w=keys(lanes.get(name,()),t)
    return [interpolate(a,b,w,t,a.get(k,default),b.get(k,default),i) for i,k in enumerate(fields)]

def skeleton(src,data,skin):
    doc=json.loads(read(src,data['skeletonJSON'])['m_Script'])
    check(doc['skeleton']['spine'].startswith('4.') and 0<len(doc['bones'])<=512 and len(doc['slots'])<=512,'骨骼版本或规模不支持')
    bones={b['name']:i for i,b in enumerate(doc['bones'])}
    skins={s['name']:s.get('attachments',{}) for s in doc['skins']}
    check((skin or 'default') in skins,'角色皮肤缺失')
    pages={}
    for ref in data['atlasAssets']:
        atlas=read(src,ref)
        materials={}
        for r in atlas['materials']:
            tex=dict(read(src,r)['m_SavedProperties']['m_TexEnvs'])['_MainTex']['m_Texture']
            materials[read(src,tex)['m_Name']]=oid(tex)
        for page in re.split(r'\n\s*\n',read(src,atlas['atlasFile'])['m_Script'].replace('\r','').strip()):
            w,h,regions=mm._atlas(page,source_png=True)
            pid=materials[page.splitlines()[0].strip()[:-4]]
            for name,r in regions.items():
                check(name not in pages,'同名图集区域')
                pages[name]=(pid,w,h,r,'pma:true' in page.replace(' ',''))
    @lru_cache(6)
    def texture(pid,pma):
        obj=src.objects[pid]
        tex=src.read(pid)
        check(0<tex['m_Width']<=4096 and 0<tex['m_Height']<=4096,'贴图尺寸不符')
        mm._texture_source(obj.assets_file,tex)
        im=obj.read().image.convert('RGBA')
        return Image.frombytes('RGBa',im.size,im.tobytes()) if pma else im.convert('RGBa')
    @lru_cache(512)
    def mesh(i,label):
        slot=doc['slots'][i];name=slot['name']
        owner=skin if label in skins.get(skin,{}).get(name,{}) else 'default'
        a=skins[owner][name][label]
        region=a.get('path') or a.get('name') or label
        pid,w,h,r,pma=pages[region]
        m=mm._mesh(dict(bone=slot['bone'],attachment=label),dict(a,color='ffffffff'),{region:r},w,h,bones)
        return pid,pma,m,owner
    def pose(anim,t):
        # shortcut: only unconstrained transforms, add a solver when attack timelines use IK.
        world=[]
        for b in doc['bones']:
            lanes=anim.get('bones',{}).get(b['name'],{})
            x,y=axis(lanes,'translate',t)
            sx,sy=axis(lanes,'scale',t,1)
            u,v=axis(lanes,'shear',t)
            rot,=axis(lanes,'rotate',t,0,('value',))
            local=matrix(x+b.get('x',0),y+b.get('y',0),rot+b.get('rotation',0),sx*b.get('scaleX',1),sy*b.get('scaleY',1),u+b.get('shearX',0),v+b.get('shearY',0))
            world.append(mul(world[bones[b['parent']]],local) if 'parent' in b else local)
        layers=[]
        for i,slot in enumerate(doc['slots']):
            name=slot['name']
            lanes=anim.get('slots',{}).get(name,{})
            label=keys(lanes.get('attachment',()),t)[0].get('name',slot.get('attachment'))
            if not label or not any(label in skins.get(k,{}).get(name,{}) for k in (skin,'default')):continue
            a,b,w=keys(lanes.get('rgba',()),t)
            def alpha(r):return int(r.get('color',slot.get('color','ffffffff'))[-2:],16)/255
            opacity=max(0.,min(1.,interpolate(a,b,w,t,alpha(a),alpha(b),3)))
            if not opacity:continue
            pid,pma,m,owner=mesh(i,label)
            im=texture(pid,pma)
            deform=anim.get('deform',{}).get(owner,{}).get(name,{}).get(label,())
            a,b,w=keys(deform,t)
            def delta(r,j):
                j-=r.get('offset',0)
                values=r.get('vertices',())
                return values[j] if 0<=j<len(values) else 0
            def shift(j):return (1-w)*delta(a,j)+w*delta(b,j)
            xy=[];j=0
            for weights in m['weights']:
                x=y=0
                for idx,u,v,weight in weights:
                    dx,dy=point(world[idx],u+shift(j),v+shift(j+1))
                    x+=dx*weight;y+=dy*weight;j+=2
                xy.append((x*data['scale'],y*data['scale']))
            uv=[(u*im.width,v*im.height) for u,v in zip(m['uv'][::2],m['uv'][1::2])]
            layers.append((im,xy,uv,m['indices'],opacity))
        return paint(layers)
    return doc['animations'],pose

def render(src,slot,tracks):
    owned={}
    for r in src.app.get('_spineSkins',()):
        skin=read(src,r)
        if skin.get('_isDisableSpine'):continue
        a=read(src,skin.get('_spine_Animation'))
        if a.get('skeletonDataAsset'):owned.setdefault(oid(a['skeletonDataAsset']),[]).append(a)
    moves=[]
    for _,tr,_ in tracks:
        for c in tr.get('m_Clips',[]):
            asset=read(src,c['m_Asset'])
            if 'SpineAnimationStateClip' not in asset.get('m_Name',''):continue
            link=read(src,asset['template']['animationReference'])
            name=link['animationName']
            if name.lower().startswith(('idle','idel')):continue
            pid=oid(link['skeletonDataAsset'])
            # The editor label may be stale. Unity plays the linked animation
            # on the owning skeleton, whose animation table is checked below.
            check(len(owned.get(pid,[]))==1,'骨骼动画与当前角色不匹配')
            if not hasattr(src,'rig_skeletons'):src.rig_skeletons={}
            if pid not in src.rig_skeletons:
                src.rig_skeletons[pid]=skeleton(src,read(src,link['skeletonDataAsset']),owned[pid][0].get('initialSkinName'))
            animations,pose=src.rig_skeletons[pid]
            check(name in animations and animations[name],'缺少骨骼动作')
            moves.append((c['m_Start'],c['m_Start']+c['m_Duration'],c,(pose,animations[name])))
    spans=schedule(moves)
    seq=[(t,lambda pose=fn,a=a,u=u:pose(a,u)) for t,u,(fn,a) in sample_times(spans)]
    return pack(src,slot,seq,spans[0][0],spans[-1][1],'spine')

