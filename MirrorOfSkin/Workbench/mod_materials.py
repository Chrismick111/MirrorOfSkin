"""Read-only workbench references, deliberately separate from native battle events."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
from threading import Lock

from framepack_dialogue import MAX_WAV, _valid_wav, _checked_wav
from skill_ui import _archive_index, _identifier, _index, _key, _levels, _scope_data, _regular

_LIMIT = 32 * 1024**2
_META = 512 * 1024
_ID = re.compile(r'story_WBImp_[0-9a-f]{24}')


def preview_wave(data):
    # Correct derived fields in a private preview only. Keep the PCM payload intact.
    import struct
    if (44 < len(data) <= MAX_WAV and data[:4]==b'RIFF' and data[8:20]==b'WAVEfmt \x10\0\0\0'
            and data[36:40]==b'data' and int.from_bytes(data[4:8],'little')==len(data)-8
            and int.from_bytes(data[40:44],'little')==len(data)-44):
        fmt,ch,hz,rate,align,bits=struct.unpack_from('<HHIIHH',data,20)
        if (fmt==1 and ch in (1,2) and 8000<=hz<=192000 and bits==16 and align==ch
                and rate==hz*ch and (len(data)-44)%(2*ch)==0):
            data=data[:28]+struct.pack('<IH',rate*2,align*2)+data[34:]
    return _checked_wav(data,require_signal=True,normalize=True)


import math
from io import BytesIO

_MAX_SCENE=6*1024**2

def _need(ok):
    if not ok:raise ValueError('骨骼结构或动画暂不支持')

def _num(x):
    _need(type(x) in (int,float) and math.isfinite(x) and abs(x)<=100000)
    return x

def _entries(pairs):
    obj=dict(pairs)
    _need(len(obj)==len(pairs))
    return obj

def _atlas(text,*,source_png=False):
    lines=text.strip().splitlines()
    _need(2<len(lines)<12000 and lines[0].strip().lower().endswith('.png'))
    regions={}
    page={}
    current=page
    for raw in lines[1:]:
        line=raw.strip()
        _need(line and len(line)<512)
        if ':' not in line:
            _need(line not in regions and not line.lower().endswith('.png'))
            current=regions[line]={}
        else:
            field,_,val=line.partition(':')
            _need(field not in current)
            current[field]=val.strip()
    width,height=map(int,page['size'].split(','))
    _need(0<width<=4096 and 0<height<=4096 and width*height<=4096*1024 and regions
          and page.get('repeat','none')=='none'
          and page.get('pma','false') in (('true','false') if source_png else ('false',)))
    return width,height,regions

def _mesh(slot,attachment,regions,w,h,bone):
    _need(slot.get('color','ffffffff').lower()=='ffffffff' and not slot.get('dark')
          and slot.get('blend','normal')=='normal' and attachment.get('color','ffffffff').lower()=='ffffffff')
    r=regions[attachment.get('path') or attachment.get('name') or slot['attachment']]
    rotation=r.get('rotate','false')
    _need(rotation in ('true','false','0','90') and r.get('index','-1')=='-1')
    rotate=rotation in ('true','90')
    if 'bounds' in r:x,y,rw,rh=map(int,r['bounds'].split(','))
    else:
        x,y=map(int,r['xy'].split(','))
        rw,rh=map(int,r['size'].split(','))
    if 'offsets' in r:ox,oy,ow,oh=map(int,r['offsets'].split(','))
    else:
        ox,oy=map(int,r.get('offset','0,0').split(','))
        ow,oh=map(int,r.get('orig',str(rw)+','+str(rh)).split(','))
    _need(0<rw<=ow<=8192 and 0<rh<=oh<=8192 and min(x,y,ox,oy)>=0 and ox+rw<=ow and oy+rh<=oh
          and x+(rh if rotate else rw)<=w and y+(rw if rotate else rh)<=h)
    kind=attachment.get('type','region')
    if kind=='region':
        angle=math.radians(_num(attachment.get('rotation',0)))
        sine,cosine=math.sin(angle),math.cos(angle)
        verts=[]
        uv=[]
        for ux,uy in ((ox,oh-oy-rh),(ox+rw,oh-oy-rh),(ox+rw,oh-oy),(ox,oh-oy)):
            u,v=ux/ow,uy/oh
            a=(u-.5)*_num(attachment['width'])*_num(attachment.get('scaleX',1))
            b=(.5-v)*_num(attachment['height'])*_num(attachment.get('scaleY',1))
            verts.extend((a*cosine-b*sine+_num(attachment.get('x',0)),a*sine+b*cosine+_num(attachment.get('y',0))))
            uv.extend((u,v))
        triangles=[0,1,2,0,2,3]
    else:
        _need(kind=='mesh' and not attachment.get('sequence'))
        uv,verts,triangles=attachment['uvs'],attachment['vertices'],attachment['triangles']
    count=len(uv)//2
    _need(3<=count<=4096 and len(uv)==2*count and 3<=len(triangles)<=24576 and len(triangles)%3==0
          and all(type(n) is int and 0<=n<count for n in triangles))
    weights=[];tex=[];p=0
    for n in range(count):
        u=_num(uv[2*n])*ow-ox
        v=_num(uv[2*n+1])*oh-(oh-oy-rh)
        _need(-.1<=u<=rw+.1 and -.1<=v<=rh+.1)
        tex.extend(((x+v)/w,(y+rw-u)/h) if rotate else ((x+u)/w,(y+v)/h))
        if len(verts)==len(uv):
            influences=[[bone[slot['bone']],_num(verts[p]),_num(verts[p+1]),1]]
            p+=2
        else:
            size=verts[p];p+=1
            _need(type(size) is int and 0<size<=24)
            influences=[]
            for _ in range(size):
                i,px,py,f=verts[p:p+4];p+=4
                _need(type(i) is int and 0<=i<len(bone) and 0<=_num(f)<=1)
                influences.append([i,_num(px),_num(py),f])
            _need(abs(sum(a[3] for a in influences)-1)<.002)
        weights.append(influences)
    _need(p==len(verts))
    return dict(uv=tex,weights=weights,indices=triangles)

def _scene(data,text,texture,*,source_png=None):
    width,height,regions=_atlas(text,source_png=source_png is not None)
    _need(data['skeleton']['spine'].startswith('4.') and len(data['skins'])==1
          and not any(data.get(k) for k in ('ik','transform','path','physics'))
          and 0<len(data['bones'])<=256 and 0<len(data['slots'])<=256 and 0<len(data['animations'])<=32)
    bones=[];index={}
    for b in data['bones']:
        parent=index[b['parent']] if 'parent' in b else -1
        _need((parent!=-1 or not bones) and b['name'] not in index and b.get('transform','normal')=='normal'
              and b.get('inherit','normal')=='normal' and not b.get('shearX') and not b.get('shearY')
              and abs(_num(b.get('scaleX',1)))<=10 and abs(_num(b.get('scaleY',1)))<=10)
        index[b['name']]=len(bones)
        bones.append([parent,*[_num(b.get(field,0)) for field in ('x','y','rotation')],
                      b.get('scaleX',1),b.get('scaleY',1)])
    skin=data['skins'][0]['attachments']
    meshes=[];vertices=0
    for slot in data['slots']:
        if not slot.get('attachment'):continue
        mesh=_mesh(slot,skin[slot['name']][slot['attachment']],regions,width,height,index)
        vertices+=len(mesh['weights'])
        _need(vertices<=8192)
        meshes.append(mesh)
    _need(meshes)
    animations=[];total=0
    for label,anim in data['animations'].items():
        if not anim or set(anim)!={'bones'} or not label or len(label)>128:continue
        if any(set(t)-{'rotate','translate','scale'} for t in anim['bones'].values()):continue
        duration=0;tracks=[]
        for bone,lanes in anim['bones'].items():
            for kind,frames in lanes.items():
                track=[]
                for f in frames:
                    total+=1
                    time=_num(f.get('time',0))
                    _need(total<=16384 and 0<=time<=120 and (not track or time>track[-1][0])
                          and f.get('curve','linear') in ('linear','stepped'))
                    duration=max(duration,time)
                    default=1 if kind=='scale' else 0
                    values=(_num(f.get('value',0)),0) if kind=='rotate' else (_num(f.get('x',default)),_num(f.get('y',default)))
                    if kind=='scale':_need(all(0<v<=10 for v in values))
                    track.append([time,*values,int(f.get('curve')=='stepped')])
                if track:tracks.append([index[bone],kind=='rotate',track]+([True] if kind=='scale' else []))
        if duration>0:animations.append(dict(name=label,duration=duration,tracks=tracks))
    _need(animations)
    if source_png is not None:
        # The frame pack importer premultiplies a declared original PNG on
        # upload. The existing WebGL preview does the same exactly once.
        image=source_png()
    else:
        tex=texture.read()
        _need((tex.m_Width,tex.m_Height)==(width,height))
        stream=tex.m_StreamData
        if stream and stream.size:
            path=stream.path
            _need(isinstance(path,str) and re.fullmatch(r'archive:/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.resS',path))
            file=texture.assets_file.parent.files[path.rsplit('/',1)[1]]
            _need(0<=stream.offset and 0<stream.size<=32*1024**2 and stream.offset+stream.size<=file.Length)
        image=tex.image
    _need(image.size==(width,height))
    encoded=BytesIO()
    image.save(encoded,format='PNG')
    result=dict(width=width,height=height,bones=bones,meshes=meshes,animations=animations,
                texture=b64encode(encoded.getvalue()).decode('ascii'))
    payload=json.dumps(result,separators=(',',':'),allow_nan=False).encode()
    _need(len(payload)<=_MAX_SCENE)
    return payload

def spine_summary(env, *, preview_budget=0):
    """Match a unique skeleton, atlas and texture in one bundle before preparing playback."""
    textures={};pages={};rigs={}
    def unique(table,k,value):
        table[k]=value if k not in table else None
    for obj in env.objects:
        try:
            if obj.type.name=='Texture2D':
                unique(textures,str(obj.peek_name()).casefold(),obj)
            if obj.type.name!='TextAsset' or not 0<obj.byte_size<=8*1024**2:continue
            raw=obj.read_typetree()['m_Script']
            if not isinstance(raw,str):continue
            key=str(obj.peek_name()).casefold().removesuffix('.txt')
            if key.endswith('.atlas'):
                names={Path(line.strip()).stem.casefold() for line in raw.splitlines() if line.strip().casefold().endswith('.png')}
                if names:unique(pages,key[:-6],(names,raw))
            elif raw.lstrip().startswith('{'):
                data=json.loads(raw,object_pairs_hook=_entries)
                if isinstance(data,dict) and isinstance(data.get('skeleton'),dict) and isinstance(data.get('bones'),list) and data['bones'] and isinstance(data.get('animations'),dict):
                    unique(rigs,key.removesuffix('.json'),data)
        except (ValueError,KeyError,TypeError,RecursionError,EOFError,AttributeError):continue
    result=[]
    for name,data in rigs.items():
        pair=pages.get(name)
        if not data or not pair or not all(textures.get(k) is not None for k in pair[0]):continue
        row=dict(bones=len(data['bones']),animations=len(data['animations']))
        if preview_budget>0 and len(pair[0])==1:
            try:
                payload=_scene(data,pair[1],textures[next(iter(pair[0]))])
                if len(payload)<=preview_budget:
                    row['_scene']=payload
                    preview_budget-=len(payload)
            except Exception:
                # Optional preview failures never invalidate a usable battle appearance.
                row['unsupported']=True
        result.append(row)
    return result


def _frame_rigs(archive,skin):
    from pathlib import PurePosixPath
    from frame_pack_model import _png
    if not skin.spine_dir:return []
    folder=str(skin.spine_dir).casefold()
    files={p.name:info for key,info in skin.members.items()
           if str((p:=PurePosixPath(key)).parent)==folder}
    targets={k.casefold():v for k,v in skin.visual.get('spine_targets',{}).items()}
    rows=[]
    budget=8*1024**2
    for name,info in sorted(files.items()):
        if not name.endswith('.atlas') or info.file_size>512*1024 or not budget:continue
        stem=name[:-6]
        if targets.get(stem,'sd')!='sd':continue
        try:
            atlas=archive.read(info).decode('utf-8-sig').strip()
            if atlas.splitlines()[0].strip().casefold()!=stem+'.png':continue
            source=files[stem+'.json']
            image=files[stem+'.png']
            _need(0<source.file_size<=8*1024**2 and 0<image.file_size<=16*1024**2)
            data=json.loads(archive.read(source),object_pairs_hook=_entries)
            payload=_scene(data,atlas,None,source_png=lambda:_png(archive,image))
            if len(payload)<=budget:
                rows.append(dict(bones=len(data['bones']),animations=len(data['animations']),_scene=payload))
                budget-=len(payload)
        except Exception:
            # A preview must never invalidate an otherwise importable skin.
            continue
        if len(rows)>=8:break
    return rows

def _frame_words(archive,frame):
    """Match complete author event keys within one declared exclusive locale."""
    from appearance_dialogue import _battle_line,_event_owner,_framepack_owner
    from skill_ui import _read_rows
    from pathlib import PurePosixPath
    if not frame.locale_exclusive_dir:return {}
    base=PurePosixPath(str(frame.locale_exclusive_dir).casefold())
    labels={'battlespeechbubbletext':'战斗气泡','battlespeechbubbledlg':'战斗气泡','personalityvoicedlg':'角色台词'}
    entries={}
    remaining=8*1024**2
    for name,info in frame.members.items():
        path=PurePosixPath(name)
        if not path.is_relative_to(base) or path.suffix!='.json' or info.file_size>remaining:continue
        roles={labels[k] for k in path.relative_to(base).parts[:-1] if k in labels}
        if len(roles)!=1:continue
        remaining-=info.file_size
        kind=roles.pop()
        for row in _read_rows(archive,info,locale=True):
            event=row.get('id')
            if not isinstance(event,str) or len(event)>160:continue
            event=event.casefold()
            owner=_framepack_owner(event) if kind=='战斗气泡' else _event_owner(event)
            text=_battle_line(row.get('dlg'))
            if text and owner==frame.personality:entries.setdefault(event,set()).add((kind,text))
    return {key:next(iter(rows)) for key,rows in entries.items() if len(rows)==1}

def _motion_refs(skill, attacks):
    from motion_bundle_timelines import timeline_slot
    # Only join owner-qualified skill rows to an unambiguous attack on this model.
    refs=[]
    for level,row in sorted(_levels(skill.get('skillData'),'gaksungLevel').items()):
        slot=row.get('skillMotion')
        if row.get('defType')!='ATTACK' or not isinstance(slot,str) or not re.fullmatch(r'[sS][1-9][0-9]?',slot):
            continue
        link=timeline_slot(slot.lower())
        action=attacks.get(link[0]) if link else None
        if not action or action.get('evidence')!='timeline':
            continue
        parts=action.get('parts')
        if isinstance(parts,list) and 0<len(parts)<=128 and all(isinstance(s,str) and 0<len(s)<=256 for s in parts):
            refs.append(dict(detail=link[0],slot=slot.upper(),level=level,parts=parts))
    return refs

def _skills(definitions, locales, rows, actions):
    attacks=_index(actions.get('attack',()),lambda a:_identifier(a.get('detail')))
    skills = _index(definitions['skill'], lambda r: _identifier(r.get('id')))
    localized = {}
    for language in ('', 'cn','zh','zh-cn','zh-hans','zhs','zh-tw','zh-hant','en','en-us','en-gb',
                     'jp','ja','ja-jp','kr','ko','ko-kr'):
        for ident, row in _index(locales.get(language, ()), lambda r: _identifier(r.get('id'))).items():
            localized.setdefault(ident, row)
    seen = set()
    for row in rows:
        if len(row)!=6 or row[0]!='S' or row[1] in seen:
            continue
        sid = _identifier(row[1])
        key = _identifier(skills.get(sid, {}).get('textID')) or sid
        loc = localized.get(key)
        if not loc:
            continue
        seen.add(row[1])
        levels = _levels(loc.get('levelList'), 'level') or {0:loc}
        sections = []
        for level,item in sorted(levels.items()):
            desc = item.get('desc')
            parts = [desc.strip()] if isinstance(desc,str) and desc.strip() else []
            coins = item.get('coinlist', item.get('coinList'))
            for n,coin in enumerate(coins if isinstance(coins,list) else (),1):
                lines = coin.get('coindescs') if isinstance(coin,dict) else None
                if isinstance(lines,list):
                    text = '\n'.join(r['desc'].strip() for r in lines if isinstance(r,dict)
                                     and isinstance(r.get('desc'),str) and r['desc'].strip())
                    if text:
                        parts.append('硬币 '+str(n)+' · '+text)
            if parts:
                sections.append(('等级 '+str(level)+'\n' if len(levels)>1 else '')+'\n'.join(parts))
        if sections:
            item=dict(id=row[1],name=row[4],text='\n\n'.join(sections),icon=bool(row[5]))
            refs=_motion_refs(skills.get(sid,{}),attacks)
            if refs:item['motions']=refs
            yield item


def collect(archive, records, sidecars, portraits, scan, source):
    from custom_portraits import validate_png
    from framepack_manifest import read_framepacks
    members = _archive_index(archive)
    frames=_index(read_framepacks(archive),lambda s:(_key(str(s.package_root)),s.personality))
    scopes = {}
    owners = {}
    budget = 64 * 1024**2
    for rec in records:
        entry = rec.get('entry', {})
        decl = entry.get('private_declaration') or {}
        if decl.get('source') == source.casefold():
            key = (_key(decl['root']), decl['personality'])
            owners[key] = rec if key not in owners else None
    for rec,(sidecar,icons) in zip(records,sidecars):
        entry = rec.get('entry', {})
        identity = entry.get('identity_id','')
        if not _ID.fullmatch(identity):
            continue
        rows = [line.split('\t') for line in sidecar.decode('utf8').splitlines()]
        profile = {r[1] for r in rows if len(r)==2 and r[0]=='P' and r[1] in icons}
        if len(profile)==1 and identity not in portraits:
            image = icons[next(iter(profile))]
            try:
                validate_png(image,max_dimension=512)
            except ValueError:
                pass
            else:
                portraits[identity]=image
        decl = entry.get('private_declaration') or {}
        if not decl or budget <= 0 or not scan:
            continue
        scope,owner = _key(decl['root']),decl['personality']
        if owners.get((scope,owner)) is not rec:
            continue
        frame=frames.get((scope,owner))
        if scope not in scopes:
            scopes[scope] = _scope_data(archive,members,scope,frame)
        skills = []
        size = 0
        motion_budget = _META // 4
        for item in _skills(*scopes[scope],rows,rec.get('actions',{})):
            if 'motions' in item:
                cost=len(json.dumps(item['motions'],ensure_ascii=False).encode('utf8'))
                if cost>motion_budget:item.pop('motions')
                else:motion_budget-=cost
            size += len(item['text'])+len(item['name'])
            if size>_META:
                break
            skills.append(item)
        lines, audio = [], bytearray()
        pairs = [p for p in getattr(scan,'command_pairs',()) if (p.scope,p.owner)==(scope,owner)]
        for p in sorted(pairs,key=lambda p:(p.timing,p.category,p.row_id,p.text,str(p.audio)))[:128]:
            offset = len(audio)
            info = members.get(p.audio.parts)
            if (info and p.audio.suffix=='.wav' and 0 < info.file_size <= min(MAX_WAV,_LIMIT-offset,budget-offset)):
                data = archive.read(info)
                if _valid_wav(data,require_signal=True,scan=True):
                    audio.extend(data)
            lines.append(dict(timing=p.timing,text=p.text,start=offset,end=len(audio)))
        # Unbound recordings are pack references only. No native trigger is generated.
        if frame or (len(records)==1 and len(owners)==1):
            from collections import Counter
            keys=members
            words={}
            if frame:
                prefix=_key(str(frame.voice_dir)) if frame.voice_dir else None
                keys={k:v for k,v in members.items() if prefix and k[:len(prefix)]==prefix}
                words=_frame_words(archive,frame)
            counts=Counter(k[-1] for k in keys if k and k[-1].endswith('.wav'))
            used={p.audio.parts for p in pairs}
            remaining=64*1024**2
            for path,info in sorted(keys.items()):
                if len(lines)>=128:
                    break
                if (not path or path in used or not path[-1].endswith('.wav') or not _regular(info)
                        or set(path[:-1]) & {'music','bgm','sfx','effects','backup','uninstallation','original'}
                        or not 44 < info.file_size<=min(MAX_WAV,_LIMIT-len(audio),budget-len(audio),remaining)):
                    continue
                remaining-=info.file_size
                blob=preview_wave(archive.read(info))
                if not blob:
                    continue
                start=len(audio)
                audio.extend(blob)
                event=path[-1][:-4]
                if event in words and counts[path[-1]]==1:
                    tag,text=words[event]
                    lines.append(dict(timing=tag+' · '+event,text=text,start=start,end=len(audio)))
                else:
                    lines.append(dict(timing='包内录音 · 未绑定',text=path[-1][:160],start=start,end=len(audio),
                                      event=event[:160]))
        rigs=[]
        # Append optional rig bytes after the last WAV, leaving existing clip
        # offsets and the old metadata + newline + payload format intact.
        candidates=_frame_rigs(archive,frame) if frame else (rec.pop('_spine',[])[:32] if len(records)==1 else ())
        for entry_rig in candidates:
            summary=dict(entry_rig)
            scene=summary.pop('_scene',None)
            if scene and len(audio)+len(scene)<=min(_LIMIT,budget-_META-1):
                summary['span']=[len(audio),len(audio)+len(scene)]
                audio.extend(scene)
            rigs.append(summary)
        if frame:lines.sort(key=lambda r:0 if r['timing'].startswith('战斗气泡') else 1 if r['timing'].startswith('角色台词') else 2)
        if not skills and not lines and not rigs:
            continue
        meta = json.dumps(dict(identity=identity,skills=skills,lines=lines,rigs=rigs), ensure_ascii=False,
                          separators=(',',':')).encode('utf8')
        if len(meta)>_META and any('motions' in s for s in skills):
            for s in skills:s.pop('motions',None)
            meta=json.dumps(dict(identity=identity,skills=skills,lines=lines,rigs=rigs),ensure_ascii=False,
                            separators=(',',':')).encode('utf8')
        if len(meta)>_META or len(meta)+len(audio)+1>budget:
            rec['presentation_warning']='模组资料超出工作台预览上限'
            continue
        data = meta+b'\n'+audio
        budget-=len(data)
        entry['mod_materials']=sha256(data).hexdigest()
        rec['_materials']=data


def _caption_refs(store,lines):
    """Exact, unique event IDs in the installed language pack. Reference text only."""
    keys={r['event'] for r in lines if r.get('event')}
    if not keys or not hasattr(store,'addon_root'):
        return
    from faust_dialogue import existing
    folder=Path(store.addon_root).parents[1]/'lang/LLC_zh-CN'
    found={}
    for file in sorted(folder.glob('BattleSpeechBubbleDlg*.json'))[:64]:
        try:
            rows=json.loads(existing(file) or b'{}').get('dataList',[])
        except (ValueError,OSError,AttributeError,RecursionError):
            continue
        for row in rows if isinstance(rows,list) else ():
            if isinstance(row,dict) and (key:=str(row.get('id','')).casefold()) in keys:
                text=row.get('dlg')
                if isinstance(text,str) and text and len(text)<=4096:
                    found[key]=re.sub(r'</?color(?:=[^>]+)?>','',text) if key not in found else None
    for line in lines:
        if text:=found.get(line.get('event')):
            line['reference']=text
            line['text']+='\n同编号汉化参考 · '+text


def _read(store,identity):
    if not isinstance(identity,str) or not _ID.fullmatch(identity):
        raise ValueError('无效的外观资料请求')
    root = Path(store.root).resolve()
    path = root/'Assets/ImportedSkins'/(identity[6:]+'.materials')
    if path.resolve()!=path or not path.is_file() or path.stat().st_size>_LIMIT+_META+1:
        raise ValueError('找不到资料，请重新导入外观')
    catalog=json.loads((root/'Assets/runtime/all_sinners_pools.json').read_bytes())
    owners=[r for group in catalog.values() for r in group.get('entries',()) if r.get('identity_id')==identity]
    raw=path.read_bytes()
    digest=sha256(raw).hexdigest()
    if len(owners)!=1 or owners[0].get('mod_materials')!=digest:
        raise ValueError('资料与当前外观不匹配，请重新导入')
    meta,sep,audio=raw.partition(b'\n')
    doc=json.loads(meta)
    if not sep or doc['identity']!=identity:
        raise ValueError('资料所属外观无效')
    return doc,audio,digest


def clip_choices(store,identity):
    """Only list this look's resources. Timing hints do not select a target event."""
    doc,_,digest=_read(store,identity)
    _caption_refs(store,doc['lines'])
    result=[]
    for i,r in enumerate(doc['lines']):
        loose='event' in r
        caption=r.get('reference','') if loose else r['text']
        label=r['timing']+' · '+r['text'].split('\n')[0][:90]
        if loose and caption:
            label+=' · 同编号汉化参考'
        result.append(dict(clip=i,label=label,revision=digest,caption=caption,playable=r['end']>r['start']))
    return result,digest


