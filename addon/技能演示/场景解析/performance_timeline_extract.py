"""Read the player's installed Unity bundles."""
import argparse,json,math,pathlib,re,sys
def scalar(v,depth=0):
 if v is None or isinstance(v,(str,bool,int)):return v
 if isinstance(v,float):return v if math.isfinite(v) else None
 if hasattr(v,'m_PathID'):return {'file_id':v.m_FileID,'path_id':str(v.m_PathID)}
 if type(v).__name__=='AnimationCurve' and hasattr(v,'m_Curve'):
  keys=[[scalar(k.time),scalar(k.value),scalar(k.inSlope),scalar(k.outSlope),
         getattr(k,'weightedMode',0),scalar(getattr(k,'inWeight',0)),scalar(getattr(k,'outWeight',0))]
        for k in v.m_Curve]
  return {'keys':keys}
 if v.__class__.__name__ in ('ColorRGBA','Color') and all(hasattr(v,k) for k in 'rgba'):
  return {k:scalar(getattr(v,k)) for k in 'rgba'}
 if isinstance(v,(list,tuple)):return [scalar(x,depth+1) for x in v[:512]] if depth<4 else '<depth-limit>'
 if hasattr(v,'__dict__') and depth<4:return {k:scalar(x,depth+1) for k,x in vars(v).items() if k not in ('object_reader','assetsfile') and not k.startswith('_')}
 return str(v)
def resolve(ref):
 if not ref or not ref.m_PathID:return {'status':'null'}
 try:
  x=ref.read();return {'status':'resolved','name':getattr(x,'m_Name',None),'fields':scalar(x),'ref':scalar(ref)}
 except Exception as e:return {'status':'unresolved','error':str(e),'ref':scalar(ref)}

def object_source(ref):
 if not ref or not ref.m_PathID:return None
 try:
  obj=ref.deref()
  return {'cab':obj.assets_file.name,'path_id':str(obj.path_id),'type':obj.type.name}
 except Exception:
  return None

def tracks(timeline,script_resolver=None,bindings=None,exposed=None,director_source=None,body_binding=None):
 out=[];seen=set()
 def walk(ref,parent=None,path=()):
  key=(ref.m_FileID,ref.m_PathID)
  if key in seen:return
  seen.add(key)
  try:
   t=ref.read();row={'name':getattr(t,'m_Name',''),'ref':scalar(ref),'parent':parent,'track_path':list(path),'script':script_resolver.resolve(getattr(t,'m_Script',None)) if script_resolver else resolve(getattr(t,'m_Script',None)),'muted':getattr(t,'m_Muted',None),'clips':[],'markers':[],
       'binding':(bindings or {}).get(ref.m_PathID),'infinite_clip':object_source(getattr(t,'m_InfiniteClip',None))}
   if body_binding and row['binding'] is None and re.fullmatch(r'Animation ?Track(?: \([0-9]+\))?',row['name']):
    row['binding']=body_binding
   for c in getattr(t,'m_Clips',[]) or []:
    asset=getattr(c,'m_Asset',None)
    clip=effect=None
    try:
     playable=asset.read()
     clip=object_source(getattr(playable,'m_Clip',None))
     reference=getattr(playable,'exposedReference',None)
     if reference is not None:
      name=getattr(reference,'exposedName',None)
      effect={'name':name,'director':director_source,
              'target':(exposed or {}).get(name) or object_source(getattr(reference,'defaultValue',None))}
    except Exception:
     pass
    pre=getattr(c,'m_PreExtrapolationTime',0.)
    post=getattr(c,'m_PostExtrapolationTime',0.)
    row['clips'].append({'name':getattr(c,'m_DisplayName',None),'start':getattr(c,'m_Start',None),'duration':getattr(c,'m_Duration',None),
                        'pre_mode':getattr(c,'m_PreExtrapolationMode',0),'pre_time':None if pre==math.inf else pre,
                        'post_mode':getattr(c,'m_PostExtrapolationMode',0),'post_time':None if post==math.inf else post,
                        'clip_in':getattr(c,'m_ClipIn',None),'time_scale':getattr(c,'m_TimeScale',None),
                        'animation_clip':clip,'exposed_effect':effect,'asset':resolve(asset)})
   markers=getattr(getattr(t,'m_Markers',None),'m_Objects',[]) or []
   for p in markers:row['markers'].append(resolve(p))
   out.append(row)
   for i,p in enumerate(getattr(t,'m_Children',[]) or []):walk(p,row['name'],path+(i,))
  except Exception as e:out.append({'ref':scalar(ref),'track_path':list(path),'status':'unresolved','error':str(e)})
 for i,ref in enumerate(getattr(timeline,'m_Tracks',[]) or []):walk(ref,None,(i,))
 marker=getattr(timeline,'m_MarkerTrack',None)
 if marker and marker.m_PathID:walk(marker,None,(-1,))
 return out

