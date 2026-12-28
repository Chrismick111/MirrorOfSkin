"""Publish a validated whole-copy body overlay. Never write Unity's on-disk cache."""
import hashlib,math,struct,uuid
from types import SimpleNamespace
from PIL import Image
from sprite_facing import body_rig_scale,body_scale_ratio
import coin_actions as a,coin_install as ins,coin_transfer as x,coin_battle as b
check=a.check
FILE='coin-live.bin'
LIMIT=96*1024*1024
HEADER=struct.Struct('<8s16sI')
FRAME=struct.Struct('<96sIIffIIfff')
MAGIC=b'MOSCOIN1'

def hot_scale(rx,ry):
    check(math.isclose(rx,ry,rel_tol=1e-6),'非等比缩放请用启动投放')
    return rx

def timeline(parts):
    # The launch patch advances the source only during target clips. A Hold
    # between two clips extends the previous frame without moving hit events.
    check(parts,'录制身体轨道请用启动投放')
    span=0.
    gaps=[]
    stop=parts[0]['m_Start']
    for i,c in enumerate(parts):
        gap=c['m_Start']-stop
        check(gap>=-1e-6 and c['m_Duration']>0,'重叠身体轨道请用启动投放')
        if gap>1e-6:
            check(parts[i-1].get('m_PostExtrapolationMode')==1 and parts[i-1].get('m_PostExtrapolationTime',0)+1e-6>=gap,'非保持型间隔请用启动投放')
            gaps.append((span,gap))
        stop=c['m_Start']+c['m_Duration']
        span+=c['m_Duration']
    start=parts[0]['m_Start']
    check(0<=start<stop<120,'动作时长不符')
    first,last=parts[0],parts[-1]
    pre=first.get('m_PreExtrapolationTime',0)
    post=last.get('m_PostExtrapolationTime',0)
    check(pre>=0 and post>=0 and (not pre or first.get('m_PreExtrapolationMode')==1)
          and (not post or last.get('m_PostExtrapolationMode')==1),'非保持型延伸请用启动投放')
    # Infinite Hold ends with the current director/coin. The wire format caps
    # all times at 120 seconds, including the last frame.
    def absolute(t):
        if not t:return max(0.,start-pre)
        if t==1:return min(120.,stop+post)
        at=t*span
        return start+at+sum(gap for boundary,gap in gaps if at>=boundary-1e-7)
    return absolute

def encode(item,sources):
    data=bytearray(HEADER.size)
    count=0
    seen=set()
    for stage,sid,model,form,writes in b._physical_groups(item):
        dst=sources[model]
        check(not form and model.isascii() and 0<len(model)<96,'此形态共用模型，请用启动投放')
        sign=dst._rig(model)[1]
        target_scale=dst._rig_scale(model)
        for slot,choice in writes:
            detail,part=map(int,slot.split('/'))
            check(not choice.get('withFx'),'连同特效替换请用启动投放')
            check((model,slot) not in seen and 7<=detail<=34 and 0<=part<128,'动作位置重叠，请用启动投放')
            seen.add((model,slot))
            check(not a.paired_tail(item['identity'],stage,sid,slot) and not choice.get('split_pair')
                  and not a.group_skills(item['identity'],stage)[sid].get('cutMotion')
                  and (item['identity'],stage,sid) not in a.ATTACK_WINDOWS,'分支或复合窗口需用启动投放')
            check(not (item['identity']=='10515' and slot=='9/2') and not (item['identity']=='11116' and sid=='1111608' and choice['coin']<=2),'多角色或双状态目标请用启动投放')
            tid,track,*_=dst.target(item['identity'],stage,slot)
            check(tid not in dst.layouts and not dst.preserved.get(tid) and not getattr(dst,'linked_rigs',{}).get(tid),
                  '多层或联动目标需用启动投放')
            parts=sorted(track['m_Clips'],key=lambda c:c['m_Start'])
            absolute=timeline(parts)
            owner=choice['identity']
            key=owner if x.external(owner) else a.index()['phases'][owner][choice['stage']-1][0]
            src=getattr(dst,'transfer_sources',{}).get(key) or x.stock(dst,key)
            donor_scale=body_rig_scale(SimpleNamespace(app=src.app,tree=src.read,objects=src.objects))
            scale=hot_scale(*body_scale_ratio(donor_scale,target_scale))
            seq,mirror=x.pose_sequence(src,choice,sign)
            check(seq and seq[0][0]==0,'动作时长不符')
            for i,(t,pid) in enumerate(seq):
                end=seq[i+1][0] if i+1<len(seq) else 1.
                check(0<=t<end<=1,'身体帧时间重叠')
                im,left,bottom,ppu=x.pixels(src,pid)
                if mirror:
                    im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    left=-left-im.width
                ppu/=scale
                w,h=im.size
                check(count<512 and len(data)+FRAME.size+4*w*h+32<=LIMIT,'热应用帧过多，请减少动作或使用启动投放')
                data.extend(FRAME.pack(model.encode(),detail,part,absolute(t),absolute(end),w,h,-left/w,-bottom/h,ppu))
                data.extend(im.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
                count+=1
            x.validate(src)
    check(count,'请先选择要修改的硬币')
    return data,count

def handle(store,body):
    op=body['op']
    path=store.root/FILE
    if op=='hotStatus':
        import re
        check(set(body)=={'op','token'} and isinstance(body['token'],str) and re.fullmatch('[0-9a-f]{32}',body['token']),'请求标识无效')
        ack=store.root/'coin-live.status'
        if ack.is_file() and ack.stat().st_size<=96:
            parts=ack.read_bytes().split()
            if len(parts)==3 and parts[0]==body['token'].encode() and parts[1].isdigit():
                from battle_studio import _bg_task_names
                if _bg_task_names().get(int(parts[1]))=='limbuscompany.exe' and parts[2] in (b'active',b'failed',b'cleared'):
                    return dict(state=parts[2].decode())
        return dict(state='pending')
    check(op in ('hotApply','hotClear'),'热应用操作无效')
    clear=op=='hotClear'
    def revision():
        check(path.resolve()==path,'热应用文件路径异常')
        if not path.exists():return None
        stat=path.stat()
        return stat.st_mtime_ns,stat.st_size,stat.st_ino
    before=revision()
    if clear:
        check(set(body)=={'op'},'撤回参数无效')
        data,count=bytearray(HEADER.size),0
    else:
        check(set(body)=={'op','identity','revision','uid'},'请重新选择热应用副本')
        uid=body['uid']
        rev,doc=a.read_copies(store.root/a.COPIES)
        check(isinstance(uid,str) and uid in doc['copies'] and rev==body['revision'],'副本已更新，请重开')
        item=doc['copies'][uid]
        check(item['identity']==body['identity'],'副本外观不符')
        previous=ins.owned(ins.location(store)/'mods'/ins.NAME)
        _,_,sources,_=b.generate(store,uid,item['identity'],rev,retire=ins.handoff(previous))
        data,count=encode(item,sources)
        for source in sources.values():source.check()
    token=uuid.uuid4()
    HEADER.pack_into(data,0,MAGIC,token.bytes,count)
    data.extend(hashlib.sha256(data).digest())
    with store.lock:
        if not clear:check(a.read_copies(store.root/a.COPIES)[0]==rev,'副本已变化，请重新热应用')
        check(before==revision(),'另一个操作已更新热应用，请重新确认')
        a.put(path,data)
    return dict(token=token.hex,state='pending',frames=count)
