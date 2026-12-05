"""Experimental SpriteRenderer sequence decoder, not a full animator.

An optional constant Transform position is ignored: returned frames do not
describe composition, transforms, effects, or final appearance on screen.
"""
import math, struct

def decode_sprite_layers(tree, *, allow_other_bindings=False):
    """Extract independent Sprite curves from streamed multi-layer clips.

    Other curves, layer visibility and transforms are not composed or rendered.
    Sprite key indices are in the streamed discrete region. When explicitly
    enabled, other discrete curves are skipped and dense/constant numeric
    curves are ignored. They do not contribute any canvas transforms.
    """
    try:
        binding=tree['m_ClipBindingConstant']['genericBindings'];refs=tree['m_ClipBindingConstant']['pptrCurveMapping']
        muscle=tree['m_MuscleClip'];start=float(muscle['m_StartTime']);stop=float(muscle['m_StopTime'])
        clip=muscle['m_Clip']['data'];stream=clip['m_StreamedClip'];words=stream['data']
        continuous=stream['curveCount'];count=stream.get('discreteCurveCount')
        if count is None and allow_other_bindings:
            # Older Unity clips include PPtr keys in the serialized total.
            count = sum(bool(row.get('isPPtrCurve')) for row in binding)
            if not count or any(not row.get('isPPtrCurve') for row in binding[-count:]):
                raise ValueError('ambiguous legacy bindings')
            continuous -= count
        if not isinstance(continuous,int) or not isinstance(count,int) or continuous<0 or count<1 or count>64:raise ValueError('unsupported curve count')
        if allow_other_bindings:
            discrete = [b for b in binding if b.get('isPPtrCurve') or b.get('isIntCurve')]
            if len(discrete) != count or tree.get('m_PPtrCurves'):
                raise ValueError('ambiguous bindings')
        else:
            if len(binding)<count or any(x.get('isPPtrCurve') for x in binding[:-count]) or any(x.get('isPPtrCurve')!=1 or x.get('typeID')!=212 for x in binding[-count:]):raise ValueError('ambiguous bindings')
            if clip['m_DenseClip']['m_CurveCount'] or clip['m_ConstantClip']['data']:raise ValueError('unsupported additional curve storage')
            discrete = binding[-count:]
        if not math.isfinite(start) or not math.isfinite(stop) or stop<=start:raise ValueError('invalid bounds')
        layers=[{'path':b.get('path'),'frames':[]} if b.get('isPPtrCurve') and b.get('typeID') == 212 else None
                for b in discrete];i=0;ended=False
        while i<len(words):
            if i+2>len(words):raise ValueError('truncated frame')
            t=struct.unpack('<f',struct.pack('<I',words[i]))[0];n=words[i+1];i+=2
            if math.isinf(t) and t>0 and n==0:
                if i!=len(words):raise ValueError('trailing data')
                ended=True;break
            if not isinstance(n,int) or n<0 or i+n*5>len(words):raise ValueError('truncated keys')
            if t < -1e30:t=start
            if not math.isfinite(t) or t<start:raise ValueError('invalid frame time')
            for _ in range(n):
                idx=words[i];value=struct.unpack('<f',struct.pack('<I',words[i+4]))[0];i+=5
                if idx<continuous:continue
                layer=idx-continuous
                if layer>=count:raise ValueError('invalid discrete key index')
                if layers[layer] is None:continue
                if t>=stop or not math.isfinite(value) or value!=int(value) or not 0<=int(value)<len(refs):raise ValueError('invalid sprite key')
                ref=refs[int(value)];frames=layers[layer]['frames'];item={'start':t,'file_id':ref['m_FileID'],'path_id':ref['m_PathID']}
                if frames and t<=frames[-1]['start']:
                    if item==frames[-1]:continue
                    raise ValueError('nonmonotonic sprite keys')
                frames.append(item)
        if not ended:raise ValueError('missing sequence boundary')
        layers = [layer for layer in layers if layer is not None]
        for layer in layers:
            frames=layer['frames']
            if not frames or frames[0]['start']!=start:raise ValueError('missing layer initial sprite')
            for j,frame in enumerate(frames):frame['duration']=(frames[j+1]['start'] if j+1<len(frames) else stop)-frame['start']
        return layers
    except (KeyError,TypeError,IndexError,struct.error,OverflowError) as exc:
        raise ValueError('unsupported or invalid animation data') from exc

def decode_single_sprite_sequence(tree):
    try:
        bindings=tree['m_ClipBindingConstant']['genericBindings']
        refs=tree['m_ClipBindingConstant']['pptrCurveMapping']
        muscle=tree['m_MuscleClip'];start=float(muscle['m_StartTime']);stop=float(muscle['m_StopTime'])
        clip=muscle['m_Clip']['data'];stream=clip['m_StreamedClip'];words=stream['data']
        if not bindings or bindings[0].get('typeID')!=212 or bindings[0].get('isPPtrCurve')!=1:raise ValueError('unsupported bindings')
        constants=clip['m_ConstantClip']['data'];rest=bindings[1:]
        if rest and (len(rest)!=1 or rest[0].get('typeID')!=4 or rest[0].get('attribute')!=1 or rest[0].get('isPPtrCurve')!=0 or len(constants)!=3):raise ValueError('unsupported bindings')
        if stream.get('curveCount')!=0 or stream.get('discreteCurveCount')!=1 or clip['m_DenseClip']['m_CurveCount']!=0 or (not rest and constants):raise ValueError('unsupported curves')
        if not math.isfinite(start) or not math.isfinite(stop) or stop<=start:raise ValueError('invalid bounds')
        frames=[];i=0;ended=False
        while i<len(words):
            if i+2>len(words):raise ValueError('truncated frame')
            t=struct.unpack('<f',struct.pack('<I',words[i]))[0];n=words[i+1];i+=2
            if math.isinf(t) and t>0 and n==0:
                if i!=len(words):raise ValueError('trailing data')
                ended=True;break
            if n!=1 or i+5>len(words):raise ValueError('unsupported frame')
            curve=words[i];v=struct.unpack('<f',struct.pack('<I',words[i+4]))[0];i+=5
            if curve!=0 or not math.isfinite(v) or v!=int(v) or not 0<=int(v)<len(refs):raise ValueError('invalid sprite reference')
            if t < -1e30:t=start
            if not math.isfinite(t) or t<start or t>=stop or (frames and t<=frames[-1]['start']):raise ValueError('invalid frame time')
            ref=refs[int(v)];frames.append({'start':t,'file_id':ref['m_FileID'],'path_id':ref['m_PathID']})
        if not ended or not frames or frames[0]['start']!=start:raise ValueError('missing sequence boundary')
        for i,frame in enumerate(frames):frame['duration']=(frames[i+1]['start'] if i+1<len(frames) else stop)-frame['start']
        return frames
    except (KeyError,TypeError,IndexError,struct.error,OverflowError) as exc:
        raise ValueError('unsupported or invalid animation data') from exc
