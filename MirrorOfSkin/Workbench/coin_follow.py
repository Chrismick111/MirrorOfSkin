"""File-based linked appearance edits. The two authored sections aren't assumed to be coins."""
import io
import json
import os
import sys
import lzma
import math
import zipfile
from copy import deepcopy
from pathlib import Path

import coin_actions as a
import coin_battle as b
import coin_demo as cd
import coin_transfer as transfer
import coin_install as ins
from follow_pins import SPEC

need=b.need
PARTNERS=tuple(SPEC["branches"])
SLOTS=tuple(SPEC["choices"])

def borrowed(owner,value):
    if not isinstance(value,str) or '|' not in value:return False
    need(len(value)<=192,'联动动作标识过长')
    # Follow segments live outside the ordinary stage groups, even for the same performer.
    key,n,slot=a.unpack_choice(owner,0,value)
    need(value==f'{key}|{n}|{slot}','联动动作标识无效')
    return key,n,slot

def resolve(store,owner,value,cache):
    choice=borrowed(owner,value)
    need(choice,'请选择来源外观与动作')
    key,n,slot=choice
    external=transfer.external(key)
    model=key if external else a.index()['phases'][key][n-1][0]
    if model not in cache:cache[model]=transfer.imported(store,model)
    timeline=transfer.title(slot) if external else a.source_options(key,n)[slot][0]
    return cache[model],dict(identity=key,stage=n,slot=slot,timeline=timeline)

def emit(z,records):
    for name,data in records:
        need(len(z.filelist)<512 and name not in z.NameToInfo,'联动素材过多或重复，请减少替换段数')
        z.writestr(zipfile.ZipInfo(name),lzma.compress(data,format=lzma.FORMAT_XZ,preset=2))

def validate(rows):
    need(type(rows) is dict and 0<len(rows)<=len(PARTNERS),"请选择联动动作")
    for partner,slots in rows.items():
        need(type(partner) is str and partner in PARTNERS,"未知的联动队友")
        need(type(slots) is list and len(slots)==2 and any(slots) and
             all(s is None or type(s) is str and (s in SLOTS or borrowed(OWNER,s)) for s in slots),"联动片段或动作无效")

def source_windows(source,slots):
    need(source.digest==SPEC["digest"],"鸿璐的基础外观版本已变化")
    options=a.options("10613",1)
    windows={}
    for slot in sorted(slots):
        row=SPEC["choices"][slot]
        tid,tree,_,play=source.get(SPEC["model"],slot,options[slot][0],read_only=True,allow_holds=True)
        clip=source.objects[b.local(play["m_Clip"])]
        need(tid==row["track"] and clip.path_id==row["key"] and b.sha(clip.get_raw_data())==row["clip"]
             and b.binding(play)==row["binding"],"联动动作来源已变化")
        parts=sorted(tree["m_Clips"],key=lambda x:x["m_Start"])
        begin=end=row["timing"][0][0]
        need(len(parts)==len(row["timing"]),"来源片段数已变化")
        for part,expected in zip(parts,row["timing"]):
            local=source.trees[b.local(part["m_Asset"])]
            t=part["m_ClipIn"]
            need(b.local(local["m_Clip"])==clip.path_id and b.binding(local)==row["binding"] and
                 [t,part["m_Duration"],part["m_TimeScale"]]==expected and abs(t-end)<1e-6,
                 "仅支持同一动作的连续片段")
            end=t+part["m_Duration"]*part["m_TimeScale"]
        windows[slot]=(begin,end)
    source.check()
    return windows

