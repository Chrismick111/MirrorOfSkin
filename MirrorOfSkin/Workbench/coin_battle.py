"""Compile the selected appearance copy into Faust's numeric visual track overrides."""
import io,json,lzma,math,re,zipfile,hashlib
from copy import deepcopy
from pathlib import Path
from collections import Counter
import coin_actions as a
import coin_transfer as transfer
import coin_demo as cd
from battle_binding import load_equipped

# With launch-time cross-appearance +fx, one target appearance may carry several
# cloned timelines/effect closures plus mixed body-only edits. Keep the launch
# archive under its byte cap while allowing multiple 550-record samples.
MAX_RECORDS=8192
# Zip-bomb / OOM guards for reading back an installed launch archive. Legit packs
# above 8 MiB stay supported; only absurd sizes are refused.
MAX_ENTRY_PACKED=64*1024*1024
MAX_ENTRY_EXPANDED=128*1024*1024
MAX_TOTAL_PACKED=512*1024*1024
MAX_TOTAL_EXPANDED=1024*1024*1024
TYPE_META_NAME='__carra2_types.json'

def bounded_record_sha(z,item,limit,why):
    """Stream one xz-wrapped zip entry; never hold more than a chunk, refuse > limit bytes expanded."""
    d=lzma.LZMADecompressor(format=lzma.FORMAT_XZ,memlimit=96*1024*1024)
    h=hashlib.sha256();total=0
    try:
        with z.open(item) as f:
            read=0
            while not d.eof:
                if d.needs_input:
                    chunk=f.read(1024*1024)
                    read+=len(chunk)
                    need(chunk and read<=item.file_size,why)
                else:chunk=b''
                out=d.decompress(chunk,1024*1024)
                total+=len(out);need(total<=limit,why)
                h.update(out)
            need(not d.unused_data and not f.read(1),why)
    except (lzma.LZMAError,zipfile.BadZipFile,EOFError) as exc:
        raise ValueError(why) from exc
    need(total>0,why)
    return total,h.hexdigest()

def need(ok,why):
    if not ok:raise ValueError(why)

def sha(b):return hashlib.sha256(b).hexdigest()

def local(ref):
    need(ref and ref.get('m_FileID')==0 and ref.get('m_PathID'),'引用不在本地资源内')
    return ref['m_PathID']

def binding(play):
    return {k:v for k,v in play.items() if k not in ('m_Name','m_Clip')}

# Only reviewed destination tracks, with the original timeline and bundle identity.
CROSSFADE={
    **{('10110_Yisang_DeadButterflyAppearance',slot):
        ('705be75e7984f4b0fde344daa512f73d795dd50f20fc1a8c8518e6e91d37b4c1',
         -8324925720479578169,59925755102971847) for slot in ('9/2','15/2')},
    ('11016_Sinclair_BuffetAppearance','9/2'):
        ('383047142af0c49888bd0cbd96ce2a9da7fc34c3f365d4e0a81102be1edfd640',
         3812568621021835405,6756878802439352461),
}

def _blended(digest,tid):
    return any((digest,tid)==(h,body) for h,_,body in CROSSFADE.values())

def _check_edges(parts):
    """Require matching, non-nested two-way fades and no missing body time."""
    overlap=0.0
    fades=0
    for j,p in enumerate(parts):
        start=p['m_Start']
        length=p['m_Duration']
        end=start+length
        right=end-parts[j+1]['m_Start'] if j+1<len(parts) else 0.0
        need(math.isfinite(end) and start>=0 and right>=-1e-12 and
             length>overlap+max(0,right) and p['m_PreExtrapolationMode']==p['m_PostExtrapolationMode']==1 and
             p['m_EaseInDuration']==p['m_EaseOutDuration']==0,
             '身体轨道有空白、嵌套或额外淡化')
        for key,expected in [('m_BlendInDuration',overlap),('m_BlendOutDuration',right)]:
            value=p[key]
            need(math.isfinite(value) and (abs(value-expected)<1e-10 if expected>1e-12 else value<=0),
                 '身体轨道过渡与交叠时间不一致')
        if right>1e-12:fades+=1
        overlap=max(0,right)
    need(fades,'缺少已核对的交叠过渡')

# Each entry binds a verified timeline to the sprite track. A transform
# recording can animate the same hierarchy without containing sprite keys.
# Fields: timeline, sprite track, transform-only recording (when present).
_CUT_TRACKS={
 '7/0':(-353912145205299897,234957246841713991,None),
 '7/1':(137398354875538028,8894594246458169964,None),
 '8/0':(-6889524063583608483,5396925934412751197,9196218102536135005),
 '8/1':(-7504211163438929394,-9172497926273455602,None),
 '8/2':(2397990538254426891,7718444739516113675,-3707596481727290613),
 **{key:(pin[-2],pin[-1],aux) for key,aux in zip(
    ('9/0','9/1','9/2','9/3'),(3582923297606671961,-863454992758216242,8911292256473424665,6896773980879924005))
    for pin in [a.MOTION_MIRRORS['10814'][2][key]]}}
_CUT_PROFILE=a.MOTION_MIRRORS['10814'][:2]
_CUT_BODIES={row[1] for row in _CUT_TRACKS.values()}

# Only the four timeline windows that share the same 3-layer sprite animation.
_RYO_MODEL='10415_Ryoshu_Pinky_FatherAppearance'
_RYO_BUILD='b0a507bc4ee4eff14759f493b52b1a58b607ea4f69f057770196b850ec921567'
_RYO_CUTS={-8878328342652204531:8082884740676438541,
           -6190230313056494601:-8285516771927417865,
            4473362413885213860:5279698341642325156,
           -7322737123862189534:5504968232604199458}
_CUTS_BY_DIGEST={_CUT_PROFILE[1]:_CUT_BODIES,_RYO_BUILD:frozenset(_RYO_CUTS.values())}

def _cut_set(digest):
    return _CUTS_BY_DIGEST.get(digest,())

def _cut_windows(row):
    """Order by playback, while retaining original storage indexes."""
    parts=row['m_Clips']
    need(0<len(parts)<=32,'动作片段数异常')
    total=0.
    result=[]
    prev=None
    for i in sorted(range(len(parts)),key=lambda i:parts[i]['m_Start']):
        p=parts[i]
        start,span=p['m_Start'],p['m_Duration']
        need(all(math.isfinite(p[k]) and p[k]>=0 for k in ('m_Start','m_Duration','m_ClipIn','m_TimeScale'))
             and span>0 and p['m_TimeScale']>0 and not p['m_Recordable']
             and p['m_PreExtrapolationMode']==p['m_PostExtrapolationMode']==1
             and all(p[k]<=0 for k in ('m_EaseInDuration','m_EaseOutDuration','m_BlendInDuration','m_BlendOutDuration')),
             '仅支持无交叠的独立攻击片段')
        if prev:
            gap=start-(prev['m_Start']+prev['m_Duration'])
            need(gap>=-1e-7 and abs(gap-prev['m_PostExtrapolationTime'])<1e-7
                 and p['m_PreExtrapolationTime']==0,'停顿区间不匹配')
        result.append((total,total+span,i,p))
        total+=span
        prev=p
    need(math.isfinite(total) and math.isfinite(start+span),'动作区间无效')
    return total,result

def _project_cuts(target,source):
    """Map the moving time of each donor slice, not the gaps, to the target."""
    duration,outgoing=_cut_windows(target)
    length,incoming=_cut_windows(source)
    ratio=length/duration
    chunks=[[] for _ in outgoing]
    for lo,hi,i,old in outgoing:
        # Snap only equivalent endpoints. Never bridge a target hold or
        # interpolate through an authored jump in the source sampling clock.
        cursor=lo
        for left,right,_,take in incoming:
            begin=max(lo,left/ratio)
            end=min(hi,right/ratio)
            if end-begin<=1e-7:continue
            need(abs(begin-cursor)<=1e-7,'动作区间断开')
            begin=cursor
            if abs(end-hi)<=1e-7:end=hi
            scale=take['m_TimeScale']*ratio
            shift=max(0.,begin*ratio-left)
            offset=take['m_ClipIn']+shift*take['m_TimeScale']
            need(0.05<=scale<=20 and math.isfinite(offset)
                 and shift+(end-begin)*ratio<=take['m_Duration']+1e-6,'动作采样超出片段')
            piece=dict(old,m_Asset=take['m_Asset'],m_ClipIn=offset,m_TimeScale=scale,
                       m_Start=old['m_Start']+(begin-lo),m_Duration=end-begin)
            if begin!=lo:piece.update(m_PreExtrapolationTime=0.,m_BlendInDuration=-1.)
            if end!=hi:piece.update(m_PostExtrapolationTime=0.,m_BlendOutDuration=-1.)
            chunks[i].append(piece)
            cursor=end
        need(chunks[i] and cursor==hi,'未覆盖整段动作')
    parts=[p for group in chunks for p in group]
    need(len(parts)<=32,'动作切分过多')
    return dict(target,m_Clips=parts)

def _protected_cuts(target,source,locked):
    """Sample the full donor in order without splitting or moving a target window."""
    length,incoming=_cut_windows(source)
    parts=target['m_Clips']
    order=sorted(range(len(parts)),key=lambda i:parts[i]['m_Start'])
    slots=[i for j,i in enumerate(order) if j not in locked]
    need(len(incoming)<=len(slots)<=32,'保留动作以外的窗口不足')
    total=[0.]
    for i in slots:total.append(total[-1]+parts[i]['m_Duration'])
    # Keep donor jumps on existing cuts. Minimize cumulative timing error,
    # ignoring pauses in both clocks. Each source must cover at least one cut.
    states={0:(0.,())}
    for j,(_,end,_,take) in enumerate(incoming):
        options={}
        for start,(cost,prior) in states.items():
            for stop in range(start+1,len(slots)-(len(incoming)-j-1)+1):
                span=total[stop]-total[start]
                if not span>0:continue
                rate=take['m_TimeScale']*take['m_Duration']/span
                if not 0.05<=rate<=20:continue
                score=cost+(total[stop]/total[-1]-end/length)**2
                if stop not in options or score<options[stop][0]:
                    options[stop]=(score,prior+((start,stop,rate),))
        states=options
    need(len(slots) in states,'保留动作窗口无法在安全倍率内完整播放来源')
    updated=list(parts)
    for (start,stop,rate),(_,_,_,take) in zip(states[len(slots)][1],incoming):
        for i in range(start,stop):
            offset=take['m_ClipIn']+(total[i]-total[start])*rate
            need(math.isfinite(offset),'片段取样无效')
            updated[slots[i]]=dict(parts[slots[i]],m_Asset=take['m_Asset'],m_ClipIn=offset,m_TimeScale=rate)
    return dict(target,m_Clips=updated)


def _old_held_copy(tid,target,donor,actual):
    """2.0.150 used one playable for continuous motion across held windows."""
    if tid not in (_CUT_TRACKS['7/0'][1],_CUT_TRACKS['8/1'][1]) or donor[2]!='7/1':
        return False
    length,incoming=_cut_windows(donor[0])
    duration,outgoing=_cut_windows(target)
    original=Source._continuous_take([p for _,_,_,p in incoming])[0]
    offset=original['m_ClipIn']
    scale=original['m_TimeScale']*length/duration
    expected=[]
    for _,_,_,p in outgoing:
        expected.append(dict(p,m_Asset=original['m_Asset'],m_TimeScale=scale,m_ClipIn=offset))
        offset+=p['m_Duration']*scale
    return dict(target,m_Clips=expected)==actual

def _project_crossfade(target,source):
    """Map one continuous sample range to wall time, preserving file order."""
    take=sorted(source['m_Clips'],key=lambda x:x['m_Start'])
    need(all(all(c[k]<=0 for k in ('m_BlendInDuration','m_BlendOutDuration',
                                    'm_EaseInDuration','m_EaseOutDuration'))
             and c['m_PreExtrapolationMode']==c['m_PostExtrapolationMode']==1 for c in take),
         '交叠目标需要无混合的连续来源')
    sample=Source._continuous_take(take)[0]
    clips=target['m_Clips']
    start=min(c['m_Start'] for c in clips)
    end=max(c['m_Start']+c['m_Duration'] for c in clips)
    rate=sample['m_Duration']*sample['m_TimeScale']/(end-start)
    need(0.05<=rate<=20,'动作倍率超出范围')
    return dict(target,m_Clips=[
        dict(c,m_Asset=sample['m_Asset'],m_TimeScale=rate,
             m_ClipIn=sample['m_ClipIn']+(c['m_Start']-start)*rate) for c in clips])

# Keep the same clip clock on both sides of the active interval. Anchor the
# cut to the authored timeline, parent tracks, signals, and original playable.
_WINDOW_TIMELINE=-7373845694668073237
_WINDOW_BODY=-2490319366746990869
_WINDOW_PINS={-8285960052980967701: '63f650539efb546ced07ab3eb72276bcfe2bf633d7c199471904a557d8de1db1',
 -7373845694668073237: 'e39909e9d01ed84961565e5d0d5da2803e04aae285e10a9a99b0bc79116ce891',
 -6908548375174637845: 'd62e5450ae0cc7a6b0396ee92fe4588879f915dfea7ea892bd63c0d9a69278b0',
 -2618949702989375765: '64bff0b5a21c4bcb35298291ee7ef83b85d3de39b6bb14a726eab5106ec1d552',
 -2490319366746990869: '2d78b429b92c96a67de014a4272479f3aa13e711c1b2a48bb4928462665069b3',
 328452133555541739: '1df17bbf870cb34b3ea35e5d60a53fff9c341f2639ac11cea73e2a9933d836b2',
 454416167983978219: '46b4cc32387eea2e682427684911e529bfce914af4d98e091011ab774a3cb818',
 1258440348860225259: 'c15465c800cef947c31bde0f12636ef7b4ccfd5ba856398b4696d2b189cc9eef',
 4103233856736663275: '2c68453cf561eb65ac54fc47c9d151603e10ff2c5df051f51cea748f47a8ceb4',
 7494174887707678443: '2ec13e2819ee5e96223c89682f7a94c5be639863f68b44d2939cff58e68743b8'}

# Impact times in the pinned fourth-form timeline set. No event or FX tracks move.
_RECORD_BODY=725813194840215956
_RECORD_HITS={-2838781975666813827:27, -5725171003010015853:16,
              3162935094710626686:16, 1657207274544411780:31,
              -4255373996869433966:38}

def _record_window(stock,source_id,donor):
    hit=_RECORD_HITS.get(source_id)
    need(hit and local(stock['m_Parent'])==6850591109518463380 and len(stock['m_Clips'])==1,
         '请选择同形态穿腹第 2 币或即刻处刑前四币')
    original=stock['m_Clips'][0]
    take=sorted(donor['m_Clips'],key=lambda c:c['m_Start'])
    need(original['m_Recordable']==1 and original['m_Start']==original['m_ClipIn']==0 and
         all(c['m_TimeScale']==1 and c['m_PreExtrapolationMode']==c['m_PostExtrapolationMode']==1 and
             all(c[f]<=0 for f in ('m_BlendInDuration','m_BlendOutDuration','m_EaseInDuration','m_EaseOutDuration'))
             for c in [original,*take]) and take and take[0]['m_Start']==0 and
         all(not c['m_Recordable'] and local(c['m_ParentTrack'])==source_id for c in take),
         '特殊演出片段或倍率改变')
    offset=(149-hit)/60
    body=[dict(c,m_Start=c['m_Start']+offset,m_ParentTrack=original['m_ParentTrack']) for c in take]
    last=body[-1]
    stop=last['m_Start']+last['m_Duration']
    need(last['m_Start']<=149/60<=stop+1e-8 and stop<original['m_Duration'],'命中位置超出借用片段')
    last['m_PostExtrapolationTime']=0.0
    return dict(stock,m_Clips=[dict(original,m_Duration=offset,m_PostExtrapolationTime=0.0),
        *body,dict(original,m_Start=stop,m_ClipIn=stop,m_Duration=original['m_Duration']-stop,
                   m_PreExtrapolationTime=0.0)])

def _window_bounds(source):
    for key,digest in _WINDOW_PINS.items():
        obj=source.objects.get(key)
        need(obj and sha(obj.get_raw_data())==digest and source.trees.get(key)==obj.read_typetree(),
             '连续演出的身体轨道、标记或所属轨道已改变')
    begin,end=(source.trees[i]['m_Time'] for i in (328452133555541739,4103233856736663275))
    need(0<begin<source.trees[-6908548375174637845]['m_Time']<source.trees[454416167983978219]['m_Time']
         <source.trees[-8285960052980967701]['m_Time']<end,'连续演出标记顺序已变化')
    return begin,end

