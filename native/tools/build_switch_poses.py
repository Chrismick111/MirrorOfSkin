"""Generate visual-only poses from stock multi-root GameObject activation tracks.
No hit markers, combat callbacks or control of body damage states."""
import re,zlib,json,sys
from pathlib import Path
from collections import defaultdict
from story_nodes import switches,require

def ll(n):
    require(type(n)==int and 0<abs(n)<1<<63,'identity')
    return str(n)+'LL'

def find_frames(q,primary,asset):
    tree=q['tree']
    names=defaultdict(list)
    for key,t in tree.items():
        require(zlib.crc32(t['path'].encode())==t['crc'],'tree path')
        names[t['crc']].append(t)
    def node(h):
        require(len(names[h])==1,'ambiguous hierarchy')
        return names[h][0]
    def path(h):return node(h)['path']
    parts=set(q['parts'])
    require(len(parts)==len(q['parts']) and parts<=set(map(int,q['renderers'])),'part IDs')
    default=q['renderers'][str(primary)]
    require(not any(default['sprite'].values()) and default['full'].endswith('/[SpRenderer]Default'),'primary')
    pivot=default['full'].rsplit('/',1)[0]
    prefix=pivot+'/[SpRenderer]SkillList/'
    require(all(b['typeID']==1 for b in asset['bindings']) and not asset['refs'],'switches only')
    for lo,hi,state in switches(dict(asset,stop=asset['stop']/1e6)):
        require(state.get(default['path'])==0 and path(default['path'])==default['full'],'default visible')
        active=[path(h) for h,v in state.items() if v]
        leaves=[s for s in active if not any(x.startswith(s+'/') for x in active)]
        require(len(leaves) in (1,2,3) and all(s.startswith(prefix) for s in leaves),'active roots')
        body=[];layers={};pairs={};roots=[]
        for leaf in leaves:
            token=leaf[len(prefix):]
            match=re.fullmatch(r'\[SpRenderer\]skill(\d+)/Pivot/skill\1(?:_(body|cape|root) )?(\d+)',token,re.I)
            if not match:match=re.fullmatch(r'\[SpRenderer\]skill(\d+)/Pivot/skill\1(_)(\d+)',token,re.I)
            require(match,'pose root '+token)
            is_body=match[2] in ('_','body')
            if is_body:body.append(leaf)
            roots.append(node(zlib.crc32(leaf.encode()))['owner'])
            for n in range(1,len(leaf.split('/'))+1):
                parent='/'.join(leaf.split('/')[:n]);h=zlib.crc32(parent.encode())
                require(path(h)==parent and state.get(h,node(h)['enabled']),'inactive parent')
            found=set()
            for key,r in q['renderers'].items():
                full=r['full']
                if full!=leaf and not full.startswith(leaf+'/'):continue
                rid=int(key)
                require(rid in parts and r['enabled'] and rid not in layers and
                        not r['sprite']['m_FileID'] and r['sprite']['m_PathID'] and r['label'],'part')
                require(path(r['path'])==full and node(r['path'])['sprites']==[rid],'wrong renderer')
                label=r['label']
                if is_body:
                    segs=full[len(leaf)+1:].split('/')
                    require(len(segs)==2 and node(zlib.crc32((leaf+'/'+segs[0]).encode()))['enabled'],'part layout')
                    label=re.sub(r'_\d+$','',label)
                    require(label in ('head','head dead','body','body dead','neck','L arm','R arm','leaf','jewel','cape','R cape') and label not in found,'part role '+label)
                    if label.split()[0] in ('head','body'):pairs[label]=rid
                else:
                    require(full==leaf and label==leaf.split('/')[-1],'accessory')
                found.add(label)
                layers[rid]=r['sprite']['m_PathID']
            if is_body:require({'head','head dead','body','body dead','neck','L arm','jewel','leaf'}<=found and len({'R arm','R cape'}&found)==1,'missing body')
            else:require(len(found)==1,'missing accessory')
        require(len(body)==1 and 4<len(layers)<=63 and len(set(roots))==len(roots),'body')
        stack=sorted(layers.items())
        masks=[sum(1<<i for i,(r,_) in enumerate(stack) if r not in
                   (pairs['head'+('' if dead&1 else ' dead')],pairs['body'+('' if dead&2 else ' dead')])) for dead in range(4)]
        yield lo,hi,stack,sorted(roots),masks

def generate(data):
    stacks=[];poses=[];slots=[]
    for name,x in sorted(data.items()):
        r=x['record'];s=x['source'];q=r['proof']
        require(name==s['model'] and s['identity']=='story_'+name and s['current']==r['digest'] and
                re.fullmatch(r'[0-9a-f]{64}',r['digest']) and re.fullmatch(r'\w{1,57}',name,re.ASCII),'model')
        require(q['rootOwner']==r['go'] and q['rootInfo']==[[r['animator'],r['go'],True]] and q['director'],'actor')
        for token,p in sorted(r['parts'].items()):
            d,j=map(int,token.split('/'))
            group=s['sections'][str(d)];f=group[j]
            require(f['asset']==p['timeline'] and f['name']==p['name'] and re.fullmatch(r'[\w ()-]+',p['name'],re.ASCII),'slot')
            c,=p['clips'];track=c['track'];rec,=p['records'];clock=rec['clock']
            asset=q['clips'][str(c['aid'])]
            require(q['roots'][str(track)]==dict(timeline=p['timeline'],name=rec['role'],live=[[c['aid'],0,c['duration']]]) and
                    not q['targets'].get(str(track)) and not c['binding'] and
                    rec['parent']==p['timeline'] and rec['pid']==c['aid'] and rec['track']==track and rec['mode']=='scheduled' and not rec['file'] and
                    c['enabled'] and c['speed']==1 and c['start']==c['offset']==0 and c['startBlend']<=0 and c['endBlend']<=0 and
                    not clock['loop'] and not clock['begin'] and clock['scheduled']==1 and
                    0<asset['stop']==round(clock['end']*1e6)<=c['duration']<=round(f['duration']*1e6),'clip')
            first=len(poses);cursor=0
            for lo,hi,stack,roots,masks in find_frames(q,r['renderer'],asset):
                require(lo==cursor and hi>lo,'gap')
                poses.append([lo,hi,len(stacks),len(stack),len(roots),'{'+','.join(map(ll,roots))+'}','{'+','.join(map(str,masks))+'}'])
                stacks.extend(stack);cursor=hi
            require(cursor==asset['stop'] and len(poses)-first>=2,'motion')
            slots.append([json.dumps(v) for v in (name,s['identity'],r['digest'],p['name'])]+
                         [d,j,len(group),first,len(poses)-first,cursor]+list(map(ll,(r['go'],r['animator'],r['renderer'],p['timeline'],track,c['aid']))))
    def table(typ,var,rows):
        return 'static const '+typ+' '+var+'[]={\n'+''.join(' {'+','.join(map(str,row))+'},\n' for row in rows)+'};\n'
    return table('MosBodyLayer','switch_layers',[(ll(a),ll(b)) for a,b in stacks])+table('SwitchPose','switch_poses',poses)+table('SwitchAsset','switch_assets',slots)
if __name__=='__main__':
    Path(sys.argv[2]).write_text(generate(json.loads(Path(sys.argv[1]).read_bytes())),encoding='ascii')
