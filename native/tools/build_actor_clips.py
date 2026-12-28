"""Visual-only clips linked by root AnimatorController states, never by filename alone."""
from pathlib import Path
import json,re,zlib,sys
from actor_body_keys import body_indices
from story_nodes import require
def ll(n):
    require(type(n)==int and -(1<<63)<n<1<<63,'id')
    return str(n)+'LL'
def extract(actor,c):
    require(not c['eventCount'] and not c['start'] and not c['loop'] and 0<c['stop']<=30 and
            not c['dense']['m_CurveCount'] and not c['constants']['data'],'not a plain visual clip')
    anim={'m_ClipBindingConstant':{'pptrCurveMapping':c['refs'],'genericBindings':c['bindings']},
          'm_MuscleClip':{'m_Clip':{'data':{'m_StreamedClip':c['stream']}}}}
    parts=actor['parts'];primary=actor['renderer'];layered=bool(parts)
    require(len(set(parts+[primary]))==len(parts)+1<=63,'renderer count')
    ids=sorted(parts+[primary]);paths={}
    for rid in ids:
        r=actor['renderers'][str(rid)]
        h=zlib.crc32(r['full'].encode())
        require(r['enabled'] and r['active'] and r['path']==h and h not in paths,'renderer')
        t,=[t for t in actor['tree'].values() if t['crc']==h]
        require(t['path']==r['full'] and t['sprites']==[rid],'tree')
        paths[h]=rid
    if layered:require(not actor['renderers'][str(primary)]['sprite']['m_PathID'],'nonempty primary')
    curves={}
    for b in c['bindings']:
        k=b['typeID'],b['attribute'],b['customType'],b['isPPtrCurve']
        group=curves.setdefault(b['path'],set())
        require(k not in group and not any(b['script'].values()),'duplicate curve')
        group.add(k)
    required={(4,1,0,0),(212,0,23,1)}
    if layered:required.update({(4,4,4,0),(4,3,0,0),(212,3762991556,26,0)})
    require(curves and all(v==required for v in curves.values()),'curve shape')
    clock=None;columns={};bound=set()
    for path in curves:
        keys=body_indices(anim,path)
        times=[t for t,_ in keys]
        if clock is None:clock=times
        require(len(times)>1 and times==clock and times[-1]<round(c['stop']*1e6),'key alignment')
        refs=[c['refs'][i] for _,i in keys]
        require(len(set(i for _,i in keys))==len(keys) and all(i not in bound for _,i in keys),'duplicate reference')
        bound.update(i for _,i in keys)
        if path not in paths:
            # A shared clip can contain only empty keys for an absent renderer.
            require(not any(refs) and all(t['crc']!=path for t in actor['tree'].values()),'unresolved active path')
            continue
        rid=paths[path]
        require(not layered or rid!=primary,'undeclared layer')
        columns[rid]=refs
    require(len(bound)==len(c['refs']),'unaccounted reference')
    seen=set()
    for i,t in enumerate(clock):
        row=[];labels=set();known=set();vis=0
        for pos,rid in enumerate(ids):
            ref=columns[rid][i] if rid in columns else None
            row.append((rid,ref[1] if ref else 0))
            if not ref:continue
            require(ref[0]==0 and ref[1] and ref[2]=='Sprite','foreign sprite')
            vis|=1<<pos
            if layered:
                m=re.fullmatch(r's(\d+)_f(\d+)_l(\d+)_p(\d+)_nd',ref[3])
                require(m and int(m[2])==i+1 and actor['renderers'][str(rid)]['full'].endswith(
                    '/AnimRenderRoot/p'+m[4]+'_nd/Layer_'+m[3]),'layer ownership')
                labels.add(m[1]);known.add(int(m[3]))
            else:require(re.fullmatch(r'skill\d+(?:_\d+)?',ref[3],re.I),'non skill')
        if layered:require(len(labels)==1 and known==set(range(1,vis.bit_count()+1)) and len(known)>1,'incomplete layer set')
        require(vis,'empty picture')
        seen.add(tuple(row))
        yield t,clock[i+1] if i+1<len(clock) else round(c['stop']*1e6),vis,row
    require(len(seen)>1,'stationary')
def generate(rows):
    layers=[];frames=[];assets=[]
    for name,r in sorted(rows.items()):
        a=r['actor']
        require(r['digest']==a['digest'] and re.fullmatch('[0-9a-f]{64}',a['digest']) and
                a['identity']=='story_'+name and re.fullmatch(r'\w{1,57}',name,re.ASCII),'identity')
        host,=[c for c in r['controllers'] if not c['path']]
        cid=host['controller']
        require(host['enabled'] and host['owner']==a['animator'] and r['root']==a['go'] and
                a['rootInfo']==[[a['animator'],a['go'],1]] and not cid[0] and cid[1] and cid[2]=='AnimatorController','root')
        names=dict(host['names'])
        machine,=host['states']['m_StateMachineArray']
        require(len(host['states']['m_LayerArray'])==1 and len(names)==len(host['names']),'state layer')
        seen=set();shared={}
        for item in machine['data']['m_StateConstantArray']:
            state=item['data'];label=names[state['m_NameID']]
            if not re.fullmatch('S[1-9]',label) or not state['m_BlendTreeConstantArray']:continue
            tier=int(label[1:])
            full=names[state['m_FullPathID']]
            require(full=='Base Layer.'+label and zlib.crc32(full.encode())==state['m_FullPathID'] and
                    tier not in seen and state['m_BlendTreeConstantIndexArray']==[0] and state['m_Speed']==1 and
                    not any(state[k] for k in ('m_Loop','m_Mirror','m_CycleOffset','m_SpeedParamID','m_TimeParamID',
                                             'm_MirrorParamID','m_CycleOffsetParamID')),'state')
            seen.add(tier)
            tree,=state['m_BlendTreeConstantArray'];node,=tree['data']['m_NodeArray']
            v=node['data']
            require(not v['m_ChildIndices'] and not v['m_Mirror'] and not v['m_CycleOffset'] and 0<=v['m_ClipID']<len(host['clips']),'blend')
            f,aid,kind,clipname=host['clips'][v['m_ClipID']]
            clip=r['clips'][str(aid)]
            require(not f and aid and kind=='AnimationClip' and clipname==clip['name'] and
                    re.fullmatch(r'\w+_S\d+',clipname,re.ASCII),'asset')
            if aid not in shared:
                first=len(frames)
                for start,end,mask,row in extract(a,clip):
                    frames.append([start,end,len(layers),len(row),str(mask)+'ULL'])
                    layers.extend(row)
                shared[aid]=(first,len(frames)-first,tier)
            first,count,origin=shared[aid]
            assets.append([json.dumps(z) for z in (name,a['identity'],a['digest'],clipname)]+
                 [tier,origin,first,count,frames[first+count-1][1],str(state['m_FullPathID'])+'u']+
                 [ll(z) for z in (a['go'],a['animator'],a['renderer'],cid[1],aid)])
    require(assets,'empty')
    def table(t,k,rows):
        return 'static const '+t+' '+k+'[]={\n'+''.join(' {'+','.join(map(str,row))+'},\n' for row in rows)+'};\n'
    return table('MosBodyLayer','actor_layers',[(ll(a),ll(b)) for a,b in layers])+table('ActorFrame','actor_frames',frames)+table('ActorClip','actor_clips',assets)
if __name__=='__main__':Path(sys.argv[2]).write_text(generate(json.loads(Path(sys.argv[1]).read_bytes())),encoding='ascii')