def _clip(doc,audio,i):
    if type(i)!=int or not 0<=i<len(doc['lines']):
        raise ValueError('语音编号无效')
    r=doc['lines'][i]
    if (type(r['start'])!=int or type(r['end'])!=int or
            not 0<=r['start']<r['end']<=len(audio)):
        raise ValueError('这条台词没有可试听的语音')
    data=audio[r['start']:r['end']]
    if not data or len(data)>MAX_WAV or not _valid_wav(data,require_signal=True,scan=True):
        raise ValueError('这条台词没有可试听的语音')
    return data


def selected_wave(store,identity,i,expected):
    doc,audio,digest=_read(store,identity)
    if digest!=expected:
        raise ValueError('模组录音已更新，请重新打开配音')
    return _clip(doc,audio,i)


_sound_lock=Lock()

def _model_info(store,identity):
    import import_packages as packages
    from package_lifecycle import _regular
    from mos_data import imported_config_shape
    root,addon=Path(store.root).resolve(),Path(store.addon_root).resolve()
    index=packages.read_index(root)
    if not index.get('library') or index['library']!=packages.read_library(addon):
        raise ValueError('当前外观库与登记不一致')
    pkg,=[p for p in index['packages'] if identity in p['identities'] and identity not in p.get('missing_identities',())]
    folder=packages.managed_root(addon)/pkg['directory']
    if not packages._marked_package(folder,pkg['id']):
        raise ValueError('找不到对应的外观包')
    loc=packages.locator_path(root,identity)
    lines=_regular(loc.with_suffix('.cfg')).read_bytes().decode('ascii').splitlines()
    if not imported_config_shape(lines) or not re.fullmatch(r'[0-9a-f]{64}\.bundle',lines[3]):
        raise ValueError('外观配置无效')
    if _regular(loc).read_bytes()!=packages.relative_model_path(pkg,lines[3]).encode('utf8'):
        raise ValueError('模型与登记不匹配')
    return _regular(folder/lines[3]),lines[2]