def _project_window(stock,donor,bounds):
    begin,end=bounds
    need(len(stock['m_Clips'])==1,'连续演出的原始片段数量已变化')
    original=stock['m_Clips'][0]
    start=original['m_Start']
    stop=start+original['m_Duration']
    take=sorted(donor['m_Clips'],key=lambda c:c['m_Start'])
    need(start<begin<end<stop and take and all(
        all(p[k]<=0 for k in ('m_EaseInDuration','m_EaseOutDuration','m_BlendInDuration','m_BlendOutDuration'))
        and p['m_PreExtrapolationMode']==p['m_PostExtrapolationMode']==1 for p in [original,*take]),
        '攻击区间或来源过渡不符')
    need(all(abs(y['m_Start']-x['m_Start']-x['m_Duration'])<1e-7 for x,y in zip(take,take[1:])),
         '攻击区间不能借用带停顿或重叠的来源')
    total=sum(p['m_Duration'] for p in take)
    chunks=[dict(original,m_Duration=begin-start,m_PostExtrapolationTime=0.0)]
    cursor=begin
    for i,p in enumerate(take):
        duration=end-cursor if i+1==len(take) else p['m_Duration']*(end-begin)/total
        need(duration>0,'攻击区间长度无效')
        rate=p['m_TimeScale']*p['m_Duration']/duration
        need(.05<=rate<=20,'攻击区间动作倍率超出范围')
        chunks.append(dict(original,m_Start=cursor,m_Duration=duration,m_Asset=p['m_Asset'],
                           m_ClipIn=p['m_ClipIn'],m_TimeScale=rate,
                           m_PreExtrapolationTime=0.0,m_PostExtrapolationTime=0.0))
        cursor+=duration
    chunks.append(dict(original,m_Start=end,m_Duration=stop-end,m_PreExtrapolationTime=0.0,
                       m_ClipIn=original['m_ClipIn']+(end-start)*original['m_TimeScale']))
    return dict(stock,m_Clips=chunks)

