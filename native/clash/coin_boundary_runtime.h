/* No Unity hierarchy work in ChangeMotion or timeline-end callbacks.
   All queued native calls are delivered after the old callback stack returns. */
#include "queue_scope.h"
static int g_motionDispatchDepth;
static void *m_endTimeline,*orig_endTimeline;
static int motion_busy_mask(void *app){
 if(!app)return 0;
 int mask=0;void *field=find_field_obj(app,"_isRunningTimeline");
 if(field&&*(uint8_t *)((char *)app+((size_t (*)(void *))api[API_FIELD_OFFSET])(field)))mask|=1;
 if(rfield(app,"_curAction"))mask|=2;
 if(rfield(app,"_activeTimelineDelayReleaseCallback"))mask|=4;
 if(director_playing(app))mask|=8;
 return mask;
}
static int motion_handoff_busy(void *app,PendingMotion *m){
 int mask=motion_busy_mask(app);
 /* Only a completed native end callback proves its delegates were delivered.
    Their retained references do not prove playback is still in progress.
    Never exempt a running timeline/director, or another appearance. */
 Unit *u=unit_for_app(app);
 if(m->endReturned&&app==m->source&&(!m->scoped||(u&&m->captureGeneration==u->playbackGeneration)))mask&=9;
 return mask!=0;
}
static int motion_completed_tail(Unit *u,PendingMotion *m,void *current,int mask){
 if(mask!=8||g_presentationGate||current!=m->source)return 0;
 /* The first coin (including a single-coin skill) can follow a completed
    clash/idle director. End callbacks may return BEFORE motion_capture. */
 if(u->endedApp==current&&u->endedDirector&&u->endedGeneration==u->playbackGeneration&&
    u->endedDirector==rfield(current,"_playableDirector")&&
    (!m->scoped||(m->captureGeneration==u->endedGeneration&&u->endedAsset&&u->endedAsset==playback_asset(u->endedDirector)&&
     u->playback.generation==u->endedGeneration&&u->playback.status==PlaybackCompleted&&
     u->playback.action==m->action&&u->playback.viewer==m->viewer&&m->coin>u->playback.coin)))return 1;
 if(m->scoped)return 0;
 return u->deliveredValid&&
   u->deliveredApp==current&&m->action&&u->deliveredAction==m->action&&
   m->coin>u->deliveredCoin&&u->observedAction==m->action&&u->observedViewer;
}
static void motion_release(PendingMotion *m){
 ui_unroot(m->sourceRoot);ui_unroot(m->callbackRoot);
 ui_unroot(m->actionRoot);ui_unroot(m->viewerRoot);memset(m,0,sizeof(*m));
}
static void motion_clear(Unit *u){
 for(int i=0;i<u->motionCount;i++)motion_release(&u->motions[i]);u->motionCount=0;
}
static int motion_capture(void *self,int detail,uint8_t a1,int index,uint8_t a3,void *callback,uint8_t a5,void *mi){
 if(!g_cfg||g_cfg->mode!=1||g_creating||g_motionDepth||cleanup_pending||!enabled_now())return 0;
 Unit *u=unit_for_app(self);
 if(!u||u->dead||u->switching||u->preserveSpecial||introUnit==u||u->coinDefense||g_presentationGate)return 0;
 if(!sr_attack_detail(detail,u->coinKnown,u->coinMotion,0,0)||u->wanted<0)return 0;
 int k=skin_index(u,u->wanted);if(k<0)return 0; /* User can play before warmup; never freeze waiting for an asset. */
 char diagnostic[160];snprintf(diagnostic,sizeof(diagnostic),"币元数据 罪人=%lu 币=%d 类型=%s 源组=%d 源片段=%d",(unsigned long)u->sinner,u->wantedSourceCoin,diagnostic_coin_type(u),detail,index);bootlog(diagnostic);
 PendingMotion m={0};m.source=self;m.detail=detail;m.index=index;m.a1=a1;m.a3=a3;m.a5=a5;m.callback=callback;m.method=mi;
 m.row=u->wanted;m.coin=u->wantedSourceCoin;m.tier=u->coinTier;m.last=u->coinLast;m.action=rfield(u->view,"_currentActionLog");
 m.viewer=u->observedViewer;
 int liveCoin=current_attack_coin(u);
 if(liveCoin>=0&&m.action==u->observedAction){
  m.scoped=1;m.coin=liveCoin;m.captureGeneration=u->playbackGeneration;
  m.actionRoot=ui_root(m.action);m.viewerRoot=ui_root(m.viewer);
  if(!m.actionRoot||!m.viewerRoot){motion_release(&m);return 0;}
 }
 if(u->skins[k].chapterActor)m.chapterSkill=chapter_skill_id(u,m.action);
 Skin *sourceSkin=skin_for_app(u,self);
 if(!sourceSkin&&self==u->baseApp&&u->staticHidden)sourceSkin=held_appearance(u);
 Skin *wanted=&u->skins[k];
 if(m.action&&m.action==u->observedAction&&
    ((wanted->imported&&wanted->imported->routeCount)||
     (sourceSkin&&sourceSkin->imported&&sourceSkin->imported->routeCount))){
  m.importedSkill=observed_skill_id(u,m.action,0);
  m.importedCoins=native_order_coin_count(u);
 }
 if((m.tier<1||m.tier>3)&&detail>=7&&detail<=9)m.tier=detail-6;
 /* The live viewer's coin index has already been used by decide_and_apply.
    Query final-coin semantics against that same rooted viewer, not last frame. */
 if(u->observedViewer&&u->observedAction==m.action){
  void *model=rfield(u->observedViewer,"_currentSkillModel");
  void *tier=model?find_method(ui_class(model),"GetSkillTier",0):NULL;
  int value=tier?call_int(tier,model,NULL):-1;if(value>=1&&value<=3)m.tier=value;
  void *last=find_method(ui_class(u->observedViewer),"IsLastCoin",1);int minus=-1;void *args[]={&minus};
  value=last?call_bool(last,u->observedViewer,args):-1;if(value>=0)m.last=value;
 }
 m.sourceRoot=ui_root(self);if(!m.sourceRoot){motion_release(&m);return 0;}
 if(callback){m.callbackRoot=ui_root(callback);if(!m.callbackRoot){motion_release(&m);return 0;}}
 /* Coalesce only an identical outstanding request. Distinct callbacks/coins
    remain ordered; no callback is overwritten by the following coin. */
 if(u->motionCount){
  PendingMotion *old=&u->motions[u->motionCount-1];
  if(old->action==m.action&&old->viewer==m.viewer&&old->source==m.source&&old->captureGeneration==m.captureGeneration&&
     old->coin==m.coin&&old->detail==m.detail&&old->index==m.index&&old->callback==m.callback&&
     old->method==m.method&&old->a1==m.a1&&old->a3==m.a3&&old->a5==m.a5){
   motion_release(old);*old=m;u->wanted=-1;return 1;
  }
 }
 if(u->motionCount==SR_MOTION_QUEUE){motion_release(&m);bootlog("币分发队列已满；转发原始动作");return 0;}
 u->motions[u->motionCount++]=m;u->wanted=-1;return 1;
}
/* Static donors can share a timing receiver, never a transform. A queued
   strike may follow the current body only after the queue validated its
   action, viewer and coin. A direct or unscoped request cannot do so. */
