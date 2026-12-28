"""Generate source clocks for stock segments with a contact marker but no ordinary body curve."""
from pathlib import Path
import json,sys,re
def read(p):return json.loads(p.read_bytes())
def require(x,msg):
    if not x:raise ValueError(msg)
def generate(held,profiles,timings,events,story,out):
    records=read(held)['held']
    proof={k:v for p in profiles.glob('*.json') for k,v in read(p).items()}
    cues=read(events)
    tracks=read(timings)
    raw=(story/'player_segments.inc').read_text('ascii')
    players=re.findall(r'\{"(\w+)","(\d+)",(\d+),(\d+),(\d+),(\d+)\}',raw)
    groups=raw.split('};')[0].splitlines()[2:]
    reserved=set(re.findall(r'"([^"]+)"',(story/'player_nonattacks.inc').read_text('ascii')))
    body=(story/'player_frames.inc').read_text('ascii')
    rows=[]
    for row in records:
        model,d,j,name=[row[k] for k in ('model','detail','part','timeline')]
        if name not in reserved:
            require(re.search(r'(?i)_(start|fail)$',name),name)
            print('retain',model,name)
            continue
        i,=[k for k,p in enumerate(players) if p[0]==model]
        first,num=map(int,players[i][-2:])
        group,=[g for g in groups[first:first+num] if int(g.strip(' {').split(',')[0])==d]
        require(group.split('"')[2*j+1]==name and d in (7,8,9),model)
        m=proof[model]
        ref,=[line for line in body.splitlines() if line.strip().startswith('{"'+model+'",')]
        require(ref.split('"')[3::2]==[m['digest'],m['shared']] and
                ref.split(',')[2:4]==[str(m[n])+'LL' for n in ('animator','renderer')],model)
        e,=[ss[j] for q,ss in m['rows'] if q==d]
        require(e['name']==name and not e.get('invalid') and e['asset'],name)
        t,=[v for v in tracks[model] if v['active'] and v['detail']==d and v['part']==j]
        a,=[v for v in cues[model] if v['active'] and v['part']==j and v['id']==e['asset']]
        require(a['id']==t['id'] and a['name']==t['name']==name,name)
        (tr,tid,mid,stamp,info),=[m for m in a['markers'] if m[0].startswith('Skill Give Timing Track') and 'ratios' in m[-1]]
        require(tid and mid and 0<info['ratios']<=1,name)
        end=max(c['at']+c['length'] for group in t['tracks'] if group['name'].startswith('Effect Activate Timeline Track') for c in group['cuts'])
        if e['mode']==1:end=min(end,round(e['fixed']*1e6))
        at=round(stamp*1e6)
        require(0<at<end<2**31,name)
        rows.append((i,d,j,at,end,e['asset'],tid,mid))
        print('overlay',name,at,end)
    require(len(set(r[:3] for r in rows))==len(rows)==len(reserved),'missing or duplicate coverage')
    with out.open('xb') as f:
        f.write(('/* Source markers only. No game events are emitted. */\n'+''.join(' {'+','.join(str(v)+('LL' if k>=5 else '') for k,v in enumerate(r))+'},\n' for r in rows)).encode('ascii'))
if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
