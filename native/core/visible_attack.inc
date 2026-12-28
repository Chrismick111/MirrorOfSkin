/* A visual-only donor has no authored attack. Move only its own cloned
   appearance. Its hidden timing receiver continues to deliver native callbacks. */
typedef struct { float x,y,z; } VisiblePosition;
typedef struct {
 void *app,*transform,*read,*write;
 VisiblePosition rest,applied;
 uintptr_t root;
 DWORD start;
 int wrote;
} VisibleAttack;
static VisibleAttack visibleAttacks[SR_UNIT_MAX];
static int visible_position(VisibleAttack *attack,VisiblePosition *value){
 void *box=call_obj(attack->read,attack->transform,NULL,NULL);
 VisiblePosition *position=box?ui_unbox(box):NULL;
 if(!position||!isfinite(position->x)||!isfinite(position->y)||!isfinite(position->z))return 0;
 *value=*position;return 1;
}
/* The overlay writes X and Y only. Preserve the current depth and every
   axis changed by another animation, even on the final frame. Never feed
   the previous frame's displacement back into an untouched coordinate. */
static VisiblePosition visible_attack_rest(const VisibleAttack *attack,VisiblePosition now){
 if(attack->wrote){
  if(now.x==attack->applied.x)now.x=attack->rest.x;
  if(now.y==attack->applied.y)now.y=attack->rest.y;
 }
 return now;
}
static void visible_attack_end(Unit *u){
 VisibleAttack *attack=&visibleAttacks[u-g_units];
 if(!attack->root)return;
 VisiblePosition now;
 if(attack->wrote&&visible_position(attack,&now)){
  VisiblePosition rest=visible_attack_rest(attack,now);
  if(now.x!=rest.x||now.y!=rest.y){
   void *args[]={&rest};call_exc(attack->write,attack->transform,args);
  }
 }
 ui_unroot(attack->root);memset(attack,0,sizeof(*attack));
}
static VisiblePosition visible_attack_pose(VisiblePosition rest,DWORD elapsed){
 /* Short lift, strike and settle, in donor-local units. */
 float phase=(float)elapsed/420.f;
 float lift=phase<0.28f?phase/0.28f:phase<0.55f?(0.55f-phase)/0.27f:0;
 float strike=phase<0.28f?0:phase<0.55f?(phase-0.28f)/0.27f:phase<1?(1-phase)/0.45f:0;
 rest.y+=lift*.19f;rest.x+=strike*.46f-lift*.12f;return rest;
}
/* This also runs when a watch expires after a pool change or a
   game-owned hide. A cached application pointer alone cannot opt in. */
static int visible_motion_allowed(Unit *u,Skin *skin){
 if(!skin||!skin->app||skin->row<0||(uint32_t)skin->row>=g_rowCount||
    (g_rows[skin->row].excluded&2u))return 0;
 return !u->hiddenAppearance||(u->hiddenAppearance!=skin->app&&
                              (!u->staticHidden||u->hiddenAppearance!=u->baseApp));
}
static void visible_attack_tick(Unit *u,DWORD now){
 VisibleAttack *attack=&visibleAttacks[u-g_units];
 if(!attack->root)return;
 DWORD elapsed=now-attack->start;
 Skin *held=held_appearance(u);
 if(!enabled_now()||cleanup_pending||u->dead||elapsed>=420||!visible_motion_allowed(u,held)||held->app!=attack->app){
  visible_attack_end(u);return;
 }
 VisiblePosition current;
 if(!visible_position(attack,&current)){visible_attack_end(u);return;}
 attack->rest=visible_attack_rest(attack,current);
 VisiblePosition pose=visible_attack_pose(attack->rest,elapsed);
 void *args[]={&pose};if(call_exc(attack->write,attack->transform,args)){attack->applied=pose;attack->wrote=1;}
}
static void visible_watch_clear(Unit *u);
static void visible_attack_begin(Unit *u,Skin *skin,int detail,int coin){
 /* A direct strike supersedes an older delayed idle check. */
 visible_watch_clear(u);
 visible_attack_end(u);
 VisibleAttack *attack=&visibleAttacks[u-g_units];
 void *transform=call_obj(m_getTransform,skin->go,NULL,NULL);
 if(!transform)return;
 attack->read=find_method(ui_class(transform),"get_localPosition",0);
 attack->write=find_method(ui_class(transform),"set_localPosition",1);
 attack->transform=transform;
 if(!attack->write||!attack->read||!visible_position(attack,&attack->rest))return;
 attack->root=ui_root(transform);if(!attack->root)return;
 attack->app=skin->app;attack->start=GetTickCount()-16;visible_attack_tick(u,GetTickCount());
 char line[200];snprintf(line,sizeof line,"可见借用动作 外观=%.63s 源=%d 币=%d 已应用=%d",skin->look,detail,coin,attack->wrote);bootlog(line);
}

/* Observe the primary body sprite before playback. A running director with
   no primary sprite renderer may be an animated multi-part or skeletal body. */
typedef struct {
 void *app,*renderer,*getSprite,*firstSprite;
 uintptr_t spriteRoot;
 DWORD start;
 int detail,coin;
} VisibleWatch;
static VisibleWatch visibleWatches[SR_UNIT_MAX];
static void visible_watch_clear(Unit *u){
 VisibleWatch *watch=&visibleWatches[u-g_units];
 ui_unroot(watch->spriteRoot);memset(watch,0,sizeof(*watch));
}
static void visible_watch_begin(Unit *u,Skin *skin,int detail,int coin){
 visible_watch_clear(u);visible_attack_end(u);
 VisibleWatch *watch=&visibleWatches[u-g_units];
 watch->app=skin->app;watch->detail=detail;watch->coin=coin;watch->start=GetTickCount();
 watch->renderer=rfield(skin->app,"sprenderer_charactermotion");
 if(watch->renderer)watch->getSprite=find_method(ui_class(watch->renderer),"get_sprite",0);
 if(watch->getSprite){
  watch->firstSprite=call_obj(watch->getSprite,watch->renderer,NULL,NULL);
  watch->spriteRoot=ui_root(watch->firstSprite);
 }
}
static void visible_watch_tick(Unit *u,DWORD now){
 VisibleWatch *watch=&visibleWatches[u-g_units];Skin *skin=held_appearance(u);
 if(!enabled_now()||cleanup_pending||u->dead||!visible_motion_allowed(u,skin)||skin->app!=watch->app){
  visible_watch_clear(u);return;
 }
 if(watch->getSprite&&call_obj(watch->getSprite,watch->renderer,NULL,NULL)!=watch->firstSprite){
  visible_watch_clear(u);return;
 }
 /* A live director can hold the primary sprite while animating a weapon,
    a second body or a transform. Leave the authored motion untouched. */
 if(director_playing(skin->app)||presentation_busy(skin->app)||
    (u->endedApp==skin->app&&u->endedGeneration==u->playbackGeneration)){
  visible_watch_clear(u);return;
 }
 if(now-watch->start<180)return;
 visible_attack_begin(u,skin,watch->detail,watch->coin);
}
