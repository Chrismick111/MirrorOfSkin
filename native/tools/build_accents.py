"""Only local effect references of the displayed root are eligible. No event code."""
from pathlib import Path
import json
def check(v):
    if not v:raise ValueError('unverified visual cue')
def ll(v):
    check(type(v) is int and 0<abs(v)<2**63)
    return str(v)+'LL'
def row(*items):return ' {'+','.join(map(str,items))+'},'
q=json.dumps
def build(data,models):
    actors=[];effects=[];speech=[]
    for model,r in sorted(data.items()):
        meta=models[model]
        check(meta['identity']==r['identity']=='story_'+model and r['digest']==meta['current']
              and meta['pair'][1]==meta['catalogRevision'])
        pair=r['pair']
        ids=[]
        if pair:
            ids=[ll(pair['controller'])]
            for side in ('Front','Back'):
                v=pair[side]
                check(v['loop']==1 and v['animation']==pair['loop'] and v['speed']==[1,1] and v['attachments']['default'])
                ids.extend(ll(v[k]) for k in ('skin','component','renderer','skeleton','actor'))
            check(len(set(ids))==len(ids))
            check(pair['Front']['initial']==pair['declared'][1] and pair['Back']['initial'] in ('','default'))
            shapes=[set(pair['Front']['attachments'][name]) for name in pair['declared'][1:]]
            check(len(shapes)==2 and all(a-b for a,b in (shapes,shapes[::-1])))
        for key,s in sorted(r['slots'].items()):
            if not s['fx']:continue
            d,part=map(int,key.split('/'))
            check(len(s['ends'])<=1 and len(s['fx'])<=32 and len(s['voices'])<=2)
            start=len(effects);first=len(speech)
            end=max(s['ends']+[f['hi'] for f in s['fx']])
            check(0<end<2**31 and 7<=d<=16 and 0<=part<32)
            targets=set()
            for f in sorted(s['fx'],key=lambda x:(x['lo'],x['asset'])):
                flags=f['flags']
                check(not flags['isDisable'] and flags['isOnceEffect'] in (0,1) and flags['activeTime']==-1)
                check(f['speed']==1 and not f['offset'] and not f['fallback'] and not f['direct'] and f['match']==1
                      and f['chain'] and f['chain'][0]==f['actor'] and r['root'] not in f['chain']
                      and len(set(f['chain']))==len(f['chain']) and f['target'] not in targets and 0<=f['lo']<f['hi']<=end)
                targets.add(f['target'])
                effects.append(row(*[ll(f[k]) for k in ('track','asset','target','actor')],f['lo'],f['hi'],flags['isOnceEffect']))
            for v in s['voices']:
                check(pair and v['speed']==1 and v['offset']==0 and 0<=v['lo']<v['hi']<=end and any(v['guid']))
                speech.append(row(q(v['name'].split(' [')[0]),v['lo'],v['hi'],'{'+','.join(map(str,v['guid']))+'}'))
            check(bool(s['arm'])==bool(pair))
            if pair:
                check(s['arm'][0][2]==0 and all(i[3] in (1,2) and 0<=i[2]<end for i in s['arm']))
            actors.append(row(q(model),q(r['identity']),q(r['digest']),q(s['name']),ll(r['root']),ll(r['appearance']),
                       ll(r['director']),ll(s['asset']),d,part,end,start,len(s['fx']),first,len(s['voices']),
                       '{'+','.join(ids or ['0'])+'}'))
    out=[]
    for name,ty,rows in [('accent_slots','AccentSlot',actors),('accent_effects','MosAccentEffect',effects),('accent_lines','AccentVoice',speech)]:
        check(rows)
        out+=[f'static const {ty} {name}[]={{',*rows,'};']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    records={p.stem:json.loads(p.read_bytes()) for p in Path('records').glob('*.json')}
    Path('accent_table.inc').open('x',encoding='ascii',newline='\n').write(build(records,json.loads(Path('models.json').read_bytes())))