def _embedded_wave(file,a):
    # Only read a bounded subrange of the current in-memory bundle.
    # The UnityPy converter's external resource resolver is deliberately unused.
    hz,ch=a['m_Frequency'],a['m_Channels']
    if not (type(hz) is int and 8000<=hz<=96000 and type(ch) is int and ch in (1,2)
            and 0<_num(a['m_Length'])<=45):
        raise ValueError('音频长度或格式超出范围')
    resource=a['m_Resource']
    path=resource['m_Source']
    offset,size=resource['m_Offset'],resource['m_Size']
    if not (path in ('archive:/'+file.name+'/'+file.name+suffix for suffix in ('.resS','.resource'))
            and re.fullmatch(r'CAB-[a-fA-F0-9]{32}',file.name)
            and type(offset) is int and type(size) is int and offset>=0 and 44<=size<=MAX_WAV):
        raise ValueError('不是可读取的包内音轨')
    stream=file.parent.files[path.rsplit('/',1)[1]]
    if offset+size>stream.Length:raise ValueError('音轨越界')
    previous=stream.Position
    try:
        stream.Position=offset
        blob=stream.read_bytes(size)
    finally:
        stream.Position=previous
    if len(blob)!=size:raise ValueError('音轨不完整')
    if blob[:4]==b'FSB5':
        import struct
        version,count,headers,names,length=struct.unpack_from('<5I',blob,4)
        if not (version==1 and count==1 and headers>=8 and 60+headers+names+length<=len(blob)
                and 0<(struct.unpack_from('<Q',blob,60)[0]>>34)<=hz*46):
            raise ValueError('不支持的采样库')
        from fmod_toolkit import raw_to_wav
        blob,=raw_to_wav(blob,'preview',ch,hz).values()
    data=preview_wave(blob)
    if not data:raise ValueError('音轨无有效录音')
    return data

