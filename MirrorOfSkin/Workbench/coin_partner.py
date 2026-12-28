"""Linked performer settings. Resolve existing local sprite references only."""
import io
import zipfile
from copy import deepcopy

import coin_actions as a
import coin_battle as b
import coin_follow as link
import coin_transfer as transfer
from sprite_sequence import decode_sprite_layers

need=b.need
OWNER="10412"
TITLE="良秀"
PARTNER="10113"
FILE="linked_skill_actions_10412.json"
LAYER="MOS-DuoActions"
MODEL="10412_Ryoshu_JiahuanAppearance"
SOURCE="167976db083f0bbf20e14a6feafa93d64b7b8c805057ea8f05ac1c7f29a97179"
HOST="10113_YiSang_DerSchutzeAppearance"
DEST="bf78dd030c110b00f78c4387a9f1b285b2fe093ca0a8d6b31d372a65e2d7890a"
TARGETS={"on":3770141730973454105,"off":-326860761468079922}
BODY=1257685109
SLOTS={f"{detail}/{i}":sid for detail,count,sid in
       [(7,2,"1041201"),(8,2,"1041202"),(9,3,"1041203")] for i in range(count)}

def choices():
    db=a.index()["people"]
    opts=a.options(OWNER,1)
    return {PARTNER:db[PARTNER]["name"]},{
        slot:dict(label=db[OWNER]["skills"][sid]["name"]+" · 第 "+str(1+int(slot.split("/")[1]))+" 币",
                  timeline=opts[slot][0]) for slot,sid in SLOTS.items()}

def validate(rows):
    need(type(rows)is dict and set(rows)=={PARTNER},"仅支持凶弹李箱与良秀联动")
    pair=rows[PARTNER]
    need(type(pair)is list and len(pair)==2 and pair[0] is None and type(pair[1])is str and (pair[1] in SLOTS or link.borrowed(OWNER,pair[1])),
         "第一段固定保留待机和防御，请选择第二段攻击")

def sample_intervals(source,slot,mode):
    detail,idx=map(int,slot.split("/"))
    motion,=[r for r in source.apps[MODEL][0]["motionList"] if r["_motiondetail"]==detail]
    view=source.trees[b.local(motion["timelineAssets"][idx])]
    need(view["m_Name"]==a.options(OWNER,1)[slot][0],"良秀来源技能发生变化")
    track,=[source.trees[b.local(x)] for x in view["m_Tracks"] if source.trees[b.local(x)]["m_Name"]==mode]
    parts=sorted(track["m_Clips"],key=lambda c:c["m_Start"])
    total=0.
    spans=[]
    for i,c in enumerate(parts):
        node=source.trees[b.local(c["m_Asset"])]
        obj=source.objects[b.local(node["m_Clip"])]
        name="Ryoshu_Jiahuan_S"+str(detail-6)+("_off" if mode=="off" else "")
        need(obj.peek_name()==name and not c["m_Recordable"],"良秀的动作形态不一致")
        tree=obj.read_typetree()
        need(not tree["m_Events"] and not tree["m_MuscleClip"]["m_LoopTime"],"不支持循环或包含事件的身体动作")
        frames,=[z["frames"] for z in decode_sprite_layers(tree) if z["path"]==BODY]
        start=c["m_ClipIn"]
        end=start+c["m_Duration"]*c["m_TimeScale"]
        stop=tree["m_MuscleClip"]["m_StopTime"]
        need(0<=start<stop and c["m_TimeScale"]>0,"原动作区间无效")
        for frame in frames:
            duration=(min(end,frame["start"]+frame["duration"])-max(start,frame["start"]))/c["m_TimeScale"]
            if duration<=1e-6:continue
            pid=frame["path_id"]
            need(not frame["file_id"] and pid and source.objects[pid].type.name=="Sprite","身体图像不在本分包")
            if spans and spans[-1][0]==pid:spans[-1][1]+=duration
            else:spans.append([pid,duration])
        need(spans,"来源缺少身体帧")
        gap=parts[i+1]["m_Start"]-c["m_Start"]-c["m_Duration"] if i+1<len(parts) else 0.
        need(gap>=-1e-6,"身体片段存在叠加")
        spans[-1][1]+=max(0.,gap)+max(0.,end-stop)/c["m_TimeScale"]
        total+=max(0.,gap)+c["m_Duration"]
    need(spans and abs(sum(d for _,d in spans)-total)<1e-5,"片段时间不完整")
    return spans