class Branch(b.Source):
    def _allows_record(self,pid):
        return pid==1 or pid in self.body_ids

    def __init__(self,root,partner,retire=None):
        spec=SPEC["branches"][partner]
        self.family,self.revision=spec["pair"]
        self.digest=spec["digest"]
        current=root/self.family/self.revision/"__data"
        original=current.with_name("__original")
        self.active=None
        self.path=current
        if original.exists():
            if retire is None:retire=ins.retired(LAYER)
            need(retire is not None,"联动资源已被修改，请先恢复")
            self.path=original
            self.active=current
            need(current.resolve()==current and current.is_file() and current.stat().st_size<=32*1024*1024,
                 "联动投放缓存异常")
            self.active_sha=cd.fingerprint(current)
        need(self.path.is_file() and self.path.resolve()==self.path and self.path.stat().st_size<=32*1024*1024,
             "缺少已核对的联动资源 "+partner)
        self.check()
        raw=self.path.read_bytes()
        need(b.sha(raw)==self.digest,"联动资源已变化")
        reader=cd.ps.unity()
        cd.ps.resource_catalog._ensure_unity_config(reader)
        self.env=reader.load(raw)
        need(len(self.env.assets)==1,"联动资源目录异常")
        self.objects={o.path_id:o for o in self.env.objects}
        self.body_ids={target['track'] for target in spec['targets']}
        self.applied={}
        self.apps={}
        self.extra={}
        self.layouts={}
        self.preserved={}
        if self.active:self._verify_current(reader,retire)
        trees={k:o.read_typetree() for k,o in self.objects.items() if o.type.name=="MonoBehaviour"}
        self.trees=trees
        owner=[t for t in trees.values() if "ownerID" in t]
        expected=[t["view"] for t in spec["targets"]]
        need(len(owner)==1 and owner[0]["ownerID"]==partner and
             owner[0]["m_Name"]=="CharacterFollowTimeline_10613_"+partner and
             list(map(b.local,owner[0]["timelines"]))==expected and len(set(expected))==2,
             "联动队友或分段不一致")
        clip=self.objects[spec["s2"]]
        need(clip.type.name=="AnimationClip" and clip.peek_name()=="Honglu_Jiaqiu_S2" and
             b.sha(clip.get_raw_data())==spec["clip"] and not clip.read_typetree()["m_Events"],
             "队伍内的动作版本不一致")
        bundle=self.objects[1].read_typetree()
        containers=bundle['m_Container']
        need(len(containers)==1 and Path(containers[0][0]).name=='CharacterFollowTimeline_10613_'+partner+'.asset','联动预载入口变化')
        self.follow_root=b.local(containers[0][1]['asset'])
        need(trees[self.follow_root] is owner[0],'联动预载角色有误')
        preload={p["m_PathID"] for p in bundle["m_PreloadTable"] if p["m_FileID"]==0}
        self.bodies=[]
        self.ref=None
        for j,item in enumerate(spec["targets"],1):
            view=trees[item["view"]]
            tid=item["track"]
            track=trees[tid]
            refs=[b.local(c["m_Asset"]) for c in track["m_Clips"]]
            need(view["m_Name"]==f"Honglu_Jiaqiu_S5_{partner}_Timeline {j}" and
                 [b.local(r) for r in view["m_Tracks"]].count(tid)==1 and
                 b.local(track["m_Parent"])==item["view"] and track["m_Name"]=="Animation Track" and
                 not track["m_Muted"] and not track["m_Children"] and refs==item["refs"] and refs,
                 "未能确认鸿璐本人的独立轨道")
            self.bodies.append((tid,track))
            last=-math.inf
            for c in sorted(track["m_Clips"],key=lambda p:p["m_Start"]):
                play=b.local(c["m_Asset"])
                src=b.local(trees[play]["m_Clip"])
                need(play in preload and not c["m_Recordable"] and c["m_Duration"]>0 and
                     c["m_Start"]>=last-1e-6 and b.binding(trees[play])==SPEC["choices"]["8/0"]["binding"]
                     and self.objects[src].peek_name() in {"Honglu_Jiaqiu_S"+num for num in "24567"},
                     "联动片段并非已核对的身体动作")
                last=c["m_Start"]+c["m_Duration"]
                if j==1 and src==clip.path_id and self.ref is None:self.ref=c["m_Asset"]
        need(self.ref is not None and clip.path_id in preload,"缺少已预载的本地动作")

    def edit(self,index,window):
        tid,track=self.bodies[index]
        new=deepcopy(track)
        # Sort references only. The serialized order, gap lengths, pauses and offsets stay intact.
        parts=sorted(new["m_Clips"],key=lambda c:c["m_Start"])
        start,end=window
        scale=(end-start)/sum(p["m_Duration"] for p in parts)
        need(.05<=scale<=20,"联动播放倍率超出范围")
        for c in parts:
            c.update(m_Asset=deepcopy(self.ref),m_ClipIn=start,m_TimeScale=scale)
            start+=scale*c["m_Duration"]
        need(abs(start-end)<1e-6,"联动动作时间范围不符")
        obj=self.objects[tid]
        raw=obj.get_raw_data()
        need(obj.save_typetree(track)==raw,"身体轨道无法无损读写")
        data=obj.save_typetree(new)
        need(len(raw)==len(data) and raw!=data,"所选片段和原动作相同或长度异常")
        return f"{self.family}/{tid}.{obj.type_id}",data

def performer(store,model):
    retire=None
    if store is not None:
        retire=ins.handoff(ins.owned(ins.location(store)/'mods'/ins.NAME))
    return b.Source(model,retire=retire)

def generate(rows,retire=None,*,store=None):
    validate(rows)
    stock=performer(store,SPEC["model"])
    windows=source_windows(stock,{k for pair in rows.values() for k in pair if k in SLOTS})
    stock.transfer_sources={}
    rig=stock._rig(SPEC['model'])
    root=stock.path.parents[2]
    sources=[stock]
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w") as z:
        for partner in sorted(rows):
            branch=Branch(root,partner,retire)
            for i,slot in enumerate(rows[partner]):
                if slot is None:continue
                if slot in windows:
                    emit(z,[branch.edit(i,windows[slot])])
                else:
                    src,choice=resolve(store,OWNER,slot,stock.transfer_sources)
                    track=branch.bodies[i]
                    branch.linked_rigs={track[0]:(rig[0],rig[1],())}
                    branch.linked_scales={track[0]:stock._rig_scale(SPEC['model'])}
                    emit(z,transfer.write(branch,SPEC['model'],track,src,choice))
            if branch.extra:emit(z,branch.preload())
            # Keep file identities for final validation, release parsed bundles.
            del branch.env,branch.objects,branch.bodies,branch.trees
            sources.append(branch)
    for s in sources:s.check()
    return output.getvalue(),sources

