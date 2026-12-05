#include "ch9_skill_map.h"
#include "ch9_skill_binding.h"
static _Thread_local Unit *matthiasTransitionDispatch;
static int observed_skill_id(Unit *u,void *action,int strictOwner){
 if(!u||!u->viewerActive||!action||u->observedAction!=action||!u->observedViewer||
    rfield(u->view,"_currentActionLog")!=action||rfield(u->observedViewer,"_actor")!=u->view)return 0;
 void *model=rfield(u->observedViewer,"_currentSkillModel");
 if(!model)return 0;
 static void *lastClass,*getter,*idField;
 static int genericGetter;
 void *klass=ui_class(model);
 if(lastClass!=klass){
  lastClass=klass;getter=NULL;idField=NULL;genericGetter=0;
  const char *names[]={"GetSkillID","GetSkillId","get_SkillID","get_SkillId","GetID","get_ID"};
  for(unsigned i=0;i<sizeof(names)/sizeof(*names);i++){
   void *method=find_method(klass,names[i],0);
   if(method&&team_returns(method,"System.Int32")){getter=method;genericGetter=i>=4;break;}
  }
  const char *fields[]={"_skillID","_skillId","skillID","skillId","<SkillID>k__BackingField"};
  for(unsigned i=0;i<sizeof(fields)/sizeof(*fields);i++){
   void *f=find_field_obj(model,fields[i]);if(!f)continue;
   void *t=((void *(*)(void*))api[API_FIELD_TYPE])(f);
   char *n=t?((char *(*)(void*))api[API_TYPE_NAME])(t):NULL;
   int isInt=n&&!strcmp(n,"System.Int32");if(n)((void (*)(void*))api[API_FREE])(n);
   if(isInt){idField=f;break;}
  }
 }
 int id=getter?call_int(getter,model,NULL):0;
 int owner=atoi(u->baseName);
 if(id>0&&((!strictOwner&&!genericGetter)||id/100==owner))return id;
 if(idField){
  void *boxed=((void *(*)(void*,void*))api[API_FIELD_VALUE])(idField,model);
  int *value=boxed?ui_unbox(boxed):NULL;
  if(value&&*value>0&&(!strictOwner||*value/100==owner))return *value;
 }
 /* A model instance ID cannot identify a personality skill record. */
 return 0;
}
static int chapter_skill_id(Unit *u,void *action){
 return observed_skill_id(u,action,1);
}
static NativeCoinEvidence chapter_native_coin(Unit *unit,void *action,int coin){
 NativeCoinEvidence none={0};
 if(!playback_live(unit,action,coin))return none;
 void *logs=rfield(unit->observedViewer,"_coinLogs");
 if(coin>=list_count(logs))return none;
 void *log=list_item(logs,coin);
 if(!log)return none;
 void *type=ui_class(log);
 void *index=find_method(type,"GetCoinLogIndex",0);
 void *origin=find_method(type,"GetOriginCoinIndx",0);
 void *reroll=find_method(type,"IsReRolledCoin",0);
 if(!index||!origin||!reroll||!team_returns(index,"System.Int32")||
    !team_returns(origin,"System.Int32")||!team_returns(reroll,"System.Boolean"))return none;
 int actual=call_int(index,log,NULL),authored=call_int(origin,log,NULL),repeated=call_bool(reroll,log,NULL);
 if(actual!=coin||authored<0||repeated<0)return none;
 void *real=find_method(type,"GetRealCoinIndx",0),*level=find_method(type,"GetSkillLevel",0);
 return (NativeCoinEvidence){log,actual,authored,repeated,
   real&&team_returns(real,"System.Int32")?call_int(real,log,NULL):-1,
   level&&team_returns(level,"System.Int32")?call_int(level,log,NULL):-1};
}
/* 1071605 is the player's S6 guard. Lucio's 130606 uses the stock Guard
   Animator state, with no S6 defense Timeline to replace the source graph. */
