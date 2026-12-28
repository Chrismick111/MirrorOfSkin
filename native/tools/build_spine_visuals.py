"""Project presentation-only stock tracks. Never emit timings for gameplay."""
import math,re

def emit(records,after,aliases):
    known={r['model']:r for r in after}
    def q(s):
        if not re.fullmatch(r'[a-zA-Z0-9 +_.-]{1,127}',s):raise ValueError('invalid string')
        return '"'+s+'"'
    def pid(s):
        n=int(s)
        if not -(2**63)<n<2**63 or not n or str(n)!=s:raise ValueError('bad asset reference')
        return str(n)+'LL'
    rows=[];seen=set()
    for model,record in sorted(records.items()):
        row=known[model]
        if row['bundle_sha256']!=record['digest']:raise ValueError('revision mismatch')
        for p in record['presentations']:
            slot=(model,p['detail'],p['part'])
            if slot in seen or not 0<=slot[2]<32 or p['changes']<=0:raise ValueError('invalid visual')
            seen.add(slot)
            if row['observed'][str(slot[1])][slot[2]]!=p['timeline']:raise ValueError('slot mismatch')
            if type(p['layer']) is not int or not 0<=p['layer']<32:raise ValueError('layer mismatch')
            t,d=p['start'],p['duration']
            if not (0<=t<=600 and 0<d<=600 and round(d*1e6)>0):raise ValueError('invalid interval')
            values=list(map(q,[model,aliases[model],record['digest'],p['timeline'],p['phase'],p['animation']]))
            values+=list(map(pid,[p['phase_id'],p['skeleton_id'],p['animation_id']]))
            values+=list(map(str,[slot[1],slot[2],p['layer'],round(t*1e6),round(d*1e6)]))
            rows.append(' {'+','.join(values)+'},')
    if not rows:raise ValueError('empty proof')
    return '\n'.join(['/* Generated Spine visuals. No damage or callback ownership. */',*rows,''])