def fit(spans,frames):
    # Monotone alignment. Every source pose gets at least one stock sample.
    n=len(spans)
    need(1<n<=len(frames),"来源姿势数量与目标动作不兼容")
    scale=sum(f["duration"] for f in frames)/sum(d for _,d in spans)
    boundaries=[0.]
    for _,duration in spans:boundaries.append(boundaries[-1]+duration*scale)
    best={0:(0.,[])}
    for f in frames:
        nxt={}
        for i,(cost,seq) in best.items():
            for j in range(i,min(n,i+(2 if seq else 1))):
                overlap=max(0.,min(f["start"]+f["duration"],boundaries[j+1])-max(f["start"],boundaries[j]))
                loss=cost+f["duration"]-overlap
                if j not in nxt or loss<nxt[j][0]:nxt[j]=(loss,seq+[spans[j][0]])
        best=nxt
    return best[n-1][1]

class Partner(b.Source):
    def _allows_record(self,pid):
        return self.digest==DEST and ((pid==1 and self.objects[pid].type.name=='AssetBundle') or
            (pid in TARGETS.values() and self.objects[pid].type.name=="AnimationClip"))

    def __init__(self,retire=None):
        root,paths,exact=b.cd.candidates(HOST)
        need(exact and len(paths)==1,"缺少唯一的凶弹李箱联动资源")
        self.family,self.revision,leaf=paths[0][0].split("/")
        need((self.family,self.revision)==("ea4df2a967bacb22ed60d851d6b933fa","8b4afa8e5bbb8b8cabc3f8407829a1cc")
             and leaf in ("__original","__data"),"联动版本未核对")
        folder=root/self.family/self.revision
        self.path=folder/"__data"
        self.digest=DEST
        self.active=None
        if (folder/"__original").exists():
            if retire is None:retire=link.ins.retired(LAYER)
            need(retire is not None,"凶弹李箱的资源已被占用，请先恢复该外观")
            self.active=self.path
            self.path=folder/"__original"
            need(self.active.resolve()==self.active and self.active.is_file() and self.active.stat().st_size<96*1024*1024,
                 "当前联动缓存异常")
            self.active_sha=b.cd.fingerprint(self.active)
        self.check()
        reader=b.cd.ps.unity()
        b.cd.ps.resource_catalog._ensure_unity_config(reader)
        raw=self.path.read_bytes()
        need(b.sha(raw)==DEST,"联动资源变化")
        self.env=reader.load(raw)
        need(len(self.env.assets)==1,"联动分包不唯一")
        self.objects={o.path_id:o for o in self.env.objects}
        self.applied={}
        self.apps={}
        self.extra={}
        bundle=self.objects[1].read_typetree()
        ranges={(r["preloadIndex"],r["preloadSize"]) for k,r in bundle["m_Container"] if k.endswith("/"+HOST+".prefab")}
        need(ranges=={(6,1626)},"联动预载范围变化")
        self.roots={b.local(row['asset']) for k,row in bundle['m_Container'] if k.endswith('/'+HOST+'.prefab')}
        need(len(self.roots)==2,'联动预载入口已变化')
        self.pre={r["m_PathID"] for r in bundle["m_PreloadTable"][6:1632] if r["m_FileID"]==0}
        if self.active:self._verify_current(reader,retire)

    def pose_clip(self,pid,keys):
        obj=self.objects[pid]
        tree=obj.read_typetree()
        need(pid in self.pre and pid in TARGETS.values() and not tree['m_Events'],'联动身体片段不匹配')
        length=tree['m_MuscleClip']['m_StopTime']
        part=dict(m_ClipIn=0.,m_TimeScale=1.,m_Duration=length)
        return transfer.replace_lane(tree,BODY,keys,tree['m_Name'],part)

    def verify_poses(self,pid,tree,actual,added,why):
        from mod_materials import _sprite_keys
        keys=_sprite_keys(tree,BODY)
        need(keys and all(k in added and actual[k].type.name=='Sprite' for _,k in keys),why)
        need(self.pose_clip(pid,keys)==tree,why)
        return {k for _,k in keys}

    def _rig_scale(self,model=None):
        if not hasattr(self,'_host_rig_scale'):
            from types import SimpleNamespace
            from sprite_facing import body_rig_scale
            app=None
            for pid in sorted(self.roots):
                obj=self.objects.get(pid)
                if obj is None or obj.type.name!='GameObject':continue
                go=obj.read_typetree()
                for row in go.get('m_Component',[]) or []:
                    ref=row.get('component') or {}
                    if ref.get('m_FileID'):continue
                    comp=self.objects.get(b.local(ref))
                    if comp is None or comp.type.name!='MonoBehaviour':continue
                    tree=comp.read_typetree()
                    if 'sprenderer_charactermotion' in tree and 'motionList' in tree and 'charInfo' in tree:
                        app=tree;break
                if app is not None:break
            need(app is not None,'联动目标外观缺少身体组件')
            self._host_rig_scale=body_rig_scale(SimpleNamespace(
                app=app,objects=self.objects,tree=lambda p:self.objects[p].read_typetree()))
        return self._host_rig_scale

    def poses(self,src,choice,sign):
        dependencies=set()
        seq,refs,records,_=transfer.import_poses(self,src,choice,sign,dependencies,target_scale=self._rig_scale())
        self.extra=dict.fromkeys(self.roots,dependencies)
        for pid in TARGETS.values():
            obj=self.objects[pid]
            length=obj.read_typetree()['m_MuscleClip']['m_StopTime']
            keys=[(t*length,b.local(ref)) for (t,_),ref in zip(seq,refs)]
            tree=self.pose_clip(pid,keys)
            records.append((f'{self.family}/{pid}.{obj.type_id}',obj.save_typetree(tree)))
        return records+list(self.preload())

    def edit(self,source,slot,mode):
        pid=TARGETS[mode]
        obj=self.objects[pid]
        raw=obj.get_raw_data()
        tree=obj.read_typetree()
        need(pid in self.pre and not tree["m_PPtrCurves"] and not tree["m_Events"] and
             obj.peek_name()=="Ryoshu_Jiahuan_S4"+("_off" if mode=="off" else ""),"联动攻击引用异常")
        body,overlay=decode_sprite_layers(tree)
        need(body["path"]==BODY and overlay["path"]!=BODY,"身体和特效无法区分")
        # Prove actual pointer indices, including repeated images and invisible FX.
        probe=deepcopy(tree)
        for j,r in enumerate(probe["m_ClipBindingConstant"]["pptrCurveMapping"]):r["m_PathID"]=j+1
        indices=[[f["path_id"]-1 for f in layer["frames"]] for layer in decode_sprite_layers(probe)]
        need(indices==[list(range(16)),list(range(16,31))],"身体与特效共用引用，不能编辑")
        spans=sample_intervals(source,slot,mode)
        pose_ids=fit(spans,body["frames"])
        need(obj.save_typetree(tree)==raw,"联动动作不能无损读写")
        refs=tree["m_ClipBindingConstant"]["pptrCurveMapping"]
        for j,key in enumerate(pose_ids):
            need(key in self.pre and self.objects[key].type.name=="Sprite" and
                 self.objects[key].get_raw_data()==source.objects[key].get_raw_data(),"本地联动未预载同一姿势")
            refs[j]={"m_FileID":0,"m_PathID":key}
        need(decode_sprite_layers(tree)[1]==overlay,"联动特效变化")
        encoded=obj.save_typetree(tree)
        need(len(raw)==len(encoded) and raw!=encoded,"动作未变化或长度不符")
        return f"{self.family}/{pid}.{obj.type_id}",encoded

def generate(rows,retire=None,*,store=None):
    validate(rows)
    source=link.performer(store,MODEL)
    need(source.digest==SOURCE and source._rig(MODEL)[0]==BODY,"良秀来源版本或身体节点不一致")
    partner=Partner(retire)
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w") as archive:
        slot=rows[PARTNER][1]
        if slot in SLOTS:
            link.emit(archive,[partner.edit(source,slot,mode) for mode in TARGETS])
        else:
            source.transfer_sources={}
            src,choice=link.resolve(store,OWNER,slot,source.transfer_sources)
            link.emit(archive,partner.poses(src,choice,source._rig(MODEL)[1]))
    source.check()
    partner.check()
    return output.getvalue(),[source,partner]
