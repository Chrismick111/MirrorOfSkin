/* 1353's streaked sprites and mirror_dungeon skin are authored in its own
   prefab. Sprite animation remains on its Animator and Timeline bindings.
   Restore the native Spine selector only when this donor becomes visible. */
typedef struct {void *view,*app;DWORD after;} LotusSpinePending;
static LotusSpinePending lotusSpinePending[SR_UNIT_MAX];
static int mirror_lotus_sync(Unit *unit,Skin *skin){
 if(!unit||!unit->view||!skin||skin->imported||strcmp(skin->look,"1353_Pinky_DiscipleAppearance")||
    !sr_chapter_actor(unit->baseName,skin->look)||rfield(unit->view,"_curAppearance")!=skin->app)return 0;
 LotusSpinePending *pending=&lotusSpinePending[unit-g_units];
 if(pending->view!=unit->view||pending->app!=skin->app)*pending=(LotusSpinePending){unit->view,skin->app,0};
 if(g_timelineEndDepth||presentation_busy(skin->app))return 0;
 DWORD now=GetTickCount();
 if(pending->after&&(LONG)(now-pending->after)<0)return 0;
 pending->after=now+100;
 void *spine=matthias_spine_component(skin);
 void *skeleton=matthias_skeleton(spine);
 void *before=matthias_render_get(skeleton,"get_Skin","Spine.Skin");
 char name[32]={0};int changed=0;
 if(!skeleton||(before&&!string_ascii(matthias_render_get(before,"get_Name","System.String"),name,sizeof(name))))return 0;
 if(strcmp(name,"mirror_dungeon")){
  const char *types[]={"System.String"};
  void *data=matthias_render_get(skeleton,"get_Data","Spine.SkeletonData");
  void *find=data?pick_method(ui_class(data),"FindSkin",types,1):NULL;
  void *set=pick_method(ui_class(skeleton),"SetSkin",types,1);
  void *setup=find_method(ui_class(skeleton),"SetSlotsToSetupPose",0);
  if(!find||!team_returns(find,"Spine.Skin")||!set||!team_returns(set,"System.Void")||
     !setup||!team_returns(setup,"System.Void"))return 0;
  void *label=make_string("mirror_dungeon");uintptr_t root=ui_root(label);
  if(!root)return 0;
  void *args[]={label};
  void *authored=call_obj(find,data,args,NULL);
  int applied=authored&&call_exc(set,skeleton,args)&&
              matthias_render_get(skeleton,"get_Skin","Spine.Skin")==authored&&call_exc(setup,skeleton,NULL);
  ui_unroot(root);
  if(!applied)return 0;
  changed=1;
 }
 void *renderer=rfield(spine,"_spine_renderer");
 void *sprite=rfield(skin->app,"sprenderer_charactermotion");
 char material[64];matthias_renderer_material(renderer,material);
 char line[320];snprintf(line,sizeof(line),
  "Mirror Lotus authored render battle=%p view=%p appearance=%p revision=%u gen=%u skin=mirror_dungeon restored=%d mesh=%p sprite=%p material=%.63s",
  unit->chapterBattleModel,unit->view,skin->app,unit->stageRevision,unit->playbackGeneration,changed,renderer,sprite,material);
 bootlog(line);
 *pending=(LotusSpinePending){0};
 return 1;
}
static void mirror_lotus_retry(Unit *unit,Skin *skin){
 if(strcmp(skin->look,"1353_Pinky_DiscipleAppearance"))return;
 const LotusSpinePending *pending=&lotusSpinePending[unit-g_units];
 if(pending->app==skin->app&&pending->view==unit->view)mirror_lotus_sync(unit,skin);
}
