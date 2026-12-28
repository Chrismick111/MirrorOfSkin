"""Compile audited stock sequence evidence into visual-only intervals and UI notes."""
import json
import re
from pathlib import Path


def require(value):
    if not value:
        raise ValueError('inconsistent stock animation contract')


def quoted(s):
    require(isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9_ .+-]{1,128}',s))
    return json.dumps(s)


def asset_id(value):
    require(type(value) is str and re.fullmatch(r'-?[1-9][0-9]{0,18}',value)
            and -(1<<63)<int(value)<(1<<63))
    return value+'LL'


def sample(clip,t):
    if not clip['attack']:return 'idle'
    pos=t-clip['start']+clip['offset']
    if clip['loop']:
        if not clip['period']:return 'unproven'
        pos%=clip['period']
    return 'motion' if clip['changes'] and pos<clip['last_change'] else 'unproven'


def compile_tables(observed,rules):
    rows=[]
    notes={}
    for name,obs in sorted(observed.items()):
        rule=rules[name]
        digest=obs['sha256']
        require(rule['identity']=='story_'+name and re.fullmatch('[a-f0-9]{64}',digest)
                and rule['bundle']==digest and obs['revision']==rule['model_revision'])
        def slot(x):
            d,p=x['detail'],x['part']
            names=rule['slots'][str(d)]
            require(type(p) is int and type(d) is int and 0<=p<len(names)<=32
                    and names[p]==x['timeline'] and x.get('parts',len(names))==len(names))
            return d,p
        missing={slot(x) for x in obs['missing']}
        seen=set()
        idle=accepted=0
        for seq in obs['sequences']:
            d,p=slot(seq)
            require((d,p) not in seen)
            seen.add((d,p))
            clips=seq['clips']
            layer=seq['layer']
            require(type(layer) is int and 0<=layer<32 and clips and seq['hits'])
            end=0
            for c in clips:
                require(all(type(c[k]) is int and 0<=c[k]<=600000000 for k in
                         ('start','end','offset','period','last_change','changes')))
                require(end==c['start']<c['end'] and c['target']==clips[0]['target']
                        and type(c['loop']) is bool and type(c['attack']) is bool)
                end=c['end']
                require(c['attack']==bool(re.fullmatch(r'(skill|attack|atk)[_ ]?\d+(?:_\d+)*',c['animation'],re.I)))
            states=[]
            for h in seq['hits']:
                t=h['time']
                require(type(t) is int and t>=0)
                c=next((w for w in clips if w['start']<=t<w['end']),None)
                state=sample(c,t) if c else 'outside'
                require(h['state']==state)
                states.append(state)
            require(seq['covers_hits'] is all(s=='motion' for s in states))
            idle+=int('idle' in states)
            if not seq['covers_hits'] or (d,p) in missing or obs['phases']:continue
            # A single skill followed by an optional idle stop. No stitching of skills.
            c=clips[0]
            if not c['attack'] or any(i['attack'] for i in clips[1:]):continue
            accepted+=1
            values=[quoted(v) for v in (name,rule['identity'],digest,seq['timeline'],c['animation'])]
            values.extend([asset_id(c['target']),asset_id(c['reference'])])
            values.extend(map(str,(d,p,layer,c['start'],c['end'],c['offset'],c['period'],c['last_change'])))
            rows.append(' {'+','.join(values)+'},')
        if seen or missing or obs['phases']:
            notes[name]=dict(bundle=digest,binary=rule['binary'],segments=len(seen),
                             covered=accepted,idle=idle,missing=len(missing),phase_slots=len(obs['phases']))
    require(rows)
    return ('/* Visual intervals only. End is exclusive. */\n'+'\n'.join(rows)+'\n',
            json.dumps(notes,indent=1,sort_keys=True)+'\n')


if __name__=='__main__':
    import sys
    source,manifest,out,ui=map(Path,sys.argv[1:])
    result=compile_tables(json.loads(source.read_bytes()),json.loads(manifest.read_bytes()))
    for p,data in zip((out,ui),result):
        if p.exists():require(p.read_bytes()==data.encode())
        else:p.write_bytes(data.encode())
