"""Compile a component-only sprite strip from the stock actor binding graph.
Do not export any script calls, effect tracks or battle events."""
from pathlib import Path
import json,sys,zlib,re

def require(condition):
    if not condition:raise ValueError('inconsistent actor strip')

def literal(n):
    require(type(n) is int and 0<abs(n)<2**63)
    return str(n)+'LL'

def compile_strip(raw):
    meta,r=raw['meta'],raw['record']
    s=r['proof']
    root,animator,renderer=r['go'],r['animator'],r['renderer']
    require(meta['pair'][1]==meta['catalogRevision'] and r['digest']==meta['current']
            and re.fullmatch('[0-9a-f]{64}',r['digest']) and meta['identity']=='story_'+meta['model'])
    require(s['rootInfo']==[[animator,root,1]] and s['rootOwner']==root
            and s['declared']==dict(m_FileID=0,m_PathID=animator))
    rs=s['renderers']
    main=rs[str(renderer)]
    require(main['active'] and main['enabled'] and main['sprite']==dict(m_FileID=0,m_PathID=0))
    layers=s['parts']
    require(len(layers)==len(set(layers))==3)
    parent=rs[str(layers[0])]['full'].rsplit('/',1)[0]+'/'
    require(parent.startswith(main['full']+'/') and
            {int(k) for k,v in rs.items() if v['full'].startswith(parent)}==set(layers))
    base={}
    for rid in layers:
        v=rs[str(rid)]
        require(v['active'] and v['enabled'] and v['sprite']['m_FileID']==0
                and zlib.crc32(v['full'].encode())==v['path'])
        base[rid]=v['sprite']['m_PathID']
        literal(base[rid])
    result=['static const PartKey part_keys[]={']
    motion=None
    for detail in (7,8):
        part=r['parts'][str(detail)+'/0']
        cuts=sorted((c for c in part['clips'] if c['refs']),key=lambda c:c['start'])
        end=duration=0
        track=None
        sprites=[]
        for c in cuts:
            require(c['enabled']==1 and c['start']>=end and c['duration']>0 and c['speed']==1
                    and c['offset']==duration and c['startBlend']<0 and c['endBlend']<0)
            end=c['start']+c['duration']
            duration+=c['duration']
            if track is None:track=c['track']
            require(track==c['track']==c['binding'] and s['targets'][str(track)]==[[0,animator]])
            clip=s['clips'][str(c['aid'])]
            require(clip['all_curves']==1 and duration<=clip['stop'] and len(clip['channels'])==1)
            (channel,keys),=clip['channels'].items()
            rid=int(channel)
            if motion is None:motion=rid
            require(rid==motion and rid in base)
            b,=clip['bindings']
            require(b['typeID']==212 and b['isPPtrCurve']==1 and b['customType']==23
                    and b['path']==rs[channel]['path'] and clip['paths']==[b['path']]
                    and sum(v['path']==b['path'] for v in rs.values())==1)
            require(len(clip['refs'])==c['refs'] and c['spriteIds']==[x[1] for x in clip['refs']])
            require(keys and keys[0][0]==0)
            for j,(tick,index) in enumerate(keys):
                stop=keys[j+1][0] if j+1<len(keys) else clip['stop']
                require(0<=tick<stop<=clip['stop'] and type(index) is int and 0<=index<c['refs'])
                file,sprite,label=clip['refs'][index]
                require(file==0 and label and sprite!=base[rid])
                lo,hi=max(tick,c['offset']),min(stop,duration)
                if hi<=lo:continue
                sprites.append(sprite)
                frame=dict(base)
                frame[rid]=sprite
                vals=[json.dumps(x) for x in [meta['model'],meta['identity'],meta['current'],part['name']]]
                vals+=list(map(str,[detail,c['start'],c['offset'],lo,hi]))
                vals+=list(map(literal,[root,animator,renderer,part['timeline'],track,c['aid']]))
                vals.append('{'+','.join('{'+literal(k)+','+literal(v)+'}' for k,v in frame.items())+'}')
                result.append(' {'+','.join(vals)+'},')
        require(len(set(sprites))>=2 and duration==clip['stop'])
    return '\n'.join(result+['};',''])
if __name__=='__main__':
    sys.stdout.write(compile_strip(json.loads(Path(sys.argv[1]).read_bytes())))