class Source:
    def __init__(self,model,*,retire=None):
        root,paths,exact=cd.candidates(model)
        need(exact and len(paths)==1,'没有唯一的本地外观版本')
        rel,size,_,self.digest=paths[0]
        self.path=root/rel
        self.family,self.revision,leaf=rel.split('/')
        need(leaf in ('__data','__original') and all(re.fullmatch('[0-9a-f]{32}',p) for p in (self.family,self.revision)),'外观缓存目录异常')
        self.active=None
        if leaf=='__original':
            if retire is None:
                import coin_install
                retire=coin_install.retired()
            need(retire is not None,'当前缓存中还有其他模组，请先恢复原动作')
            self.active=self.path.with_name('__data')
            need(self.active.resolve()==self.active and self.active.is_file() and self.active.stat().st_size<=224*1024*1024,'无法验证上次缓存')
            self.active_sha=cd.fingerprint(self.active)
        self.check()
        reader=cd.ps.unity()
        cd.ps.resource_catalog._ensure_unity_config(reader)
        need(size<=(192 if model.startswith('story_') else 96)*1024*1024,'资源过大')
        raw=self.path.read_bytes()
        need(sha(raw)==self.digest,'资源已变化')
        self.env=reader.load(raw)
        need(len(self.env.assets)==1,'此分包有多个对象目录')
        self.objects={o.path_id:o for o in self.env.objects}
        self.applied={}
        self.split_applied={}
        self.split_peers={}
        self._index_motion()
        if self.active:self._verify_current(reader,retire)

    def _index_motion(self):
        self.trees={p:o.read_typetree() for p,o in self.objects.items() if o.type.name=='MonoBehaviour'}
        self.refs=Counter()
        self.tracks=Counter()
        self.apps={}
        self.extra={}
        self.extra_scripts={}
        self.redirected=set()
        self.donors=set()
        self.preserved={}
        self.layer_paths={}
        self.layouts={}
        for t in self.trees.values():
            if 'motionList' in t:
                name=self.objects[local(t['m_GameObject'])].read_typetree()['m_Name']
                self.apps.setdefault(name,[]).append(t)
                self.refs.update(x['m_PathID'] for m in t['motionList'] for x in m.get('timelineAssets',[]) if not x['m_FileID'])
            for key in ('m_Tracks','m_Children'):
                for x in t.get(key,[]) or []:
                    if isinstance(x,dict) and x.get('m_FileID')==0:self.tracks[x['m_PathID']]+=1

    def _allows_record(self,pid):
        return self.objects[pid].type.name in ('MonoBehaviour','AssetBundle')

    def _verify_current(self,reader,retire):
        why='上次投放与当前资源不符，已保留现有模组'
        import coin_fxclone
        expected={};types={};type_meta=None;budget={'packed':0,'expanded':0}
        with zipfile.ZipFile(retire) as z:
            infos=z.infolist()
            need(0<len(infos)<=MAX_RECORDS,why)
            for item in infos:
                need(not item.is_dir(),why)
                m=re.fullmatch(r'([a-f0-9]{32})/(-?[0-9]+)\.(-?[0-9]+)',item.filename)
                if m is None:
                    meta_match=re.fullmatch(r'([a-f0-9]{32})/__carra2_types\.json',item.filename)
                    need(meta_match is not None,why)
                    need(0<item.file_size<=coin_fxclone.TYPE_META_MAX_BYTES,why)
                    raw=z.read(item)
                    need(len(raw)==item.file_size,why)
                    meta=coin_fxclone.decode_type_meta(raw,why=why)
                    if meta_match[1]==self.family:
                        need(type_meta is None,why)
                        type_meta=meta
                    continue
                if m[1]!=self.family:continue
                pid=int(m[2])
                need(pid not in expected,why)
                types[pid]=int(m[3])
                need(0<item.file_size<=MAX_ENTRY_PACKED and item.compress_size<=MAX_ENTRY_PACKED,why)
                budget['packed']+=item.file_size
                need(budget['packed']<=MAX_TOTAL_PACKED,why)
                size,digest=bounded_record_sha(z,item,MAX_ENTRY_EXPANDED,why)
                budget['expanded']+=size
                need(budget['expanded']<=MAX_TOTAL_EXPANDED,why)
                expected[pid]=digest
        need(expected,why)
        data=self.active.read_bytes()
        need(sha(data)==self.active_sha,why)
        env=reader.load(data)
        actual={o.path_id:o for o in env.objects}
        need(len(env.assets)==1,why)
        if actual.keys()-self.objects.keys():
            import split_slots
            added=actual.keys()-self.objects.keys()
            if any(actual[k].type.name in ('GameObject','ParticleSystem') for k in added):
                coin_fxclone.verify(self,actual,expected,types,why,type_meta=type_meta)
            elif any(actual[k].type.name=='Texture2D' for k in added):
                need(type_meta is None,why)
                transfer.verify(self,actual,expected,types,why)
            else:
                need(type_meta is None,why)
                split_slots.verify(self,actual,expected,types,why)
            return
        need(type_meta is None,why)
        need(actual.keys()==self.objects.keys() and all(k in self.objects and self._allows_record(k)
             and types[k]==self.objects[k].type_id for k in expected),why)
        for pid,obj in self.objects.items():
            now=actual[pid]
            need(now.type_id==obj.type_id,why)
            if pid in expected:
                need(sha(now.get_raw_data())==expected[pid] and sha(obj.get_raw_data())!=expected[pid],why)
                if obj.type.name=='MonoBehaviour':self.applied[pid]=now.read_typetree()
            else:need(now.get_raw_data()==obj.get_raw_data(),why)

    def check(self):
        for src in getattr(self,'transfer_sources',{}).values():transfer.validate(src)
        for path,digest,_ in getattr(self,'paired_files',{}).values():
            need(path.resolve()==path and path.is_file() and not path.with_name('__original').exists()
                 and cd.fingerprint(path)==digest,'双状态动作资源已变化')
        if self.active:
            need(self.active.resolve()==self.active and cd.fingerprint(self.active)==self.active_sha,'当前投放资源已变化')
        else:need(not self.path.with_name('__original').exists(),'当前缓存中还有模组。请恢复原动作。')
        need(self.path.resolve()==self.path and
             [p for p in self.path.parent.parent.iterdir() if p.is_dir()]==[self.path.parent] and
             cd.fingerprint(self.path)==self.digest,'外观已加载、存在多个缓存版本或内容改变，请退出游戏后重试')
    def _script_is(self,obj,ref,assembly,namespace,name):
        from types import SimpleNamespace
        if not ref or not ref.get('m_PathID'):return False
        if not hasattr(self,'_scripts'):self._scripts=cd.ps.script_types.shared(self.path.parents[2])
        resolved=self._scripts.resolve(SimpleNamespace(assetsfile=obj.assets_file,**ref))
        return (resolved.get('status'),resolved.get('assembly'),resolved.get('namespace'),resolved.get('class'))==(
            'resolved',assembly,namespace,name)

    def _isolated_effect(self,model,bindings):
        # No resource references, events, motion, scripts, transforms or extra curves.
        allowed={(1,2086281974,0),(212,2526845255,0),(212,4215373228,0),(212,2334886179,0),
                 (212,3762991556,26),(212,304273561,0)}
        if (len(bindings)!=len(allowed) or
            {(v['typeID'],v['attribute'],v.get('customType')) for v in bindings}!=allowed or
        any(v.get('isIntCurve')!=0 or v.get('isPPtrCurve')!=0 or v.get('isSerializeReferenceCurve')!=0
                or v['script']!={'m_FileID':0,'m_PathID':0} for v in bindings)):
            return False
        path=bindings[0]['path']
        if any(v['path']!=path for v in bindings) or path in self._rig(model)[2]:return False
        matches=self._effect_nodes(model,path)
        return (len(matches)==1 and matches[0][0].split('/')[-2:-1]==['[Transform]DefaultEffectPivot']
                and matches[0][1]==['Transform','SpriteRenderer'] and not matches[0][2])

    def _effect_nodes(self,model,path):
        import zlib
        read=lambda k:self.objects[k].read_typetree()
        anim=local(self.apps[model][0]['_anim'])
        root=local(read(anim)['m_GameObject'])
        matches=[]
        seen=set()
        def visit(go,name,level,parent):
            need(go not in seen and level<64 and len(seen)<4096,'无法确认特效节点层级')
            seen.add(go)
            node=read(go)
            ids=[local(ref['component']) for ref in node['m_Component']]
            types=[self.objects[k].type.name for k in ids]
            need(types.count('Transform')==1,'特效节点变换不唯一')
            tr=ids[types.index('Transform')]
            t=read(tr)
            need(local(t['m_GameObject'])==go and (not parent or local(t['m_Father'])==parent),
                 '特效节点父子关系不符')
            if zlib.crc32(name.encode())==path:
                matches.append((name,types,t['m_Children'],ids,go))
            for ref in t['m_Children']:
                child=local(read(local(ref))['m_GameObject'])
                part=read(child)['m_Name']
                need('/' not in part and part,'特效节点路径不明确')
                visit(child,name+'/'+part if name else part,level+1,tr)
        visit(root,'',0,None)
        return matches

    def _mang_effect(self,model,tid,node,ids):
        # This controller lives beside the body, not on its animation path.
        # Verify every curve and playable before excluding the whole FX track.
        path=3388769011
        empty={'m_FileID':0,'m_PathID':0}
        if (not 1<=len(node['m_Clips'])<=9 or not ids or node.get('m_Children')!=[]
            or node.get('m_Muted')!=0 or node.get('m_Markers',{}).get('m_Objects')!=[]
            or any(node.get(k)!=empty for k in ('m_AnimClip','m_AvatarMask','m_Curves','m_InfiniteClip'))
            or not self._script_is(self.objects[tid],node['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationTrack')):
            return False
        expected={(4,1,0),(4,4,4),(4,3,0),(1,2086281974,0)}
        for pid in ids:
            if self.objects[pid].type.name!='AnimationClip':return False
            clip=self.objects[pid].read_typetree()
            rows=clip['m_ClipBindingConstant']['genericBindings']
            if (clip.get('m_Events')!=[] or len(rows)!=len(expected)
                or {(v['typeID'],v['attribute'],v.get('customType')) for v in rows}!=expected
                or any(v['path']!=path or v.get('script')!=empty or v.get('isIntCurve')!=0
                       or v.get('isPPtrCurve')!=0 or v.get('isSerializeReferenceCurve')!=0 for v in rows)):
                return False
        for segment in node['m_Clips']:
            asset=local(segment['m_Asset'])
            if (segment.get('m_ParentTrack')!={'m_FileID':0,'m_PathID':tid}
                or segment.get('m_Recordable')!=1 or segment.get('m_ExposedParameterNames')!=[]
                or segment.get('m_AnimationCurves')!=empty
                or not self._script_is(self.objects[asset],self.trees[asset].get('m_Script'),
                                       'Unity.Timeline','UnityEngine.Timeline','AnimationPlayableAsset')):
                return False
        matches=self._effect_nodes(model,path)
        if len(matches)!=1 or path in self._rig(model)[2]:return False
        name,types,children,components,go=matches[0]
        if (name!='[Transform,Fixed]ScaleAndPositionPivot/[Transform]PivotForAnim/[Transform]DefaultEffectPivot/Fx_PC_BaseFx_Mang'
            or types!=['Transform','MonoBehaviour'] or len(children)!=6):return False
        ctrl=self.objects[components[1]]
        data=self.trees[components[1]]
        return (local(data['m_GameObject'])==go and
                self._script_is(ctrl,data['m_Script'],'Assembly-CSharp','','MangSkillController'))

    def _camera_track(self,model,node,bindings):
        # One recorded camera, two transforms. Never discard a mixed body path.
        cameras={v['path'] for v in bindings if v['typeID']==20}
        if len(cameras)!=1:return False
        camera=cameras.pop()
        if camera not in {'CamActor':(2096144260,3011585261),'CamEnemy':(208349373,)}.get(node.get('m_Name'),()):return False
        expected={(1751990848,1,0,4),(1751990848,4,4,4),(2833358195,4,4,4),
                  (camera,3305885265,0,20),(camera,3138646591,37,20)}
        return (node.get('m_Muted')==0
                and node.get('m_Children')==[] and len(bindings)==len(expected)
                and {(v.get('path'),v.get('attribute'),v.get('customType'),v.get('typeID'))
                     for v in bindings}==expected
                and all(v['path'] not in self._rig(model)[2] and
                        v.get('script')=={'m_FileID':0,'m_PathID':0} and
                        all(v.get(k)==0 for k in ('isIntCurve','isPPtrCurve','isSerializeReferenceCurve'))
                        for v in bindings))
    def _auxiliary_track(self,tid,node,body_path,model=None,recorded=None):
        # Only exclude a track from body selection. Its clips and bindings stay intact.
        ids={local(self.trees[local(c['m_Asset'])]['m_Clip']) for c in node['m_Clips']}
        if node['m_InfiniteClip']['m_PathID']:ids.add(local(node['m_InfiniteClip']))
        if not ids:
            if node.get('m_Name')=='CamActor':return False
            return (all(node.get(k)=={'m_FileID':0,'m_PathID':0} for k in
                        ('m_AnimClip','m_Curves','m_AvatarMask','m_InfiniteClip'))
                    and node.get('m_Markers',{}).get('m_Objects')==[]
                    and self._script_is(self.objects[tid],node['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationTrack'))
        for pid in ids:
            obj=self.objects[pid]
            if obj.type.name!='AnimationClip':return False
            clip=obj.read_typetree()
            bindings=clip['m_ClipBindingConstant']['genericBindings']
            if clip.get('m_Events') or not bindings:return False
            if model and any(v['path']==3388769011 for v in bindings):
                if not self._mang_effect(model,tid,node,ids):return False
                if recorded is not None:recorded.add(tid)
                return True
            camera=model and self._camera_track(model,node,bindings)
            if node.get('m_Name') in ('CamActor','CamEnemy') and not camera:return False
            # An independent transform recording never supplies a sprite. Keep every
            # recorded key and all particle emissions in their original objects.
            if model and all(v['script']=={'m_FileID':0,'m_PathID':0} and not v['isIntCurve']
                             and not v['isPPtrCurve'] and not v.get('isSerializeReferenceCurve') for v in bindings):
                signature={(v['path'],v['typeID'],v['attribute'],v['customType']) for v in bindings}
                if (len(bindings)==3 and signature=={(body_path,4,4,4),(body_path,4,1,0),(3920210823,4,1,0)}
                    and node['m_Clips'] and not node['m_InfiniteClip']['m_PathID']
                    and all(c['m_Recordable'] and local(c['m_ParentTrack'])==tid for c in node['m_Clips'])):
                    continue
                if (not node['m_Clips'] and node['m_InfiniteClip']['m_PathID'] and
                    any(v['typeID']==198 for v in bindings) and
                    all(path not in self._rig(model)[2] and (kind,attr,custom) in
                        {(4,1,0),(4,3,0),(4,4,4),(198,3923576726,27)} for path,kind,attr,custom in signature)):
                    continue
            if camera or (model and self._isolated_effect(model,bindings)):
                empty={'m_FileID':0,'m_PathID':0}
                if (camera and not node['m_Clips'] and node['m_InfiniteClip']['m_PathID']
                    and node.get('m_Markers',{}).get('m_Objects')==[]
                    and all(node.get(k)==empty for k in ('m_AnimClip','m_AvatarMask','m_Curves'))
                    and self._script_is(self.objects[tid],node['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationTrack')):
                    continue
                if (len(node['m_Clips'])!=1 or node.get('m_Markers',{}).get('m_Objects')!=[] or
                    any(node.get(k)!=empty for k in ('m_AnimClip','m_AvatarMask','m_Curves','m_InfiniteClip')) or
                    not self._script_is(self.objects[tid],node['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationTrack')):
                    return False
                segment=node['m_Clips'][0]
                asset=local(segment['m_Asset'])
                if (segment.get('m_ParentTrack')!={'m_FileID':0,'m_PathID':tid} or
                    segment.get('m_Recordable')!=(1 if camera else 0) or segment.get('m_ExposedParameterNames')!=[] or
                    segment.get('m_AnimationCurves')!=empty or
                    not self._script_is(self.objects[asset],self.trees[asset].get('m_Script'),
                                        'Unity.Timeline','UnityEngine.Timeline','AnimationPlayableAsset')):
                    return False
                continue
            for v in bindings:
                if v['path']==body_path or v['isPPtrCurve'] or v.get('isSerializeReferenceCurve'):return False
                if v['typeID']==4:continue
                if not (v['typeID']==114 and v.get('customType')==0
                        and (v['attribute'],v.get('isIntCurve')) in ((4067533511,1),(1113184174,0))
                        and self._script_is(obj,v['script'],'Assembly-CSharp','','GrabAnimComponent')):
                    return False
        return True

    # timeline -> body, recorded transform, effect track, effect clip, evade, attack
    _blade_timelines={
        1122077837991269398:(7902104581452715030,5692162853633643542,-8885913582683106282,
                             3433841683403101206,-9067858583013724947,4508265788713776417),
        -6124750411761435583:(6974293914919779393,5220260003261791297,-1364159933027566527,
                              -2632532504723506111,3756553510014069556,2825466558326476471),
    }
    def _blade_body(self,timeline,model,actors):
        body,transform,effect,clip,evade,attack=self._blade_timelines[timeline]
        nodes=dict(actors)
        need(self.digest==a.MOTION_MIRRORS['10512'][1] and self.refs[timeline]==1
             and len(actors)==3 and set(nodes)=={body,transform,effect},'末币的原始轨道或版本已变化')
        for key in (timeline,body,transform,effect):
            need(self.trees[key]==self.objects[key].read_typetree(),'末币的轨道内容已变化')
        path,_,rig=self._rig(model)
        need(self._auxiliary_track(transform,nodes[transform],path,model,set())
             and not nodes[effect]['m_Clips'] and local(nodes[effect]['m_InfiniteClip'])==clip,
             '末币的录制轨道或特效已变化')
        fx=self.objects[clip].read_typetree()
        bindings=fx['m_ClipBindingConstant']['genericBindings']
        need(not fx.get('m_Events') and bindings and all(v['path'] not in rig
             and not v['isPPtrCurve'] and not v.get('isSerializeReferenceCurve') and
             (v['typeID']==4 or (v['path'],v['typeID'],v['attribute'])==(4130419949,1,2086281974))
             for v in bindings),'末币的附加轨道含身体绑定或事件')
        pivots=self._effect_nodes(model,4130419949)
        need(len(pivots)==1 and pivots[0][0].endswith('/[Transform]DefaultEffectPivot/BladeBurst1/Pivot'),
             '附属特效节点不匹配')
        parts=sorted(nodes[body]['m_Clips'],key=lambda c:c['m_Start'])
        need(self._protected(body,parts)==frozenset([0]),'末币闪避位置不符')
        return body,nodes[body]

    def _sprite_body(self,timeline,model,actors,pin):
        tl,body,transform=pin
        nodes=dict(actors)
        need(timeline==tl and self.digest==_CUT_PROFILE[1] and body in nodes
             and len(nodes)==len(actors),'外观包或身体轨道已变化')
        rig=self._rig(model)[0]
        if transform is not None:
            need(transform in nodes,'缺少原位移轨道')
            movement=nodes[transform]
            need(movement['m_Clips'] and not movement['m_InfiniteClip']['m_PathID']
                 and movement==self.objects[transform].read_typetree(),'位移轨道已变化')
            for c in movement['m_Clips']:
                need(c['m_Recordable'] and local(c['m_ParentTrack'])==transform,'位移轨道不是原始录制')
                obj=self.objects[local(self.trees[local(c['m_Asset'])]['m_Clip'])]
                need(obj.type.name=='AnimationClip','位移录制引用已变化')
                clip=obj.read_typetree()
                links=clip['m_ClipBindingConstant']['genericBindings']
                need(not clip.get('m_Events') and len(links)==3
                     and {(v['path'],v['attribute']) for v in links}=={(rig,4),(rig,1),(3920210823,1)}
                     and all(v['typeID']==4 and not v['isPPtrCurve'] and not v.get('isSerializeReferenceCurve') for v in links),
                     '位移录制含其他动画、图片或事件')
        for tid,node in actors:
            if tid not in (body,transform):
                need(self._auxiliary_track(tid,node,rig,model,set()),'存在额外的身体轨道')
        for c in nodes[body]['m_Clips']:
            node=self.trees[local(c['m_Asset'])]
            obj=self.objects[local(node['m_Clip'])]
            parts=obj.read_typetree()['m_ClipBindingConstant']['genericBindings']
            need(len(parts)==3 and {(v['path'],v['typeID'],v['attribute'],v['isPPtrCurve']) for v in parts}==
                 {(4100687600,1,2086281974,0),(4100687600,212,0,1),(rig,212,0,1)},
                 '身体动画或随身图层绑定已变化')
        return body,nodes[body]

    def _effect_override(self,model,parent,child):
        # The extra layer must be an isolated Effect child, never a second
        # body, event, movement curve, or a source of motion.
        k=local(child)
        row=self.trees[k]
        need(local(row['m_Parent'])==parent and self.tracks[k]==1 and not row['m_Children']
             and not row['m_Clips'] and not row['m_Muted'] and not row['m_Markers']['m_Objects']
             and not row['m_AvatarMask']['m_PathID'] and not row['m_Curves']['m_PathID']
             and self._script_is(self.objects[k],row['m_Script'],'Unity.Timeline','UnityEngine.Timeline','AnimationTrack'),
             '身体叠加层并非独立特效')
        obj=self.objects[local(row['m_InfiniteClip'])]
        need(obj.type.name=='AnimationClip','附加层录制类型变化')
        data=obj.read_typetree()
        links=data['m_ClipBindingConstant']['genericBindings']
        spec={(x,0,0)for x in (304273561,4215373228,2334886179,4197328169,2368279999,2526845255)}
        spec.update({(3762991556,26,0),(0,23,1)})
        need(not data['m_Events'] and len(links)==len(spec)
             and {(v['attribute'],v['customType'],v['isPPtrCurve']) for v in links}==spec
             and all(v['path']==links[0]['path'] and v['typeID']==212 and not v['isIntCurve']
                     and not v.get('isSerializeReferenceCurve') and v['script']==dict(m_FileID=0,m_PathID=0)
                     for v in links),'附加层不是单独的精灵特效')
        path=links[0]['path']
        body=self._effect_nodes(model,self._rig(model)[0])
        fx=self._effect_nodes(model,path)
        need(len(body)==len(fx)==1 and fx[0][0]==body[0][0]+'/Effect' and not fx[0][2]
             and fx[0][1]==['Transform','SpriteRenderer','SpriteMask','SortingGroup'],'附加层不属于身体特效')

    def _bound_sprite_track(self,model,actors,path):
        """Resolve ambiguous multi-track timelines by animator and sprite binding.

        Unrelated camera, grab, particle and transform recordings stay intact.
        Never choose between multiple tracks animating the body sprite.
        """
        app,=self.apps[model]
        animator=app['_anim']
        anim=self.objects[local(animator)]
        need(anim.type.name=='Animator' and anim.read_typetree()['m_GameObject']==app['m_GameObject'],
             '角色动画器与身体不在同一对象')
        directors=[obj.read_typetree() for obj in self.objects.values() if obj.type.name=='PlayableDirector']
        candidates=[]
        for k,node in actors:
            clips=[local(self.trees[local(c['m_Asset'])]['m_Clip']) for c in node['m_Clips']]
            if node['m_InfiniteClip']['m_PathID']:clips.append(local(node['m_InfiniteClip']))
            sprite=False
            for pid in set(clips):
                obj=self.objects[pid]
                need(obj.type.name=='AnimationClip','附属轨道类型不明')
                bindings=obj.read_typetree()['m_ClipBindingConstant']['genericBindings']
                if any(link['path']==path and link['typeID']==212 and link['isPPtrCurve']
                       and link['attribute']==0 for link in bindings):sprite=True
            if not sprite:continue
            targets=[(d['m_GameObject'],link['value']) for d in directors for link in d['m_SceneBindings']
                     if link['key']==dict(m_FileID=0,m_PathID=k)]
            need(targets==[(app['m_GameObject'],animator)],'主精灵轨道没有唯一的本体动画器绑定')
            candidates.append((k,node))
        need(len(candidates)==1,'此币没有唯一的身体轨道')
        return candidates

    def _prop_only(self,model,row):
        # Stock props are enabled alongside the motion. Never redirect them.
        pins={
            '10213_Faust_Shi_EastAppearance':('b54fb377df57f54204c0a9c1df2fa24e82a77bc6a34f7ea6b533e41c55b9a5c9',2713162284272356124,'Pivot_Arrow'),
            '10914_Rodion_RCorpAppearance':('ea1c697c46b891062ae5a5a3ad513771bcb00f9a0ba5b945f97ac2da968047e5',2455525910213578661,'FX_PC_2_Rodion_RCorp_HeadLight1'),
        }
        if model not in pins or row['_motiondetail'] not in (7,8,9,10,11):return False
        digest,k,name=pins[model]
        digest=a.effective_model_sha(model,digest)
        if self.digest!=digest or row['motionObjects']!=[dict(m_FileID=0,m_PathID=k)]:return False
        obj=self.objects[k]
        return obj.type.name=='GameObject' and obj.read_typetree()['m_Name']==name


    def _body_track(self,timeline,model,*,read_only=False):
        """Group tracks are containers, not a second body. Check every parent link."""
        seen=set()
        actors=[]
        def visit(ref,parent,muted,depth):
            tid=local(ref)
            need(depth<24 and len(seen)<1024 and tid not in seen,'时间轴层级重复或过深')
            seen.add(tid)
            node=self.trees[tid]
            need(local(node['m_Parent'])==parent and self.tracks[tid]==1,'动作轨道被多处共用或父级不匹配')
            off=muted or node['m_Muted']
            if not off and 'm_InfiniteClip' in node:
                if node['m_Children']:
                    need(not read_only and len(node['m_Children'])==1,'叠加轨道不能作为来源')
                    self._effect_override(model,tid,node['m_Children'][0])
                    actors.append((tid,node))
                    return
                actors.append((tid,node))
            for child in node['m_Children']:visit(child,tid,off,depth+1)
        for ref in self.trees[timeline]['m_Tracks']:visit(ref,timeline,False,0)
        if model=='10909_Rodion_TCorpAppearance' and timeline==6174542650771934520:
            # Only the bound S10 track is a target. The unbound Guard track
            # may be attached dynamically and must remain intact.
            from guard_bridge import FORM_GUARDS
            _,_,digest,_,(target,)=FORM_GUARDS['10909',1,'g16']
            other=7258721340955921720
            need(not read_only and self.digest==digest and {k for k,_ in actors}=={target,other}
                 and len(self.apps[model])==1,'守备双轨只允许在已核对的模型中作为目标')
            animator=self.apps[model][0]['_anim']
            links=[(p['key']['m_PathID'],p['value']) for obj in self.objects.values()
                   if obj.type.name=='PlayableDirector' for p in obj.read_typetree()['m_SceneBindings']
                   if not p['key']['m_FileID'] and p['key']['m_PathID'] in (target,other)]
            need(local(animator) and len(links)==2 and dict(links)==
                 {target:animator,other:dict(m_FileID=0,m_PathID=0)},'守备角色绑定已变化')
            actors=[pair for pair in actors if pair[0]==target]
        if model==_CUT_PROFILE[0]:
            profile=next((v for v in _CUT_TRACKS.values() if v[0]==timeline),None)
            if profile:return self._sprite_body(timeline,model,actors,profile)
        if model==_RYO_MODEL and timeline in _RYO_CUTS:
            expected=_RYO_CUTS[timeline]
            need(self.digest==_RYO_BUILD and self.refs[timeline]==1 and self._rig(model)[0]==1257685109,
                 '身体片段或模型已变化')
            # Preserve every recording and effect binding, including those on the root.
            nodes=dict(actors)
            need(len(nodes)==len(actors) and expected in nodes and all(
                r==self.objects[tid].read_typetree() for tid,r in actors),'录制层或身体动画已变化')
            body=nodes[expected]
            _cut_windows(body)
            for part in body['m_Clips']:
                anim=local(self.trees[local(part['m_Asset'])]['m_Clip'])
                need(anim==3031479411564876643,'身体片段来自不同动画')
            return expected,body
        if model=='11115_Outis_Middle_FatherAppearance':
            # In these cuts only the sprite stack is editable. Preserve all
            # recording tracks, including those bound to the same animator.
            bodies={6850591109518463380:725813194840215956,
                    -514818045766423434:-3484039254326989706,
                    5893325257065549299:124935476857982451,
                    -5955509058971158715:-3157209056401737915,
                    8892108909724993057:2296642473589835297,
                    6078897056418822527:5365767601603410303}
            if timeline in bodies:
                import phase_bindings
                need(not read_only and self.digest==phase_bindings.MODELS[model][0] and
                     self.refs[timeline]==(2 if timeline==-514818045766423434 else 1),'附带录制轨的演出仅可作为已核对的目标')
                target=bodies[timeline]
                nodes=dict(actors)
                need(target in nodes and len(nodes)==len(actors) and
                     self.trees[timeline]==self.objects[timeline].read_typetree(),'角色演出结构已变化')
                links=[p['value'] for obj in self.objects.values() if obj.type.name=='PlayableDirector'
                       for p in obj.read_typetree()['m_SceneBindings']
                       if not p['key']['m_FileID'] and p['key']['m_PathID']==target]
                need(links==[self.apps[model][0]['_anim']],'身体绑定不唯一')
                for tid,node in actors:
                    need(node==self.objects[tid].read_typetree(),'录制轨或身体动作已变化')
                    if tid==target:continue
                    for part in node['m_Clips']:
                        anim=self.objects[local(self.trees[local(part['m_Asset'])]['m_Clip'])].read_typetree()
                        allowed=(1,4,198,199)
                        if timeline==6850591109518463380:
                            if tid==5568749385218331028:allowed=(4,20)
                            elif tid==-1433114679589989996:
                                need(anim['m_Name']=='Outis_Middle_Father_Move' and
                                     len(node['m_Clips'])==1 and not anim['m_Events'],'起步动作变化')
                                continue
                        if timeline==-514818045766423434:
                            if tid in (-3415822674354656138,-4347928062015460234):allowed=(4,20)
                            elif tid==8976171515737975926:allowed=(4,114)
                        need(not anim['m_Events'] and all(v['typeID'] in allowed
                             for v in anim['m_ClipBindingConstant']['genericBindings']),'录制轨含有其他身体动作')
                return target,nodes[target]
        # A duplicated cut in two branches can be sampled only as a donor.
        # Never select a writable target by track order.
        profile=a.FINISHERS.get(model) or a.FORM_ROUTES.get(model,{})
        twins=profile.get('twins',{}).get(timeline)
        if twins:
            need(read_only and self.digest==profile['digest'] and [k for k,_ in actors]==twins
                 and len(actors)==2,'双轨动作仅可在原形态中作为已核实的来源')
            def sample(tid,node):
                need(len(node['m_Clips'])==1 and not node['m_InfiniteClip']['m_PathID'],'双轨片段已变化')
                clip=node['m_Clips'][0]
                need(local(clip['m_ParentTrack'])==tid,'双轨片段的父轨道不匹配')
                play=self.trees[local(clip['m_Asset'])]
                return (dict(node,m_Parent=None,m_Clips=[]),dict(clip,m_ParentTrack=None,m_Asset=None),
                        dict(play,m_Name=''))
            need(sample(*actors[0])==sample(*actors[1]),'两条来源轨道的动画或时间不一致')
            return actors[0]
        if timeline in self._blade_timelines and model==a.MOTION_MIRRORS['10512'][0]:
            need(not read_only,'含原闪避的末币不可作为来源')
            return self._blade_body(timeline,model,actors)
        recorded=set()
        pin=profile.get('effects',{}).get(timeline)
        if pin:
            # Only omit reviewed, immutable effect tracks from body selection.
            # Their assets and events stay in the stock timeline.
            need(self.digest==profile['digest'] and
                 {tid for tid,_ in actors}==set(pin['actors']),'形态附属轨道或资源版本已变化')
            for tid,refs in pin['tracks'].items():
                need(tid in refs and all(sha(self.objects[k].get_raw_data())==digest and
                     (k not in self.trees or self.trees[k]==self.objects[k].read_typetree())
                     for k,digest in refs.items()),'形态特效或事件已变化，保留本招原动作')
            actors=[row for row in actors if row[0] not in pin['tracks']]
        if len(actors)>1:
            path=self._rig(model)[0]
            actors=[row for row in actors if not self._auxiliary_track(*row,path,model,recorded)]
            if len(actors)>1:actors=self._bound_sprite_track(model,actors,path)
        need(len(actors)==1,'此币没有唯一的身体轨道')
        if pin:need(actors[0][0]==pin['body'],'形态身体轨道已变化')
        if recorded and not read_only and model=='10115_YiSang_Index_FatherAppearance' and timeline==8121078279512054743:
            # Keep the initial evade and its authored hold. Only the three
            # following attack clips share one body binding. Never use as a donor.
            track,node=actors[0]
            parts=sorted(node['m_Clips'],key=lambda c:c['m_Start'])
            need(self.digest==a.UNIFORM_TRACKS['10115']['g9']['digest'] and track==-3043627642500162601 and len(recorded)==1
                 and [local(self.trees[local(c['m_Asset'])]['m_Clip'])for c in parts]==[4254261322998661486, 5634836361818712211, 5634836361818712211, 5634836361818712211]
                 and self._protected(track,parts)==frozenset([0]),'闪避或抓取轨道已更改')
            return actors[0]
        if recorded:
            # Separate controller events still need a verified coin order.
            parts=actors[0][1]['m_Clips']
            need(len(recorded)==1 and 1<=len(parts)<=32 and
                 len({local(self.trees[local(c['m_Asset'])]['m_Clip']) for c in parts})==1,
                 '本段包含多种身体动作，保留原演出')
        return actors[0]

    def _protected(self,tid,pieces):
        """Identify non-attack windows on mixed body tracks, in playback order."""
        keys=[local(self.trees[local(p['m_Asset'])]['m_Clip']) for p in pieces]
        for body,_,_,_,evade,attack in self._blade_timelines.values():
            if tid==body and self.digest==a.MOTION_MIRRORS['10512'][1]:
                need(keys==[evade]+[attack]*4,'末币的闪避或攻击顺序已变化')
                return frozenset([0])
        if len(set(keys))<2:return frozenset()
        # A recordable playable may have a distinct binding. Treat it as opaque
        # only on the verified stock sequence, never as a source of motion.
        recorded={i for i,p in enumerate(pieces) if p['m_Recordable']}
        if recorded and len(recorded)==1 and len(pieces)==2:
            idx=next(iter(recorded))
            marker=self.objects[keys[idx]]
            real=self.objects[keys[1-idx]]
            if marker.type.name==real.type.name=='AnimationClip':
                data=marker.read_typetree()
                bindings=data['m_ClipBindingConstant']['genericBindings']
                other=real.read_typetree()
                if (not data['m_Events'] and len(bindings)==1 and
                    bindings==other['m_ClipBindingConstant']['genericBindings'] and
                    bindings[0]['typeID']==212 and bindings[0]['isPPtrCurve'] and bindings[0]['attribute']==0
                    and re.fullmatch(r'.+_S[0-9]+',other['m_Name'],re.I)):
                    return frozenset(recorded)
        if recorded:
            pin={-6412608486910030530:(5,3,-452138828770669250),
                 -2560586303731524900:(4,2,-6080480575023539492),
                 -6996352004449503678:(6,4,8230123562153408066),
                 -2720960598710435946:(6,4,8990809111024025494),
                  5757812668942991987:(3,1,8348615459771531891)}.get(tid)
            need(self.digest==a.BRANCHES['10913']['digest']
                 and pin and len(keys)==pin[0] and recorded=={pin[1]} and keys[pin[1]]==pin[2],
                 '保留未经核对的录制动作')
        names={k:self.objects[k].read_typetree()['m_Name'] for k in set(keys)}
        locked=set(recorded)
        attacks=set()
        for i,k in enumerate(keys):
            if i in recorded:continue
            name=names[k]
            if re.search(r'_(?:Evade|Guard|Hit|Damaged?|Hurt)(?:_|$)',name,re.I):locked.add(i)
            elif re.fullmatch(r'.+_S[0-9]+',name,re.I):attacks.add(i)
        if not locked:return frozenset()
        locked.update(i for i,k in enumerate(keys) if re.search(r'_(?:Default|Move)(?:_|$)',names[k],re.I))
        need(attacks and len(attacks)+len(locked)==len(keys),'复合轨道的攻击片段不明确，保留原动作')
        return frozenset(locked)

    def target(self,identity,stage,slot):
        model=a.index()['phases'][identity][stage-1][0]
        options=a.options(identity,stage)
        pin=a.uniform_spec(identity,stage,'g'+slot.split('/')[0])
        if pin:
            d=int(slot.split('/')[0])
            rows=[r for r in self.apps[model][0]['motionList'] if r['_motiondetail']==d]
            need(model==pin['model'] and self.digest==pin['digest'] and slot in pin['slots'] and
                 len(rows)==1 and [local(x) for x in rows[0]['timelineAssets']]==pin['views'] and
                 all(self.refs[x]==1 for x in pin['views']),'整招时间轴或引用已变化')
            pos=pin['slots'].index(slot)
            result=self.get(model,slot,pin['titles'][pos])
            need(result[0]==pin['tracks'][pos],'整招身体轨道已变化')
            return result
        if stage==1 and slot=='7/0' and identity in a.WHOLE_TRACKS and identity not in a.TRACK_PAIRS:
            _,owner,digest,title,timeline,track=a.WHOLE_TRACKS[identity]
            need(model==owner and self.digest==digest and options[slot][0]==title and
                 self.refs[timeline]==1,'整招动作资源或引用已变化')
            result=self.get(model,slot,title)
            row=[v for v in self.apps[model][0]['motionList'] if v['_motiondetail']==7]
            need(len(row)==1 and len(row[0]['timelineAssets'])==1 and
                 local(row[0]['timelineAssets'][0])==timeline and result[0]==track,'整招动作不再唯一')
            return result
        mirror=a.motion_mirror(identity,stage,slot)
        if mirror:
            _,_,_,aliases,timeline,track=mirror
            pinned,digest,_=a.MOTION_MIRRORS[identity]
            need(model==pinned and self.digest==digest and self.refs[timeline]==len(aliases)+1,
                 '共用动作的版本或引用次数已变化')
            for other in (*aliases,slot):
                need(other in options,'共用动作的对应片段缺失')
                result=self.get(model,other,options[other][0],shared=(timeline,track))
            return result
        if stage==1 and identity in a.TRACK_PAIRS:
            digest,pairs=a.TRACK_PAIRS[identity]
            for _,_,x,_,_,y,timeline,track in pairs:
                if slot not in (x,y):continue
                need(self.digest==digest and self.refs[timeline]==2,'共用轨道的资源或引用已变化，请重新核对')
                # Both distinct positions must resolve to the same verified timeline.
                for k in (x,y):
                    result=self.get(model,k,options[k][0],shared=(timeline,track))
                if identity in a.WHOLE_TRACKS:
                    _,owner,expected,title,tl,body=a.WHOLE_TRACKS[identity]
                    row=[r for r in self.apps[model][0]['motionList'] if r['_motiondetail']==7]
                    need(owner==model and expected==digest and (tl,body)==(timeline,track) and
                         options['7/0'][0]==title and len(row)==1 and len(row[0]['timelineAssets'])==1,
                         '整招和共用动作的绑定已变化')
                return result
        return self.get(model,slot,options[slot][0])

    def get(self,model,slot,expected,*,read_only=False,shared=None,allow_holds=False):
        if read_only:need(slot not in a.FORM_ROUTES.get(model,{}).get('retained',()),
                          '连续演出跨越本币结束标记，请选择其他来源')
        apps=self.apps.get(model,[])
        need(len(apps)==1,'无法唯一确定战斗模型')
        detail,n=map(int,slot.split('/'))
        rows=[x for x in apps[0]['motionList'] if x['_motiondetail']==detail]
        if model=='11115_Outis_Middle_FatherAppearance' and detail in (11,12,13):
            import phase_bindings as pb
            need(not read_only or (slot not in ('12/2','12/3','13/4') and allow_holds),
                 '共用片段不能独立借用')
            need(self.digest==pb.MODELS[model][0] and len(rows)==1 and
                 pb.template_map(model,apps[0],self.objects)[detail] is rows[0],'附属对象不唯一')
        else:
            need(len(rows)==1 and not rows[0].get('isSpineAnim') and not rows[0].get('damageObj')
                 and (not rows[0].get('motionObjects') or self._prop_only(model,rows[0])),'此动作不是独立时间轴')
        refs=rows[0]['timelineAssets']
        need(0<=n<len(refs),'本地没有指定的硬币动作')
        timeline=local(refs[n])
        t=self.trees[timeline]
        need((read_only or shared or self.refs[timeline]==1) and t['m_Name']==expected,'时间轴被其他动作共用或名称已改变')
        if model==_CUT_PROFILE[0]:
            main=a.mirror_primary('10814',1,slot)
            if main:need(not read_only and shared,'请从本招选取对应硬币，关联组不能独立使用')
            pin=_CUT_TRACKS.get(main or slot)
            if pin:need(timeline==pin[0] and self.refs[timeline]==(2 if (main or slot).startswith('9/') else 1),
                        '多段动作时间轴或引用次数变化')
        tid,r=self._body_track(timeline,model,read_only=read_only)
        for owner,profile in a.BRANCHES.items():
            if model!=profile['model']:continue
            group=a.branch_group(owner,1,slot)
            if group:
                need(not read_only or slot in group['legacy'] or not a.branch_locked(owner,1,slot),
                     '新增的特殊演出只供预演')
                need(model==profile['model'] and self.digest==profile['digest'] and
                     [local(v) for v in refs]==[v[2] for v in group['tracks']] and
                     [slot,expected,timeline,tid]==group['tracks'][n],'特殊演出或身体轨道已变化')
        form=a.FORM_ROUTES.get(model)
        if form:
            group=form['groups'].get('g'+str(detail))
            if group and group.get('windowSlot')==slot:
                need(not read_only and self.digest==form['digest'] and timeline==_WINDOW_TIMELINE
                     and tid==_WINDOW_BODY and self.refs[timeline]==1,'连续演出只支持已核对的原攻击区间')
                _window_bounds(self)
            if group and 'timeline_ids' in group:
                need(self.digest==form['digest'] and [local(x) for x in refs]==group['timeline_ids']
                     and all(self.refs[x]==1 for x in group['timeline_ids'])
                     and group['slots'][n]==slot and group['tracks'][n]==tid and group['timelines'][n]==expected,
                     '形态动作槽、顺序或身体轨道已变化')
        profile=a.PRIMARY_CUTS.get(model)
        pin=profile and profile['slots'].get(slot)
        if pin:
            need(self.digest==profile['digest'] and len(refs)==1 and self.refs[timeline]==1
                 and expected==pin['title'] and timeline==pin['timeline'] and tid==pin['body'],
                 '普通形态的资源、时间轴或身体轨道已变化')
        split=a.FINISHERS.get(model)
        if split and detail==split['detail']:
            tracks=split['tracks']
            need(self.digest==split['digest'] and [local(v) for v in refs]==[r[2] for r in tracks]
                 and [slot,expected,timeline,tid]==tracks[n] and all(self.refs[r[2]]==1 for r in tracks),
                 '起手、硬币或额外收尾已变化')
        pin=a.DOWNLOAD_MARKERS.get((model,slot))
        if pin:
            need(len(refs)==1 and self.refs[timeline]==1 and pin[1:]==(self.digest,timeline,tid),
                 '下载的单币动作来源或轨道已变化，请重新核对')
        if shared:need(shared==(timeline,tid),'共用动作或身体轨道已变化')
        if r['m_InfiniteClip']['m_PathID']:
            marker=self.objects[local(r['m_InfiniteClip'])]
            need(marker.type.name=='AnimationClip','额外录制类型不符')
            empty=marker.read_typetree()
            need(not read_only and empty['m_MuscleClipSize']==0 and not empty['m_Events']
                 and not empty['m_HasGenericRootTransform'] and not empty['m_HasMotionFloatCurves']
                 and not any(empty['m_ClipBindingConstant'].values())
                 and not any(v for k,v in empty.items() if k.endswith('Curves')),
                 '身体轨道含独立的录制动作')
        need(1<=len(r['m_Clips'])<=32,'缺少独立身体片段')
        pieces=sorted(r['m_Clips'],key=lambda v:v['m_Start'])
        crossfade=CROSSFADE.get((model,slot))
        if crossfade:
            need(not read_only and (self.digest,timeline,tid)==crossfade,
                 '交叠片段只支持已核对的目标硬币，不能作为来源')
            _check_edges(pieces)
        if r['m_Children']:
            need(len(pieces)==2 and pieces[0]['m_Recordable'] and not pieces[1]['m_Recordable']
                 and pieces[0]['m_Start']==0 and not read_only,'附加层的保留窗口变化')
            record=self.objects[local(self.trees[local(pieces[0]['m_Asset'])]['m_Clip'])]
            need(record.type.name=='AnimationClip','附加层起手录制类型变化')
            tree=record.read_typetree()
            links=tree['m_ClipBindingConstant']['genericBindings']
            need(not tree['m_Events'] and len(links)==3 and
                 {(v['attribute'],v['customType'],v['isPPtrCurve']) for v in links}==
                 {(0,23,1),(4197328169,0,0),(2368279999,0,0)}
                 and all(v['typeID']==212 and v['path']==self._rig(model)[0] and not v['isIntCurve']
                         and not v.get('isSerializeReferenceCurve') and v['script']==dict(m_FileID=0,m_PathID=0)
                         for v in links),'叠加层起手录制不符')
            protected=frozenset({0})
        else:protected=self._protected(tid,pieces)
        need(not (crossfade and protected),'交叠窗口不能跨越保留动作')
        need(not (protected and read_only),'含闪避、防御或录制片段的动作不能作为来源')
        first=next(c for j,c in enumerate(pieces) if j not in protected)
        play=self.trees[local(first['m_Asset'])]
        end=None
        previous=None
        path=self._rig(model)[0]
        checked=set()
        layouts=set()
        for j,c in enumerate(pieces):
            need(local(c['m_ParentTrack'])==tid and not c['m_AnimationCurves']['m_PathID']
                 and not c['m_ExposedParameterNames'] and (not c['m_Recordable'] or j in protected or
                       (tid==725813194840215956 and model=='11115_Outis_Middle_FatherAppearance'
                        and not read_only and len(pieces)==1 and c['m_Recordable']==1)),'动作存在额外曲线或绑定不符')
            need(all(math.isfinite(c[k]) and c[k]>=0 for k in ('m_Start','m_Duration','m_ClipIn','m_TimeScale'))
                 and c['m_Duration']>0 and c['m_TimeScale']>0,'动画区间无效')
            if previous is not None:
                gap=c['m_Start']-end
                if not crossfade and abs(gap)>=1e-7:
                    need((not read_only or allow_holds) and gap>0 and previous['m_PostExtrapolationMode']==1
                         and abs(previous['m_PostExtrapolationTime']-gap)<1e-7
                         and c['m_PreExtrapolationTime']==0,'身体片段重叠或中间留空，无法确认停顿')
            end=c['m_Start']+c['m_Duration']
            previous=c
            node=self.trees[local(c['m_Asset'])]
            if c['m_Recordable'] and j in protected:continue
            need(binding(node)==binding(play) and (not read_only or node['m_Clip']==play['m_Clip']),
                 '同一币使用多种来源动画或绑定，不直接拼接')
            key=local(node['m_Clip'])
            if key in checked:continue
            checked.add(key)
            clip=self.objects[key]
            need(clip.type.name=='AnimationClip','动作没有可验证的动画')
            asset=clip.read_typetree()
            need(not asset.get('m_Events'),'身体动画含事件，不能直接切换')
            links=asset['m_ClipBindingConstant']['genericBindings']
            direct=any(x['path']==path and x['typeID']==212 and x['isPPtrCurve'] and x['attribute']==0 for x in links)
            layouts.add(None if direct else self._layer_layout(model,links))
        need(len(layouts)==1,'身体分层不一致')
        layout=layouts.pop()
        if layout:
            locked=set(protected)
            for j,c in enumerate(pieces):
                obj=self.objects[local(self.trees[local(c['m_Asset'])]['m_Clip'])]
                name=obj.read_typetree()['m_Name']
                if re.search(r'_(?:Move|Default|Guard|Evade|Hit|Damaged?|Hurt)(?:_|$)',name,re.I):
                    locked.add(j)
                elif tid==725813194840215956 and model=='11115_Outis_Middle_FatherAppearance':
                    need(not read_only and len(pieces)==1 and obj.path_id==8964656051257086356 and name=='Recorded',
                         '特殊录制身体片段已变化')
                else:need(re.fullmatch(r'.+_S[0-9]+',name,re.I),'多层身体非攻击片段不明确')
            need(len(locked)<len(pieces) and not (locked and read_only),'含保留动作的分层片段不能作为来源')
            protected=frozenset(locked)
            first=next(c for j,c in enumerate(pieces) if j not in protected)
            play=self.trees[local(first['m_Asset'])]
            self.layouts[tid]=layout
        if protected:self.preserved[tid]=protected
        return tid,r,first,play

    def _layer_layout(self,model,bindings):
        """Only complete sprite stacks rooted below the stock body renderer."""
        import zlib
        def read(ref):
            return self.objects[local(ref)].read_typetree()
        def transform(go):
            ids=[local(c['component']) for c in go['m_Component']]
            ts=[i for i in ids if self.objects[i].type.name=='Transform']
            need(len(ts)==1,'身体节点层级不唯一')
            return ts[0]
        if model not in self.layer_paths:
            app=self.apps[model][0]
            root=transform(read(read(app['_anim'])['m_GameObject']))
            body=local(read(app['sprenderer_charactermotion'])['m_GameObject'])
            seen=set()
            paths={}
            names={}
            duplicates=set()
            body_paths=set()
            def visit(tid,prefix,inside,depth):
                need(depth<=48 and len(seen)<4096 and tid not in seen,'身体层级无效')
                seen.add(tid)
                tr=self.objects[tid].read_typetree()
                go=read(tr['m_GameObject'])
                need(transform(go)==tid,'身体节点引用不符')
                name=go['m_Name']
                need('/' not in name and name,'身体节点路径不明确')
                path=prefix+'/'+name if depth>1 else name
                digest=zlib.crc32(path.encode())
                # Repeated effect nodes outside the body do not participate in
                # sprite bindings. Reject any collision involving the body.
                if inside or local(tr['m_GameObject'])==body:
                    body_paths.add(path)
                if digest in names:
                    need(names[digest]==path,'身体节点路径哈希冲突')
                    duplicates.add(path)
                names[digest]=path
                renderers=[local(c['component']) for c in go['m_Component']
                           if self.objects[local(c['component'])].type.name=='SpriteRenderer']
                paths[digest]=inside and len(renderers)==1 and local(self.objects[renderers[0]].read_typetree()['m_GameObject'])==local(tr['m_GameObject'])
                for child in tr['m_Children']:
                    need(local(read(child)['m_Father'])==tid,'身体节点父级变化')
                    visit(local(child),path,inside or local(tr['m_GameObject'])==body,depth+1)
            for child in self.objects[root].read_typetree()['m_Children']:
                need(local(read(child)['m_Father'])==root,'身体节点根引用不符')
                visit(local(child),'',False,1)
            for path in body_paths:
                while path:
                    need(path not in duplicates,'身体节点路径重复')
                    path=path.rpartition('/')[0]
            self.layer_paths[model]={k for k,v in paths.items() if v}
        expected={(4,1,0,0),(4,4,4,0),(4,3,0,0),(212,3762991556,26,0),(212,0,23,1)}
        groups={}
        for v in bindings:
            need(v['path'] in self.layer_paths[model] and not v.get('isSerializeReferenceCurve')
                 and v['script']=={'m_FileID':0,'m_PathID':0},'动画含身体分层以外的绑定')
            groups.setdefault(v['path'],set()).add((v['typeID'],v['attribute'],v['customType'],v['isPPtrCurve']))
        need(len(groups)>=2 and len(bindings)==len(groups)*len(expected) and
             all(row==expected for row in groups.values()),'身体分层动画通道不完整')
        return (model,frozenset(groups))

    def _rig(self,model):
        from types import SimpleNamespace
        from sprite_facing import body_rig
        app=self.apps[model][0]
        def read(p):
            node=self.objects[p].read_typetree()
            if 'm_LocalScale' in node:
                y=node['m_LocalScale']['y']
                need(math.isfinite(y) and y>0,'身体层级含竖直翻转或无效缩放')
            return node
        if app['_anim']==transfer.ref(0):
            from coin_rig import root_anim
            app=dict(app,_anim=transfer.ref(root_anim(transfer.stock(self,model))))
        rig=body_rig(SimpleNamespace(app=app,objects=self.objects,tree=read))
        renderer=read(local(app['sprenderer_charactermotion']))
        need(not renderer.get('m_FlipY') and renderer.get('m_DrawMode')==0,'此身体渲染方式不支持借用')
        return rig

    def _rig_scale(self,model):
        """Product of local scales from the prefab root to the body renderer."""
        from types import SimpleNamespace
        from sprite_facing import body_rig_scale
        app=self.apps[model][0]
        def read(p):
            node=self.objects[p].read_typetree()
            if 'm_LocalScale' in node:
                y=node['m_LocalScale']['y']
                need(math.isfinite(y) and y>0,'身体层级含竖直翻转或无效缩放')
            return node
        return body_rig_scale(SimpleNamespace(app=app,objects=self.objects,tree=read))

    def preload(self):
        indices=[o for o in self.objects.values() if o.type.name=='AssetBundle']
        need(len(indices)==1,'无法确定图集依赖目录')
        obj=indices[0]
        old=obj.read_typetree()
        raw=obj.get_raw_data()
        need(obj.save_typetree(old)==raw,'外观依赖目录不能无损读写')
        tree=deepcopy(old)
        table=old['m_PreloadTable']
        extra_scripts=getattr(self,'extra_scripts',{})
        for root in sorted(set(self.extra)|set(extra_scripts)):
            paths=self.extra.get(root,set())
            scripts=extra_scripts.get(root,set())
            matches=[(k,x) for k,x in tree['m_Container'] if x['asset']==dict(m_FileID=0,m_PathID=root)]
            need(matches and len({(x['preloadIndex'],x['preloadSize']) for _,x in matches})==1,
                 '外观模型没有唯一的预加载入口')
            row=matches[0][1]
            keys={k for k,_ in matches}
            start,count=row['preloadIndex'],row['preloadSize']
            need(0<=start and 0<count<=len(table)-start,'预加载范围不符')
            original=table[start:start+count]
            present={(p['m_FileID'],p['m_PathID']) for p in original}
            head=[]
            if scripts:
                ext_count=len(self.env.assets[0].externals)
                state=getattr(self,'_fx_new_type_state',None)
                if state and state.get('externals'):
                    ext_count+=len(state['externals'])
                imports=getattr(self,'imports',{})
                for fid,spid in sorted(scripts):
                    need(isinstance(fid,int) and not isinstance(fid,bool)
                         and isinstance(spid,int) and not isinstance(spid,bool)
                         and fid>=0 and spid!=0,'预加载脚本引用无效')
                    if fid:
                        need(1<=fid<=ext_count,'预加载脚本外部索引越界')
                    else:
                        need(spid in self.objects or spid in imports,'预加载脚本对象未登记')
                    if (fid,spid) not in present:
                        head.append(dict(m_FileID=fid,m_PathID=spid))
                        present.add((fid,spid))
            missing=paths-{p['m_PathID'] for p in original if not p['m_FileID']}-{p['m_PathID'] for p in head if not p['m_FileID']}
            extra=[]
            for x in table:
                if not x['m_FileID'] and x['m_PathID'] in missing:
                    extra.append(x)
                    missing.remove(x['m_PathID'])
            for pid in sorted(missing.intersection(getattr(self,'imports',{}))):
                extra.append(transfer.ref(pid))
                missing.remove(pid)
            need(not missing,'借用动作的依赖未在原包登记')
            if head or extra:
                new_start=len(tree['m_PreloadTable'])
                new_size=len(head)+count+len(extra)
                for k,sibling in tree['m_Container']:
                    if k in keys and (sibling['preloadIndex'],sibling['preloadSize'])==(start,count):
                        sibling.update(preloadIndex=new_start,preloadSize=new_size)
                tree['m_PreloadTable'].extend(head+original+extra)
        if tree!=old:
            yield f'{self.family}/{obj.path_id}.{obj.type_id}',obj.save_typetree(tree)

    def _keep_binding(self,original,take,body,donor):
        # Keep the target's playable. Only redirect its clip pointer. Never change
        # a shared playable or one selected as another coin's source.
        p,q=binding(body),binding(donor)
        need(len(original)==len(take)==1 and p.get('m_ApplyFootIK') in (0,1)
             and q.get('m_ApplyFootIK') in (0,1) and dict(p,m_ApplyFootIK=q['m_ApplyFootIK'])==q,
             '两段动画的绑定参数不一致')
        ref=original[0]['m_Asset']
        pid=local(ref)
        count=sum(row.get('m_Asset')==ref for t in self.trees.values()
                  for row in t.get('m_Clips',[]) or [] if isinstance(row,dict))
        need(count==1 and pid not in self.redirected and pid not in self.donors,
             '目标动画绑定已被其他硬币使用')
        need(body['m_Clip']!=donor['m_Clip'],'原动作与所选动作一致')
        obj=self.objects[pid]
        raw=obj.get_raw_data()
        need(obj.save_typetree(body)==raw,'动作绑定不能无损往返')
        data=obj.save_typetree(dict(body,m_Clip=donor['m_Clip']))
        need(len(data)==len(raw) and data!=raw,'动作绑定写入不完整')
        self.redirected.add(pid)
        return f'{self.family}/{pid}.{obj.type_id}',data

    @staticmethod
    def _continuous_take(take):
        # get() has already checked that these playables sample a single clip
        # with identical bindings. Held time belongs to the destination.
        start=take[0]['m_ClipIn']
        rate=take[0]['m_TimeScale']
        elapsed=0.0
        for part in take:
            need(rate==part['m_TimeScale'] and abs(part['m_ClipIn']-start-rate*elapsed)<1e-7,
                 '来源动作有跳帧或变速，无法保留本币的停顿')
            elapsed+=part['m_Duration']
        return [dict(take[0],m_Duration=elapsed)]

    @staticmethod
    def _preserved_seam(parts,pos,key):
        # Only for destination cuts whose times and blend fields are copied verbatim.
        # Adjacent edges must report the very same rounding-sized overlap.
        part=parts[pos]
        value=part[key]
        if value<=0:return True
        if key=='m_BlendInDuration':pos-=1
        if pos<0 or pos+1>=len(parts):return False
        left,right=parts[pos:pos+2]
        stop=left['m_Start']+left['m_Duration']
        return (math.isfinite(stop) and 0<value<=min(5*math.ulp(stop),1e-12)
                and left['m_BlendOutDuration']==right['m_BlendInDuration']==value
                and stop-right['m_Start']==value)

    def redirect(self,dest,src):
        tid,r,c,body=dest
        _,_,s,donor=src
        new=deepcopy(r)
        take=sorted(src[1]['m_Clips'],key=lambda x:x['m_Start'])
        original=sorted(r['m_Clips'],key=lambda x:x['m_Start'])
        protected=self.preserved.get(tid,())
        need(src[0] not in self.preserved,'复合轨道不能作为动作来源')
        keep=binding(body)!=binding(donor)
        if tid==_RECORD_BODY and self.layouts.get(tid,('',))[0]=='11115_Outis_Middle_FatherAppearance':
            need(not protected and self.layouts.get(src[0])==self.layouts[tid] and
                 binding(body).get('m_RemoveStartOffset')==0 and
                 all(dict(binding(body),m_RemoveStartOffset=1)==binding(self.trees[local(x['m_Asset'])])
                     for x in take),'特殊演出要求同形态、同骨架的身体片段')
            ids={local(c['m_Asset']) for c in take+original}
            need(ids.isdisjoint(self.redirected),'特殊演出使用的动画绑定已改变')
            new=_record_window(r,src[0],src[1])
            self.donors.update(ids)
            return self._write_track(tid,r,new)
        if tid in self.layouts or src[0] in self.layouts:
            need(self.layouts.get(tid)==self.layouts.get(src[0]) and not keep,'分层动画仅支持同模型同层级的直接片段')
        blend=_blended(self.digest,tid)
        if tid==_WINDOW_BODY:
            need(not keep and not protected,'攻击区间的身体绑定不一致')
            new=_project_window(r,src[1],_window_bounds(self))
        if blend:
            need(not keep,'交叠动作的身体绑定不一致')
            new=_project_crossfade(r,src[1])
        records=[]
        if keep:records.append(self._keep_binding(original,take,body,donor))
        else:
            ids={local(x['m_Asset']) for x in take}
            need(ids.isdisjoint(self.redirected),'来源动画绑定正在被其他硬币修改')
            self.donors.update(ids)
        if tid in _cut_set(self.digest):
            need(not keep and not protected and src[0] in _cut_set(self.digest) and tid!=src[0],'请选择同一形态的其他攻击硬币')
            return self._write_track(tid,r,_project_cuts(r,src[1]))
        if blend or tid==_WINDOW_BODY:return self._write_track(tid,r,new)
        held=any(right['m_Start']-left['m_Start']-left['m_Duration']>=1e-7
                 for left,right in zip(original,original[1:]))
        seam=any(p[k]>0 for p in original for k in ('m_BlendInDuration','m_BlendOutDuration'))
        if len(original)>1 or len(take)>1:
            for parts in (original,take):
                for i,x in enumerate(parts):
                    preserve=parts is original and (held or protected or seam)
                    # An authored ease inside a held body window. The destination
                    # is copied clip by clip, including easing and extrapolation.
                    ease=(preserve and held and tid==1862282833421365610 and len(parts)==9 and i==2
                          and self.digest==a.UNIFORM_TRACKS['10115']['g9']['digest'] and x['m_EaseInDuration']==0.001407027244567871
                          and x['m_EaseOutDuration']==0 and x['m_Duration']>x['m_EaseInDuration'])
                    need((ease or all(x[k]<=0 for k in ('m_EaseInDuration','m_EaseOutDuration')))
                         and all(self._preserved_seam(parts,i,k) if preserve else x[k]<=0
                                 for k in ('m_BlendInDuration','m_BlendOutDuration'))
                         and x['m_PostExtrapolationMode']==1
                         and (x['m_PreExtrapolationMode']==1 or
                              (preserve and r['m_Children'] and i==1 and protected=={0}
                               and x['m_PreExtrapolationMode']==0 and not x['m_PreExtrapolationTime']) or
                              (preserve and i==0 and i in protected and x['m_Recordable']
                               and x['m_PreExtrapolationMode']==0)),
                         '身体片段有混合或循环，不能直接重排')
        # Project the donor's ordered cut points onto the existing body window.
        # Preserve its source trims (including intentional jumps), never the donor's signals.
        out_start=c['m_Start']
        out_duration=sum(x['m_Duration'] for j,x in enumerate(original) if j not in protected)
        in_duration=sum(x['m_Duration'] for x in take)
        if any(right['m_Start']-left['m_Start']-left['m_Duration']>=1e-7
               for left,right in zip(take,take[1:])):
            need(not keep,'带停顿的来源动作需要相同的身体绑定')
            try:
                take=self._continuous_take(take)
            except ValueError:
                # A local donor can intentionally skip or replay frames between holds.
                # Keep the existing continuous path and all protected windows intact.
                need(tid!=src[0],'请选择另一段动作')
                projected=_protected_cuts(r,src[1],protected) if protected or seam else _project_cuts(r,src[1])
                def samples(track):
                    return [(self.trees[local(p['m_Asset'])]['m_Clip'],p['m_Start'],p['m_Duration'],
                             p['m_ClipIn'],p['m_TimeScale']) for p in sorted(track['m_Clips'],key=lambda p:p['m_Start'])]
                before,after=samples(r),samples(projected)
                need(len(before)!=len(after) or any(x[0]!=y[0] or any(abs(i-j)>1e-7 for i,j in zip(x[1:],y[1:]))
                     for x,y in zip(before,after)),'所选片段与本币的实际取样相同')
                return self._write_track(tid,r,projected)
        cursor=out_start
        chunks=[]
        if seam and not held and not protected:
            need(len(original)>1 and not keep,'无法保留原有片段交叠')
            if len(take)>1:
                return self._write_track(tid,r,_protected_cuts(r,src[1],()))
        if held or protected or seam:
            # Retain every authored target window, including its held endpoints.
            need(len(take)==1,'有停顿的目标请选单段来源动作')
            scale=s['m_TimeScale']*in_duration/out_duration
            need(0.05<=scale<=20,'动作倍率超出范围')
            offset=s['m_ClipIn']
            for j,part in enumerate(original):
                if j in protected:
                    chunks.append(deepcopy(part))
                    continue
                chunks.append(dict(deepcopy(part),m_Asset=deepcopy(s['m_Asset']),
                                   m_ClipIn=offset,m_TimeScale=scale))
                offset+=part['m_Duration']*scale
            take=[]
        for j,part in enumerate(take):
            out=deepcopy(c)
            last=j+1==len(take)
            duration=(out_duration if len(take)==1 else
                      out_start+out_duration-cursor if last else part['m_Duration']*out_duration/in_duration)
            need(math.isfinite(duration) and duration>0,'身体帧段长度无效')
            out.update(m_Start=cursor,m_Duration=duration,m_Asset=deepcopy(c['m_Asset'] if keep else part['m_Asset']),
                       m_ClipIn=part['m_ClipIn'],m_TimeScale=part['m_TimeScale']*part['m_Duration']/duration)
            if j:out['m_PreExtrapolationTime']=0.0
            out['m_PostExtrapolationTime']=original[-1]['m_PostExtrapolationTime'] if last else 0.0
            need(0.05<=out['m_TimeScale']<=20,'动作倍率超出范围')
            chunks.append(out)
            cursor+=duration
        blade=self.digest==a.MOTION_MIRRORS['10512'][1] and any(tid==v[0] for v in self._blade_timelines.values())
        if protected or seam or (tid in self.layouts and held):
            need(len(chunks)==len(original),'分层动作窗口数量已变化')
            by_original={id(part):update for part,update in zip(original,chunks)}
            chunks=[by_original[id(part)] for part in r['m_Clips']]
        elif blade or (self.digest==a.UNIFORM_TRACKS['10115']['g9']['digest'] and tid in (-3043627642500162601, 7907891975412499828, 1862282833421365610)):
            # The authored array is not necessarily ordered by time. Preserve
            # original serialized indices after projecting in chronological order.
            need(held and len(chunks)==len(original),'共用演出的停顿或片段数已变化')
            by_original={id(part):update for part,update in zip(original,chunks)}
            chunks=[by_original[id(part)]for part in r['m_Clips']]
        new['m_Clips']=chunks
        if keep and new==r:return records
        return [*self._write_track(tid,r,new),*records]

    def branch_views(self,owner,sid):
        # Last two timelines form one explicit edit. Neither is a fourth coin.
        group=a.BRANCHES[owner]['groups'][sid]
        views=[self.target(owner,1,key) for key,_,_,_ in group['tracks'][2:]]
        need(len(views)==2 and views[0][0]!=views[1][0],'末两段的身体轨道不独立')
        return views

    def branch_projection(self,views,donor):
        need(donor[0] not in self.layouts and all(v[0] not in self.layouts for v in views),'分层动画不能跨分支投放')
        take=sorted(donor[1]['m_Clips'],key=lambda p:p['m_Start'])
        need(donor[0] not in self.preserved and all(
             all(p[k]<=0 for k in ('m_EaseInDuration','m_EaseOutDuration','m_BlendInDuration','m_BlendOutDuration'))
             and p['m_PreExtrapolationMode']==p['m_PostExtrapolationMode']==1 for p in take),
             '末两段仅可借用连续、无混合的身体动作')
        sample=self._continuous_take(take)[0]
        result={}
        for tid,tree,_,body in views:
            need(binding(body)==binding(donor[3]),'末两段的身体绑定与来源不一致')
            clips=tree['m_Clips']
            order=sorted(range(len(clips)),key=lambda i:clips[i]['m_Start'])
            keep=self.preserved.get(tid,())
            duration=sum(clips[i]['m_Duration'] for j,i in enumerate(order) if j not in keep)
            scale=sample['m_TimeScale']*sample['m_Duration']/duration
            need(.05<=scale<=20,'末段动作倍率超出范围')
            # Do not redistribute holds, reorder clips, or overwrite evade and hit windows.
            changed=list(clips)
            offset=sample['m_ClipIn']
            for j,i in enumerate(order):
                if j in keep:continue
                piece=clips[i]
                need(all(piece[k]<=0 for k in ('m_EaseInDuration','m_EaseOutDuration','m_BlendInDuration','m_BlendOutDuration'))
                     and piece['m_PreExtrapolationMode']==piece['m_PostExtrapolationMode']==1,
                     '末段含未核对的过渡')
                changed[i]=dict(piece,m_Asset=sample['m_Asset'],m_ClipIn=offset,m_TimeScale=scale)
                offset+=piece['m_Duration']*scale
            result[tid]=dict(tree,m_Clips=changed)
            need(result[tid]!=tree,'末段与选中动作相同')
        return result

    def inspect_branches(self,owner,sid):
        views=self.branch_views(owner,sid)
        actual={tid:self.applied.get(tid,stock) for tid,stock,_,_ in views}
        for track in actual.values():
            need(all(local(c['m_Asset']) not in self.applied for c in track['m_Clips']),
                 '末段的动画绑定已改变')
        if not any(tid in self.applied for tid in actual):
            return dict(label='原动作',choice=None,known=True)
        need(all(tid in self.applied for tid in actual),'末两段投放不完整')
        model=a.BRANCHES[owner]['model']
        matched=[]
        for slot in a.BRANCH_CHOICES[sid]:
            try:
                donor=self.get(model,slot,a.options(owner,1)[slot][0],read_only=True,allow_holds=True)
                expected=self.branch_projection(views,donor)
            except ValueError:continue
            if expected==actual:matched.append(slot)
        need(len(matched)==1,'末两段来源不一致或无法唯一确认')
        slot=matched[0]
        for entry in a.group_skills(owner,1).values():
            if slot in entry['slots']:
                pos=entry['slots'].index(slot)+1
                label=entry['name']+' · 第 '+str(pos)+(' 币' if entry['kind']=='skill' else ' 段')
                return dict(label=label+' · 末两段同步',choice=slot,known=True,identity=owner)
        raise ValueError('末两段来源标签缺失')

    def _write_track(self,tid,r,new):
        need(new!=r,'原动作与所选动作一致')
        obj=self.objects[tid]
        raw=obj.get_raw_data()
        need(obj.save_typetree(r)==raw,'轨道不能无损往返')
        encoded=obj.save_typetree(new)
        need(encoded and encoded!=raw and (len(r['m_Clips'])!=len(new['m_Clips']) or len(encoded)==len(raw)),'轨道写入不完整')
        return [(f'{self.family}/{tid}.{obj.type_id}',encoded)]

_FOURTH_SKILLS={'1111505':(11,2),'1111506':(12,5),'1111507':(13,5),'1111509':(24,1)}
def _fourth(identity,stage,skill):
    return identity=='11115' and stage==4 and skill in _FOURTH_SKILLS

def _guard_form(identity,stage,skill):
    from guard_bridge import FORM_GUARDS
    return FORM_GUARDS.get((identity,stage,skill))

def _same_guard_rows(source,model,detail,ids,positions):
    # Keep the serialized object and every physical reference intact.
    # Only this guard's resolver sees the de-duplicated logical view.
    app,=source.apps[model]
    rows=app['motionList']
    hits=tuple(i for i,r in enumerate(rows) if r['_motiondetail']==detail)
    need(hits==positions and len(hits)==2 and rows[hits[0]]==rows[hits[1]]
         and tuple(local(p) for p in rows[hits[0]]['timelineAssets'])==ids
         and len(set(ids))==len(ids) and all(source.refs[t]==2 for t in ids),
         '重复守备记录或引用归属有变化')
    index=hits[1]
    source.apps={**source.apps,model:[dict(app,motionList=rows[:index]+rows[index+1:])]}
    source.refs=source.refs.copy()
    source.refs.subtract(ids)

def _check_form(source,identity,stage,skill):
    model,form=a.index()['phases'][identity][stage-1]
    route=a.form_routes(identity,stage).get(skill)
    if _fourth(identity,stage,skill):
        import phase_bindings as pb
        detail,count=_FOURTH_SKILLS[skill]
        need(pb.shared(identity) and model in pb.MODELS and source.digest==pb.MODELS[model][0]
             and len(source.apps[model])==1,'共享模型或形态已变化')
        entry=pb.template_map(model,source.apps[model][0],source.objects)[detail]
        seq=a.group_skills(identity,stage)[skill]['slots']
        need(seq==[str(detail)+'/'+str(i) for i in range(count)] and
             len(entry['timelineAssets'])==count and all(
             source.trees[local(t)]['m_Name']==a.options(identity,stage)[key][0]
             and '_Phase4_' in a.options(identity,stage)[key][0] for key,t in zip(seq,entry['timelineAssets'])),
             '共享形态技能或片段已变化')
        return
    guard=_guard_form(identity,stage,skill)
    if guard:
        import guard_bridge
        binding=guard_bridge.table_binding(identity,stage,skill)
        sid,expected,digest,ids,tracks=guard
        need(binding and binding[1]==int(sid) and model==expected and source.digest==digest
             and len(source.apps.get(model,()))==1,'当前守备形态或技能版本不符')
        slots=a.group_skills(identity,stage)[skill]['slots']
        duplicate=guard_bridge.DUPLICATE_ROWS.get((identity,stage,skill))
        if duplicate:
            _same_guard_rows(source,model,binding[4],ids,duplicate)
        if (identity,stage,skill) in guard_bridge.DUEL_PEERS:
            import split_slots
            need(len(slots)==1,'拼点共用守备币序失效')
            split_slots.prepare(source,identity,skill,1)
            return
        rows=[r for r in source.apps[model][0]['motionList'] if r['_motiondetail']==binding[4]]
        need(len(rows)==1 and tuple(local(v) for v in rows[0]['timelineAssets'])==ids
             and all(source.refs[tid]==1 for tid in ids),'守备形态引用或顺序发生变化')
        options=a.options(identity,stage)
        need(tuple(source.get(model,x,options[x][0])[0] for x in slots)==tracks,'守备形态身体轨道不符')
        return
    if not form and not route:return
    need(route and a.FORM_ROUTES[model]['digest']==source.digest,'特殊形态模型或资源版本尚未核对')
    if 'prelude' in route:
        d=int(route['slots'][0].split('/')[0])
        heads=[r['timelineAssets'] for r in source.apps[model][0]['motionList'] if r['_motiondetail']==d]
        need(len(heads)==1 and len(heads[0])==1+len(route['slots']) and
             local(heads[0][0])==route['prelude'],'准备动作或攻击段数已变化')
    tracks=[source.get(model,key,title)[0] for key,title in zip(route['slots'],route['timelines'])]
    need(tracks==route['tracks'] and len(set(tracks))==len(route['slots']),'形态身体轨道已变化')

def inspect_skill(identity,stage,skill,retire):
    """Resolve the delivered clip from stock records. No account, pool or save reads."""
    need(type(identity) is str and identity in a.index()['phases'] and type(stage) is int
         and 1<=stage<=len(a.index()['phases'][identity]),'外观形态无效')
    groups=a.group_skills(identity,stage)
    need(type(skill) is str and skill in groups,'技能不属于当前外观')
    model,form=a.index()['phases'][identity][stage-1]
    if form:need(_fourth(identity,stage,skill) or skill in a.form_routes(identity,stage) or _guard_form(identity,stage,skill),'特殊形态尚不能单独核对')
    s=Source(model,retire=retire)
    _check_form(s,identity,stage,skill)
    need(s.active and (s.applied or s.split_applied),'当前外观包没有可核对的逐币投放')
    def cuts(t):return sorted(t['m_Clips'],key=lambda x:x['m_Start'])
    def imported_choice(track):
        imported={s.applied.get(local(c['m_Asset']),{}).get('m_Name','') for c in cuts(track)}
        imported={v[len(transfer.PREFIX):] for v in imported if v.startswith(transfer.PREFIX)}
        if not track['m_Clips'] and track.get('m_InfiniteClip'):
            name=s.applied.get(track['m_InfiniteClip']['m_PathID'],{}).get('m_Name','')
            if name.startswith(transfer.WINDOW_PREFIX):imported.add(name[len(transfer.WINDOW_PREFIX):])
        if len(imported)==1:
            key,=imported
            peer,_,_=a.unpack_choice(identity,stage,key)
            return dict(label='跨外观 · '+key.split('|')[-1],choice=key,known=True,identity=peer)
    def imported_pair(views):
        picks=[imported_choice(s.applied.get(tid,stock)) for tid,stock,*_ in views]
        if any(picks):
            need(all(p==picks[0] for p in picks),'双轨投放来源不一致')
            for tid,stock,*_ in views:
                parts=cuts(s.applied[tid])
                before=cuts(stock)
                need(len(parts)==len(before),'双轨片段数量不一致')
                cursor=0.
                for i,part in enumerate(parts):
                    old=before[i]
                    if i in s.preserved.get(tid,()):
                        need(part==old,'双轨保留区间发生变化')
                        continue
                    play=s.applied.get(local(part['m_Asset']),{})
                    need(play.get('m_Name')==transfer.PREFIX+picks[0]['choice'] and
                         part==dict(old,m_Asset=part['m_Asset'],m_ClipIn=cursor,m_TimeScale=1.),'双轨身体动作不完整')
                    cursor+=part['m_Duration']
            return picks[0]
    def trace(track,applied):
        out=[]
        for part in cuts(track):
            pid=local(part['m_Asset'])
            play=applied.get(pid,s.trees[pid])
            offset=part['m_ClipIn']
            scale=part['m_TimeScale']
            duration=part['m_Duration']
            need(all(math.isfinite(x) for x in (offset,scale,duration)) and scale>0 and duration>0,'动画取样异常')
            clip=local(play['m_Clip'])
            if out and out[-1][0]==clip and abs(out[-1][1]+out[-1][2]-offset)<1e-7:
                _,start,length=out.pop()
                out.append((clip,start,length+scale*duration))
            else:out.append((clip,offset,scale*duration))
        return out
    def match(left,right):
        return len(left)==len(right) and all(x==y and abs(i-j)<1e-7 and abs(t-u)<1e-7
               for (x,i,t),(y,j,u) in zip(left,right))
    def same_pointer(track,stock):
        actual=[p['m_Asset'] for p in cuts(track)]
        reference=[p['m_Asset'] for p in cuts(stock)]
        # A single source clip can span several held target windows. The trace
        # has already matched its clip, in-point and sampled length.
        pieces=cuts(stock)
        if any(y['m_Start']-x['m_Start']-x['m_Duration']>=1e-7 for x,y in zip(pieces,pieces[1:])):
            # A continuous source with authored holds is written using its
            # first playable only. Identical clips can belong to different skills.
            try:s._continuous_take(pieces)
            except ValueError:return False
            return all(ptr==reference[0] for ptr in actual)
        if len(reference)==1 and len(actual)>1:
            return all(ptr==reference[0] for ptr in actual)
        return actual==reference
    lookup=[]
    for peer in [identity]+a._battle_peers(identity)[stage-1]:
        for nth,(name,variant) in enumerate(a.index()['phases'][peer],1):
            if name not in s.apps or (variant and not form):continue
            if form and (peer,nth)!=(identity,stage):continue
            options=a.options(peer,nth)
            for entry in a.group_skills(peer,nth).values():
                for pos,slot in enumerate(entry['slots'],1):
                    try:
                        row=s.get(name,slot,options[slot][0],read_only=True,allow_holds=name==model and (not form or _fourth(identity,stage,skill)))
                        label=entry['name']+(' · 整招共用' if entry.get('whole') else ' · 第 '+str(pos)+(' 币' if entry['kind']=='skill' else ' 段'))
                        key=slot if (peer,nth)==(identity,stage) else peer+'|'+str(nth)+'|'+slot
                        lookup.append((row[1],trace(row[1],{}),key,label,peer,(peer,nth,row[0])))
                    except (ValueError,KeyError,IndexError):continue
    out=[]
    import coin_timeline
    fx_swaps=coin_timeline.applied_swaps(s,model)
    linked=a.track_links(identity,stage).get(skill,{})
    for pos,slot in enumerate(groups[skill]['slots']):
        try:
            if slot in fx_swaps:
                tokens=fx_swaps[slot]
                cross=[p for p in tokens if '|' in p]
                if cross:
                    need(len(cross)==1 and len(tokens)==1,'含特效动作来源不唯一')
                    token=cross[0]
                    peer,_,_=a.unpack_choice(identity,stage,token+a.FX_SUFFIX)
                    info=getattr(s,'fx_clones',{}).get(model,{}).get('swaps',{}).get(slot,{})
                    timeline=info.get('timeline_name') or token.split('|')[-1]
                    out.append(dict(label='跨外观 · '+timeline+'（含特效与语音）',
                                    choice=token+a.FX_SUFFIX,known=True,identity=peer,withFx=True))
                    continue
                picks=[p for p in tokens if p in a.options(identity,stage)]
                need(picks,'找不到含特效动作来源')
                labels=list(dict.fromkeys(row[3] for row in lookup if row[2] in picks and row[4]==identity))
                if not labels:
                    labels=[g['name']+' · 第 '+str(i)+' 币' for g in groups.values()
                            for i,v in enumerate(g['slots'],1) if v in picks]
                need(labels,'找不到含特效动作来源')
                if len(picks)==1:
                    out.append(dict(label=labels[0]+'（含特效）',choice=picks[0]+a.FX_SUFFIX,known=True,identity=identity,withFx=True))
                else:
                    out.append(dict(label='含特效 · '+' / '.join(labels),known=False,
                                    equivalent=[p+a.FX_SUFFIX for p in picks],identity=identity,withFx=True))
                continue
            import paired_tracks
            if paired_tracks.selected(s,identity,stage,skill,slot):
                out.append(paired_tracks.inspect(s,identity,slot))
                continue
            picks=s.split_applied.get((identity,stage,skill,pos))
            import split_slots
            if not picks and split_slots.pinned(identity,stage,slot):
                _,_,bodies,_=split_slots.window(s,identity,stage,slot)
                if not s.applied.keys() & set(bodies):
                    out.append(dict(label='原动作',choice=None,known=True))
                    continue
                if identity=='11116' and stage==1 and slot in split_slots.LINKED_ACTORS and any(
                        imported_choice(s.applied.get(k,s.trees[k])) for k in bodies):
                    out.append(imported_pair(split_slots.linked_views(s,slot)))
                    continue
                if (identity,stage,slot)==('10515',1,'9/2'):
                    choice=imported_pair(split_slots.dual_views(s,identity,stage,slot))
                    if choice:
                        out.append(choice)
                        continue
                if len(bodies)==1:
                    choice=imported_choice(s.applied[bodies[0]])
                    if choice:
                        out.append(choice)
                        continue
                picks=[]
                for token in a.options(identity,stage):
                    try:edited,plan=split_slots.project(s,identity,stage,slot,token)
                    except (ValueError,KeyError,IndexError):continue
                    if not plan and all(s.applied.get(k)==row for k,row in edited.items()):picks.append(token)
                need(picks,'动作已改，未找到匹配来源')
            if picks and len(picks)==1 and '|' in picks[0]:
                token=picks[0]
                peer,_,_=a.unpack_choice(identity,stage,token)
                out.append(dict(label='跨外观 · '+token.split('|')[-1],choice=token,known=True,identity=peer))
                continue
            if picks:
                labels=list(dict.fromkeys(row[3] for row in lookup if row[2] in picks))
                if not labels:
                    # Verified private animation copies have no events. Their stock
                    # sources are deliberately absent from the normal donor list.
                    labels=[g['name']+' · 第 '+str(i)+' 币' for g in groups.values()
                            for i,v in enumerate(g['slots'],1) if v in picks]
                need(labels,'找不到独立动作来源')
                if len(picks)==1:out.append(dict(label=labels[0],choice=picks[0],known=True,identity=identity))
                else:out.append(dict(label='共用动作 · '+' / '.join(labels),known=False,equivalent=picks,identity=identity))
                continue
            if a.paired_tail(identity,stage,skill,slot):
                views=s.branch_views(identity,skill)
                both=imported_pair(views)
                out.append(both or s.inspect_branches(identity,skill))
                continue
            title=a.options(identity,stage)[slot][0]
            primary=a.mirror_primary(identity,stage,slot)
            if (identity,stage,slot) in s.split_peers:
                tid,stock,*_=s.get(model,slot,title,shared=s.split_peers[identity,stage,slot])
            elif _fourth(identity,stage,skill) and slot in ('12/2','12/3','13/4'):
                import split_slots
                plan=split_slots.shared(s,identity,stage,skill,slot)
                tid,stock,*_=plan['dest']
                need(tid not in s.applied,'共用原轨道被修改')
            elif primary:
                tid,stock,*_=s.target(identity,stage,primary)
            elif pos in linked or groups[skill].get('whole') or a.motion_mirror(identity,stage,slot):
                tid,stock,*_=s.target(identity,stage,slot)
            else:
                try:tid,stock,*_=s.get(model,slot,title)
                except ValueError:tid,stock,*_=s.get(model,slot,title,read_only=True)
            track=s.applied.get(tid,stock)
            changed=tid in s.applied or any(local(p['m_Asset']) in s.applied for p in cuts(track))
            if not changed:
                out.append(dict(label='原动作',choice=None,known=True))
                continue
            choice=imported_choice(track)
            if choice:
                if tid==_WINDOW_BODY:
                    parts=cuts(track)
                    need(len(parts)==3 and parts[1]['m_TimeScale']==1 and parts[1]['m_ClipIn']==0
                         and local(parts[1]['m_Asset']) in s.applied and
                         _project_window(stock,dict(m_Clips=parts[1:2]),_window_bounds(s))==track,
                         '攻击窗口之外的演出发生变化')
                out.append(choice)
                continue
            protected=s.preserved.get(tid)
            if protected:
                delivered,original=cuts(track),cuts(stock)
                need(len(delivered)==len(original),'复合动作窗口数已变化')
                for j,(part,old) in enumerate(zip(delivered,original)):
                    if j in protected:
                        need(part==old and local(old['m_Asset']) not in s.applied,'保留的动作已变化')
                    else:
                        need(dict(part,**{k:old[k] for k in ('m_Asset','m_ClipIn','m_TimeScale')})==old,
                             '攻击动作的时间窗口已变化')
                track=dict(track,m_Clips=[p for j,p in enumerate(delivered) if j not in protected])
            if tid==_RECORD_BODY and _fourth(identity,stage,skill):
                exact=[]
                for candidate in lookup:
                    if candidate[5][:2]!=(identity,stage):continue
                    try:projection=_record_window(stock,candidate[5][2],candidate[0])
                    except ValueError:continue
                    if projection==track and all(local(p['m_Asset']) not in s.applied for p in cuts(track)):
                        exact.append(candidate)
                possible=exact
            elif tid==_WINDOW_BODY:
                bounds=_window_bounds(s)
                allowed=a.FORM_PAIRS[model][slot]
                exact=[]
                for candidate in lookup:
                    if candidate[5][:2]!=(identity,stage) or candidate[2] not in allowed:continue
                    try:projection=_project_window(stock,candidate[0],bounds)
                    except ValueError:continue
                    if projection==track and all(local(p['m_Asset']) not in s.applied for p in cuts(track)):
                        exact.append(candidate)
                possible=exact
            elif tid in _cut_set(s.digest):
                exact=[]
                for candidate in lookup:
                    if candidate[5][:2]!=(identity,stage) or candidate[5][2] not in _cut_set(s.digest) or candidate[5][2]==tid:continue
                    try:projection=_project_cuts(stock,candidate[0])
                    except ValueError:continue
                    if (projection==track or _old_held_copy(tid,stock,candidate,track)) and not any(local(x['m_Asset']) in s.applied for x in cuts(track)):
                        exact.append(candidate)
                possible=exact
            elif _blended(s.digest,tid):
                # A crossfade samples the same interval twice. Compare authored
                # windows in file order instead of summing overlapping samples.
                exact=[]
                for candidate in lookup:
                    if candidate[5][:2]!=(identity,stage):continue
                    try:projection=_project_crossfade(stock,candidate[0])
                    except ValueError:continue
                    if projection==track and all(local(p['m_Asset']) not in s.applied for p in cuts(track)):
                        exact.append(candidate)
                possible=exact
            else:
                actual=trace(track,s.applied)
                possible=[x for x in lookup if match(x[1],actual)]
                exact=[x for x in possible if same_pointer(track,x[0])]
                if not any(local(p['m_Asset']) in s.applied for p in cuts(track)):
                    for candidate in possible:
                        if candidate in exact or candidate[5][:2]!=(identity,stage) or candidate[5][2]==tid:continue
                        try:
                            if protected:
                                projected=_protected_cuts(stock,candidate[0],protected)
                                projected=dict(projected,m_Clips=[p for j,p in enumerate(cuts(projected)) if j not in protected])
                            elif any(p[k]>0 for p in cuts(stock) for k in ('m_BlendInDuration','m_BlendOutDuration')):
                                projected=_protected_cuts(stock,candidate[0],())
                            else:projected=_project_cuts(stock,candidate[0])
                        except ValueError:continue
                        if projected==track:exact.append(candidate)
            if exact:possible=exact
            by_key={key:(label,peer) for _,_,key,label,peer,_ in possible}
            if len(by_key)==1:
                key,(label,peer)=next(iter(by_key.items()))
                out.append(dict(label=label,choice=key,known=True,identity=peer))
            elif exact and len({x[5] for x in exact})==1:
                # Distinct source slots can reference one physical track. The
                # delivered bytes establish that track, never the original click.
                labels=list(dict.fromkeys(label for label,_ in by_key.values()))
                out.append(dict(label='共用动作 · '+' / '.join(labels),known=False,
                                equivalent=sorted(by_key),identity=exact[0][4]))
            else:out.append(dict(label='动作已改，来源待确认',known=False))
        except (ValueError,KeyError,IndexError):
            out.append(dict(label='无法单独核对',known=False))
    s.check()
    return out

def generate(store,uid,identity,revision,*,retire=None,shared_defense=None,shared_skills=None,branch_skills=None,window_skills=None,mirror_slots=None):
    with store.lock:
        rev,doc=a.read_copies(store.root/a.COPIES)
        item=doc['copies'].get(uid)
        need(revision==rev and item and item['identity']==identity,'副本已变化，请重新打开')
    owners=[]
    branches=[]
    windows=[]
    for key in sorted(item['rules']):
        stage,sid=key.split('|')
        if stage=='1' and sid in a.BRANCHES.get(identity,{}).get('groups',{}) and item['rules'][key][2]:
            branches.append(sid)
        spec=a.uniform_spec(identity,int(stage),sid)
        if spec and 'owners' in spec:owners.extend(spec['owners'])
        route=a.form_routes(identity,int(stage)).get(sid)
        if route and 'owners' in route:owners.extend(route['owners'])
        if a.group_skills(identity,int(stage))[sid].get('cutMotion') and any(item['rules'][key]):
            windows.append(sid)
        protected=a.ATTACK_WINDOWS.get((identity,int(stage),sid))
        if protected and item['rules'][key][protected[0]-1]:windows.append(sid)
        if route and route.get('windowSlot') and item['rules'][key][route['slots'].index(route['windowSlot'])]:
            windows.append(route['skill'])
    need(mirror_slots==(a.mirror_impacts(item) or None),'请重新确认独立替换的币位及保留的共用片段')
    need(window_skills==(windows or None),'投放前请确认仅替换连续演出的攻击区间')
    need(branch_skills==(branches or None),'应用前请确认第三币与第四段同步修改')
    need(shared_skills==(owners or None),'投放前请确认共用演出会影响两招')
    impact=a.defense_for_copy(item)
    need((not impact and shared_defense is None) or
         (impact and type(shared_defense)is str and shared_defense==impact['id']),
         '投放前请确认同动作编号的防御技能可能一同变化')
    committed=load_equipped(store,uid,identity)
    files,changes,sources=_resolve_tracks(item,retire,store=store)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for name,record in sorted(files.items()):
            if name.rsplit('/',1)[-1]==TYPE_META_NAME:
                z.writestr(zipfile.ZipInfo(name),record,compress_type=zipfile.ZIP_DEFLATED)
            else:
                z.writestr(zipfile.ZipInfo(name),lzma.compress(record,format=lzma.FORMAT_XZ,preset=2))
    for source in sources.values():source.check()
    with store.lock:
        need(a.read_copies(store.root/a.COPIES)[0]==rev,'生成期间副本已变')
    return buf.getvalue(),changes,sources,sha(committed.table)

def _physical_groups(item):
    """Require agreement across all aliases before opening any bundle."""
    identity=item['identity']
    import split_slots
    plan=[]
    paired=set()
    physical={}

    def register_dest(model,dest,selection,with_fx):
        key=(model,dest)
        if with_fx:
            same=(selection['identity'],selection['stage'])==(identity,stage)
            sig=('self',selection['slot']) if same else (
                'cross',selection['identity'],selection['stage'],selection['slot'])
            prior=physical.get(key)
            if prior is not None and (not prior[0] or prior[1]!=sig):
                need(False,'同一物理动作位置不能同时指定不同的动作或含特效来源')
            physical[key]=(True,sig)
        else:
            prior=physical.get(key)
            if prior is not None and prior[0]:
                need(False,'同一物理动作位置不能同时含特效与其他动作修改')
            else:
                physical.setdefault(key,(False,None))

    for key in sorted(item['rules']):
        stage,sid=key.split('|');stage=int(stage)
        model,form=a.index()['phases'][identity][stage-1]
        if form:need(_fourth(identity,stage,sid) or sid in a.form_routes(identity,stage) or _guard_form(identity,stage,sid),'特殊形态需要独立绑定')
        groups=a.group_skills(identity,stage)
        need(not groups[sid].get('endingOnly'),'额外收尾仅供预演，请在外观组还原该段再应用')
        usage=Counter(x for v in groups.values() for x in v['slots'])
        pair=a.paired_skills(identity,stage).get(sid)
        links=a.track_links(identity,stage).get(sid,{})
        aliased=a.aliased_slots(model)
        pin=a.uniform_spec(identity,stage,sid)
        if pin:
            need(a.uniform_choice(pin,item['rules'][key]),'本招只能统一修改所有身体片段')
        writes=[]
        for dest,selection in zip(groups[sid]['slots'],a.resolve_copy(item,stage,sid)):
            if selection['origin']!='choice':continue
            if selection.get('withFx'):
                if (selection['identity'],selection['stage'])!=(identity,stage):
                    need(not form and not a.form_routes(identity,stage).get(sid)
                         and not _fourth(identity,stage,sid) and not _guard_form(identity,stage,sid)
                         and not a.branch_locked(identity,stage,dest),
                         '特殊形态或复合演出暂不支持跨外观连同特效替换')
                else:
                    need(not form and selection['slot']!=dest,'连同特效替换仅支持本形态的其他动作')
                register_dest(model,dest,selection,True)
                writes.append((dest,selection))
                continue
            if dest in a.FORM_ROUTES.get(model,{}).get('retained',()):
                need(a.form_routes(identity,stage).get(sid,{}).get('windowSlot')==dest and
                     ((selection['identity'],selection['stage'])!=(identity,stage) or item['rules'][key][selection['coin']-1] in a.FORM_PAIRS[model][dest]),
                     '攻击区间请选核对通过的同形态动作')
            need(not a.unchanged_slice(identity,stage,dest,item['rules'][key][selection['coin']-1]),
                 '所选片段与本币身体动作相同，请重置或换段')
            if a.branch_locked(identity,stage,dest):
                need(a.paired_tail(identity,stage,sid,dest) and selection['coin']==3
                     and a.tail_choice(identity,stage,sid,item['rules'][key][2]),
                     '第三币请选末两段都可用的动作，第四段不能单独应用')
            mirror=a.motion_mirror(identity,stage,dest)
            if mirror:
                need((sid,selection['coin'])==(mirror[0],mirror[2]) and usage[dest]==1
                     and dest in aliased and ((selection['identity'],selection['stage'])!=(identity,stage)
                     or selection['slot'] not in mirror[3]),'请选择未共用的动作')
            else:
                need(dest not in aliased or split_slots.pinned(identity,stage,dest) or (_fourth(identity,stage,sid) and sid=='1111507' and dest=='13/4'),'同一段被多招使用，无法只改这枚硬币')
            pos=selection['coin']-1
            if pos in links:
                peer=links[pos]['peer']
                j=links[pos]['position']
                peer_key=str(stage)+'|'+peer
                other=groups[peer]['slots'][j]
                raw=item['rules'].get(peer_key,[None]*len(groups[peer]['slots']))
                picks=a.group_rule(identity,stage,peer,raw)
                # Preserve the original single write for synchronized copies.
                if links[pos].get('independent') and (identity=='10606' or picks[j]!=item['rules'][key][pos]):
                    need(usage[dest]==1,'该币没有独立位置')
                    need((selection['identity'],selection['stage'])!=(identity,stage) or selection['slot']!=other,'该片段与本币共用原动作，请重置或换段')
                    register_dest(model,dest,selection,False)
                    writes.append((dest,dict(selection,split_pair=True)))
                    continue
                need(picks[j] and picks[j]==item['rules'][key][pos],
                     '第 '+str(pos+1)+' 币与「'+groups[peer]['name']+'」第 '+str(j+1)+' 币共用，请同步为同一动作再应用')
                pair_id=(stage,tuple(sorted([dest,other])))
                if pair_id in paired:continue
                paired.add(pair_id)
            elif usage[dest]!=1:
                need(usage[dest]==2 and pair and pos in pair['positions'],'同一段被多招使用，无法只改这枚硬币')
                peer=pair['peer']
                other_key=str(stage)+'|'+peer
                picks=item['rules'].get(other_key)
                need(picks and len(picks)==len(groups[peer]['slots']) and picks[pos]==item['rules'][key][pos],
                     '第 '+str(pos+1)+' 币与「'+groups[peer]['name']+'」共用。请同步为同一动作再应用')
                if (stage,dest) in paired:continue
                paired.add((stage,dest))
            register_dest(model,dest,selection,False)
            writes.append((dest,selection))
        if writes:plan.append((stage,sid,model,form,writes))
    return plan

def _same_bundle(source,other):
    root,paths,exact=cd.candidates(other)
    need(exact and len(paths)==1 and root/paths[0][0]==source.path,
         '同包来源与当前缓存不符，请重新选择')
    need(paths[0][3]==source.digest,'同一资源包的内容已变化，请重新核对')

def _resolve_tracks(item,retire,*,trial_source=None,store=None):
    identity=item['identity']
    files={};sources={};changes=[];splits={};fx_picks={};fx_meta={};fx_clones={};fx_clone_meta={}
    for stage,sid,model,form,writes in _physical_groups(item):
        if model not in sources:
            if trial_source is None:
                # Two forms in one bundle must extend its preload table once.
                shared=next((v for v in sources.values() if model in v.apps),None)
                if shared is not None:_same_bundle(shared,model)
                sources[model]=shared if shared is not None else Source(model,retire=retire)
            else:
                from copy import copy
                need(model in trial_source.apps and not sources,'核对范围应为单一外观')
                trial=copy(trial_source)
                trial.redirected=set()
                trial.donors=set()
                trial.preserved={}
                trial.extra={}
                trial.extra_scripts={}
                trial.objects=trial_source.objects.copy()
                sources[model]=trial
        source=sources[model]
        _check_form(source,identity,stage,sid)
        for dest,selection in writes:
            if selection.get('withFx') and (selection['identity'],selection['stage'])==(identity,stage):
                import coin_timeline
                bucket=fx_picks.setdefault(model,{})
                need(dest not in bucket or bucket[dest]==selection['slot'],'同一动作位置不能指定不同的含特效来源')
                bucket[dest]=selection['slot']
                fx_meta.setdefault(model,[]).append((stage,sid,selection,a.options(identity,stage)[dest][0]))
                continue
            if selection.get('withFx'):
                need(trial_source is None,'连同特效替换不支持逐币核对模式')
                choice=selection['identity']+'|'+str(selection['stage'])+'|'+selection['slot']
                jobs=fx_clones.setdefault(model,[])
                prior=next((job for job in jobs if job['dest']==dest),None)
                if prior is not None:
                    need(prior['choice']==choice,'同一物理动作位置不能指定不同的含特效来源')
                else:
                    jobs.append(dict(
                        stage=stage, skill=sid, dest=dest, selection=selection,
                        target=a.options(identity,stage)[dest][0], choice=choice))
                fx_clone_meta.setdefault(model,[]).append(
                    (stage,sid,selection,a.options(identity,stage)[dest][0]))
                continue
            owner=selection['identity']
            mod=transfer.external(owner)
            other,variant=(owner,0) if mod else a.index()['phases'][owner][selection['stage']-1]
            target=a.options(identity,stage)[dest][0]
            # Even in a shared CAB, borrow body frames only. Other forms
            # can reuse the target prefab, so compare form as well as model.
            if mod or variant!=form or model!=other:
                shared=not mod and other in source.apps
                if trial_source is not None:
                    need(shared,'同包外观不在当前缓存中')
                    if other not in trial_source.checked_models:
                        _same_bundle(trial_source,other)
                        trial_source.checked_models.add(other)
                elif shared:_same_bundle(source,other)
                import split_slots
                if a.paired_tail(identity,stage,sid,dest):
                    origins=source.branch_views(identity,sid)
                    isolated=None
                elif identity=='11116' and stage==1 and dest in split_slots.LINKED_ACTORS:
                    origins=split_slots.linked_views(source,dest)
                    isolated=None
                elif (identity,stage,dest)==('10515',1,'9/2'):
                    origins=split_slots.dual_views(source,identity,stage,dest)
                    isolated=None
                else:
                    origin,isolated=split_slots.borrowed(source,identity,stage,sid,dest,selection.get('split_pair'))
                    origins=[origin]
                if not hasattr(source,'transfer_sources'):source.transfer_sources={}
                cache=source.transfer_sources
                if other not in cache:
                    if trial_source is not None:cache[other]=transfer.stock(trial_source,other)
                    elif mod:cache[other]=transfer.imported(store,other)
                    else:
                        src=transfer.donor(store,other,retire)
                        cache[other]=transfer.stock(src,other)
                if trial_source is not None:
                    for origin in origins:
                        source.objects[origin[0]]=copy(source.objects[origin[0]])
                    for pid,obj in trial_source.objects.items():
                        if obj.type.name=='AssetBundle':source.objects[pid]=copy(obj)
                records=[r for origin in origins for r in transfer.write(source,model,origin,cache[other],selection,plan=isolated)]
                if isolated:
                    splits.setdefault(model,[]).append((isolated,None))
                    body=isolated['ids'][isolated['body']]
                    records.sort(key=lambda r:not r[0].startswith(f'{source.family}/{body}.'))
                for name,data in records:
                    need(name not in files,'多个选择指向同一身体轨道')
                    files[name]=data
                changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,
                                    source=selection['timeline'],member=records[0][0]))
                continue
            if form:need((owner,selection['stage'])==(identity,stage),'此形态只支持同一模型内的独立动作')
            import split_slots
            import paired_tracks
            if split_slots.pinned(identity,stage,dest):
                need((identity,stage)==(selection['identity'],selection['stage']),'请选择本形态的来源')
                pick=selection['slot']
                edited,plan=split_slots.project(source,identity,stage,dest,pick)
                if plan:
                    splits.setdefault(model,[]).append((plan,pick))
                    records=split_slots.emit(source,plan,pick,plans=[])
                    members=[(f'{source.family}/{k}.{kind}',raw) for k,(kind,raw) in records.items()]
                else:
                    members=[]
                    for k,row in edited.items():
                        if trial_source is not None:source.objects[k]=copy(source.objects[k])
                        members.extend(source._write_track(k,source.trees[k],row))
                for name,data in members:
                    need(name not in files,'多个动作修改同一身体轨道')
                    files[name]=data
                changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,source=selection['timeline'],member=members[0][0]))
                continue
            if paired_tracks.selected(source,identity,stage,sid,dest):
                need(identity==selection['identity'] and stage==selection['stage'],'双状态守备只支持同人格动作')
                records=paired_tracks.write(source,identity,dest,selection['slot'])
                for name,data in records:
                    need(name not in files,'多个动作修改同一状态轨道')
                    files[name]=data
                changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,source=selection['timeline'],member=records[0][0]))
                continue
            split=(split_slots.prepare(source,identity,sid,selection['coin']) if selection.get('split_pair')
                   else split_slots.shared(source,identity,stage,sid,dest))
            if split:
                need(identity==selection['identity'] and stage==selection['stage'],'共用轨道只支持同人格同形态的动作')
                split=split_slots.with_source(source,split,selection['slot'])
                splits.setdefault(model,[]).append((split,selection['slot']))
                records=split_slots.emit(source,split,selection['slot'],plans=[])
                for k,(kind,raw) in records.items():
                    name=f'{source.family}/{k}.{kind}'
                    need(name not in files,'多个独立引用修改同一记录')
                    files[name]=raw
                body=split['ids'][split['body']]
                changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,
                    source=selection['timeline'],member=f'{source.family}/{body}.{records[body][0]}'))
                continue
            tail=a.paired_tail(identity,stage,sid,dest)
            if tail:
                need((selection['identity'],selection['stage'])==(identity,stage),'末两段只支持同一模型')
                views=source.branch_views(identity,sid)
                origin=views[0]
            else:origin=source.target(identity,stage,dest)
            donor=source.get(other,selection['slot'],selection['timeline'],read_only=True,
                             allow_holds=other==model and (not form or _fourth(identity,stage,sid)))
            if trial_source is not None:
                # redirect serializes only the destination track and its playable.
                # Keep UnityPy's writable object buffers private to this candidate.
                from guard_bridge import SINGLE_COIN_GROUPS
                need(not changes or a.uniform_spec(identity,stage,sid) or
                     (len(writes)==SINGLE_COIN_GROUPS.get((identity,stage,sid)) and
                      len({v['slot'] for _,v in writes})==1),'每次仅核对一枚硬币')
                for pid in {origin[0]}|{local(x['m_Asset']) for x in origin[1]['m_Clips']}:
                    source.objects[pid]=copy(source.objects[pid])
            if tail:
                if trial_source is not None:source.objects[views[1][0]]=copy(source.objects[views[1][0]])
                ids={local(x['m_Asset']) for x in donor[1]['m_Clips']}
                need(ids.isdisjoint(source.redirected),'来源动画绑定已被其他硬币修改')
                source.donors.update(ids)
                projected=source.branch_projection(views,donor)
                records=[record for tid,raw,_,_ in views for record in source._write_track(tid,raw,projected[tid])]
            else:records=source.redirect(origin,donor)
            for name,data in records:
                need(name not in files,'不同规则共用同一身体轨道')
                files[name]=data
            changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,source=selection['timeline'],member=records[0][0]))
    for model in sorted(set(fx_picks)|set(fx_clones)):
        import coin_timeline
        src=sources[model]
        picks=fx_picks.get(model,{})
        jobs=fx_clones.get(model,[])
        need(picks or jobs,'没有可应用的连同特效替换')
        need(trial_source is None,'连同特效替换不支持逐币核对模式')
        if jobs:
            import coin_fxclone
            batch=[]
            for job in jobs:
                selection=job['selection']
                donor,donor_model=coin_fxclone._donor_source(store,selection,retire,src)
                batch.append(dict(dest=job['dest'],donor=donor,donor_model=donor_model,
                                  donor_slot=selection['slot'],choice=job['choice']))
            records,report=coin_fxclone.clone_many(src,model,batch,picks=picks or None,emit_preload=False)
            for name,data in records:
                need(name not in files,'跨外观特效替换与其他动作修改了同一记录，请分开保存')
                files[name]=data
            member=records[0][0]
            for stage,sid,selection,target in fx_meta.get(model,[]):
                changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,
                                    source=selection['timeline'],member=member,withFx=True))
            for stage,sid,selection,target in fx_clone_meta.get(model,[]):
                changes.append(dict(model=model,stage=stage,skill=sid,
                                    coin=selection['coin'],target=target,
                                    source=selection['timeline'],member=member,withFx=True))
        else:
            records=coin_timeline.swap(src,model,picks)
            for name,data in records:
                need(name not in files,'连同特效替换与其他动作修改了同一动作表，请分开保存')
                files[name]=data
            for stage,sid,selection,target in fx_meta.get(model,[]):
                changes.append(dict(model=model,stage=stage,skill=sid,coin=selection['coin'],target=target,
                                    source=selection['timeline'],member=records[0][0],withFx=True))
    for model,batch in splits.items():
        src=sources[model]
        plan,pick=batch[0]
        imports=getattr(src,'imports',{})
        if imports:
            need(all(p is None for _,p in batch) and set().union(*src.extra.values())==set(imports),
                 '独立轨道同时引用本包与跨包动作，请分开保存')
        combined=split_slots.emit(src,plan,pick,plans=[row[0] for row in batch],imports=imports)
        for k,(kind,raw) in combined.items():
            name=f'{src.family}/{k}.{kind}'
            if k not in src.objects:need(files.get(name)==raw,'重建独立币位不一致')
            else:
                need(name not in files,'共享目录已有其他改动')
                files[name]=raw
    need(files,'没有可应用的修改')
    for src in sources.values():
        keys={int(name.split('/')[-1].split('.')[0]) for name in files
              if name.startswith(src.family+'/') and name.rsplit('/',1)[-1]!=TYPE_META_NAME}
        if keys-src.objects.keys()-getattr(src,"imports",{}).keys():
            need((not src.extra or getattr(src,"imports",None)) and not src.redirected and len(files)<=MAX_RECORDS,
                 '独立守备与其他修改同时占用预加载目录或绑定，请另存副本')
    for source in dict.fromkeys(sources.values()):
        has_scripts=bool(getattr(source,'extra_scripts',None))
        if (source.extra and not any(source is sources[m] for m in splits)) or has_scripts:
            for key,record in source.preload():
                need(key not in files,'多个形态需要改写同一预加载目录，已保留原设置')
                files[key]=record
    need(len(files)<=MAX_RECORDS,"动作对象数量超出上限，请减少片段")
    return files,changes,sources

