"""Resolve only the declared local SpriteRenderer's discrete object curve.
Follow one binding. Do not assign all sprite references in a clip to the actor."""
import math,struct
def fl(u):return struct.unpack('<f',struct.pack('<I',u))[0]
def body_indices(anim,path):
    b=anim.get('m_ClipBindingConstant') or {}
    refs=b.get('pptrCurveMapping') or []
    if path is None or not refs:return []
    bindings=b.get('genericBindings',[])
    channel=0;target=[]
    for row in bindings:
        if row.get('isPPtrCurve') and row.get('typeID')==212 and row.get('attribute')==0 and row.get('path')==path:
            target.append(channel)
        if target:break
        if row.get('typeID')==4:
            dim={1:3,2:4,3:3,4:3}.get(row['attribute'])
            if not dim:return []
            channel+=dim
        else:channel+=1
    if len(target)!=1 or sum(bool(r.get('isPPtrCurve') and r.get('typeID')==212 and r.get('attribute')==0 and r.get('path')==path) for r in bindings)!=1:return []
    stream=anim.get('m_MuscleClip',{}).get('m_Clip',{}).get('data',{}).get('m_StreamedClip',{})
    first=stream.get('curveCount',0);total=first+stream.get('discreteCurveCount',0)
    if not first<=channel<total:return []
    raw=stream['data'];pos=0;keys=[];prev=-math.inf
    while pos<len(raw):
        if pos+2>len(raw):return []
        t=fl(raw[pos]);count=raw[pos+1];pos+=2
        if not prev<t or count>total or pos+5*count>len(raw):return []
        prev=t;seen=set()
        for i in range(pos,pos+count*5,5):
            q=raw[i]
            if q in seen or q>=total:return []
            seen.add(q)
            if q!=channel:continue
            value=fl(raw[i+4])
            if not value.is_integer() or not 0<=value<len(refs) or not math.isfinite(t):return []
            if t<0 and (keys or t>-1e30):return []
            ts=round(max(0,t)*1000000)
            if keys and keys[-1][0]>=ts:return []
            keys.append([ts,int(value)])
        pos+=5*count
    if not keys or keys[0][0] or prev!=math.inf:return []
    return keys