static void static_strike_visual(Unit *u,Skin *requested,int detail,int coin,int verifiedCoin){
 if(!enabled_now()||cleanup_pending||u->switching||!u->view||u->coinDefense||
    !u->baseApp||introUnit==u)return;
 Skin *body=held_appearance(u);
 if(!visible_motion_allowed(u,body)||!body->go||(!verifiedCoin&&requested!=body)||
    !(g_rows[body->row].excluded&SR_STATIC_APPEARANCE_FLAG))return;
 void *current=rfield(u->view,"_curAppearance");
 if(current!=body->app&&!(u->staticHidden&&current==u->baseApp))return;
 visible_attack_begin(u,body,detail,coin);
}
static void motion_dispatch(Unit *u,int original_only){
 if(g_quitting||!u||!u->motionCount||g_timelineEndDepth||g_motionDispatchDepth||u->switching)return;
 if(u->dead||!u->view||!rfield(u->view,"m_CachedPtr")){motion_clear(u);return;}
 PendingMotion m=u->motions[0];
 memmove(u->motions,u->motions+1,(u->motionCount-1)*sizeof(PendingMotion));u->motionCount--;
 if(m.scoped){
  int live=current_attack_coin(u);
  if(m.action!=rfield(u->view,"_currentActionLog")||
     (live>=0&&(m.viewer!=u->observedViewer||m.coin!=live))){
   bootlog("playback cancelled stale queued viewer/action/coin");
   motion_release(&m);return;
  }
  if(live<0){
   /* A transient gap in viewer observation does not cancel an otherwise
      still-current native request. Keep its original receiver and arguments. */
   if(rfield(m.source,"m_CachedPtr")){
    g_motionDispatchDepth++;
    ((void (*)(void *,int,uint8_t,int,uint8_t,void *,uint8_t,void *))orig_changeMotion)(
      m.source,m.detail,m.a1,m.index,m.a3,m.callback,m.a5,m.method);
    g_motionDispatchDepth--;
   }
   motion_release(&m);return;
  }
 }
 void *target=m.source;int detail=m.detail,index=m.index,changed=0;
 void *current=rfield(u->view,"_curAppearance");
 int slot=m.row>=0&&(uint32_t)m.row<g_rowCount?skin_index(u,m.row):-1;
 /* A real scope or a still-playing timeline must not stop native delivery:
    forwarding to the original receiver lets its own end markers complete. */
 int currentMask=motion_busy_mask(current),baseMask=motion_busy_mask(u->baseApp);
 if(!original_only&&enabled_now()&&!g_presentationGate&&slot>=0&&(!motion_handoff_busy(current,&m)||motion_completed_tail(u,&m,current,currentMask))){
  Skin *held=held_appearance(u);
  int busy=(u->baseApp!=current&&motion_handoff_busy(u->baseApp,&m))||
    (held&&held->app!=current&&held->app!=u->baseApp&&motion_handoff_busy(held->app,&m));
  if(!busy){
   Skin *skin=&u->skins[slot];
   if(current==skin->app||unit_switch(u,skin)){
    target=skin->app;changed=current!=target;
   }
  }
 }
 if(target==m.source&&slot>=0&&current!=u->skins[slot].app){
  char why[320];snprintf(why,sizeof(why),"币交接被拒绝 罪人=%lu 币=%d 镜头=%d 当前掩码=%d 基准掩码=%d 结束证据=%d 代际=%u:%u 同动作=%d 已交付币=%d 槽位=%d 仅原始=%d",(unsigned long)u->sinner,m.coin,g_presentationGate,currentMask,baseMask,u->endedApp==current,u->endedGeneration,u->playbackGeneration,u->deliveredAction==m.action,u->deliveredCoin,slot,original_only);bootlog(why);
 }
 /* During a handoff veto the currently displayed donor owns the visual. */
 Skin *shownDonor=skin_for_app(u,current);
 if(!shownDonor&&u->staticHidden&&current==u->baseApp)shownDonor=held_appearance(u);
 if(!original_only&&enabled_now()&&target==u->baseApp&&shownDonor&&!(g_rows[shownDonor->row].excluded&2))target=shownDonor->app;
 Skin *playing=skin_for_app(u,target);
 if(playing&&(g_rows[playing->row].excluded&SR_STATIC_APPEARANCE_FLAG)){
  if(!original_only)static_strike_visual(u,playing,m.detail,m.coin,m.scoped);
  target=u->baseApp;detail=m.detail;index=m.index;playing=NULL;
 }
 if(playing&&playing->imported&&!playing->chapterActor){
  detail=imported_attack_detail_with_source(u,playing,m.detail,m.tier,m.importedSkill,m.importedCoins);
  index=imported_attack_part(u,playing,m.action,m.coin,m.detail,detail,m.index,m.last);
 }else if(playing&&!playing->chapterActor){
  detail=sr_resolve_attack(playing->motionCounts,detail,1,m.tier,m.detail,0,0);
  if(strcmp(playing->look,u->baseName))detail=sr_donor_tier_detail(playing->motionCounts,detail,m.tier);
  detail=sr_native_motion_detail(playing->motionCounts,playing->nativeMotionDetail,detail,detail);
  int paired=sr_verified_paired_attack(playing->motionCounts,paired_source(u,playing),motion_identity(playing),m.detail,-1);
  if(paired>=0)detail=paired;

  if(detail>=0&&detail<SR_MOTION_CACHE){
   if(paired>=0)index=counterpart_part(u,playing,m.action,m.coin,m.detail,playing->motionCounts[paired],m.index,m.last);
   else if(!native_order_index(u,m.action,m.coin,playing->motionCounts[detail],&index)){
    index=sr_playback_index(index,playing->motionCounts[detail],m.last);
    static DWORD lastFallback;DWORD now=GetTickCount();if(now-lastFallback>5000){lastFallback=now;bootlog("原生顺序不可用；回退到旧版序号");}
   }
  }
 }
 if(playing&&!playing->chapterActor)sr_salvador_s3(playing->motionCounts,u->baseName,motion_identity(playing),m.detail,m.coin,&detail,&index);
 if(rfield(target,"m_CachedPtr")){
  ++g_motionDispatchDepth;
  /* Apply only while the captured event still matches live skill context. */
  if(playing&&playing->chapterActor&&enabled_now()&&!cleanup_pending)
   target=chapter_forward(u,playing,m.detail,m.index,m.chapterSkill,m.action,m.coin,m.last,m.a1,m.a3,m.callback,m.a5,m.method);
  else{
   MotionDelivery sent=forward_projected_motion(target,detail,m.a1,index,m.a3,m.callback,m.a5,m.method,m.detail,m.index,m.coin,sr_queue_scope(m.action,m.viewer,m.coin,m.tier,u->observedAction,u->observedViewer,current_attack_coin(u),u->coinTier),m.action,m.coin);
   target=sent.app;detail=sent.detail;index=sent.index;playing=skin_for_app(u,target);
  }
  --g_motionDispatchDepth;
  /* The native metadata container already projects donor motion onto the
     source motion. Do not override SetAnimSpeed after native playback starts:
     that changes callback timing and can apply projection a second time.
     Cached raw timeline lengths are diagnostic, not a gameplay clock. */

  u->deliveredAction=m.action;u->deliveredApp=target;u->deliveredCoin=m.coin;u->deliveredValid=1;
  if(changed)InterlockedIncrement(&g_switches);
  void *visible=rfield(u->view,"_curAppearance");Skin *shown=skin_for_app(u,visible);
  char line[480];snprintf(line,sizeof(line),"币播放 罪人=%lu 币=%d 已选=%.63s 接收=%.63s 显示=%.63s 已切换=%d 原始=%d 组=%d 片段=%d 结束返回=%d 镜头=%d 当前掩码=%d 基准掩码=%d",(unsigned long)u->sinner,m.coin,m.row>=0&&(uint32_t)m.row<g_rowCount?g_rows[m.row].identity:"unknown",playing?g_rows[playing->row].identity:u->baseName,shown?g_rows[shown->row].identity:visible==u->baseApp?u->baseName:"native_special",changed,target==m.source,detail,index,m.endReturned,g_presentationGate,currentMask,baseMask);bootlog(line);
 }
 motion_release(&m);
}
static void timeline_end_hook(void *app,void *director,void *mi){
 Unit *before=unit_for_app(app);unsigned generation=before?before->playbackGeneration:0;
 void *owner=rfield(app,"_playableDirector");
 void *asset=director&&director==owner?playback_asset(director):NULL;
 g_timelineEndDepth++;
 ((void (*)(void *,void *,void *))orig_endTimeline)(app,director,mi);
 /* Capture happens during the callback; permit handoff only after it returns. */
 Unit *u=unit_for_app(app);
 if(before&&u==before&&u->playbackGeneration!=generation)
  playback_report(&u->playback,"callback-handoff",-1,NAN,NAN);
 else if(u&&director&&director!=owner)
  playback_report(&u->playback,"DIRECTOR_MISMATCH",-1,NAN,NAN);
 if(u&&u==before&&u->playbackGeneration==generation&&director==owner&&owner==rfield(app,"_playableDirector")){
  PlaybackContext *p=&u->playback;
  int scoped=p->generation==generation&&p->status!=PlaybackNone;
  int matching=!scoped||(p->advanced&&p->receiver==app&&p->director==director&&p->asset&&p->asset==asset&&
    asset==playback_asset(director)&&p->unit==u->view&&p->visible==rfield(u->view,"_curAppearance")&&
    playback_action_current(u,p));
  if(scoped&&p->receiver==app&&!matching){
   const char *reason=!playback_action_current(u,p)?"VIEWER_MISMATCH":
      p->director!=director?"DIRECTOR_MISMATCH":p->asset&&asset&&p->asset!=asset?"STALE_CALLBACK":"end-unverified";
   playback_report(p,reason,-1,NAN,NAN);
  }
  if(matching&&!(motion_busy_mask(app)&7)){
   u->endedApp=app;u->endedDirector=director;u->endedGeneration=generation;u->endedAsset=asset;
   if(scoped&&p->status>=PlaybackReady&&p->status<=PlaybackPaused){
    p->status=PlaybackCompleted;playback_report(p,"native-end",director_playing(app),playback_scalar(director,"get_time"),playback_scalar(director,"get_duration"));
   }
  }
  if(matching)for(int i=0;i<u->motionCount;i++){
   PendingMotion *m=&u->motions[i];
   if(m->source==app&&(!m->scoped||(m->captureGeneration==generation&&asset&&
     (!scoped||(m->action==p->action&&m->viewer==p->viewer&&m->coin>p->coin)))))m->endReturned=1;
  }
 }
 g_timelineEndDepth--;
}