def _director(app):
 director=getattr(app,'_playableDirector',None)
 try:
  if director and director.m_PathID:
   choices=[director]
  else:
   choices=[component for component in app.m_GameObject.read().m_Components
            if component.deref().type.name=='PlayableDirector']
 except Exception:
  return None
 return choices[0] if len(choices)==1 else None

def _bindings(app,director):
 if not director:return {},{}
 body=object_source(getattr(app,'_anim',None))
 result={}
 data=director.read()
 for binding in getattr(data,'m_SceneBindings',[]) or []:
  try:
   key,value=binding.key,binding.value
   if not key.m_PathID:continue
   target=object_source(value)
   if not target:continue
   item=value.read()
   go=getattr(item,'m_GameObject',None)
   target['name']=go.read().m_Name if go and go.m_PathID else getattr(item,'m_Name','')
   target['actor']=body is not None and all(target[k]==body[k] for k in ('cab','path_id'))
   result[key.m_PathID]=target
  except Exception:
   continue
 exposed={}
 table=getattr(data,'m_ExposedReferences',None)
 for name,value in getattr(table,'m_References',[]) or []:
  if name in exposed:
   exposed[name]=None
  else:
   exposed[name]=object_source(value)
 return result,exposed

def _character_body_binding(app):
 # Older prefabs bind their default animation track at runtime. Identify only
 # the sprite curve targeting this animator's actual character-body renderer.
 from private_server_art import _body_path
 try:
  renderer=app.sprenderer_charactermotion.deref()
  animator=app._anim.deref()
  root=animator.read().m_GameObject.deref()
  if renderer.assets_file is not root.assets_file:return None
  path=_body_path(renderer.assets_file.objects,root.path_id,renderer.read_typetree())
  layers={}
  for field,role in (('_sprenderer_charactermotion_Parts','part'),('sprenderer_charactermotion_Effects','effect')):
   for ref in getattr(app,field,None) or ():
    try:
     obj=ref.deref()
     if obj.assets_file is not root.assets_file or obj.type.name!='SpriteRenderer':continue
     tree=obj.read_typetree()
     curve=_body_path(obj.assets_file.objects,root.path_id,tree)
     layers[str(curve)]=dict(role=role,order=int(tree.get('m_SortingOrder',0)))
    except (AttributeError,KeyError,TypeError,ValueError,IndexError,FileNotFoundError):
     continue
  return dict(object_source(app._anim),actorLayerPath=path,appearanceLayers=layers,name=root.peek_name())
 except (AttributeError,KeyError,TypeError,ValueError,IndexError,FileNotFoundError):
  return None

def extract(bundle,appearance,script_resolver=None,env=None,prefab=None):
 from resource_tools import unity
 UnityPy=unity()
 UnityPy.config.FALLBACK_UNITY_VERSION='6000.3.0f1'
 env=UnityPy.load(bundle) if env is None else env
 variants=[];errors=[]
 for obj in env.objects:
  try:
   if obj.type.name!='MonoBehaviour':continue
   d=obj.read()
   if not hasattr(d,'motionList'):continue
   if prefab is not None:
    owner=d.m_GameObject.deref()
    if (owner.assets_file.name,owner.path_id)!=(prefab.assets_file.name,prefab.path_id):continue
   elif d.m_GameObject.read().m_Name!=appearance:continue
   motions=[]
   director=_director(d)
   director_source=object_source(director)
   bindings,exposed=_bindings(d,director)
   body_binding=_character_body_binding(d)
   if body_binding and director:
    for binding in bindings.values():
     if binding.get('actor'):
      binding['appearanceLayers']=body_binding['appearanceLayers']
   for m in d.motionList:
    parts=[]
    for i,ref in enumerate(m.timelineAssets or []):
     part={'index':i,'ref':scalar(ref)}
     try:
      t=ref.read();part.update({'name':getattr(t,'m_Name',None),'source':object_source(ref),'duration_mode':getattr(t,'m_DurationMode',None),'fixed_duration':getattr(t,'m_FixedDuration',None),'tracks':tracks(t,script_resolver,bindings,exposed,director_source,body_binding if director else None),'status':'resolved'})
     except Exception as e:part.update({'status':'unresolved','error':str(e)})
     parts.append(part)
    motions.append({'detail':m._motiondetail,'parts':parts})
   variants.append({'owner_path_id':str(obj.path_id),'owner_cab':obj.assets_file.name,'motions':motions,'body_binding':body_binding})
  except Exception as e:
   if len(errors)<30:errors.append({'path_id':str(obj.path_id),'error':str(e)})
 return {'bundle':bundle,'appearance':appearance,'variants':variants,'object_errors_sample':errors,'note':'Game bundle fields only; fixed_duration is not necessarily playback duration. Unresolved pointers remain explicit.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('bundle');p.add_argument('appearance');p.add_argument('--output',required=True);a=p.parse_args();r=extract(a.bundle,a.appearance);pathlib.Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');print('variants',len(r['variants']),'object_errors_sample',len(r['object_errors_sample']));return 0 if r['variants'] else 2
if __name__=='__main__':sys.exit(main())
