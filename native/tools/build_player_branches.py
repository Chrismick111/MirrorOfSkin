"""Generate a separate visual clock for non-attack branches of the stock roster."""
from pathlib import Path
import json,re,sys,hashlib
from build_player_frames import read,require,skill_sprite
from build_follow_clock import intervals

def classify(name):
    found=re.findall(r'(?i)(?:^|_)(start|ready|reload|fail)(?=_|$)',name)
    if len(found)!=1:return ''
    return found[0].lower()

def render_keys(m,e,role):
    # Intersect the local animation, the physical cut and the director.
    # Never borrow failure or grab scenes, even if they include skill sprites.
    if role not in ('ready','start','reload') or not e['body'] or e.get('invalid'):return []
    if len({(b,tr) for b,tr,*_ in e['body']})!=1 or m['shared']:return []
    if any('grab' in (s or '').casefold() for s in e['tracks']):return []
    ranges=[];data=[]
    limit=round(e['fixed']*1e6) if e['mode']==1 else 2147483647
    require(e['mode'] in (0,1) and 0<limit<2147483648,e['name'])
    for bind,track,aid,start,duration,rate,offset in e['body']:
        cuts=[x for x in e['cuts'] if x[:6]==[track,aid,start,duration,offset,rate]]
        if len(cuts)!=1 or max(cuts[0][6:8])>0 or cuts[0][8:]!=[0,False]:return []
        if rate!=1 or not track or not aid or min(start,offset)<0 or duration<=0:return []
        anim,keys,stop=m['clips'][str(aid)]
        if not anim or anim.split('_')[0].lower()!=m['model'].split('_')[1].lower():return []
        if not stop or not keys:return []
        for j,(at,sid,label,_) in enumerate(keys):
            end=keys[j+1][0] if j+1<len(keys) else round(stop*1e6)
            if not sid or sid in m['poses']:continue
            if not (skill_sprite(label) or role=='reload' and re.fullmatch('reload_[0-9,]+',label,re.I)):continue
            lo=start+max(0,at-offset)
            hi=min(limit,start+duration,start+min(end,round(stop*1e6))-offset)
            if hi<=lo:continue
            require(hi<2147483648 and hi-start+offset<2147483648,e['name'])
            ranges.append((lo,hi,len(data),j))
            data.append((start,offset,bind,track,aid,sid))
    # Reserve overlaps. No extrapolation, dead time or repeat-last-pose fallback.
    result=[];elapsed=0
    for a,b,w,_ in intervals(ranges):
        result.append((a,b,elapsed,*data[w]))
        elapsed+=b-a
    return result

def generate(manifest,folder,story,out):
    roster=read(manifest)['models']
    raw=(story/'player_segments.inc').read_text('ascii')
    groups=raw.split('};')[0].splitlines()[2:]
    players=re.findall(r'\{"(\w+)","(\d+)",(\d+),(\d+),(\d+),(\d+)\}',raw)
    require(len(players)==len(roster),'incomplete roster')
    rows={};clips=[];labels={};proof=[];reserved=set()
    for file in folder.glob('*.json'):
        for name,m in read(file).items():
            meta=roster[name]
            require(name not in rows and name==m['model'] and file.stem==meta['pair'][1] and m['digest']==meta['sha256'],name)
            rows[name]=m
    for i,(name,identity,form,_,offset,count) in enumerate(players):
        if name not in rows:continue
        m=rows[name]
        require(roster[name]['identity']==identity and int(form)==roster[name]['form'],name)
        for group in groups[int(offset):int(offset)+int(count)]:
            d,num,bits=group.strip(' {').split(',')[:3]
            d,num=int(d),int(num)
            candidates=[row for dd,row in m['rows'] if dd==d]
            if len(candidates)!=1:continue
            items=candidates[0]
            if len(items)!=num:continue
            for j,e in enumerate(items):
                if not e or not e.get('asset') or e.get('invalid') or e['name']!=group.split('"')[2*j+1]:continue
                role=classify(e['name'])
                if 'Grab' in e['tracks'] and not e['body']:role='grab'
                if not role and e['body'] and all(m['clips'][str(v[2])][1] and
                    all(re.fullmatch(r'Booster_\d+',k[2] or '',re.I) for k in m['clips'][str(v[2])][1]) for v in e['body']):role='booster'
                # Plain numbered timelines can be prop tracks or an end hold.
                # A local clip offset at its exclusive end carries no motion.
                hold=e['body'] and all(v[5]==1 and m['clips'][str(v[2])][2] and
                    v[6]>=round(m['clips'][str(v[2])][2]*1e6) for v in e['body'])
                if hold or role in ('grab','booster'):reserved.add(e['name'])
                if not role:continue
                labels.setdefault(name,dict(bundle=m['digest'],parts={} ))['parts'][f'{d}/{j}']=role
                active=render_keys(m,e,role)
                info=dict(model=name,detail=d,part=j,role=role,timeline=e['name'],active=len(active),
                    sprites=len({v[-1] for v in active}),eligible=False)
                proof.append(info)
                if len({v[-1] for v in active if v[1]-v[0]>=16666})<2:continue
                require(m['animator'] and m['renderer'] and not m.get('shared'),name)
                skill=re.search(r'(?i)_S(\d+)_',e['name'])
                variant=re.search(r'(?i)_Ready_(\d+)$',e['name'])
                if role!='reload' and not skill:continue
                info['eligible']=True
                info['static_binding']=all(x[5] for x in active)
                info['first']=active[0][0];info['last']=active[-1][1]
                size=active[-1][2]+active[-1][1]-active[-1][0]
                seq=(i,d,j,('start','ready','reload').index(role)+1,int(skill[1]) if skill else 0,
                     int(variant[1]) if variant else 1,len(clips),len(active),size,e['asset'])
                info['record']=seq
                clips.extend(active)
    require(clips,'no special body keys')
    def array(t,key,records,ints):
        return 'static const '+t+' '+key+'[]={\n'+''.join(' {'+','.join(str(v)+('LL' if i>=ints else '') for i,v in enumerate(row))+'},\n' for row in records)+'};\n'
    text='/* Generated. Dedicated branch clocks only. */\n'
    text+=array('MosBranchKey','branch_keys',clips,5)
    text+=array('MosBranchRow','branch_rows',(x['record'] for x in proof if x['eligible']),9)
    out.mkdir()
    excluded='/* Body evidence rules out a generic strike. */\n'+''.join(json.dumps(s)+',\n' for s in sorted(reserved))
    for file,data in [('player_branches.inc',text),('player_nonattacks.inc',excluded),('player_branches.json',json.dumps(labels,sort_keys=True,separators=(',',':'))+'\n'),('details.json',json.dumps(proof,indent=1))]:
        b=data.encode('ascii')
        with (out/file).open('xb') as f:f.write(b)
        print(file,len(b),hashlib.sha256(b).hexdigest())
    print(len(rows),len(proof),sum(x['eligible'] for x in proof),len(clips))

if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