def _motion_audio(file,timeline,read,kind):
    from skin_motions import _object_id
    pending=list(timeline['m_Tracks'])
    seen=set()
    cues=[]
    samples={}
    encoded={}
    total=0
    skipped=0
    while pending:
        pid=_object_id(pending.pop())
        if not pid or pid in seen or len(seen)>=1024:raise ValueError('时间轴层级无效')
        seen.add(pid)
        track=read(pid)
        if track.get('m_Muted'):continue
        pending.extend(track.get('m_Children') or [])
        for clip in track.get('m_Clips') or []:
            asset=read(_object_id(clip.get('m_Asset'))) or {}
            sample=_object_id(asset.get('m_Clip'))
            if not sample or kind(sample)!='AudioClip':continue
            if len(cues)+skipped>=64:raise ValueError('音轨数量超出上限')
            try:
                start=_num(clip.get('m_Start',0))
                duration=_num(clip.get('m_Duration'))
                offset=_num(clip.get('m_ClipIn',0))
                speed=_num(clip.get('m_TimeScale',1))
                volume=_num(track.get('m_TrackProperties',{}).get('volume',1))*_num(asset.get('m_ClipProperties',{}).get('volume',1))
                if volume==0:continue
                if not (0<=start<45 and 0<duration<=45-start and 0<=offset<45 and .1<=speed<=8
                        and 0<volume<=4 and not asset.get('m_Loop')):
                    raise ValueError('不支持的剪辑')
                a=read(sample)
                length=min(duration,(_num(a['m_Length'])-offset)/speed)
                if timeline.get('m_DurationMode')==1:
                    length=min(length,_num(timeline['m_FixedDuration'])-start)
                if length<=0:continue
                if sample not in samples:
                    if len(samples)>=16 or total>=MAX_WAV:raise ValueError('音频过大')
                    wav=_embedded_wave(file,a)
                    if total+len(wav)>MAX_WAV:raise ValueError('音频过大')
                    total+=len(wav)
                    samples[sample]=len(samples)
                    encoded[samples[sample]]=b64encode(wav).decode('ascii')
                cues.append(dict(name=str(a.get('m_Name') or '音轨')[:120],sample=samples[sample],start=start,
                                 length=length,offset=offset,speed=speed,volume=volume))
            except (ValueError,KeyError,TypeError,AttributeError,ImportError,OSError,RuntimeError,OverflowError):
                skipped+=1
    return dict(cues=sorted(cues,key=lambda c:c['start']),samples=list(encoded.values()),skipped=skipped)

