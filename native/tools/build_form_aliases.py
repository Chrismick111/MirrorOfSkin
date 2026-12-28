"""Verify alternate stock prefabs against a shipped pool and AP16 model inventory."""
import hashlib,json,re,sys
from pathlib import Path
def require(b,reason):
    if not b:raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def build(story,catalog,inventory,out,proof,sparse):
    raw=catalog.read_bytes()
    rows={}
    for group in json.loads(raw).values():
        for r in group['entries']:
            rows.setdefault(r['identity_id'],[]).append(r)
    inv=json.loads(inventory.read_bytes())['models']
    table=(story/'player_segments.inc').read_text('ascii')
    bodies=(story/'player_frames.inc').read_text('ascii')
    groups=[(int(d),int(n)) for d,n in re.findall(r'\{(\d+),(\d+),0x\w+,\{',table)]
    models=re.findall(r'\{"(\w+)","(\d+)",(\d+),(\d+),(\d+),(\d+)\}',table)
    aliases=[]
    for i,(model,num,form,size,start,count) in enumerate(models):
        if int(size)<2 or not int(form):continue
        label='story_'+model
        if label not in rows:continue
        ref=inv[model]
        require(ref['identity']==num and ref['form']==int(form) and ref['forms'][int(form)]==model,model)
        require(all(r['forms']==ref['forms'] for r in rows[num]),num)
        require(ref['internal'].endswith('/'+model+'.prefab'),model)
        require(('{"'+model+'","'+ref['sha256']+'"') in bodies,model)
        require(len(label)<64 and len(rows[label])==1,label)
        entry=rows[label][0]
        meta=entry['story_metadata']
        require(not entry.get('forms') and entry['appearance_name']==meta['AppearanceName']==model,label)
        require(entry['asset_key']=='SD_Personality/'+model+'.prefab',label)
        declared={x['motionDetail']:len(x['motionTimelineDatas']) for x in meta['motionList']}
        require(len(declared)==len(meta['motionList']),label)
        slots=groups[int(start):int(start)+int(count)]
        require(len(slots)==int(count) and all(declared.get(d,n)==n for d,n in slots),label)
        missing=[d for d,n in slots if d not in declared]
        aliases.append(dict(index=i,identity=label,owner=num,form=int(form),digest=ref['sha256'],
                            physical=dict(slots),missing=missing))
    require(aliases and len({r['identity'] for r in aliases})==len(aliases),'duplicate')
    content='/* Single-prefab pool keys. Never infer by prefix or grant a motion bit. */\n'
    content+=''.join(' {"%s",%d},\n'%(r['identity'],r['index']) for r in aliases)
    with out.open('xb') as f:f.write(content.encode('ascii'))
    with sparse.open('xb') as f:
        f.write(('/* Metadata omissions from the catalog. Fixtures only. */\n'+
                 ''.join(' {%d,%d},\n'%(r['index'],d) for r in aliases for d in r['missing'])+
                 ' {-1,-1},\n').encode('ascii'))
    with proof.open('x') as f:json.dump(dict(catalog=sha(raw),inventory=sha(inventory.read_bytes()),aliases=aliases),f,indent=2)
    print('aliases',len(aliases),'catalog slots absent',sum(len(a['missing']) for a in aliases))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
