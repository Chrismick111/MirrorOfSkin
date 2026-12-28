"""Generate subtractive ordinary-attack rules from stock workbench evidence."""
import json, re
from copy import deepcopy
from pathlib import Path

def project(pool, records):
    names={r['model'] for r in records}
    aliases={}
    for group in pool.values():
        for e in group['entries']:
            name=e.get('appearance_name')
            if name in names:
                aliases.setdefault(name,set()).add(e['identity_id'])
    if set(aliases)!=names or any(len(ids)!=1 for ids in aliases.values()):
        raise ValueError('Missing or ambiguous pool model')
    result={name:next(iter(ids)) for name,ids in sorted(aliases.items())}
    for group in pool.values():
        for e in group['entries']:
            if e.get('identity_id') in result.values() and result.get(e.get('appearance_name'))!=e['identity_id']:
                raise ValueError('Ambiguous pool identity')
    return result

def include_installed(before,after,contracts,aliases,has_body_motion):
    """An empty new scan cannot remove an old selectable SST1 row from the test."""
    expanded=deepcopy(before)
    old={r['model']:r for r in expanded}
    current={r['model']:r for r in after}
    if set(contracts)!={m for m,r in current.items() if not r['accepted']}:
        raise ValueError('Incomplete installed fallback set')
    for model,c in contracts.items():
        row=current[model]; prev=old[model]
        if (c['identity']!=aliases[model] or c['bundle']!=row['bundle_sha256'] or
            c['model_revision']!=row['revision'] or not c['slots']):
            raise ValueError('Installed appearance drift: '+model)
        extra=[]
        for key,names in c['slots'].items():
            d=int(key)
            if (str(d)!=key or not (7<=d<=16 or 24<=d<=34) or not names or
                names!=row['observed'].get(key) or len(row['body'][key])!=len(names)):
                raise ValueError('Mismatched installed timeline: '+model)
            if (not row.get('authored',{}).get(key) and
                any(has_body_motion(*part) for part in row['body'][key])):
                raise ValueError('A usable slot must not be demoted: '+model)
            if d not in prev['accepted']:
                extra.append(d)
        if sorted(extra)!=c['add']:raise ValueError('Incorrect legacy delta')
        prev['accepted'].extend(sorted(extra))
    return expanded

def installed_inputs(base,wb,before,after,aliases,has_body_motion):
    rules=wb/'pool/stock_attack_rules.json'
    proof=base/'contracts.json'
    if not rules.exists() and not proof.exists():return before
    catalog=json.loads(rules.read_bytes())
    if proof.exists() and json.loads(proof.read_bytes())['rules']!=catalog:
        raise ValueError('Workbench rules and installed evidence disagree')
    return include_installed(before,after,catalog,aliases,has_body_motion)

def emit(before, after, aliases, has_body_motion):
    rows=[]
    prior={r['model']:r for r in before}
    if len(prior)!=len(before) or sorted(prior)!=sorted(r['model'] for r in after):
        raise ValueError('Invalid observation set')
    for r in after:
        name=r['model']
        identity=aliases[name]
        if not all(re.fullmatch(r'[A-Za-z0-9_]{1,127}',n) for n in (name,identity)):
            raise ValueError(name)
        prev=prior[name]
        for key in ('revision','bundle_sha256','observed'):
            if prev[key]!=r[key]:raise ValueError('Cache changed: '+name)
        keep=[]
        for d in prev['accepted']:
            key=str(d)
            clips=r['body'][key]
            n=len(clips)
            if not 1<=n<=32 or n!=len(r['observed'][key]) or not all(isinstance(c,list) for c in clips):
                raise ValueError('Missing body evidence: '+name)
            bits=sum(1<<i for i,c in enumerate(clips) if has_body_motion(*c))
            if r.get('authored',{}).get(key):bits=0
            if r.get('ordinary') is not None and bits!=r['ordinary'][key]:
                raise ValueError('Mask mismatch: '+name)
            if bits==(1<<n)-1:
                keep.append(d)
                if prev['motion'][key]!=r['motion'][key]:raise ValueError('Timing changed: '+name)
            else:
                rows.append((name,identity,d,n,bits))
        if keep!=r['accepted']:raise ValueError('Unexpected scan change: '+name)
    if not rows:raise ValueError('Empty evidence')
    return '/* Generated stock exclusions. Application never grants a new slot. */\n'+''.join(
        ' {"%s","%s",%d,%d,UINT32_C(%d)},\n'%row for row in sorted(rows))

if __name__=='__main__':
    import sys
    pool,base=map(Path,sys.argv[1:])
    root=Path(__file__).resolve().parents[1]
    wb=root.parent/'MirrorOfSkin/Workbench'
    sys.path[:0]=[str(wb),str(wb/'scan')]
    from skin_motions import has_body_motion
    after=json.loads((base/'after.json').read_bytes())
    aliases=project(json.loads(pool.read_bytes()),after)
    before=json.loads((base/'baseline.json').read_bytes())
    before=installed_inputs(base,wb,before,after,aliases,has_body_motion)
    text=emit(before,after,aliases,has_body_motion)
    (base/'aliases.json').write_bytes(json.dumps(aliases,indent=2).encode())
    (root/'story/wearer_masks.inc').write_bytes(text.encode('ascii'))