def _open_model(store,identity):
    from skin_motions import _appearance_reader,_object_id
    from skin_assets import _roots
    from resource_tools import unity
    path,address=_model_info(store,identity)
    if not 0<path.stat().st_size<=128*1024**2:raise ValueError('模型过大')
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=path.stem:raise ValueError('模型摘要不匹配')
    env=unity().load(raw)
    (root_addr,pid,_),=_roots(env)
    root=env.assets[0].objects[pid]
    if root_addr!=address or root.peek_name()!=identity[6:]:raise ValueError('外观不匹配')
    app,read,kind=_appearance_reader(root)
    if _object_id(app['m_GameObject'])!=pid:raise ValueError('外观组件不匹配')
    return path,address,root,app,read,kind

def _current_entry(store,identity):
    if not isinstance(identity,str) or not _ID.fullmatch(identity):raise ValueError('无效外观')
    catalog=json.loads((Path(store.root)/'Assets/runtime/all_sinners_pools.json').read_bytes())
    owner,=[e for v in catalog.values() for e in v.get('entries',()) if e.get('identity_id')==identity]
    if owner.get('appearance_name')!=identity[6:]:raise ValueError('外观标识不符')
    return owner

def _actions(app,read,kind,entry):
    from skin_motions import _object_id,_timeline,_voice_events
    groups=_index(app['motionList'],lambda m:m.get('_motiondetail') if type(m.get('_motiondetail')) is int else None)
    registered=entry.get('imported_actions',{})
    labels={}
    for key,title in [('attack','攻击'),('clash','拼点'),('defense','守备')]:
        for row in registered.get(key,()):
            if row.get('evidence')!='timeline':continue
            if key=='attack' and row['detail'] not in entry.get('verified_attack_details',()):continue
            labels.setdefault((row['detail'],tuple(row['parts'])),set()).add(title)
    actions=[]
    count=skipped=0
    for detail,motion in sorted(groups.items()):
        refs=motion.get('timelineAssets') or []
        if not refs:continue
        if not (0<=detail<128 and len(refs)<=128 and count+len(refs)<=512):
            skipped+=1
            continue
        count+=len(refs)
        parts=[]
        for ref in refs:
            t=read(_object_id(ref))
            meta=_timeline(t,read,kind)
            if not meta or not isinstance(meta['name'],str) or len(meta['name'])>256 or len(meta['hits'])>128:
                break
            # Inspect only this serialized timeline. The event does not by itself
            # identify an author recording, a bubble or the current speaker.
            events,complete=_voice_events({'motionList':[{'timelineAssets':[ref]}]},read)
            pending=list(t['m_Tracks'])
            embedded=0
            while pending:
                track=read(_object_id(pending.pop()))
                if track.get('m_Muted'):continue
                pending.extend(track.get('m_Children') or [])
                for clip in track.get('m_Clips') or []:
                    playable=read(_object_id(clip.get('m_Asset'))) or {}
                    if kind(_object_id(playable.get('m_Clip')))=='AudioClip':embedded+=1
            parts.append(dict(name=meta['name'],duration=meta['duration'],hits=[h[0] for h in meta['hits']],embedded=embedded,
                              voices=len(events),complete=complete))
        if len(parts)!=len(refs):
            skipped+=1
            continue
        roles=labels.get((detail,tuple(p['name'] for p in parts)),set())
        actions.append(dict(detail=detail,role=next(iter(roles)) if len(roles)==1 else '其他',parts=parts))
    conflicted={m.get('_motiondetail') for m in app['motionList'] if m.get('timelineAssets') and m.get('_motiondetail') not in groups}
    return actions,skipped+len(conflicted)

