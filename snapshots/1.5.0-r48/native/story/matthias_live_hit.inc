/* Track the native Animator independently of the timeline and the game callback. */
static void matthias_live_hit_log(Unit *u,Skin *skin,const char *event,float normalized){
 const MatthiasLiveHit *hit=&skin->matthiasLiveHit;
 char line[390];
 snprintf(line,sizeof(line),
   "Matthias %s battle=%u unit=%p view=%p actor=11115 look=1327 rank=%d action=%d animator=%p director=%p asset=%p gen=%u round=%llu frame=%d normalized=%.4f",
   event,u->matthiasBattle,u->matthiasUnitModel,u->view,hit->rank,hit->state,hit->animator,
   rfield(skin->app,"_playableDirector"),u->playback.generation==hit->generation?u->playback.asset:NULL,
   hit->generation,(unsigned long long)u->observedRound,g_frame,normalized);
 bootlog(line);
}
static void matthias_live_hit_end(Unit *u,Skin *skin,const char *event,float time){
 matthias_live_hit_log(u,skin,event,time);
 skin->matthiasLiveHit=(MatthiasLiveHit){0};
}
static void matthias_live_hit_request(Unit *u,Skin *skin){
 MatthiasLiveHit *hit=&skin->matthiasLiveHit;
 if(hit->requested)return;
 hit->requested=1;hit->requestedFrame=g_frame;
 matthias_live_hit_log(u,skin,"HIT_PLAY_REQUESTED",0);
}
static int matthias_idle_hash(int state){
 if(!state||!matthiasHashesReady)return 0;
 for(unsigned rank=0;rank<sizeof(matthiasIdleHashes)/sizeof(*matthiasIdleHashes);rank++)
  if(state==matthiasIdleHashes[rank][0]||state==matthiasIdleHashes[rank][1])return 1;
 return 0;
}
static int matthias_live_hit_defer_idle(void *animator,int state){
 if(!matthias_idle_hash(state))return 0;
 for(int i=0;i<SR_UNIT_MAX;i++){
  Unit *u=&g_units[i];
  Skin *skin=u->used&&!u->dead?visible_hit_skin(u):NULL;
  if(skin&&skin->matthiasLiveHit.animator==animator&&skin->matthiasLiveHit.requested&&matthias_live_hit_active(u,skin)){
   skin->matthiasLiveHit.idlePending=1;return 1;
  }
 }
 return 0;
}
static void matthias_live_hit_finish_idle(MatthiasLiveHit *hit){
 hit->requested=2;hit->requestedFrame=g_frame;
 ((void (*)(void *,int,int,float,void *))orig_animatorPlayHash)(
    hit->animator,matthiasIdleHashes[hit->rank==3?0:hit->rank][1],0,0.0f,m_animatorPlayHash);
}
static void matthias_live_hit_failed(Unit *u,Skin *skin,const char *event,int canResume,float time){
 MatthiasLiveHit *hit=&skin->matthiasLiveHit;
 if(hit->requested==1&&hit->idlePending&&canResume&&!presentation_busy(skin->app)&&
    hit->rank==sr_chapter_phase_rank(&u->matthiasPhase)){
  matthias_live_hit_log(u,skin,event,time);
  matthias_live_hit_finish_idle(hit);
 }else matthias_live_hit_end(u,skin,event,time);
}
static int matthias_read_animator_state(void *animator,int *state,float *normalized){
 int layer=0;void *args[]={&layer};
 void *box=call_obj(m_matthiasAnimatorState,animator,args,NULL);
 void *field=find_field_obj(box,"m_NormalizedTime");
 if(!field||!story_int(box,"m_FullPath",state))return 0;
 *normalized=*(float *)((char *)box+((size_t (*)(void *))api[API_FIELD_OFFSET])(field));
 return isfinite(*normalized);
}
static int matthias_live_hit_enter(Unit *u,Skin *skin){
 MatthiasLiveHit *hit=&skin->matthiasLiveHit;
 if(director_playing(skin->app))return 0;
 /* Resolve the game's queued Animator.Play without stepping the animation clock.
    The shared-prefab hit clips have no events or root motion. */
 float zero=0.0f;void *args[]={&zero};
 void *animator=hit->animator;
 unsigned generation=hit->generation;
 int expected=hit->state,state=0;float time=0;
 int evaluated=call_exc(m_matthiasAnimatorUpdate,animator,args);
 if(!matthias_live_hit_active(u,skin)||hit->generation!=generation||hit->animator!=animator||
    visible_hit_skin(u)!=skin||rfield(skin->app,"_anim")!=animator)return -1;
 if(!evaluated||!matthias_read_animator_state(animator,&state,&time)||
    state!=expected||time!=0.0f){
  matthias_live_hit_failed(u,skin,"HIT_STATE_NOT_ENTERED",!state||state==expected||matthias_idle_hash(state),time);
  return -1;
 }
 hit->entered=1;hit->requestedFrame=g_frame;
 matthias_live_hit_log(u,skin,"HIT_PLAY_ACCEPTED",time);
 matthias_live_hit_log(u,skin,"HIT_STATE_ENTERED",time);
 return 1;
}
static int matthias_live_hit_renderer_pose(Skin *skin,int rank,int damaged){
 void *renderer=rfield(skin->app,"sprenderer_charactermotion");
 void *c=renderer?ui_class(renderer):NULL;
 if(!c||call_bool(find_method(c,"get_enabled",0),renderer,NULL)!=1||
    call_bool(find_method(c,"get_forceRenderingOff",0),renderer,NULL)!=0||
    call_bool(find_method(c,"get_isVisible",0),renderer,NULL)!=1||
    call_bool(m_getActiveInHierarchy,skin->go,NULL)!=1)return 0;
 void *sprite=matthias_body_sprite(skin);
 void *rect=sprite?call_obj(find_method(ui_class(sprite),"get_rect",0),sprite,NULL,NULL):NULL;
 if(!rect)return 0;
 void *w=find_field_obj(rect,"m_Width"),*h=find_field_obj(rect,"m_Height");
 if(!w||!h)return 0;
 size_t (*offset)(void *)=api[API_FIELD_OFFSET];
 float width=*(float *)((char *)rect+offset(w)),height=*(float *)((char *)rect+offset(h));
 /* Native 1327 sprite identities. The stages reuse the same sprite names. */
 if(rank==0)return damaged?(width==487.f&&height==691.f):(width==507.f&&height==669.f);
 if(rank==1)return damaged?(width==486.f&&height==690.f):(width==506.f&&height==669.f);
 if(rank==2)return damaged?(width==484.f&&height==691.f):(width==475.f&&height==669.f);
 if(rank==3)return damaged?(width==484.f&&height==691.f):(width==475.f&&height==670.f);
 return 0;
}
static void matthias_live_hit_tick(Unit *u,Skin *skin){
 MatthiasLiveHit *hit=&skin->matthiasLiveHit;
 if(!matthias_live_hit_scope(u,skin)||visible_hit_skin(u)!=skin||
    rfield(skin->app,"_anim")!=hit->animator){
  matthias_live_hit_end(u,skin,"HIT_SUPERSEDED",0);return;
 }
 if(!hit->requested||g_frame==hit->requestedFrame)return;
 if(hit->requested==1&&!hit->entered){
  if(!director_playing(skin->app)){
   ((void (*)(void *,int,int,float,void *))orig_animatorPlayHash)(
      hit->animator,hit->state,0,0.0f,m_animatorPlayHash);
   matthias_live_hit_enter(u,skin);
  }
  return;
 }
 int state=0;float time=0;
 if(!matthias_read_animator_state(hit->animator,&state,&time)){
  if(!skin->matthiasMotionDetail)skin->matthiasMotionDetail=find_method(ui_class(skin->app),"get_CurrentMotionDetail",0);
  int detail=call_int(skin->matthiasMotionDetail,skin->app,NULL);
  matthias_live_hit_failed(u,skin,"HIT_STATE_UNAVAILABLE",sr_matthias_idle_motion(detail,detail),0);return;
 }
 if(hit->requested==2){
  if(state==matthiasIdleHashes[hit->rank==3?0:hit->rank][1]&&hit->rank==sr_chapter_phase_rank(&u->matthiasPhase)){
   int visible=matthias_live_hit_renderer_pose(skin,hit->rank,0);
   matthias_live_hit_end(u,skin,visible?"HIT_RECOVERED_VISIBLE":"HIT_RECOVERED",time);
  }else matthias_live_hit_end(u,skin,"HIT_RECOVERY_REPLACED",time);
  return;
 }
 if(state!=hit->state){
  matthias_live_hit_failed(u,skin,hit->entered?"HIT_INTERRUPTED":"HIT_STATE_NOT_ENTERED",!state||matthias_idle_hash(state),time);return;
 }
 if(time>0&&!hit->advancedFrame){
  hit->advancedFrame=g_frame;
  matthias_live_hit_log(u,skin,"HIT_FRAME_ADVANCED",time);
 }
 if(hit->advancedFrame&&!hit->visible&&matthias_live_hit_renderer_pose(skin,hit->rank,1)){
  hit->visible=1;matthias_live_hit_log(u,skin,"HIT_VISUAL_CONFIRMED",time);
 }
 /* Allow a rendered frame after the first evaluation of the authored clip. */
 if(time<1||!hit->advancedFrame||hit->advancedFrame==g_frame)return;
 if(!hit->completed){
  hit->completed=1;matthias_live_hit_log(u,skin,"HIT_COMPLETED",time);
 }
 if(!hit->idlePending||presentation_busy(skin->app)||
    hit->rank!=sr_chapter_phase_rank(&u->matthiasPhase))return;
 /* The game has already issued its native idle notification and callback. */
 matthias_live_hit_finish_idle(hit);
}
