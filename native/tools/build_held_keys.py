"""Bound non-looping final sprite holds by actor track duration and fixed director end."""
import json,sys,hashlib
from pathlib import Path
def check(x,why):
    if not x:raise ValueError(why)
def read(f):return json.loads(Path(f).read_bytes())
def table(prefix,src):
    def rows(s):
        raw=src.split(prefix+'_'+s+'[]={\n')[1].split('};')[0]
        return [json.loads('['+x.strip()[1:-2].replace('LL','')+']') for x in raw.splitlines()]
    return [rows(k) for k in ['models','windows','keys','layers']]
def generate(story,folder,meta,probes):
    tables=[table(prefix,(story/path).read_text('ascii')) for prefix,path in [('body','player_frames.inc'),('origin','player_origin_frames.inc')]]
    for t in probes:
        i,d,j=t['index'],t['detail'],t['part']
        name=t['model']
        model=meta[name]
        m=read(folder/(model['pair'][1]+'.json'))[name]
        models,windows,keys,layers=tables[t['role']==1]
        check(t['role'] in (0,1,3),name)
        if t['role'] not in (0,1):continue
        check(models[i][:4]==[name,model['sha256'],m['animator'],m['renderer']] and m['digest']==model['sha256'],name)
        e,=[row[j] for detail,row in m['rows'] if detail==d]
        check(e['name']==t['timeline'] and e['asset'] and not e.get('invalid'),name)
        a,b,wi,ki,elapsed=t['spans'][-1]
        w=windows[wi]
        check(w[:2]==[d,j] and w[7]==e['asset'] and w[5]<=ki<w[5]+w[6],name)
        k=keys[ki]
        bind,track,aid,at,length,rate,offset=next(c for c in e['body'] if [c[0],c[1],c[2],c[3]]==[w[8],w[9],w[10],w[2]])
        anim,curve,stop=m['clips'][str(aid)]
        last=round(stop*1000000)
        if rate!=1 or at+length-b<16000 or offset+b-at!=last or k[1]!=last:continue
        if curve:
            if curve[-1][1]!=k[2] or k[-1]:continue
        else:
            stack=sorted((int(r),v[-1][1]) for r,v in m['layered'][str(aid)].items())
            check(k[4] and stack==list(map(tuple,layers[k[3]:k[3]+k[4]])) and k[2] in [v for _,v in stack],name)
        cut,=[c for c in e['cuts'] if c[:6]==[track,aid,at,length,offset,1]]
        if cut[6]>0 or cut[7]>0 or cut[8] not in (0,2) or cut[9] is not False:continue
        if any(c[0]==track and c!=cut and c[2]<at+length and c[2]+c[3]>b for c in e['cuts']):continue
        end=at+length
        if e['mode']==1:end=min(end,round(e['fixed']*1000000))
        if end-b<16000:continue
        check(0<=a<b<end<2**31 and elapsed+b-a==t['active'] and offset+end-at<2**31,name)
        print(i,d,j,name,b,end,last)
        yield (i,d,j,b,end,last)
if __name__=='__main__':
    story,folder,inventory,short,out=map(Path,sys.argv[1:])
    rows=list(generate(story,folder,read(inventory)['models'],read(short)))
    check(rows and len(set(v[:3] for v in rows))==len(rows),'duplicates')
    with out.open('xb') as f:f.write(('/* Verified source-only final key holds. */\n'+''.join(' {'+','.join(map(str,row))+'},\n' for row in rows)).encode())