def defense_choices(store,body):
    """Check the actual defense address, without saving or changing the draft."""
    import guard_api,guard_bridge,coin_catalog,resource_catalog
    from guard_copy import source
    need(set(body)=={'op','identity','stage','skill','level','coin'},'请重新选择守备技能')
    owner,n,sid,level,pos=(body[k] for k in ('identity','stage','skill','level','coin'))
    cat,_=guard_api.catalog()
    need(type(owner)is str and owner in a.index()['phases'] and type(n)is int and
         1<=n<=len(a.index()['phases'][owner]),'守备形态无效')
    key,_=guard_bridge.route(cat,owner,n,sid,level)
    row=guard_bridge.binding(cat,owner,sid,level)
    need(type(pos)is int and 1<=pos<=len(row['coins']),'守备币序无效')
    path=coin_catalog._stock_path(resource_catalog.resolve_roots())
    need(path and sha(path.read_bytes())==cat['digest'],'本机技能表与守备目录不符')
    stamp=path.stat()
    repeat=guard_bridge.SINGLE_COIN_GROUPS.get((owner,n,key),1)
    report=coin_choices(store,dict(op='checkCoinChoices',identity=owner,stage=n,skill=key,coin=pos),
                        repeat=repeat)
    accepted=[]
    for pick in report['accepted']:
        try:source(owner,n,pick)
        except ValueError:continue
        accepted.append(pick)
    now=path.stat()
    need((stamp.st_size,stamp.st_mtime_ns,stamp.st_ino)==(now.st_size,now.st_mtime_ns,now.st_ino),
         '核对期间技能表已变化')
    return dict(identity=owner,stage=n,skill=sid,level=level,coin=pos,group=key,accepted=accepted)


