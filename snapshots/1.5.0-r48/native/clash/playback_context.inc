/* Observe the original viewer and graph. A context never advances a coin or invokes a delegate. */
static int playback_live(Unit *u,void *action,int coin){
 return action&&coin>=0&&u->observedAction==action&&current_attack_coin(u)==coin;
}
static int playback_action_current(Unit *u,const PlaybackContext *p){
 return !p->action||(p->viewer&&p->viewer==u->observedViewer&&
   p->action==u->observedAction&&p->action==rfield(u->view,"_currentActionLog")&&
   rfield(p->viewer,"_actor")==u->view);
}
static void *playback_asset(void *director){
 void *get=director?find_method(ui_class(director),"get_playableAsset",0):NULL;
 return get?call_obj(get,director,NULL,NULL):NULL;
}
static double playback_scalar(void *director,const char *property){
 void *get=find_method(ui_class(director),property,0);
 int ok=0;void *box=get&&team_returns(get,"System.Double")?call_obj(get,director,NULL,&ok):NULL;
 double *value=ok&&box?ui_unbox(box):NULL;
 return value?*value:NAN;
}
static void playback_report(const PlaybackContext *p,const char *event,int state,double time,double duration){
 char line[960];snprintf(line,sizeof(line),
  "playback %s view=%p action=%p viewer=%p persona=%.63s skill=%d coin=%d/%d appearance=%p receiver=%p donor=%.63s stage=%d gen=%u group=%d:%d director=%p asset=%p callback=%p status=%d player=%d time=%.4f duration=%.4f donorCount=%d phaseRevision=%u parent=%u child=%u chapterRole=%d battle=%p appearanceRevision=%u rule=%.63s correspondence=%.100s type=%.32s",
  event,p->unit,p->action,p->viewer,p->personality,p->skill,p->coin,p->coinCount,p->visible,p->receiver,p->donor,
  p->stage,p->generation,p->detail,p->part,p->director,p->asset,p->callback,p->status,state,time,duration,
  p->donorCount,p->phaseRevision,p->parentId,p->childId,p->chapterAction,p->battle,p->appearanceRevision,p->ruleId,
  p->relationId?p->relationId:"",p->relationType?p->relationType:"");
 bootlog(line);
}
static unsigned playback_arm_role(Unit *u,Skin *skin,void *app,void *action,int skill,int coin,
                                 int detail,int part,void *callback,enum ChapterActionType role){
 if(!u||(!playback_live(u,action,coin)&&role==ChapterActionNone))return 0;
 PlaybackContext *p=&u->playback;void *visible=rfield(u->view,"_curAppearance");
 *p=(PlaybackContext){.unit=u->view,.action=action,.viewer=action?u->observedViewer:NULL,
   .receiver=app,.visible=visible,.director=rfield(app,"_playableDirector"),.callback=callback,
   .generation=u->playbackGeneration,.skill=skill,.coin=coin,
   .coinCount=action?native_order_coin_count_for_action(u):0,
   .stage=skin?skin->internalStage:u->nativeStage,.detail=detail,.part=part,.status=PlaybackReady};
 snprintf(p->donor,sizeof(p->donor),"%s",skin?skin->look:u->baseName);
 snprintf(p->personality,sizeof(p->personality),"%s",u->baseName);
 if(skin&&skin->row>=0&&(uint32_t)skin->row<g_rowCount){
  const PoolRow *row=&g_rows[skin->row];
  const char *source=u->stageRuleId[0]?effective_stage_source(u,row):NULL;
  const char *rule=source&&!strcmp(u->stageSource,source)?u->stageRuleId:row->rule_id;
  memcpy(p->ruleId,rule,sizeof(p->ruleId));
  const char *appearance=motion_identity(skin);
  const SrActionCorrespondence *relation=sr_action_correspondence(u->baseName,appearance);
  if(relation){
   p->relationId=relation->id;p->relationType=relation->type;
   p->unitModel=rfield(u->view,"_unitModel");p->appearanceRevision=u->stageRevision;
  }
 }
 if(skin&&skin->chapterActor){
  p->battle=u->chapterBattleModel?u->chapterBattleModel:u->matthiasBattleModel;
  p->unitModel=rfield(u->view,"_unitModel");
  p->parentId=(unsigned)atoi(skin->chapterActor->base);
  p->childId=(unsigned)atoi(skin->look);
  p->appearanceRevision=u->stageRevision;
  p->chapterAction=role!=ChapterActionNone?role:u->coinDefense?ChapterActionCounter:ChapterActionAttack;
 }
 if(p->viewer){
  if(!p->coinCount)p->coinCount=list_count(rfield(p->viewer,"_coinLogs"));
  if(!p->skill){
   void *get=find_method(ui_class(p->viewer),"GetSkillID",0);
   if(get&&team_returns(get,"System.Int32"))p->skill=call_int(get,p->viewer,NULL);
  }
 }
 if(skin&&detail>=0&&detail<SR_MOTION_CACHE){
  int rank=sr_matthias_rank(skin->look,skin->internalStage);
  if(rank>=0&&sr_chapter_actor(u->baseName,skin->look)){
   p->stage=rank;p->phaseRevision=u->matthiasPhase.revision;
  }else if(skin->chapterActor){
   if(u->stageShown>=0)p->stage=u->stageShown;
   p->phaseRevision=u->chapterPhase.revision;
  }
  /* Unwrap's sealed fourth coin uses an alternate asset, but the authored
     group still contains three visible performances, not four. */
  int group=p->skill==1111508&&rank>=0?12:detail;
  p->donorCount=sr_chapter_motion_count(sr_matthias_parts(rank,group),skin->motionCounts[group]);
 }
 if(p->director&&part>=0&&m_getMotion){
  int actual=-1,ok=0;uint8_t exact=1;void *args[]={&detail,&exact};
  g_motionDepth++;void *motion=call_obj(m_getMotion,app,args,&ok);g_motionDepth--;
  int count=ok&&motion?timeline_count(motion,&actual):0;
  if(actual==detail&&part<count)p->asset=list_item(rfield(motion,"timelineAssets"),part);
  else if(actual==detail&&count>0){
   char msg[256];snprintf(msg,sizeof(msg),
    "playback bounds view=%p action=%p skill=%d coin=%d group=%d index=%d length=%d gen=%u list=CharacterMotion.timelineAssets",
    u->view,action,skill,coin,detail,part,count,p->generation);bootlog(msg);
  }
 }
 playback_report(p,"request",-1,NAN,NAN);
 return p->generation;
}
static unsigned playback_arm(Unit *u,Skin *skin,void *app,void *action,int skill,int coin,
                            int detail,int part,void *callback){
 return playback_arm_role(u,skin,app,action,skill,coin,detail,part,callback,
                          detail==4?ChapterActionHit:ChapterActionNone);
}
static void playback_sample(Unit *u,unsigned generation){
 PlaybackContext *p=&u->playback;
 if(!generation||p->generation!=generation||p->status<PlaybackReady||p->status>PlaybackPaused)return;
 const char *boundary=NULL;
 if(p->unit!=u->view||unit_for_app(p->receiver)!=u)boundary="OWNER_MISMATCH";
 else if(p->visible!=rfield(u->view,"_curAppearance"))boundary="appearance-ended";
 else if(p->director!=rfield(p->receiver,"_playableDirector"))boundary="DIRECTOR_MISMATCH";
 else if(p->action){
  if(p->action!=rfield(u->view,"_currentActionLog"))boundary="action-ended";
  else if(!playback_action_current(u,p))boundary="VIEWER_MISMATCH";
  else if(p->coin>=0){
   int coin=current_attack_coin(u);
   if(coin>p->coin){
    /* Observe the native viewer advancing. Only timeline_end_hook may grant handoff evidence. */
    p->status=PlaybackCompleted;
    playback_report(p,"NORMAL_COIN_ADVANCE",-1,NAN,NAN);return;
   }
   if(coin!=p->coin)boundary="viewer-coin-unavailable";
  }
 }
 if(boundary){
  p->status=PlaybackCancelled;playback_report(p,boundary,-1,NAN,NAN);return;
 }
 if(!p->asset){
  if(!presentation_busy(p->receiver)){
   p->status=PlaybackCompleted;playback_report(p,"native-state",-1,NAN,NAN);
  }
  return;
 }
 void *actual=playback_asset(p->director);
 int running=director_playing(p->receiver);
 int state=m_directorState?call_int(m_directorState,p->director,NULL):-1;
 double time=actual==p->asset?playback_scalar(p->director,"get_time"):NAN;
 enum PlaybackStatus before=p->status;
 int advanced=p->advanced;
 if(actual!=p->asset&&p->advanced)p->status=PlaybackCancelled;
 else if(actual==p->asset&&running){
  if(time>0){
   p->advanced=1;p->status=PlaybackPlaying;
   MatthiasUnseal *t=&u->matthiasUnseal;
   if(p->skill==1111508&&t->tailGeneration==generation&&p->action==t->action&&p->viewer==t->viewer)
    t->tailAdvanced=1;
  }
  if(isfinite(time)){
   DWORD now=GetTickCount();
   if(!p->lastClockAt||p->lastClock!=time){
    p->lastClockAt=now;p->lastClock=time;p->stallReported=0;
   }else if(!p->stallReported&&(DWORD)(now-p->lastClockAt)>=750){
    p->stallReported=1;
    playback_report(p,"TIMELINE_STALLED",state,time,playback_scalar(p->director,"get_duration"));
   }
  }
 }else if(presentation_busy(p->receiver)){
  p->lastClockAt=0;
  if(actual==p->asset&&p->advanced)p->status=PlaybackPaused;
 }else p->status=p->advanced?PlaybackCompleted:PlaybackFailed;
 if(before!=p->status||advanced!=p->advanced)
  playback_report(p,actual==p->asset?"director":"asset-mismatch",state,time,
                  actual==p->asset?playback_scalar(p->director,"get_duration"):NAN);
}
