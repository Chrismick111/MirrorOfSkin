"""Join one real source trigger with one model-specific target recording."""
from pathlib import Path
from build_scene_sprites import inputs,build,read,need
import re,json

def emit_lines(folder):
    profile,graphs,files=inputs(folder)
    rows=build(profile,graphs,files)
    src=profile['source'];d=profile['detail']
    contract=read(folder/'speech.json')
    voices={k:v for p in (folder/'sound').glob('*.json') for k,v in read(p).items()}
    voices[src]=contract['source']
    def literal(v):
        need(re.fullmatch(r'[a-zA-Z0-9_-]{1,127}',v),'name')
        return json.dumps(v)
    def marker(m,detail,part):
        scan=voices[m]
        asset=graphs[m]['record']
        need(scan['go']==asset['go'] and scan['sha256']==asset['digest'],'voice source')
        row,=[r for r in scan['slots'] if r['detail']==detail and r['part']==part]
        part=asset['parts'][f'{detail}/{part}']
        need(row['asset']==part['timeline'] and row['timeline']==part['name'] and row['track'] and
             row['start']>=0 and len(row['guid'])==4 and any(row['guid']) and
             all(type(x) is int and 0<=x<2**32 for x in row['guid']),'marker')
        return row
    def guid(c):return '{'+','.join('0x%08xu'%x for x in c['guid'])+'}'
    lines=['static const MosSceneCue scene_cues[]={']
    for label in ('base','reference'):
        m=profile[label]
        for j,t in enumerate(profile['parts']):
            original=marker(src,d,j)
            detail,part=map(int,t.split('/')) if label=='base' else (profile['reference_detail'],j)
            cue=marker(m,detail,part)
            bubble=detail in contract['contracts']['story_'+m][3].get(cue['key'],[])
            # The event must be seen in a continuous, confirmed actor cut.
            at=original['start']
            span,=[x for x in rows if x[0]==j and x[8]<=at<x[9]]
            end=span[9]
            for r in rows:
                if r[0]==j and r[8]==end and r[3:6]==span[3:6]:end=r[9]
            lines.append(' {%s,%s,%s,%s,%d,%d,%d,%d,%d,%s,%s},'%(
                literal(src),literal(m),literal(original['key']),literal(cue['key']),
                d,j,at,end,int(bubble),guid(original),guid(cue)))
    return '\n'.join(lines+['};',''])