static int chapter_native_guard_timing(int skill,int detail){
 return skill==1071605&&detail==12;
}
/* Both immediate and deferred playback use the same authored group. */
static const char *chapter_source(Unit *unit,const SrChapterActor *actor){
 if(actor->alternate){
  enum SrChapterSignal signal=sr_chapter_signal(unit->baseName,unit->stageSource);
  int phase=sr_chapter_phase_rank(&unit->chapterPhase);
  if((signal==CH_DON||signal==CH_FAUST)&&unit->chapterSignal==(int)signal&&
     phase>=0&&unit->observedModel&&unit->chapterModel==unit->observedModel)
   return phase?actor->alternate:actor->base;
 }
 if(actor->alternate&&(unit->nativeValid?unit->nativeStage==1:!strcmp(unit->baseName,actor->alternate)))return actor->alternate;
 return actor->base;
}
static int chapter_group(Unit *unit,Skin *skin,int requested,int skillId,int *verified){
 const SrChapterActor *actor=skin->chapterActor;
 const char *source=chapter_source(unit,actor);
 if(sr_matthias_unwrap(unit->baseName,skin->look,requested,skillId)&&skin->motionCounts[12]>=4){
  *verified=6;return 12;
 }
 if(skillId==1111508&&requested==14&&sr_matthias_rank(skin->look,skin->internalStage)==3){
  *verified=2;return skin->motionCounts[12]>=4?12:-1;
 }
 /* These source slots sit in the attack enum range but contain duel wins. */
 if(!strncmp(source,"10115_",6)&&(requested==32||requested==33)){*verified=5;return skin->chapterRole[requested]<0?-1:requested;}
 if(!strncmp(source,"11115_",6)&&requested==15){
  *verified=5;
  return !strcmp(skin->look,"1327_MiddleFinger_father_Phase4Appearance")&&skin->chapterRole[37]>=0?37:-1;
 }
 /* The awakened player's second transformation is the enemy's death slot. */
 if(!strcmp(source,"10314_Donquixote_Index_Disciple_AwakenAppearance")&&requested==21){*verified=5;return -1;}
 if(requested>=0&&requested<SR_MOTION_CACHE&&skin->chapterRole[requested]<0&&!is_skill_detail(requested)){
  *verified=5;return -1;
 }
 /* The R40 visual pairing for Nameless Slash uses the donor's two-part
    Reflect animation. Reflect remains a counter in the skill catalogue. */
 if(sr_lotus_variant(unit->baseName,skin->look)!=LotusNone){
  if(skillId==1101502&&requested==8&&skin->motionCounts[9]==2){*verified=4;return 9;}
  /* Chainstrike uses the donor's two authored Twinstrike segments.
     The first numbered clip in this prefab is a duel-win cut. */
  if(skillId==1101501&&requested==7&&skin->motionCounts[15]==2){*verified=4;return 15;}
 }
 const Ch9SkillBinding *binding=ch9_skill_binding(skin->look,skillId);
 int mapped=binding&&binding->sourceMotion==requested?binding->donorMotion:-1;
 if(mapped<0)mapped=ch9_exact_motion(skillId,skin->look,requested);
 if(!skillId)mapped=ch9_unambiguous_motion(atoi(actor->base),skin->look,requested);
 if(mapped>=0){
  /* A known skill with absent timing metadata stays with its source viewer. */
  if(mapped<SR_MOTION_CACHE&&skin->motionCounts[mapped]>0){*verified=2;return mapped;}
  *verified=5;return -1;
 }
 return sr_chapter_group(actor,source,skin->look,motion_identity(skin),skin->motionCounts,requested,verified);
}
/* A source skill can report the same motion index for several coins. Without
   per-coin de-duplication every one of those coins replays the same donor clip,
   which reads as a stuck animation. Prefer the game's native build order, then
   the next unused ordinary clip of the same group, and finally borrow an unused
   segment from the nearest attack group when the current group is exhausted. */
