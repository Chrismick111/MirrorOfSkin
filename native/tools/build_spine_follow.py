"""Generate motion-only intervals. Never supply skill or combat event timing."""
import json,re,sys
from pathlib import Path

def require(ok,why):
    if not ok:raise ValueError(why)
def ll(n):
    require(type(n)==int and 0<abs(n)<1<<63,'identity')
    return str(n)+'LL'
def name(v):
    require(isinstance(v,str) and re.fullmatch(r'[a-zA-Z0-9_ +.-]{1,110}',v),'name')
    return json.dumps(v)
def clock(n):
    require(type(n)==int and 0<=n<=600000000,'clock')
    return n

def build(data):
    rows=[];lookup={};excluded=[]
    for model,a in sorted(data.items()):
        require(a['identity']=='story_'+model and re.fullmatch('[0-9a-f]{64}',a['digest']),'actor')
        for key,slots in a['groups'].items():
            d=int(key)
            require(7<=d<=16 and str(d)==key and 0<len(slots)<=32,'group')
            group=[]
            for j,s in enumerate(slots):
                if not s['tracks']:
                    excluded.append([model,d,j,'no spine track'])
                    continue
                track,=s['tracks']
                layer=track['layer']
                require(s['enabled']==1 and type(layer)==int and 0<=layer<32,'layer')
                spans=[];end=0;phase=None;terminated=False
                for c in track['clips']:
                    require(c['scale']==1 and c['start']==end and clock(c['end'])>end and
                            all(u<=0 for u in c['blend']) and c['loop'] in (0,1),'cut')
                    end=c['end'];n=c['name'];sk=a['skins'][str(c['skeleton'])]
                    f=sk['motions'][n]
                    require(f['events']==0,'eventful')
                    lk=a['digest'],ll(c['reference'])
                    link=(n,c['skeleton'])
                    require(lookup.setdefault(lk,link)==link,'ambiguous animation')
                    if n.casefold() in ('idle','default','standby','wait'):
                        require(spans,'idle before attack')
                        terminated=True
                        excluded.append([model,d,j,'idle',c['start']]);continue
                    require(not terminated,'restart after idle')
                    level=re.fullmatch(r'atk_lv([1-9]\d?)\+skill[1-9]\d*',n)
                    if level:
                        pid,phase_name=a['phases']['phase_Lv'+level[1]]
                        require(phase_name.endswith('_Lv'+level[1]) and pid,'phase')
                    else:
                        require(not a['phases'] and re.fullmatch(r'skill[1-9]\d*(?:_\d+)*',n),'role')
                        pid=0;phase_name=''
                    pair=pid,c['skeleton']
                    if phase is None:phase=pair
                    require(pair==phase,'mixed phase')
                    if not f['changes'] or not f['intervals']:
                        excluded.append([model,d,j,'no motion',c['start']]);continue
                    period=clock(f['period']);offset=clock(c['offset'])
                    require(0<period and offset<period and
                            (not c['loop'] or end-c['start']<=32*period),'playback')
                    # A repeated clip may end a few milliseconds into its
                    # next cycle. Only retain complete cycles after the first.
                    finish=offset+end-c['start']
                    cycles=max(1,finish//period) if c['loop'] else 1
                    for repeat in range(cycles):
                        prev=-1
                        for lo,hi in f['intervals']:
                            require(prev<clock(lo)<clock(hi)<=period,'bone interval')
                            prev=hi
                            start=max(lo,offset-repeat*period)
                            stop=min(hi,finish-repeat*period)
                            if stop<=start:continue
                            spans.append([name(model),name(a['identity']),name(a['digest']),name(s['name']),name(n),
                                name(phase_name) if pid else '""',d,j,len(slots),layer,start,stop,
                                *map(ll,(a['root'],a['component'],sk['skin'],sk['component'],c['skeleton'])),
                                ll(pid) if pid else '0',*map(ll,(s['asset'],track['track'],c['clip'],c['reference'])),
                                int(n!=c['label'])])
                if spans:group.append(spans)
            if group:
                require(len(group)==len(slots),'sparse group')
                for spans in group:
                    require(0<sum(r[11]-r[10] for r in spans)<2**31,'elapsed')
                    rows.extend(spans)
    require(rows,'empty')
    return 'static const SpineSlice spine_slices[]={\n'+''.join(' {'+','.join(map(str,r))+'},\n' for r in rows)+'};\n',excluded

if __name__=='__main__':
    s,why=build(json.loads(Path(sys.argv[1]).read_bytes()))
    Path(sys.argv[2]).write_text(s,encoding='ascii')
    print('slices',s.count(' {'))
    for r in why:print(*r)
