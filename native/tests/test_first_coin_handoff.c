#define main legacy_test_main
#include "test_camera_lifecycle.c"
#undef main
static void empty_end(void *app,void *director,void *mi){}
static void reentrant_end(void *app,void *director,void *mi){playback_begin(app);}
static int nativeEnds;
static void *identity_unbox(void *obj){return obj;}
static int nativeHitCalls,animatorCalls,observedHitHash,hitReentry;
static uint8_t hitAnimatorHasState=1;
static float observedStart;
static Obj phase1State;
static int phase1UpdateStale,phase1UpdateReenters;
static void stock_animator_play(void *animator,int state,int layer,float time,void *mi){
 assert(animator==&controller&&(layer==-1||layer==0)&&mi==&manager);
 observedHitHash=state;observedStart=time;animatorCalls++;
}
static int outlineCalls,outlineRequested;
static void stock_outline(void *unitView,uint8_t on,uint8_t parrying,void *mi){
 assert(unitView==&view&&mi==&manager&&on==(outlineCalls%2==0)&&parrying==0);
 outlineCalls++;
 matthias_animator_play_hook(&controller,outlineRequested,-1,0.125f,&manager);
}
static void stock_hit_selection(void *self,int detail,uint8_t a1,int index,uint8_t a3,void *cb,uint8_t a5,void *mi){
 assert(self==&foreign&&detail==4&&a1==1&&index==3&&a3==2&&cb==&actorPivot&&a5==3&&mi==&manager);
 nativeHitCalls++;
 if(hitReentry==1)playback_begin(self);
 if(hitReentry==2)g_units[0].skins[0].internalStage=2;
 matthias_animator_play_hook(&controller,101,-1,0.125f,&manager);
}
static int stockIdleCalls;
static void stock_generic_idle(void *self,int detail,uint8_t a1,int index,uint8_t a3,void *cb,uint8_t a5,void *mi){
 assert(self==&foreign&&(detail==18||detail==0));stockIdleCalls++;foreign.field[4]=(uintptr_t)&owner;
}
static void counted_end(void *app,void *director,void *mi){nativeEnds++;}
static void counted_stage(void *view,void *mi){nativeEnds++;}
static void *playback_test_field(void *klass,const char *name){
 if(!strcmp(name,"_actor"))return (void *)6;
 if(!strcmp(name,"_anim"))return (void *)12;
 if(!strcmp(name,"sprenderer_charactermotion"))return (void *)3;
 if(!strcmp(name,"m_FullPath"))return (void *)10;
 if(!strcmp(name,"m_NormalizedTime"))return (void *)11;
 return fake_field(klass,name);
}
static void *playback_test_method(void *klass,const char *name,int count){
 if(!strcmp(name,"get_playableAsset"))return (void *)201;
 if(!strcmp(name,"get_sprite"))return (void *)203;
 if(!strcmp(name,"get_CurrentMotionDetail"))return (void *)204;
 return fake_method(klass,name,count);
}
static void *playback_test_invoke(void *method,void *obj,void **args,void **exc){
 if(method==(void *)201){*exc=NULL;return (void *)((Obj *)obj)->field[0];}
 if(method==(void *)202){
  *exc=NULL;assert(args[0]==&foreign&&*(float *)args[1]==0.f);
  foreign.field[4]=(uintptr_t)obj;return NULL;
 }
 if(method==(void *)203){*exc=NULL;return (void *)((Obj *)obj)->field[4];}
 if(method==(void *)204){static int detail;*exc=NULL;detail=(int)((Obj *)obj)->field[9];return &detail;}
 if(method==(void *)205){*exc=NULL;assert(obj==&controller&&*(int *)args[0]==0);return &hitAnimatorHasState;}
 if(method==(void *)206){*exc=NULL;assert(obj==&controller&&*(int *)args[0]==0);return &phase1State;}
 if(method==(void *)207){
  *exc=NULL;assert(obj==&controller&&*(float *)args[0]==0.0f);
  if(phase1UpdateReenters)playback_begin(&foreign);
  if(!phase1UpdateStale){
   phase1State.field[9]=(uintptr_t)observedHitHash;phase1State.field[10]=0;
  }
  return NULL;
 }
 return fake_invoke(method,obj,args,exc);
}
int main(void){
 legacy_test_main();reset();memset(g_units,0,sizeof(g_units));
 Unit *u=&g_units[0];u->used=1;u->view=&view;u->baseApp=&app;
 app.field[18]=(uintptr_t)&owner;view.field[13]=(uintptr_t)&app;
 PendingMotion m={0};m.source=&app;m.coin=0;m.action=&manager;
 g_presentationGate=0;orig_endTimeline=empty_end;
 assert(!motion_completed_tail(u,&m,&app,8));
 timeline_end_hook(&app,&owner,NULL);
 assert(motion_completed_tail(u,&m,&app,8)); /* first/single coin */
 assert(!(u->deliveredValid && u->deliveredApp==m.source && m.action && u->deliveredAction==m.action && m.coin>u->deliveredCoin && u->observedAction==m.action && u->observedViewer)); /* v55 predicate rejects this exact fixture. */
 assert(!motion_completed_tail(u,&m,&foreign,8));
 for(int mask=9;mask<16;mask++)assert(!motion_completed_tail(u,&m,&app,mask));
 g_presentationGate=1;assert(!motion_completed_tail(u,&m,&app,8));g_presentationGate=0;
 app.field[18]=(uintptr_t)&foreign;assert(!motion_completed_tail(u,&m,&app,8));app.field[18]=(uintptr_t)&owner;
 playback_begin(&app);assert(!motion_completed_tail(u,&m,&app,8));
 orig_endTimeline=reentrant_end;timeline_end_hook(&app,&owner,NULL);assert(!motion_completed_tail(u,&m,&app,8));
 orig_endTimeline=empty_end;app.field[16]=(uintptr_t)&manager;timeline_end_hook(&app,&owner,NULL);assert(!motion_completed_tail(u,&m,&app,8));
 app.field[16]=0;
 u->motionCount=1;u->motions[0]=(PendingMotion){.source=&app,.coin=0,.action=&manager};
 timeline_end_hook(&app,&foreign,NULL);
 assert(!u->motions[0].endReturned);
 orig_endTimeline=reentrant_end;
 timeline_end_hook(&app,&owner,NULL);
 assert(!u->motions[0].endReturned);
 orig_endTimeline=empty_end;
 timeline_end_hook(&app,&owner,NULL);
 assert(u->motions[0].endReturned);
 api[API_FIELD]=playback_test_field;api[API_METHOD]=playback_test_method;api[API_INVOKE]=playback_test_invoke;
 orig_endTimeline=counted_end;
 void *asset=&manager,*obsolete=&controller;
 owner.field[0]=(uintptr_t)asset;
 view.field[14]=(uintptr_t)&actorPivot;
 enemyPivot.field[5]=(uintptr_t)&view;enemyPivot.field[15]=2;
 u->observedViewer=&enemyPivot;u->observedAction=&actorPivot;u->viewerActive=1;
 u->observedCoinField=1;u->observedCoinOffset=15*sizeof(uintptr_t);
 u->playback=(PlaybackContext){.unit=&view,.receiver=&app,.visible=&app,.director=&owner,.asset=asset,
  .action=&actorPivot,.viewer=&enemyPivot,.coin=2,.advanced=1,.generation=u->playbackGeneration,.status=PlaybackPlaying};
 u->motionCount=3;
 u->motions[0]=(PendingMotion){.source=&app,.coin=3,.action=&actorPivot,.viewer=&enemyPivot,.scoped=1,
  .captureGeneration=u->playbackGeneration};
 u->motions[1]=u->motions[0];u->motions[1].action=&foreignCamera;
 u->motions[2]=u->motions[0];u->motions[2].captureGeneration--;
 Unit *second=&g_units[1];second->used=1;second->view=&ownCamera;second->baseApp=&foreign;
 second->playback=(PlaybackContext){.unit=&ownCamera,.receiver=&foreign,.asset=asset,.status=PlaybackPlaying};
 owner.field[0]=(uintptr_t)obsolete;
 timeline_end_hook(&app,&owner,NULL);assert(u->playback.status==PlaybackPlaying&&!u->motions[0].endReturned);
 owner.field[0]=(uintptr_t)asset;
 timeline_end_hook(&app,&owner,NULL);
 assert(u->playback.status==PlaybackCompleted&&u->motions[0].endReturned);
 assert(!u->motions[1].endReturned&&!u->motions[2].endReturned&&second->playback.status==PlaybackPlaying);
 assert(motion_completed_tail(u,&u->motions[0],&app,8));
 assert(!motion_completed_tail(u,&u->motions[1],&app,8));
 assert(!motion_completed_tail(u,&u->motions[2],&app,8));
 timeline_end_hook(&app,&owner,NULL);
 assert(u->playback.status==PlaybackCompleted&&nativeEnds==3); /* MOS never invokes the native delegate. */
 playback_begin(&app);u->playback.generation=u->playbackGeneration;u->playback.status=PlaybackReady;u->playback.advanced=0;
 timeline_end_hook(&app,&owner,NULL);
 assert(u->playback.status==PlaybackReady); /* Same asset/director, before the new play advances. */
 u->playback.status=PlaybackPlaying;
 playback_begin(&app);
 assert(u->playback.status==PlaybackCancelled);
 u->playback.generation=u->playbackGeneration;u->playback.status=PlaybackPlaying;u->playback.advanced=1;
 owner.field[0]=(uintptr_t)obsolete;
 playback_sample(u,u->playbackGeneration);
 assert(u->playback.status==PlaybackCancelled);
 owner.field[0]=(uintptr_t)asset;
 u->playback.status=PlaybackPlaying;
 u->observedViewer=&foreignCamera;
 playback_sample(u,u->playbackGeneration);
 assert(u->playback.status==PlaybackCancelled);
 u->observedViewer=&enemyPivot;enemyPivot.field[15]=3;
 u->playback.status=PlaybackPlaying;
 u->endedApp=NULL;
 playback_sample(u,u->playbackGeneration);
 assert(u->playback.status==PlaybackCompleted);
 assert(!u->endedApp); /* Diagnostic advancement cannot grant end-callback authority. */
 assert(second->playback.status==PlaybackPlaying);
 Skin *pose=&u->skins[0],*other=&second->skins[0];
 pose->matthiasPoseGeneration=u->playbackGeneration;
 pose->matthiasHitAt=10;pose->matthiasRestoreAfter=150;
 other->matthiasPoseGeneration=second->playbackGeneration;
 other->matthiasHitAt=20;other->matthiasRestoreAfter=160;
 assert(matthias_pose_current(u,pose)&&matthias_pose_current(second,other));
 playback_begin(&app);
 assert(!matthias_pose_current(u,pose)&&matthias_pose_current(second,other));
 pose->matthiasPoseGeneration=u->playbackGeneration;
 assert(matthias_pose_current(u,pose)); /* Consecutive hit rebinds only its unit. */
 playback_begin(&app); /* Attack or clash interruption. */
 assert(!matthias_pose_current(u,pose));
 matthias_pose_discard(pose);
 assert(!pose->matthiasHitAt&&!pose->matthiasRestoreAfter&&other->matthiasRestoreAfter==160);
 strcpy(u->baseName,"11115_Outis_Middle_FatherAppearance");
 strcpy(u->stageSource,"ch9_11115");
 SrSgStatus stage={0};
 assert(sr_chapter_phase_observe(&u->matthiasPhase,1));
 u->chapterModel=&manager;u->observedModel=NULL;
 chapter_cached_status(u,&stage);
 assert(stage.chapterValid&&stage.chapterPhase==1);
 u->observedModel=&actorPivot;
 assert(!sr_chapter_phase_observe(&u->matthiasPhase,0));
 assert(sr_chapter_phase_observe(&u->matthiasPhase,2));
 chapter_cached_status(u,&stage);
 assert(stage.chapterValid&&stage.chapterPhase==2&&!second->matthiasPhase.revision);
 assert(sr_chapter_phase_observe(&second->matthiasPhase,1));
 int beforeStage=nativeEnds;
 unsigned oldGeneration=u->playbackGeneration;
 orig_viewStageStart=counted_stage;
 matthias_bind_identity(u,&actorPivot,&manager);
 view_stage_start_hook(&view,NULL);
 assert(nativeEnds==beforeStage+1&&u->matthiasBattle==1);
 assert(u->playbackGeneration==oldGeneration&&u->matthiasPhase.rank==2);
 matthias_bind_identity(u,NULL,&owner);
 matthias_bind_identity(u,&actorPivot,NULL);
 assert(u->matthiasPhase.rank==2&&u->matthiasBattle==1);
 pose->used=1;pose->internalStage=1;pose->chapterApplied=1;
 strcpy(pose->look,"1327_MiddleFinger_fatherAppearance");
 matthias_bind_identity(u,&actorPivot,&owner);
 assert(!pose->chapterApplied&&sr_matthias_shared_form(&u->matthiasPhase,pose->internalStage)==0);
 assert(u->matthiasBattle==2);
 assert(u->playbackGeneration!=oldGeneration&&second->matthiasPhase.rank==1);
 chapter_cached_status(u,&stage);
 assert(!stage.chapterValid&&sr_chapter_phase_rank(&u->matthiasPhase)==-1);
 assert(sr_chapter_phase_observe(&u->matthiasPhase,0));
 Unit *released=&g_units[2];released->used=1;released->dead=1;
 assert(sr_chapter_phase_observe(&released->matthiasPhase,3));
 unit_release(released);
 assert(!released->used&&sr_chapter_phase_rank(&released->matthiasPhase)==-1);
 pose->used=1;pose->app=&foreign;pose->go=&foreign;pose->internalStage=1;
 strcpy(pose->look,"1327_MiddleFinger_fatherAppearance");
 pose->chapterActor=sr_chapter_actor(u->baseName,pose->look);assert(pose->chapterActor);
 pose->matthiasPose[0]=(MatthiasPoseClip){&actorPivot,(void *)202,1,1};
 pose->matthiasPose[1]=(MatthiasPoseClip){&enemyPivot,(void *)202,1,1};
 view.field[13]=(uintptr_t)&foreign;foreign.field[15]=foreign.field[16]=foreign.field[17]=0;
 assert(sample_matthias_pose(pose,1)&&foreign.field[4]==(uintptr_t)&enemyPivot);
 orig_changeMotion=stock_generic_idle;
 chapter_forward(u,pose,18,0,0,NULL,-1,0,0,0,NULL,0,NULL);
 assert(stockIdleCalls==1&&foreign.field[4]==(uintptr_t)&actorPivot);
 foreign.field[4]=(uintptr_t)&owner;
 matthias_resume_idle(u,pose,u->playbackGeneration-1,"stale");
 assert(foreign.field[4]==(uintptr_t)&owner);
 foreign.field[2]=(uintptr_t)&foreign;
 pose->matthiasPose[0].sprite=&actorPivot;
 api[API_UNBOX]=identity_unbox;
 u->viewerActive=0;u->motionCount=0;
 foreign.field[9]=7;
 matthias_keep_visible_pose(u,pose);
 assert(foreign.field[4]==(uintptr_t)&owner);
 foreign.field[9]=18;
 g_presentationGate=1;
 matthias_keep_visible_pose(u,pose);
 assert(foreign.field[4]==(uintptr_t)&owner);
 g_presentationGate=0;
 matthias_keep_visible_pose(u,pose);
 assert(foreign.field[4]==(uintptr_t)&actorPivot);
 q_head=q_tail=0;g_rowCount=2;u->sinner=111;u->ncand=1;u->cand[0]=0;
 strcpy(g_rows[0].identity,"story_1327_MiddleFinger_fatherAppearance");
 strcpy(g_rows[0].appearance_name,pose->look);
 strcpy(g_rows[1].identity,"story_1327_MiddleFinger_father_Phase4Appearance");
 g_rows[0].sinner=g_rows[1].sinner=111;g_rows[1].enabled=0;g_rows[1].weight=0;
 g_stageGroups.count=1;strcpy(g_stageGroups.id[0],"ch9_11115");g_stageGroups.group[0].enabled=1;
 matthias_warm_family(u,0);matthias_warm_family(u,0);
 assert(u->matthiasAuxRow==2&&u->ncand==1&&q_tail==1&&q_row[0]==1&&q_form[0]==0);
 puts("PASS late idle overwrite is repaired, attacks untouched, and the private fourth stage is queued once");
 foreign.field[0]=1;foreign.field[11]=(uintptr_t)&controller;
 orig_animatorPlayHash=stock_animator_play;orig_changeMotion=stock_hit_selection;
 m_animatorHasState=(void *)205;matthiasHashesReady=1;
 for(int i=0;i<4;i++){
  matthiasHitHashes[i][0]=101+i;matthiasHitHashes[i][1]=-201-i;
 }
 Skin verifiedDonor={.app=&foreign};
 strcpy(verifiedDonor.look,"1328_MiddleFinger_discipleAppearance");
 verifiedDonor.chapterActor=sr_chapter_actor("10814",verifiedDonor.look);
 verifiedDonor.chapterRole[4]=-1;
 assert(hit_receiver(u,&verifiedDonor,&app)==&foreign);
 hitAnimatorHasState=0;
 assert(hit_receiver(u,&verifiedDonor,&app)==&app);
 hitAnimatorHasState=1;
 for(int rank=0;rank<4;rank++){
  pose->internalStage=rank;
  strcpy(pose->look,rank==3?"1327_MiddleFinger_father_Phase4Appearance":"1327_MiddleFinger_fatherAppearance");
  assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
  assert(observedHitHash==-201-(rank==3?0:rank));
 }
 matthias_animator_play_hook(&controller,101,-1,0.125f,&manager);
 assert(observedHitHash==101);
 hitReentry=1;
 assert(!dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager)&&observedHitHash==101);
 pose->internalStage=1;strcpy(pose->look,"1327_MiddleFinger_fatherAppearance");
 hitReentry=2;
 assert(!dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager)&&observedHitHash==101);
 hitReentry=0;hitAnimatorHasState=0;
 assert(!dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager)&&observedHitHash==101);
 assert(nativeHitCalls==7&&animatorCalls==8&&!matthiasHitSelection);
 hitAnimatorHasState=1;
 m_animatorPlayHash=&manager;
 m_matthiasAnimatorState=(void *)206;
 m_matthiasAnimatorUpdate=(void *)207;
 u->matthiasPhase=(SrChapterPhaseLock){0};
 assert(sr_chapter_phase_observe(&u->matthiasPhase,1));
 pose->internalStage=1;
 hitAnimatorHasState=0;
 assert(!dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(!pose->matthiasLiveHit.animator);
 hitAnimatorHasState=1;
 phase1State.field[9]=(uintptr_t)-778;
 float priorTime=115.6f;
 memcpy(&phase1State.field[10],&priorTime,sizeof(priorTime));
 assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(observedHitHash==-202&&observedStart==0.0f); /* Consecutive hits restart the actual authored state. */
 assert(matthias_live_hit_active(u,pose)&&pose->matthiasLiveHit.requested==1&&pose->matthiasLiveHit.entered);
 assert(phase1State.field[9]==(uintptr_t)-202&&phase1State.field[10]==0);
 matthiasIdleHashes[1][1]=-778;
 assert(!matthias_live_hit_defer_idle(&enemyPivot,-778));
 assert(!matthias_live_hit_defer_idle(&controller,-779));
 unsigned hitGeneration=u->playbackGeneration;
 orig_changeMotion=stock_generic_idle;
 phase1State.field[9]=(uintptr_t)-202;
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.entered&&!pose->matthiasLiveHit.advancedFrame);
 float motionTime=1.2f;
 memcpy(&phase1State.field[10],&motionTime,sizeof(motionTime));
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.advancedFrame==g_frame&&matthias_live_hit_active(u,pose));
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.completed&&matthias_live_hit_active(u,pose));
 matthiasIdleHashes[3][0]=-780;matthiasIdleHashes[3][1]=-781;
 int previousAnimatorCalls=animatorCalls;
 matthias_animator_play_hook(&controller,-780,0,0,&manager);
 matthias_animator_play_hook(&controller,-781,0,0,&manager);
 assert(animatorCalls==previousAnimatorCalls&&pose->matthiasLiveHit.idlePending);
 assert(matthias_live_hit_defer_idle(&controller,-778));
 chapter_forward(u,pose,18,0,0,NULL,-1,0,0,0,NULL,0,NULL);
 assert(u->playbackGeneration==hitGeneration);
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.requested==2&&!matthias_live_hit_active(u,pose));
 phase1State.field[9]=(uintptr_t)-778;
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(!pose->matthiasLiveHit.animator);
 orig_changeMotion=stock_hit_selection;
 assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(matthias_live_hit_defer_idle(&controller,-778));
 phase1UpdateStale=1;
 memcpy(&phase1State.field[10],&priorTime,sizeof(priorTime));
 assert(matthias_live_hit_enter(u,pose)<0&&pose->matthiasLiveHit.requested==2&&observedHitHash==-778);
 phase1UpdateStale=0;
 phase1UpdateReenters=1;
 assert(!dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(!pose->matthiasLiveHit.entered&&!matthias_live_hit_active(u,pose));
 phase1UpdateReenters=0;
 assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(matthias_live_hit_defer_idle(&controller,-778));
 phase1State.field[9]=(uintptr_t)-778;
 ++g_frame;matthias_live_hit_tick(u,pose); /* Native overwrote the Animator after entry. */
 assert(pose->matthiasLiveHit.requested==2&&observedHitHash==-778);
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(!pose->matthiasLiveHit.animator);
 puts("PASS phase 1 hit waits for native evaluation, frame advancement, and completion before idle");
 assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(matthias_live_hit_active(u,pose));
 assert(sr_chapter_phase_observe(&u->matthiasPhase,2));
 assert(!sr_chapter_phase_observe(&u->matthiasPhase,-1));
 assert(!sr_chapter_phase_observe(&u->matthiasPhase,1));
 assert(!chapter_matthias_phase2_boundary_ready(u,pose));
 pose->matthiasLiveHit.completed=1;
 g_timelineEndDepth++;
 assert(!chapter_matthias_phase2_boundary_ready(u,pose));
 g_timelineEndDepth--;
 assert(chapter_matthias_phase2_boundary_ready(u,pose));
 MatthiasLiveHit oldHit=pose->matthiasLiveHit;
 pose->internalStage=2;
 assert(!matthias_live_hit_scope(u,pose));
 matthiasIdleHashes[2][1]=-779;
 assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(observedHitHash==-203&&matthias_live_hit_active(u,pose)&&pose->matthiasLiveHit.entered);
 assert(!sr_matthias_hit_phase_current(oldHit.rank,pose->internalStage,u->matthiasPhase.rank));
 assert(matthias_live_hit_defer_idle(&controller,-778)); /* Native phase 1 idle is stale. */
 memcpy(&phase1State.field[10],&motionTime,sizeof(motionTime));
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.advancedFrame==g_frame&&pose->matthiasLiveHit.rank==2);
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.requested==2&&observedHitHash==-779);
 phase1State.field[9]=(uintptr_t)-779;
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(!pose->matthiasLiveHit.animator);
 puts("PASS phase 2 upgrades the shared hit lifecycle and rejects stale phase 1 idle");
 assert(sr_matthias_hit_phase_current(0,0,0));
 assert(sr_matthias_hit_phase_current(3,3,3));
 assert(!sr_matthias_unwrap(u->baseName,"1327_MiddleFinger_father_Phase4Appearance",14,1111508));
 u->matthiasUnseal=(MatthiasUnseal){.action=&actorPivot,.viewer=u->observedViewer,.app=&foreign,.from=0};
 u->playback=(PlaybackContext){.action=&actorPivot,.viewer=u->observedViewer,.receiver=&foreign,
  .callback=&manager,.stage=0,.coin=3,.detail=10,.part=2,.generation=u->playbackGeneration-1};
 pose->internalStage=1;
 unsigned currentGen=u->playbackGeneration;
 assert(chapter_forward(u,pose,14,3,1111508,&actorPivot,3,1,0,0,&manager,0,NULL)==&foreign);
 assert(u->playbackGeneration==currentGen&&pose->internalStage==1);
 u->matthiasPhase=(SrChapterPhaseLock){0};
 assert(sr_chapter_phase_observe(&u->matthiasPhase,0));
 pose->internalStage=0;
 matthiasIdleHashes[0][1]=-777;
 assert(dispatch_matthias_hit(u,pose,&foreign,u->playbackGeneration,1,3,2,&actorPivot,3,&manager));
 assert(observedHitHash==-201&&pose->matthiasLiveHit.entered&&pose->matthiasLiveHit.rank==0);
 assert(matthias_live_hit_defer_idle(&controller,-777));
 memcpy(&phase1State.field[10],&motionTime,sizeof(motionTime));
 ++g_frame;matthias_live_hit_tick(u,pose);
 ++g_frame;matthias_live_hit_tick(u,pose);
 assert(pose->matthiasLiveHit.requested==2&&observedHitHash==-777);
 puts("PASS sealed hit enters its original Damaged and restores original Default");
 pose->matthiasLiveHit=(MatthiasLiveHit){0};
 Config idleCfg={0};idleCfg.enabled=1;idleCfg.heartbeat=GetTickCount();g_cfg=&idleCfg;
 u->matthiasPhase=(SrChapterPhaseLock){0};u->viewerActive=0;u->motionCount=0;
 u->last=0;orig_matthiasOutline=stock_outline;
 g_presentationGate=0;
 for(int rank=0;rank<3;rank++){
  matthiasIdleHashes[rank][0]=301+rank;matthiasIdleHashes[rank][1]=-777-rank;
 }
 matthiasIdleHashes[3][0]=304;matthiasIdleHashes[3][1]=-780;
 for(int rank=0;rank<4;rank++){
  pose->internalStage=rank;
  strcpy(pose->look,rank==3?"1327_MiddleFinger_father_Phase4Appearance":"1327_MiddleFinger_fatherAppearance");
  assert(sr_chapter_phase_observe(&u->matthiasPhase,rank));
  for(int toggle=0;toggle<20;toggle++){
   /* Stock can call the short-name or full-path hash overload. */
   const int requested=matthiasIdleHashes[toggle%2?3:0][(toggle/2)%2];
   const int calls=animatorCalls;
   outlineRequested=requested;
   matthias_outline_hook(&view,toggle%2==0,0,&manager);
   assert(observedHitHash==(rank==1||rank==2?-777-rank:requested));
   assert(animatorCalls==calls+1&&observedStart==0.125f);
  }
 }
 assert(outlineCalls==80);
 pose->internalStage=2;u->matthiasPhase=(SrChapterPhaseLock){0};
 strcpy(pose->look,"1327_MiddleFinger_fatherAppearance");
 assert(sr_chapter_phase_observe(&u->matthiasPhase,2));
 matthias_animator_play_hook(&controller,-778,-1,0.125f,&manager);
 assert(observedHitHash==-779); /* Previously authored rank-one idle is obsolete. */
 matthias_animator_play_hook(&controller,101,-1,0.125f,&manager);
 assert(observedHitHash==101);
 u->viewerActive=1;
 matthias_animator_play_hook(&controller,-777,-1,0.125f,&manager);
 assert(observedHitHash==-777);
 u->viewerActive=0;view.field[13]=(uintptr_t)&app;
 matthias_animator_play_hook(&controller,-777,-1,0.125f,&manager);
 assert(observedHitHash==-777);
 view.field[13]=(uintptr_t)&foreign;hitAnimatorHasState=0;
 matthias_animator_play_hook(&controller,-777,-1,0.125f,&manager);
 assert(observedHitHash==-777);
 puts("PASS current visible Matthias Animator keeps all four rank-specific idle states across ten stock selection cycles");
 puts("PASS native Animator selects all four phase hits before play, preserving native layer/time/callback and rejecting stale requests");
 puts("PASS generic stock idle writes the sealed sprite, then current stage restores its exact authored sprite");
 puts("PASS stage cache survives model outages; native stage start and unit release reset the correct lock");
 puts("PASS native coin advance is observational; consecutive hit and stale idle recovery isolated by unit and generation");
 puts("PASS wrong asset, stale generation/action, duplicate notifications and two-unit ownership");
 puts("PASS first/single coin completed director handoff; live flags/camera/wrong director/reentrant/new playback reject stale evidence");
 return 0;
}

