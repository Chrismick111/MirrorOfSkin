static void *matthias_render_get(void *object,const char *name,const char *type){
 void *get=object?find_method(ui_class(object),name,0):NULL;
 return get&&team_returns(get,type)?call_obj(get,object,NULL,NULL):NULL;
}
static void *matthias_spine_component(Skin *skin){
 void *spines=rfield(skin->app,"_spineSkins");
 return list_count(spines)==1?list_item(spines,0):NULL;
}
static void *matthias_skeleton(void *spine){
 void *animation=rfield(spine,"_spine_Animation");
 return matthias_render_get(animation,"get_Skeleton","Spine.Skeleton");
}
static int matthias_spine_rank(void *skeleton){
 void *skin=matthias_render_get(skeleton,"get_Skin","Spine.Skin");
 void *name=matthias_render_get(skin,"get_Name","System.String");
 char label[8]={0};
 return string_ascii(name,label,sizeof(label))&&!label[1]&&label[0]>='1'&&label[0]<='4'?label[0]-'1':-1;
}
static int matthias_set_render_skin(Skin *skin,int phase){
 if(phase<0||phase>2||!skin->matthiasRankController)return 0;
 void *spine=matthias_spine_component(skin);
 if(!spine)return 0;
 int before=matthias_spine_rank(matthias_skeleton(spine));
 if(before==phase)return 1;
 /* Stock SetSpine updates the skin and restores its attachments to setup pose. */
 const char *types[]={"System.Int32"};
 void *controller=skin->matthiasRankController;
 void *set=pick_method(ui_class(controller),"SetSpine",types,1);
 void *args[]={&phase};
 if(!set||!team_returns(set,"System.Void")||!call_exc(set,controller,args))return 0;
 int after=matthias_spine_rank(matthias_skeleton(spine));
 char line[236];snprintf(line,sizeof(line),"Matthias RENDER_SKIN_SYNC app=%p controller=%p spine=%p phase=%d beforeSkin=%d afterSkin=%d",
  skin->app,controller,spine,phase,before+1,after+1);bootlog(line);
 return after==phase;
}
static void matthias_sync_render_skin(Unit *u,Skin *skin,int phase){
 if(skin->matthiasSpineApplied==phase+1||g_timelineEndDepth||matthias_live_hit_active(u,skin))return;
 DWORD now=GetTickCount();
 if(skin->matthiasSpineRetry&&(LONG)(now-skin->matthiasSpineRetry)<0)return;
 if(matthias_set_render_skin(skin,phase)){
  skin->matthiasSpineApplied=phase+1;
  skin->matthiasSpineRetry=0;
 }else{
  if(!skin->matthiasSpineRetry)bootlog("Matthias deferred Spine skin until the donor renderer can be resolved");
  skin->matthiasSpineRetry=now+2000;
 }
}
static int matthias_renderer_flag(void *renderer,const char *name){
 void *get=renderer?find_method(ui_class(renderer),name,0):NULL;
 return get&&team_returns(get,"System.Boolean")?call_bool(get,renderer,NULL):-1;
}
static void matthias_renderer_material(void *renderer,char name[64]){
 void *material=matthias_render_get(renderer,"get_sharedMaterial","UnityEngine.Material");
 if(!string_ascii(matthias_render_get(material,"get_name","System.String"),name,64))strcpy(name,"-");
}
static void matthias_weapon_attachment(void *skeleton,int rank,int seal,char name[64]){
 strcpy(name,"-");
 if(!skeleton||rank<0||rank>3)return;
 char slot[24];snprintf(slot,sizeof(slot),"weapon%d%s",rank+1,seal?"_acc":"");
 const char *types[]={"System.String"};
 void *find=pick_method(ui_class(skeleton),"FindSlot",types,1);
 if(!find||!team_returns(find,"Spine.Slot"))return;
 void *label=make_string(slot);void *args[]={label};
 void *entry=label?call_obj(find,skeleton,args,NULL):NULL;
 void *attachment=matthias_render_get(entry,"get_Attachment","Spine.Attachment");
 if(!string_ascii(matthias_render_get(attachment,"get_Name","System.String"),name,64))strcpy(name,"-");
}
static void matthias_report_render(Unit *u,Skin *skin,const char *origin){
 void *sprite=rfield(skin->app,"sprenderer_charactermotion"),*spine=matthias_spine_component(skin);
 void *mesh=rfield(spine,"_spine_renderer"),*skeleton=matthias_skeleton(spine);
 void *body=matthias_body_sprite(skin);
 void *rect=matthias_render_get(body,"get_rect","UnityEngine.Rect");
 const float *bounds=rect?ui_unbox(rect):NULL;
 float width=bounds?bounds[2]:0,height=bounds?bounds[3]:0;
 char spriteMaterial[64],meshMaterial[64],weapon[64],seal[64];
 matthias_renderer_material(sprite,spriteMaterial);matthias_renderer_material(mesh,meshMaterial);
 int phase=sr_matthias_rank(skin->look,skin->internalStage);
 int spineRank=matthias_spine_rank(skeleton);
 matthias_weapon_attachment(skeleton,spineRank,0,weapon);
 matthias_weapon_attachment(skeleton,0,1,seal);
 int spriteOn=matthias_renderer_flag(sprite,"get_enabled"),meshOn=matthias_renderer_flag(mesh,"get_enabled");
 int spriteActive=matthias_renderer_flag(app_go(sprite),"get_activeInHierarchy");
 int meshActive=matthias_renderer_flag(app_go(mesh),"get_activeInHierarchy");
 char line[640];snprintf(line,sizeof(line),"Matthias RENDER origin=%s battle=%u view=%p phase=%d revision=%u donor=%s current=%p app=%p spriteRenderer=%p spriteEnabled=%d spriteActive=%d sprite=%p spriteSize=%.0fx%.0f spriteMaterial=%s meshRenderer=%p meshEnabled=%d meshActive=%d spineSkin=%d weaponAttachment=%s sealedAttachment=%s meshMaterial=%s animator=%p",
  origin,u->matthiasBattle,u->view,phase,u->matthiasPhase.revision,skin->look,rfield(u->view,"_curAppearance"),
  skin->app,sprite,spriteOn,spriteActive,body,width,height,spriteMaterial,mesh,meshOn,meshActive,spineRank+1,weapon,seal,
  meshMaterial,rfield(skin->app,"_anim"));bootlog(line);
}