static int chapter_segment_used(const Unit *unit,int coin,int detail,int part){
  for(int c=0;c<coin;c++)
    if(unit->chapterReplayDetail[c]==(unsigned char)detail&&
       unit->chapterReplayPart[c]==(unsigned char)part)return 1;
  return 0;
}
static int chapter_clip_allowed(const Skin *skin,int detail,int part){
  if(!skin||detail<0||detail>=SR_MOTION_CACHE||part<0)return 0;
  int n=skin->motionCounts[detail];
  if(n<1||n>32||part>=n)return 0;
 if(detail==12&&!strcmp(skin->look,"1327_MiddleFinger_fatherAppearance"))return 0;
  unsigned rankMask=sr_matthias_parts(sr_matthias_rank(skin->look,skin->internalStage),detail);
  if(rankMask&&!(rankMask&(1u<<part)))return 0;
  /* Without a cached ordinary mask every authored clip is fair game. */
  uint32_t mask=skin->ordinaryClips[detail];
  return !mask||(mask&(UINT32_C(1)<<part))!=0;
}
static int chapter_reroute(Unit *unit,Skin *skin,int coin,int fromDetail,int *detail,int *part){
  int bestDetail=-1,bestPart=-1,bestScore=INT_MAX;
  for(int d=0;d<SR_MOTION_CACHE;d++){
    if(sr_attack_group_slot(d)<0)continue;
    int n=skin->motionCounts[d];
    if(n<1||n>32)continue;
    int distance=d>fromDetail?d-fromDetail:fromDetail-d;
    for(int k=0;k<n;k++){
      if(!chapter_clip_allowed(skin,d,k))continue;
      if(chapter_segment_used(unit,coin,d,k))continue;
      /* Stay close to the requested group and keep the clip order stable. */
      int score=distance*40+k;
      if(score<bestScore){bestScore=score;bestDetail=d;bestPart=k;}
    }
  }
  if(bestDetail<0)return 0;
  *detail=bestDetail;*part=bestPart;return 1;
}
enum ChapterReplayPolicy { ChapterReplayVaried, ChapterReplayAuthoredGroup, ChapterReplayStockRequest };
static int chapter_replay_avoid(Unit *unit,Skin *skin,void *action,int skill,int coin,int *detail,int *part,int count,int last,enum ChapterReplayPolicy policy){
  if(!unit||!skin||!action||!detail||!part)return 0;
  if(unit->chapterReplayAction!=action||unit->chapterReplayViewer!=unit->observedViewer||
     unit->chapterReplayApp!=skin->app||unit->chapterReplayRevision!=unit->stageRevision||unit->chapterReplaySkill!=skill){
    unit->chapterReplayAction=action;
    unit->chapterReplayViewer=unit->observedViewer;
    unit->chapterReplayApp=skin->app;
    unit->chapterReplayRevision=unit->stageRevision;
    unit->chapterReplaySkill=skill;
    /* Group zero is a valid group. An unseen coin has no group yet. */
    memset(unit->chapterReplayDetail,0xff,sizeof(unit->chapterReplayDetail));
  }
  if(coin<0||coin>=SR_VARIETY_COINS)return 0;
  int chosen=*detail;
  int cached=unit->chapterReplayDetail[coin];
  int cachedPart=unit->chapterReplayPart[coin];
  if(cached<SR_MOTION_CACHE&&cachedPart<skin->motionCounts[cached]){
    int changed=chosen!=cached||*part!=cachedPart;
    *detail=cached;*part=cachedPart;
    return changed;
  }
  if(chosen<0||chosen>=SR_MOTION_CACHE)return 0;
  int limit=skin->motionCounts[chosen];
  if(limit<1||count<1)return 0;
  if(count>limit)count=limit;
  int slot=*part;
  if(slot<0||slot>=limit)return 0;
  if(policy==ChapterReplayStockRequest){
    unit->chapterReplayDetail[coin]=(unsigned char)chosen;
    unit->chapterReplayPart[coin]=(unsigned char)slot;
    return 0;
  }
  if(!last&&!chapter_segment_used(unit,coin,chosen,slot)){
    unit->chapterReplayDetail[coin]=(unsigned char)chosen;
    unit->chapterReplayPart[coin]=(unsigned char)slot;
    return 0;
  }
  /* The final coin keeps the authored tail of its own group while it is free.
     A shorter group that already exposed that clip may still need a reroute. */
  if(last&&!chapter_segment_used(unit,coin,chosen,slot)&&chapter_clip_allowed(skin,chosen,slot)){
    unit->chapterReplayDetail[coin]=(unsigned char)chosen;
    unit->chapterReplayPart[coin]=(unsigned char)slot;
    return 0;
  }
  int start=slot;
  if(!native_order_index(unit,action,coin,count,&start)||start<0||start>=count)start=slot;
  for(int j=0;j<count;j++){
    int k=(start+j)%count;
    if(!chapter_clip_allowed(skin,chosen,k))continue;
    if(chapter_segment_used(unit,coin,chosen,k))continue;
    char line[208];snprintf(line,sizeof(line),"chapter replay avoided coin=%d detail=%d from=%d to=%d",coin,chosen,slot,k);
    bootlog(line);
    unit->chapterReplayDetail[coin]=(unsigned char)chosen;
    unit->chapterReplayPart[coin]=(unsigned char)k;
    *part=k;return 1;
  }
  /* Every authored clip of this group already appeared on an earlier coin.
     Borrow the nearest unused attack segment instead of freezing on one clip. */
  int nextDetail=chosen,nextPart=slot;
  if(policy==ChapterReplayVaried&&chapter_reroute(unit,skin,coin,chosen,&nextDetail,&nextPart)){
    char line[232];snprintf(line,sizeof(line),"chapter replay rerouted coin=%d from=%d:%d to=%d:%d last=%d",
                            coin,chosen,slot,nextDetail,nextPart,last);
    bootlog(line);
    unit->chapterReplayDetail[coin]=(unsigned char)nextDetail;
    unit->chapterReplayPart[coin]=(unsigned char)nextPart;
    *detail=nextDetail;*part=nextPart;return 1;
  }
  /* Nothing is free: keep the native choice rather than blanking the motion. */
  unit->chapterReplayDetail[coin]=(unsigned char)chosen;
  unit->chapterReplayPart[coin]=(unsigned char)slot;
  return 0;
}
static enum ChapterReplayPolicy chapter_replay_policy(const char *look,int skill,int source,int donor,int sourceCount,int donorCount){
 if(skill>=1011501&&skill<=1011503&&source==donor&&source>=7&&source<=15&&sourceCount==3&&donorCount==3&&
    (!strcmp(look,"1347_Index_fatherAppearance")||!strcmp(look,"1348_Index_father_Phase2Appearance")))
  return ChapterReplayStockRequest;
 if(((skill==1101501&&source==7&&donor==15)||(skill==1101502&&source==8&&donor==9))&&
    (!strcmp(look,"1318_Pinky_DiscipleAppearance")||!strcmp(look,"1353_Pinky_DiscipleAppearance")))
  return ChapterReplayAuthoredGroup;
 return ChapterReplayVaried;
}
static void *chapter_forward(Unit *unit,Skin *skin,int requested,int index,int skillId,void *action,int coin,int last,
 uint8_t a1,uint8_t a3,void *callback,uint8_t a5,void *method){
 if(chapter_native_guard_timing(skillId,requested)&&!strcmp(skin->look,"1306_Thumb_DiscipleAppearance")){
  void *app=unit->baseApp;
  keep_hidden_timing_active(unit);
  playback_begin(app);
  unsigned generation=playback_arm_role(unit,skin,app,action,skillId,coin,requested,index,callback,ChapterActionGuard);
  if(skin->chapterRole[3]>0&&skin->clashCount[3]==0&&rfield(unit->view,"_curAppearance")==skin->app){
   int shown=play_authored_animator_state(skin,"Base Layer.Guard");
   char line[184];snprintf(line,sizeof(line),"chapter guard skill=%d app=%p native=%p gen=%u animatorRequest=%d",
                           skillId,skin->app,app,generation,shown);bootlog(line);
  }
  void *saved=hiddenTimingApp;hiddenTimingApp=app;
  ((void (*)(void *,int,uint8_t,int,uint8_t,void *,uint8_t,void *))orig_changeMotion)(app,requested,a1,index,a3,callback,a5,method);
  hiddenTimingApp=saved;
  playback_sample(unit,generation);
  return app;
 }
 MatthiasUnseal *unseal=&unit->matthiasUnseal;
 int stage=sr_matthias_rank(skin->look,skin->internalStage);
 int exact=sr_matthias_unwrap(unit->baseName,skin->look,requested,skillId);
 int sameUnseal=exact&&action&&unseal->action==action&&unseal->app==skin->app&&
                unseal->viewer==unit->observedViewer;
 int unwrapping=exact&&(sameUnseal||(stage>=0&&stage<unseal->resolved));
 PlaybackContext *old=&unit->playback;
 if(sameUnseal&&skin->internalStage>unseal->from){
  const MatthiasMotionRef *prior=sr_matthias_unwrap_motion(unseal->from,index);
  if(prior&&callback&&old->action==action&&old->receiver==skin->app&&old->viewer==unseal->viewer&&
     old->stage==unseal->from&&old->coin==coin&&old->detail==prior->detail&&
     old->part==prior->part&&old->callback==callback)return skin->app;
  /* Preserve an unseen native callback on the current form. */
  sameUnseal=0;unwrapping=0;
 }
 if(!sameUnseal&&coin==0&&is_skill_detail(requested)&&playback_live(unit,action,coin)&&
    unit->playback.action!=action)chapter_matthias_boundary(unit,skin);
 int verified=0,detail=chapter_group(unit,skin,requested,skillId,&verified);
 void *app=skin->app;
 if(!unwrapping&&detail==12&&!strcmp(skin->look,"1327_MiddleFinger_fatherAppearance")){
  int coins=native_order_coin_count_for_action(unit);
  int resident=coins>=4?9:coins==3?10:8;
  if(skin->motionCounts[resident]){detail=resident;verified=1;}
  else {detail=-1;verified=5;}
 }
 if(detail<0||(is_skill_detail(requested)&&detail<SR_MOTION_CACHE&&!skin->motionCounts[detail])){
  int fallback=verified==5?-1:sr_playback_detail(skin->motionCounts,requested,unit->coinTier);
  if(fallback>=0&&fallback<SR_MOTION_CACHE&&skin->motionCounts[fallback]>0)detail=fallback;
  else if(unit->staticHidden){
   /* Preserve source callbacks on missing attack or special-role contracts. */
   if(is_skill_detail(requested)&&verified!=5)visible_attack_begin(unit,skin,requested,coin);
   keep_hidden_timing_active(unit);app=unit->baseApp;detail=requested;
  }else detail=0;
 }
 int count=app==skin->app&&detail>=0&&detail<SR_MOTION_CACHE?skin->motionCounts[detail]:0,part=index;
 const char *source=chapter_source(unit,skin->chapterActor);
 int sourceCount=sr_chapter_source_count(source,requested);
 enum ChapterReplayPolicy policy=chapter_replay_policy(skin->look,skillId,requested,detail,sourceCount,count);
 int lotusTwoPart=policy==ChapterReplayAuthoredGroup&&skillId==1101502&&count==2;
 NativeCoinEvidence stockCoin={0};
 if(lotusTwoPart||policy==ChapterReplayStockRequest)stockCoin=chapter_native_coin(unit,action,coin);
 int lotusStock=lotusTwoPart&&stockCoin.log&&stockCoin.origin<count&&
   (stockCoin.rerolled?stockCoin.origin==1:stockCoin.index==stockCoin.origin);
 if(count>0&&index>=0&&verified!=5){
  int exact=sr_chapter_exact_part(source,skin->look,requested,index,detail,count);
  int sameSize=sourceCount==count;
  if(lotusStock){part=stockCoin.origin;policy=ChapterReplayStockRequest;}
  else if(exact>=0){part=exact;verified=4;}
  else if(is_skill_detail(requested)&&!sameSize&&coin>=0&&native_order_index(unit,action,coin,count,&part)){
   /* BuildMotionOrder may emit a negative native sentinel. Preserve it. */
   if(part>=count)part=count-1;
  }else if(index>=count||(is_skill_detail(requested)&&!sameSize&&last))part=count-1;
 }
 int rank=sameUnseal?unseal->from:sr_matthias_rank(skin->look,skin->internalStage);
 const MatthiasMotionRef *unwrap=unwrapping?sr_matthias_unwrap_motion(rank,index):NULL;
 if(unwrap&&app==skin->app&&skin->motionCounts[unwrap->detail]>unwrap->part){
  /* The viewer reads its current appearance and its playable director between
     coins. Keep them on one receiver and let Unity evaluate the rank tracks. */
  detail=unwrap->detail;part=unwrap->part;verified=6;
 }else if(rank>=0&&is_skill_detail(requested)&&app==skin->app){
  unsigned allowed=sr_matthias_parts(rank,detail);
  if(allowed&&part>=0&&part<32&&!(allowed&(1u<<part)))
   part=sr_matthias_last_part(rank,detail);
 }
 if(verified!=6&&app==skin->app&&is_skill_detail(requested)&&
    (policy!=ChapterReplayStockRequest||index>=0))
  chapter_replay_avoid(unit,skin,action,skillId,coin,&detail,&part,count,last,policy);
 if((verified==6||(policy==ChapterReplayStockRequest&&index>=0&&old->skill==skillId&&
                    old->appearanceRevision==unit->stageRevision&&old->nativeCoin.log==stockCoin.log))&&
    callback&&playback_live(unit,action,coin)&&old->action==action&&
    old->viewer==unit->observedViewer&&old->receiver==app&&old->callback==callback&&
    old->generation==unit->playbackGeneration&&old->coin==coin&&old->detail==detail&&old->part==part&&
    old->status>=PlaybackReady&&old->status<=PlaybackCompleted)return app;
 if(unwrap&&verified==6&&playback_live(unit,action,coin)){
  int tracks=chapter_matthias_transition_tracks(skin,rank);
  if(!sameUnseal){
   unseal->from=rank;unseal->action=action;unseal->viewer=unit->observedViewer;
   unseal->app=skin->app;unseal->began=GetTickCount();
   unseal->tailGeneration=0;unseal->tailAdvanced=0;
   char line[296];snprintf(line,sizeof(line),
    "Matthias UNSEAL_START battle=%u view=%p action=%p skill=1111508 from=%d to=%d cue=%s group=%d:%d timeline=%s tracks=%d",
    unit->matthiasBattle,unit->view,action,rank,rank+1,sr_matthias_unseal_cue(rank),detail,part,unwrap->asset,tracks);
   bootlog(line);
  }
 }
 void *savedApp=g_chapterPlaybackApp;int savedDetail=g_chapterPlaybackDetail;
 ProjectionContext savedProjection=g_projection;
 FxPlaybackPlan *savedCapture=g_fxCapture;uint64_t savedOwner=g_fxCaptureOwner;
 g_chapterPlaybackApp=app==skin->app?app:NULL;g_chapterPlaybackDetail=detail;
 g_projection=(ProjectionContext){0};g_fxCapture=NULL;g_fxCaptureOwner=0;
 int recoverIdle=rank>=0&&app==skin->app&&sr_matthias_idle_motion(requested,detail)&&
                 (!skin->matthiasRestoreAfter||matthias_pose_current(unit,skin));
 if(recoverIdle&&matthias_live_hit_active(unit,skin)&&skin->matthiasLiveHit.requested){
  /* Keep the original idle notification, while its Animator write is deferred. */
  skin->matthiasLiveHit.idlePending=1;
  ((void (*)(void *,int,uint8_t,int,uint8_t,void *,uint8_t,void *))orig_changeMotion)(app,detail,a1,part,a3,callback,a5,method);
  g_chapterPlaybackApp=savedApp;g_chapterPlaybackDetail=savedDetail;
  g_projection=savedProjection;g_fxCapture=savedCapture;g_fxCaptureOwner=savedOwner;
  return app;
 }
 fx_plan_close_app(app,0);playback_begin(app);
 void *savedTiming=hiddenTimingApp;
 if(app==unit->baseApp&&unit->staticHidden)hiddenTimingApp=app;
 else if(is_skill_detail(requested)&&verified!=5&&!(g_rows[skin->row].excluded&2))visible_watch_begin(unit,skin,requested,coin);
 if(is_skill_detail(requested)&&app==skin->app){
  skin->matthiasRestoreAfter=verified==6?GetTickCount()+140:0;
  skin->matthiasHitAt=0;
  skin->matthiasPoseGeneration=unit->playbackGeneration;
 }
 unsigned delivery=unit->playbackGeneration;
 unsigned generation=playback_arm(unit,app==skin->app?skin:NULL,app,action,skillId,coin,detail,part,callback);
 if(generation&&stockCoin.log){
  unit->playback.nativeCoin=stockCoin;
  char line[350];snprintf(line,sizeof(line),"native coin battle=%p action=%p view=%p log=%p skill=%d level=%d coin=%d real=%d origin=%d reroll=%d source=%d:%d donor=%d:%d revision=%u generation=%u",
    unit->playback.battle,action,unit->view,stockCoin.log,skillId,stockCoin.skillLevel,stockCoin.index,
    stockCoin.real,stockCoin.origin,stockCoin.rerolled,
    requested,index,detail,part,unit->stageRevision,generation);
  bootlog(line);
 }
 if(generation&&app==skin->app&&unit->attackDrawWhole&&
    same_attack_draw(unit,action,unit->observedViewer)&&rfield(unit->view,"_curAppearance")==app)
  unit->attackDrawRow=skin->row;
 if(verified==6&&last&&generation&&unseal->action==action){
  unseal->tailGeneration=generation;
  unseal->tailAdvanced=0;
 }
 Unit *savedUnsealDispatch=matthiasTransitionDispatch;
 matthiasTransitionDispatch=unwrap&&verified==6&&generation?unit:NULL;
 ((void (*)(void *,int,uint8_t,int,uint8_t,void *,uint8_t,void *))orig_changeMotion)(app,detail,a1,part,a3,callback,a5,method);
 matthiasTransitionDispatch=savedUnsealDispatch;
 if(recoverIdle)matthias_resume_idle(unit,skin,delivery,"native-idle-restored");
 playback_sample(unit,generation);
 if(generation&&skillId==1101503&&detail==13&&app==skin->app)
  lotus_dialogue_queue(unit,skin,LotusDialogueFirstS7);
 hiddenTimingApp=savedTiming;g_chapterPlaybackApp=savedApp;g_chapterPlaybackDetail=savedDetail;
 g_projection=savedProjection;g_fxCapture=savedCapture;g_fxCaptureOwner=savedOwner;
 if(is_skill_detail(requested)){
  char line[244];snprintf(line,sizeof(line),"chapter native look=%.63s source=%d:%d played=%d:%d receiver=%s evidence=%d skill=%d coin=%d last=%d",skin->look,requested,index,detail,part,app==skin->app?"enemy":"source",verified,skillId,coin,last);
  bootlog(line);
 }
 return app;
}