def _body_path(app,read,kind):
    """Find the actual body renderer under its Animator. Bound traversal on malformed graphs."""
    from skin_motions import _object_id as oid
    import zlib
    animator=oid(app['_anim'])
    target=oid(app['sprenderer_charactermotion'])
    _need(kind(animator)=='Animator' and kind(target)=='SpriteRenderer')
    renderer=read(target)
    chain=[]
    go=oid(renderer['m_GameObject'])
    seen=set()
    for _ in range(64):
        _need(go not in seen and kind(go)=='GameObject')
        seen.add(go)
        node=read(go)
        comps=[oid(c['component']) for c in node['m_Component']]
        if not chain:_need(target in comps)
        if animator in comps:
            _need(oid(read(animator)['m_GameObject'])==go)
            return zlib.crc32('/'.join(reversed(chain)).encode()),animator
        name=node['m_Name']
        _need(name and len(name)<=256 and '/' not in name)
        chain.append(name)
        tr,=[c for c in comps if kind(c)=='Transform']
        parent=oid(read(tr)['m_Father'])
        _need(kind(parent)=='Transform')
        go=oid(read(parent)['m_GameObject'])
    raise ValueError('无法确认角色层级')


def _sprite_keys(anim,body):
    """Read stream time and PPtr index together. Mapping order alone is not time."""
    import struct
    from skin_motions import _object_id as oid
    mapping=anim['m_ClipBindingConstant']['pptrCurveMapping']
    bindings=anim['m_ClipBindingConstant']['genericBindings']
    pointers=[b for b in bindings if b['isPPtrCurve'] or b.get('isIntCurve')]
    lanes=[i for i,b in enumerate(pointers) if b['typeID']==212 and b['path']==body and b['isPPtrCurve']]
    if not lanes:return []
    _need(len(lanes)==1 and 0<len(mapping)<=4096 and not anim.get('m_PPtrCurves'))
    stream=anim['m_MuscleClip']['m_Clip']['data']['m_StreamedClip']
    if 'discreteCurveCount' in stream:
        _need(stream['discreteCurveCount']==len(pointers))
        lane=stream['curveCount']+lanes[0]
    else:
        # Older files interleave scalar PPtrs with vector Transform lanes.
        data=anim['m_MuscleClip']['m_Clip']['data']
        size=0
        lane=None
        for b in bindings:
            if b is pointers[lanes[0]]:lane=size
            if b['isPPtrCurve']:size+=1
            elif b['typeID']==4:size+={1:3,2:4,3:3,4:3}[b['attribute']]
            elif b['typeID'] in (1,210,212,331) and not b.get('isSerializeReferenceCurve'):size+=1
            else:raise ValueError('未识别的曲线类型')
        _need(size==stream['curveCount']+data['m_DenseClip']['m_CurveCount']+len(data['m_ConstantClip']['data']))
        _need(lane is not None and lane<stream['curveCount'])
    def number(x):return struct.unpack('<f',struct.pack('<I',x))[0]
    words=stream['data']
    _need(len(words)<=2000000)
    i=0
    keys=[]
    while i<len(words):
        _need(i+2<=len(words))
        t,count=number(words[i]),words[i+1]
        i+=2
        end=i+5*count
        _need(i<=end<=len(words))
        for j in range(i,end,5):
            if words[j]!=lane:continue
            index=number(words[j+4])
            _need(0<=index<len(mapping) and index.is_integer())
            ref=mapping[int(index)]
            _need(not ref.get('m_FileID'))
            if t < -3e38:t=0.0
            _need(0<=t<=600 and (not keys or t>=keys[-1][0]) and len(keys)<1024)
            keys.append((t,oid(ref)))
        i=end
    _need(keys)
    return keys