def coin_choices(store,body,*,repeat=1):
    """Check the local model once. Each selection is independent of the user's draft."""
    import coin_install as ins
    need(set(body)=={'op','identity','stage','skill','coin'},'请重新选择硬币')
    identity,n,sid,pos=(body[k] for k in ('identity','stage','skill','coin'))
    need(type(identity)is str and identity in a.index()['phases'] and type(n)is int
         and 1<=n<=len(a.index()['phases'][identity]),'外观形态无效')
    groups=a.group_skills(identity,n)
    need(type(sid)is str and sid in groups,'技能不属于当前外观')
    seq=groups[sid]['slots']
    need(type(pos)is int and 1<=pos<=len(seq),'请重新选择硬币')
    original=seq[pos-1]
    model=a.index()['phases'][identity][n-1][0]
    pair=a.paired_skills(identity,n).get(sid)
    peer=pair['peer'] if pair and pos-1 in pair['positions'] else None
    link=a.track_links(identity,n).get(sid,{}).get(pos-1)
    if link:peer=link['peer']
    root=ins.location(store)
    previous=ins.owned(root/'mods'/ins.NAME)
    retire=ins.handoff(previous)
    options=a.options(identity,n)
    need(original in options,'本币原动作未收录')
    try:
        source=Source(model,retire=retire)
        # Preflight may fold duplicate rows. Each trial must validate the raw rows.
        import guard_bridge
        if (identity,n,sid) in guard_bridge.DUPLICATE_ROWS:
            from copy import copy
            raw=copy(source)
        else:
            raw=source
        _check_form(source,identity,n,sid)
        import split_slots
        import paired_tracks
        if split_slots.pinned(identity,n,original):split_slots.window(source,identity,n,original)
        elif paired_tracks.selected(source,identity,n,sid,original):paired_tracks.read(source,identity,original)
        elif not split_slots.shared(source,identity,n,sid,original):source.target(identity,n,original)
    except (KeyError,IndexError,TypeError,AttributeError) as exc:
        raise ValueError('目标硬币的动作资源或引用不完整，无法核对') from exc
    source=raw
    borrowing=body['op']=='checkBorrowChoices'
    if borrowing:
        families=a._battle_families()
        family=families[identity][n-1]
        options=[f'{other}|{stage}|{slot}'
                 for other in a._battle_peers(identity)[n-1]
                 for stage,other_family in enumerate(families[other],1)
                 if family and family==other_family
                 for slot in a.options(other,stage)]
        source.checked_models=set()
    accepted=[];reasons={};missing=[]
    alias=groups[peer]['slots'][link['position']] if link else None
    if link and link.get('independent') and not borrowing:peer=None
    for slot in options:
        if slot==original:continue
        if slot==alias:
            reasons[slot]='该片段与本币共用原动作，请重置或换段'
            continue
        slots=[None]*len(seq)
        pin=a.uniform_spec(identity,n,sid)
        if pin:
            if not borrowing and slot not in pin['uniform']:
                reasons[slot]='本招只能选择所有片段均可使用的动作'
                continue
            slots=[slot]*len(seq)
        if repeat>1:
            need(pos==1 and repeat==len(seq) and not borrowing,'守备片段数量变化')
            if slot in seq:continue
            slots=[slot]*repeat
        slots[pos-1]=slot
        if peer==sid:slots[link['position']]=slot
        item=dict(identity=identity,rules={})
        values=a.group_rule(identity,n,sid,slots)
        if peer and peer!=sid:a.sync_paired(item,n,sid,values,peer)
        item['rules'][str(n)+'|'+sid]=values
        try:
            _resolve_tracks(item,retire,trial_source=source)
            accepted.append(slot)
        except ValueError as exc:
            reasons[slot]=str(exc)
        except (KeyError,IndexError,TypeError,AttributeError) as exc:
            # The target was validated above. An incomplete donor cannot be offered,
            # but must not discard unrelated results. Never catch I/O or update errors.
            missing.append(slot)
            reasons[slot]='来源动作数据不完整（'+type(exc).__name__+'）'
    report=dict(identity=identity,stage=n,skill=sid,coin=pos,original=original,peer=peer,
                accepted=accepted,reasons=reasons,missing=missing,digest=source.digest)
    if borrowing:
        for model_id in source.checked_models:_same_bundle(source,model_id)
        report['donors']={p:a.source_stages(p) for p in sorted({k.split('|')[0] for k in accepted})}
    source.check()
    need(previous==ins.owned(root/'mods'/ins.NAME) and retire==ins.handoff(previous),'投放已变化，请重新核对')
    return report