LAYER="MOS-LinkedActions"
FILE="linked_skill_actions.json"

OWNER="10613"
TITLE="鸿璐"

def choices():
    db=a.index()["people"]
    opts=a.options("10613",1)
    skill=db["10613"]["skills"]["1061302"]["name"]
    partners={k:db[k]["name"] for k in PARTNERS}
    if partners["10516"].startswith("10516_"):partners["10516"]="默尔索"
    moves={slot:dict(label=skill+" · 第 "+str(i+1)+" 币",timeline=opts[slot][0]) for i,slot in enumerate(SLOTS)}
    return partners,moves

def read(path,profile):
    if not os.path.lexists(path):
        return "",dict(name=profile.TITLE+"联动",rows={})
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<16384,"联动方案文件异常")
    raw=path.read_bytes()
    doc=json.loads(raw)
    need(type(doc)is dict and set(doc)=={"name","rows"},"联动方案格式异常")
    a.copy_name(doc["name"])
    profile.validate(doc["rows"])
    return b.sha(raw),doc

def describe(store,rev,doc,profile):
    partners,moves=profile.choices()
    try:
        root=ins.location(store)
        prev=ins.owned(root/"mods"/profile.LAYER,layer=profile.LAYER)
        token=install_token(profile,prev)
        status="尚未安装联动动作"
        if prev:
            if prev.get("settings",{}).get("enable") is not True:status="已停用，下次启动恢复"
            elif prev.get("linked_revision")!=rev:status="已安装其他版本的联动方案"
            elif not json.loads((root/"config/settings.json").read_bytes())["enable_mods"]["value"]:status="浮士德的视觉模组已关闭"
            elif ins.handoff(prev,layer=profile.LAYER):status="已投放，待实战确认"
            else:status="已安装，等待浮士德启动投放"
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        prev=None
        token=""
        status="无法核对联动模组，仅可保存方案"
    return dict(owner=profile.OWNER,revision=rev,**doc,partners=partners,moves=moves,status=status,token=token,installed=bool(prev))

def install_token(profile,prev):
    raw=json.dumps(prev,sort_keys=True)
    if profile.OWNER!=OWNER:raw=profile.OWNER+"|"+raw
    return b.sha(raw.encode())

def handle(store,body):
    body=body.copy()
    ident=body.pop("owner",OWNER)
    if ident==OWNER:profile=sys.modules[__name__]
    else:
        import coin_partner as profile
        need(ident==profile.OWNER,"不支持此联动人格")
    op=body["op"]
    path=store.root/profile.FILE
    with store.lock:
        rev,doc=read(path,profile)
        if op=="openFollow":
            a.check(set(body)=={"op"})
            return describe(store,rev,doc,profile)
        need(rev==body.get("revision"),"联动方案已变化，请重新打开")
        if op=="saveFollow":
            a.check(set(body)=={"op","revision","name","rows"})
            profile.validate(body["rows"])
            doc=dict(name=a.copy_name(body["name"]),rows=body["rows"])
            raw=json.dumps(doc,ensure_ascii=False,sort_keys=True,indent=2).encode()
            a.put(path,raw)
            return describe(store,b.sha(raw),doc,profile)
        a.check(op in ("applyFollow","removeFollow") and set(body)=={"op","revision","token"})
        root=ins.location(store)
        mod=root/"mods"/profile.LAYER
        prev=ins.owned(mod,layer=profile.LAYER)
        need(install_token(profile,prev)==body["token"],"联动安装状态已变化，请重新打开")
        ins.idle()
        retire=ins.handoff(prev,layer=profile.LAYER)
        if op=="removeFollow":
            if prev and retire:
                if prev.get("settings",{}).get("enable") is not False:
                    ins.publish(root,prev,dict(prev,settings={"enable":False}),retire,layer=profile.LAYER)
            elif prev:
                ins.publish(root,prev,None,None,layer=profile.LAYER)
            return describe(store,rev,doc,profile)
        need(rev,"请先保存联动方案")
    a._table_components(verify=True)
    blob,sources=profile.generate(doc["rows"],retire,store=store)
    digest=b.sha(blob)
    count=sum(bool(k) for pair in doc["rows"].values() for k in pair)
    info=dict(name=profile.LAYER,version=a.WORKBENCH_VERSION,authors={"MirrorOfSkin":""},single_file=True,
              file_names=["coins-"+digest[:20]+".carra2"],settings={"enable":True},
              mos_coin_sha256=digest,linked_revision=rev,
              desc=f'「{doc["name"]}」{profile.TITLE}联动 · {count} 段。游戏更新前请停用并通过浮士德启动恢复。')
    with store.lock:
        need(read(path,profile)[0]==rev,"联动方案已变化，请重新打开")
        ins.conflicts(root,{s.family for s in sources[1:]},prev,retire,layer=profile.LAYER)
        for source in sources:source.check()
        ins.publish(root,prev,info,blob,retire,layer=profile.LAYER)
        return describe(store,rev,doc,profile)