def _sprite_intervals(clip,asset,anim,body,total):
    keys=_sprite_keys(anim,body)
    if not keys:return []
    start,duration,speed,begin=(_num(clip[n]) for n in ('m_Start','m_Duration','m_TimeScale','m_ClipIn'))
    muscle=anim['m_MuscleClip']
    stop=_num(muscle['m_StopTime'])
    _need(0<=start and 0<duration and 0<speed<=100 and begin>=0 and muscle['m_StartTime']==0 and 1e-6<stop<=600)
    if start>=total:return []
    length=min(duration,total-start)
    loop=asset.get('m_Loop',0)
    _need(loop in (0,1,2))
    repeat=loop==1 or (loop==0 and muscle.get('m_LoopTime'))
    offset=begin%stop if repeat else begin
    cycles=1+int((offset+length*speed)/stop) if repeat else 1
    _need(cycles*len(keys)<=2048)
    spans=[]
    for cycle in range(cycles):
        for i,(time,pid) in enumerate(keys):
            a=max(0,(cycle*stop+time-offset)/speed)
            b=min(length,(cycle*stop+keys[i+1][0]-offset)/speed) if i+1<len(keys) else (
                 min(length,((cycle+1)*stop-offset)/speed) if repeat else length)
            if a+1e-6<b:spans.append((start+a,start+b,pid,anim['m_Name'][:100]))
    if spans and clip.get('m_PostExtrapolationMode')==1:
        ext=clip.get('m_PostExtrapolationTime',0)
        _need(type(ext) in (int,float) and ext>=0)
        a,b,p,n=spans[-1]
        spans[-1]=(a,min(total,b+ext),p,n)
    return spans


def _body_spans(app,tl,read,kind,total):
    from skin_motions import _object_id as oid
    path,animator=_body_path(app,read,kind)
    director=read(oid(app.get('_playableDirector'))) or {}
    links={}
    for row in director.get('m_SceneBindings',[]):
        links.setdefault(oid(row['key']),set()).add(oid(row['value']))
    todo=[(oid(r),None) for r in tl['m_Tracks']]
    seen=set()
    spans=[]
    skipped=clips=0
    unbound=False
    while todo:
        tid,bind=todo.pop()
        _need(tid and tid not in seen and len(seen)<512)
        seen.add(tid)
        track=read(tid)
        if track.get('m_Muted'):continue
        bind=links.get(tid,bind)
        todo.extend((oid(r),bind) for r in track.get('m_Children',[]))
        if bind is not None and bind!={animator}:continue
        for clip in track.get('m_Clips',[]):
            clips+=1
            _need(clips<=2048)
            asset=read(oid(clip.get('m_Asset'))) or {}
            cid=oid(asset.get('m_Clip'))
            if kind(cid)!='AnimationClip':continue
            try:rows=_sprite_intervals(clip,asset,read(cid),path,total)
            except (KeyError,TypeError,ValueError,IndexError,OverflowError):
                skipped+=1
                continue
            if not rows:continue
            if not bind:unbound=True
            spans.extend(rows)
            _need(len(spans)<=1024)
    # At transitions draw only when all active clips agree on the sprite.
    cuts=sorted({0,total,*(t for span in spans for t in span[:2] if 0<t<total)})
    frames=[]
    ambiguous=0
    for a,b in zip(cuts,cuts[1:]):
        if b-a<=1e-6:continue
        mid=(a+b)/2
        active={p:n for x,y,p,n in spans if x<=mid<y}
        if len(active)>1:ambiguous+=1
        pid,name=next(iter(active.items())) if len(active)==1 else (0,'')
        if frames and frames[-1][2:]==[pid,name]:frames[-1][1]=b
        else:frames.append([a,b,pid,name])
    return frames,skipped,ambiguous,unbound

def _texture_source(file,obj):
    """Allow inline texture data or an exact in-bundle stream only."""
    data=obj.get('image data')
    stream=obj.get('m_StreamData') or {}
    if data:
        _need(len(data)<=32*1024**2 and not stream.get('size') and not stream.get('path'))
        return
    name=file.name
    _need(re.fullmatch(r'CAB-[a-fA-F0-9]{32}',name))
    leaf=name+'.resS'
    _need(stream.get('path')=='archive:/'+name+'/'+leaf)
    offset,size=stream['offset'],stream['size']
    _need(type(offset) is int and type(size) is int and 0<=offset and 0<size<=32*1024**2)
    reader=file.parent.files.get(leaf)
    _need(reader and reader is file.environment.get_cab(leaf) and offset+size<=reader.Length)


