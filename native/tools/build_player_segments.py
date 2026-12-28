"""Generate stock player attack and exact spoken marker data from a pinned workbench and prefab scans."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,re,json,tempfile,hashlib
from build_form_cues import build,require
def read(p):return json.loads(p.read_bytes())
def write(p,s):
    with p.open('xb') as f:f.write(s.encode('ascii'))
def voice_update(base,extra,out):
    text=base.read_text('utf8')
    pieces=text.split('[] = {\n',3)
    aliases,tail1=pieces[1].split('};\n',1)
    labels,tail2=pieces[2].split('};\n',1)
    members,tail3=pieces[3].split('};\n',1)
    def parse(s):
        rows=s.splitlines()
        keys=[x.split('"')[1] for x in rows]
        require(keys==sorted(set(keys)), 'unordered keys')
        return dict(zip(keys,rows))
    a,b=parse(aliases),parse(labels)
    old=list(b)
    m={(int(o),old[int(j)]) for o,j in re.findall(r'^ \{(\d+),(\d+)\},$',members,re.M)}
    require(len(m)==len(members.splitlines()),'duplicate owners')
    for name,(identity,events) in extra.items():
        for key in (name,identity):
            row=' {"%s",%s},'%(key,identity)
            require(a.setdefault(key,row)==row,'voice identity collision')
        for k,caption in events.items():
            require(re.fullmatch('[a-zA-Z0-9_,.-]+',k),k)
            require(re.search(r'(?<!\d)'+identity+r'(?!\d)',k),'wrong owner '+k)
            if (int(identity),k) not in m:
                require(k not in b,'existing label without membership '+k)
                b[k]=' {"%s",NULL,1,%d},'%(k,int(caption))
                m.add((int(identity),k))
    positions={k:i for i,k in enumerate(sorted(b))}
    def fmt(rows):return ''.join(rows[k]+'\n' for k in sorted(rows))
    lines=''.join(' {%d,%d},\n'%(o,positions[k]) for o,k in sorted(m))
    parts=[pieces[0],fmt(a)+'};\n'+tail1,fmt(b)+'};\n'+tail2,lines+'};\n'+tail3]
    with out.open('xb') as f:f.write('[] = {\n'.join(parts).replace('\n','\r\n').encode('utf8'))
def generate(wb,live,lang,inventory,scans,native,base,shared,out):
    sys.path.insert(0,str(wb))
    import _module_paths,stock_audition as a,faust_dialogue as dialogue,resource_catalog
    pool={}
    for group in read(live/'Assets/runtime/all_sinners_pools.json').values():
        for e in group['entries']:
            k=e['identity_id']
            if k in a._PROFILES:
                require(a._matches(k,e),'stale player '+k)
                pool[k]=e
    manifest=read(inventory)['models']
    data={};cnt=Counter();skips=[]
    for p in sorted(scans.glob('*.json')):
        for name,r in read(p).items():
            meta=manifest[name]
            require(name not in data and r['sha256']==meta['sha256'] and p.stem==meta['pair'][1],name)
            data[name]=r
    require(data.keys()==manifest.keys()=={p['name'] for rows in a._PROFILES.values() for p in rows},'incomplete')
    root=Path(resource_catalog.resolve_roots()['resource_root'])
    shared_rows={}
    prior_groups=(native/'story/stock_links.inc').read_text('utf8').split('shared_groups[]={')[1].split('};')[0]
    for proof in read(shared):
        name=proof['model']
        require(data[name]['sha256']==proof['bundle_sha256'] and proof['binding'] and proof['sources'],name)
        for src in proof['sources'].values():
            require(re.fullmatch('[0-9a-f]{32}',src['revision']),'cache key')
            path,=root.glob('*/'+src['revision']+'/__data')
            require(hashlib.sha256(path.read_bytes()).hexdigest()==src['sha256'],'shared cache changed')
        for d in proof['accepted']:
            names=proof['observed'][str(d)]
            line=' {"%s","%s",%d,%d,{%s}},'%(name,manifest[name]['identity'],d,len(names),','.join(map(json.dumps,names)))
            if line not in prior_groups.splitlines():continue
            for j,n in enumerate(names):
                prior=proof['parts']['%d/%d'%(d,j)]
                require(prior['visual'] and prior['hits'] and not prior['scene'] and prior['timeline']==n,name)
                if prior['linked']:shared_rows[name,d,j]=n
    prior=(native/'story/stock_form_cues.inc').read_text('utf8')+(native/'story/stock_link_cues.inc').read_text('utf8')
    known=set(re.findall(r'^ \{"([^"]+)","(\d+)"',prior,re.M))
    alias_text=base.read_text('utf8').split('sr_voice_labels')[0]
    groups=[];models=[];extra={};timing={};shards=defaultdict(dict)
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        for name,r in sorted(data.items()):
            meta=manifest[name];identity=meta['identity'];form=meta['form']
            require(re.fullmatch('[0-9]{5}',identity) and re.fullmatch('[a-zA-Z0-9_]+',name),name)
            require(pool[identity]['forms'][form]==name and meta['key']=='SD_Personality/'+name+'.prefab',name)
            profile=a._PROFILES[identity][form]
            require(profile['pair']==meta['pair'] and profile['bundle']==r['sha256'] and name==profile['name'],name)
            uncertain={k for k,variants in r.get('variants',{}).items() if len({tuple(e['asset'] for e in v) for v in variants})>1}
            start=len(groups)
            for k,items in sorted(r['groups'].items(),key=lambda x:int(x[0])):
                detail=int(k)
                if not (7<=detail<=16 or 24<=detail<=34):continue
                names=[e['name'] or '' for e in items]
                require(0<len(names)<=32 and all(re.fullmatch('[a-zA-Z0-9_. -]*',v) for v in names),name)
                mask=0
                for j,e in enumerate(items):
                    linked=shared_rows.get((name,detail,j))==names[j]
                    # These are authored transitions, guests and conditional outcomes.
                    # They keep their own markers but cannot replace another coin.
                    reserved=(re.search(r'(?i)(?:^|_)(?:summon|fail)(?:_|$)',names[j]) or
                              (detail==24 and re.search(r'_Timeline_[0-9]{5}$',names[j])) or
                              (identity=='11115' and detail in (14,24)))
                    if not reserved and k not in uncertain and (linked or e.get('body')) and e.get('valid') and e.get('asset') and e.get('name'):
                        mask|=1<<j
                        if linked:cnt['shared_verified']+=1
                    else:
                        skips.append([name,detail,j,names[j],'conflict' if k in uncertain else 'authored' if reserved else 'unconfirmed'])
                groups.append(' {%d,%d,0x%xu,{%s}},'%(detail,len(items),mask,','.join(map(json.dumps,names))))
                cnt['physical_slots']+=len(items)
            models.append(' {"%s","%s",%d,%d,%d,%d},'%(name,identity,form,len(pool[identity]['forms']),start,len(groups)-start))
            if (name,identity) in known:cnt['prior_voice_models']+=1;continue
            seen={};clean=[]
            for e in r['slots']:
                d,j=str(e['detail']),e['part']
                if d in uncertain:
                    matches=[v[j]['asset'] for v in r['variants'][d] if j<len(v) and v[j]['name']==e['timeline']]
                    if matches!=[e['asset']]:cnt['ambiguous_audio']+=1;continue
                    cnt['resolved_by_timeline']+=1
                key=(e['detail'],e['part'],e['start'],e['key'])
                v=(e['asset'],tuple(e['guid']))
                if key in seen:
                    require(seen[key]==v,'conflicting event')
                    cnt['collapsed_same_event']+=1;continue
                require(r['groups'][str(e['detail'])][e['part']]['asset']==e['asset'],'asset')
                clean.append(e);seen[key]=v
            if (' {"%s",%s},'%(name,identity)) not in alias_text:
                docs=dialogue.documents(lang,identity)
                bubble=Counter(k for f,rows in docs.items() if '/BattleSpeechBubbleDlg' in f for k in rows)
                extra[name]=(identity,{e['key']:bubble[e['key']]==1 for e in clean})
            shards[meta['pair'][1]][name]=dict(slots=clean,skips=r['skips'],sha256=r['sha256'])
        sub={k:manifest[k] for shard in shards.values() for k in shard}
        for rev,shard in shards.items():write(t/(rev+'.json'),json.dumps(shard))
        write(t/'selected',json.dumps({'models':sub}))
        cue=build(wb,t/'selected',t,timing,select=lambda *args:True)
    out.mkdir()
    write(out/'player_segments.inc','/* Generated by build_player_segments.py. No mask grants a live attack. */\nstatic const MosPlayerGroup player_groups[]={\n'+'\n'.join(groups)+'\n};\nstatic const MosPlayerModel player_models[]={\n'+'\n'.join(models)+'\n};\n')
    write(out/'player_cues.inc',cue)
    write(out/'player_voice_times.json',json.dumps(timing,sort_keys=True,separators=(',',':'))+'\n')
    voice_update(base,extra,out/'appearance_voice_catalog.h')
    cnt.update(models=len(models),identities=len(pool),groups=len(groups),restricted=len(skips),extra_owners=len(extra),added_models=len(timing))
    write(out/'review.json',json.dumps(dict(counts=cnt,restrictions=skips,added_owners=extra),indent=1))
    print(cnt)
if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