def check_draft(store,body):
    """Resolve one target skill in memory. No publication, file writes or profile changes."""
    import coin_install as ins
    need(set(body)-{'syncWith'}=={'op','identity','stage','skill','slots'},'请重新选择目标技能')
    identity,n,sid=body['identity'],body['stage'],body['skill']
    slots=a.group_rule(identity,n,sid,body['slots'])
    need(any(slots),'本招使用原动作')
    root=ins.location(store)
    previous=ins.owned(root/'mods'/ins.NAME)
    retire=ins.handoff(previous)
    item=dict(identity=identity,rules={})
    if 'syncWith' in body:a.sync_paired(item,n,sid,slots,body['syncWith'])
    item['rules'][str(n)+'|'+sid]=slots
    _,changes,sources=_resolve_tracks(item,retire,store=store)
    for source in sources.values():source.check()
    need(previous==ins.owned(root/'mods'/ins.NAME) and retire==ins.handoff(previous),'投放已变化，请重新核对')
    return dict(identity=identity,skill=sid,stage=n,coins=[i+1 for i,k in enumerate(slots) if k])


_RESOURCE_STATIC=None
def apply_resource_overrides(doc=None):
    import copy
    global CROSSFADE,_RYO_BUILD,_CUT_PROFILE,_CUTS_BY_DIGEST,_RESOURCE_STATIC
    if _RESOURCE_STATIC is None:
        _RESOURCE_STATIC={'CROSSFADE':copy.deepcopy(CROSSFADE),'RYO_BUILD':_RYO_BUILD}
    if doc is None:doc=a._read_resource_override_doc()
    models=doc.get('models',{})
    def eff(model,default):
        row=models.get(a._canonical_resource_name(model))
        return row['sha'] if isinstance(row,dict) else default
    CROSSFADE={key:(eff(key[0],row[0]),)+row[1:]
               for key,row in _RESOURCE_STATIC['CROSSFADE'].items()}
    _RYO_BUILD=eff(_RYO_MODEL,_RESOURCE_STATIC['RYO_BUILD'])
    _CUT_PROFILE=tuple(a.MOTION_MIRRORS['10814'][:2])
    _CUTS_BY_DIGEST={_CUT_PROFILE[1]:_CUT_BODIES,_RYO_BUILD:frozenset(_RYO_CUTS.values())}

import coin_actions as _coin_actions
_coin_actions.apply_resource_overrides()