def _frame_preview(file,app,tl,read,kind,total):
    from skin_motions import _object_id as oid
    from PIL import Image
    frames,skipped,ambiguous,unbound=_body_spans(app,tl,read,kind,total)
    images=[]
    index={}
    pixels=payload=0
    textures=set()
    for span in frames:
        pid=span[2]
        if not pid:
            span[2]=None
            continue
        if pid not in index:
            _need(kind(pid)=='Sprite' and len(index)<64)
            sprite=read(pid)
            rd=sprite['m_RD']
            atlas=oid(sprite['m_SpriteAtlas'])
            if atlas:
                _need(kind(atlas)=='SpriteAtlas')
                rd,=[value for key,value in read(atlas)['m_RenderDataMap'] if key==sprite['m_RenderDataKey']]
            else:_need(not sprite['m_SpriteAtlas']['m_FileID'] and not sprite.get('m_AtlasTags'))
            for field in ('texture','alphaTexture'):
                ref=rd.get(field)
                if not ref and field=='alphaTexture':continue
                _need(ref and not ref['m_FileID'])
                tex=oid(ref)
                if not tex and field=='alphaTexture':continue
                _need(kind(tex)=='Texture2D')
                if tex not in textures:
                    obj=read(tex)
                    _texture_source(file,obj)
                    tw,th=obj['m_Width'],obj['m_Height']
                    _need(0<tw<=8192 and 0<th<=8192)
                    pixels+=tw*th
                    _need(pixels<=40*1024**2)
                    textures.add(tex)
            rect=rd['textureRect']
            _need(all(0<_num(rect[k])<=4096 for k in ('width','height')))
            parsed=file.objects[pid].read()
            _need(parsed.assets_file is file and parsed.m_SpriteAtlas.m_PathID==atlas and not parsed.m_SpriteAtlas.m_FileID)
            _need(atlas or not parsed.m_AtlasTags)
            image=parsed.image
            w,h=image.size
            _need(0<w<=4096 and 0<h<=4096)
            units=_num(sprite['m_PixelsToUnits'])
            _need(1<=units<=10000)
            def anchor(k,dim):
                px=_num(sprite['m_Rect'][dim])*_num(sprite['m_Pivot'][k])-_num(rd['textureRectOffset'][k])
                _need(abs(px)<16384)
                return px/units
            x=anchor('x','width')
            y=anchor('y','height')
            image.thumbnail((480,480),Image.Resampling.LANCZOS)
            out=BytesIO()
            image.save(out,format='PNG')
            payload+=out.tell()
            _need(payload<=10*1024**2)
            index[pid]=len(images)
            images.append(dict(name=sprite['m_Name'][:120],left=-x,top=y-h/units,width=w/units,height=h/units,
                               png=b64encode(out.getvalue()).decode('ascii')))
        span[2]=index[pid]
    return dict(frames=frames,images=images,duration=total,skipped=skipped,ambiguous=ambiguous,unbound=unbound)



def _model_review(store,body):
    identity=body['identity_id']
    if body['model'] is not True:raise ValueError('模型请求无效')
    if not _sound_lock.acquire(timeout=3):raise ValueError('正在读取片段，请稍后重试')
    try:
        owner=_current_entry(store,identity)
        path,address,root,app,read,kind=_open_model(store,identity)
        actions,skipped=_actions(app,read,kind,owner)
        result=dict(actions=actions,revision=path.stem,skipped=skipped)
        if 'part' in body:
            from skin_motions import _object_id
            detail,part=body['detail'],body['part']
            if type(detail) is not int or type(part) is not int or body['revision']!=path.stem:
                raise ValueError('片段请求无效')
            row,=[a for a in actions if a['detail']==detail]
            if not 0<=part<len(row['parts']):raise ValueError('片段下标无效')
            motion=next(m for m in app['motionList'] if type(m.get('_motiondetail')) is int and m['_motiondetail']==detail)
            timeline=read(_object_id(motion['timelineAssets'][part]))
            if 'frames' in body:
                if body['frames'] is not True:raise ValueError('预览请求无效')
                visual=_frame_preview(root.assets_file,app,timeline,read,kind,row['parts'][part]['duration'])
                result=dict(visual,model=path.stem,part=part,detail=detail)
            else:
                result=dict(_motion_audio(root.assets_file,timeline,read,kind),model=path.stem,part=part,detail=detail)
        if _model_info(store,identity)!=(path,address) or owner!=_current_entry(store,identity):
            raise ValueError('模型已变化')
        return result
    except Exception as e:
        raise ValueError('无法核对演示，请确认外观包完整后重新打开') from e
    finally:_sound_lock.release()

def _sound(store,doc,digest,body):
    from skin_motions import _object_id
    detail,part=body['detail'],body['part']
    if not (digest==body['revision'] and type(detail) is int and type(part) is int and part>=0):
        raise ValueError('片段请求无效或资料已更新')
    tracks={tuple(m['parts']) for skill in doc['skills'] for m in skill.get('motions',[]) if m['detail']==detail}
    if len(tracks)!=1 or part>=len(next(iter(tracks))):raise ValueError('未确认此技能片段')
    identity=doc['identity']
    if not _sound_lock.acquire(timeout=3):raise ValueError('上个片段仍在读取，请稍后重试')
    try:
        path,address,root,app,read,kind=_open_model(store,identity)
        motion=_index(app['motionList'],lambda m:m.get('_motiondetail'))[detail]
        times=[read(_object_id(ref)) for ref in motion['timelineAssets']]
        if tuple(t['m_Name'] for t in times) not in tracks:raise ValueError('演示片段已更换')
        result=_motion_audio(root.assets_file,times[part],read,kind)
        if _model_info(store,identity)!=(path,address) or _read(store,identity)[2]!=digest:
            raise ValueError('资料已更新')
        return dict(result,model=path.stem,part=part,detail=detail)
    except Exception as error:
        raise ValueError('无法确认模型或读取片段，请检查外观包并重新打开资料') from error
    finally:
        _sound_lock.release()

def handle(store,body):
    if type(body) is dict and set(body) in ({'identity_id','model'},{'identity_id','model','detail','part','revision'},
            {'identity_id','model','detail','part','revision','frames'}):
        return _model_review(store,body)
    if type(body) is not dict or set(body) not in ({'identity_id'},{'identity_id','clip'},{'identity_id','rig','revision'},
            {'identity_id','revision','detail','part'}):
        raise ValueError('无效的外观资料请求')
    doc,audio,digest=_read(store,body.get('identity_id'))
    if 'detail' in body:return _sound(store,doc,digest,body)
    if 'rig' in body:
        i=body['rig']
        rigs=doc.get('rigs',[])
        if body['revision']!=digest or type(i) is not int or not 0<=i<len(rigs):
            raise ValueError('模组资料已变化，请重新打开')
        span=rigs[i].get('span')
        if not isinstance(span,list) or len(span)!=2 or not all(type(n) is int for n in span):
            raise ValueError('此骨骼没有可播放的演示')
        start,end=span
        if not max((r['end'] for r in doc['lines']),default=0)<=start<end<=len(audio) or end-start>_MAX_SCENE:
            raise ValueError('骨骼预览范围异常')
        return json.loads(audio[start:end])
    if 'clip' in body:
        return dict(wav=b64encode(_clip(doc,audio,body['clip'])).decode('ascii'))
    _caption_refs(store,doc['lines'])
    return dict(skills=doc['skills'],revision=digest,rigs=doc.get('rigs',[]),lines=[dict(timing=r['timing'],text=r['text'],
                playable=r['end']>r['start']) for r in doc['lines']])
