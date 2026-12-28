#include "wearer_policy.h"
#include "wearer_stage.h"
#include "wearer_routes.h"
#include "wearer_routes.inc"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include "segment_latch.h"
#include "playback_policy.h"
#include "voice_lookup.h"
#include "appearance_voice_catalog.h"
#include "chapter_nine_playback.h"
#include "chapter_forms.h"
#include "wearer_skills.inc"

typedef struct {
 unsigned parent;
 const char *appearance;
 int detail,part;
 const char *timeline,*key;
} SrChapterCue;
#include "chapter_cues.inc"
typedef struct {
 const char *source,*sourceId,*target,*targetId;
 int requested,detail,count;
 const char *from[32],*to[32];
} MosVisualPair;
typedef struct {const char *source,*sourceId,*target,*targetId;int requested;} MosSpecialSource;
typedef struct {const char *model,*identity;int detail,part;const char *timeline,*key;} MosLinkedCue;
typedef struct {const char *model,*identity;int detail,count;const char *names[32];} MosBodyGroup;
#include "stock_links.inc"
typedef struct {
 const char *model,*identity,*field,*timeline,*key;
 int slot;
 int32_t guid[4];
 unsigned audio,bubble;
 int detail,part;
} MosControllerRow;
typedef struct {
 const char *model,*identity,*timeline,*skin;
 int detail,part,ordinal,index,micros;
} MosFrontRow;
#include "stock_scenes.inc"
typedef struct {
 const char *model,*identity,*digest,*timeline,*phaseName,*animation;
 int64_t phaseId,skeletonId,animationId;
 int detail,part,layer,startMicros,durationMicros;
} MosSpineRow;
static const MosSpineRow spine_visuals[]={
#include "spine_visuals.inc"
};

static int linked_name(const char *actual,const char *model,const char *identity){
 return actual&&(!strcmp(actual,model)||!strcmp(actual,identity));
}
static const MosBodyGroup catalog_groups[]={
#include "stock_bound_names.inc"
};
/* Final comparison only. This index must not make a filtered pose selectable. */
static const MosBodyGroup indexed_segments[]={
#include "stock_segments.inc"
};
static const MosBodyGroup supplemental_segments[]={
#include "stock_supplement.inc"
};
static const MosBodyGroup *find_segment(const MosBodyGroup *table,size_t hi,const char *name,int detail){
 size_t lo=0;
 while(lo<hi){
  size_t mid=lo+(hi-lo)/2;
  const MosBodyGroup *r=table+mid;
  int cmp=strcmp(name,r->model);
  if(cmp==0&&detail==r->detail)return r;
  if(cmp>0||(cmp==0&&detail>r->detail))lo=mid+1;
  else hi=mid;
 }
 return NULL;
}
static const struct {const char *pool,*model;} appearance_aliases[]={
#include "stock_appearance_aliases.inc"
};
static const char *model_name(const char *look){
 if(!look||strncmp(look,"story_",6))return look;
 for(size_t i=0;i<sizeof appearance_aliases/sizeof *appearance_aliases;i++)
  if(!strcmp(look,appearance_aliases[i].pool))return appearance_aliases[i].model;
 return look+6;
}
static const MosBodyGroup *indexed_segment(const char *look,int detail){
 const char *name=model_name(look);
 if(!name)return NULL;
 const MosBodyGroup *g=find_segment(indexed_segments,sizeof indexed_segments/sizeof *indexed_segments,name,detail);
 return g?g:find_segment(supplemental_segments,sizeof supplemental_segments/sizeof *supplemental_segments,name,detail);
}
static const MosBodyGroup *shared_body(const char *look,int detail){
 for(size_t i=0;i<sizeof shared_groups/sizeof *shared_groups;i++){
  const MosBodyGroup *g=shared_groups+i;
  if(g->detail==detail&&linked_name(look,g->model,g->identity))return g;
 }
 for(size_t i=0;i<sizeof catalog_groups/sizeof *catalog_groups;i++){
  const MosBodyGroup *g=catalog_groups+i;
  if(g->detail==detail&&linked_name(look,g->model,g->identity))return g;
 }
 return NULL;
}
static const MosVisualPair *visual_pair(const char *source,const char *target,int requested){
 for(size_t i=0;i<sizeof linked_pairs/sizeof *linked_pairs;i++){
  const MosVisualPair *p=linked_pairs+i;
  if(requested==p->requested&&linked_name(source,p->source,p->sourceId)&&
     linked_name(target,p->target,p->targetId))return p;
 }
 return NULL;
}

typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
/* An identity is a pool entry. Resolve its visible prefab only after presentation.
   Internal skins on a single prefab retain their own form index. */
static const MosPlayerModel *player_model(const char *look,int form){
 if(!look||!*look)return NULL;
 size_t lo=0,hi=sizeof player_models/sizeof *player_models;
 int numeric=strlen(look)==5;
 while(lo<hi){
  size_t mid=lo+(hi-lo)/2;
  const MosPlayerModel *p=player_models+mid;
  int cmp=strcmp(look,numeric?p->identity:p->model);
  if(!cmp){
   if(!numeric||p->forms==1)return p;
   if(form<0)return NULL;
   if(p->form==form)return p;
   cmp=form-p->form;
  }
  if(cmp>0)lo=mid+1;else hi=mid;
 }
 return NULL;
}
/* Separately selectable forms have their own single-slot pool entry.
   Resolve only catalogued pairs. Do not alias the event owner or treat
   arbitrary story entries as numeric players. */
static const struct {const char *id;int model;} standalone_forms[]={
#include "player_form_aliases.inc"
};
static const MosPlayerModel *standalone_player(const char *id){
 if(strncmp(id,"story_",6))return NULL;
 for(size_t i=0;i<sizeof standalone_forms/sizeof *standalone_forms;i++){
  if(strcmp(id,standalone_forms[i].id))continue;
  int n=standalone_forms[i].model;
  if(n<0||(size_t)n>=sizeof player_models/sizeof *player_models)return NULL;
  const MosPlayerModel *p=player_models+n;
  return p->forms>1&&p->form>0&&!strcmp(id+6,p->model)?p:NULL;
 }
 return NULL;
}
static const MosPlayerModel *stage_player(const MosStage *s){
 if(!sr_sg_id_valid(s->identity))return NULL;
 if(!strncmp(s->identity,"story_",6))return s->form==0?standalone_player(s->identity):NULL;
 return player_model(s->identity,s->form);
}
static const char *stage_model(const MosStage *s){
 const MosPlayerModel *alias=standalone_player(s->identity);
 if(alias)return s->form==0?alias->model:NULL;
 const MosPlayerModel *p=player_model(s->identity,s->form);
 if(!p)return player_model(s->identity,0)?NULL:model_name(s->identity);
 return p->forms>1&&s->form!=p->form?NULL:p->model;
}
static const MosPlayerGroup *player_group(const MosPlayerModel *p,int detail){
 if(p)for(int i=0;i<p->count;i++){
  const MosPlayerGroup *g=&player_groups[p->offset+i];
  if(g->detail==detail)return g;
 }
 return NULL;
}
/* A numeric id is not sufficient to choose between two source forms. */
static const SrChapterClip *chapter_skill(const char *source,const char *target,int detail){
 const char *look=model_name(target);
 const SrChapterActor *actor=sr_chapter_actor(source,look);
 if(!actor||(actor->alternate&&strlen(source)==5))return NULL;
 if(strlen(source)==5)source=actor->base;
 for(size_t i=0;i<sizeof sr_chapter_clips/sizeof *sr_chapter_clips;i++){
  const SrChapterClip *row=&sr_chapter_clips[i];
  if(detail==row->sourceDetail&&!strcmp(source,row->source)&&!strcmp(look,row->target))return row;
 }
 return NULL;
}

static int current(MosWearer a,MosWearer b){
 return a.battle && a.wearer && a.appearanceGeneration &&
        a.battle==b.battle && a.wearer==b.wearer &&
        a.appearanceGeneration==b.appearanceGeneration && a.phase==b.phase && a.action==b.action;
}
MosSpineVisual mos_spine_visual(MosClipEvent start,MosClipEvent e,MosSpineAsset asset){
 MosSpineVisual empty={0};
 if(!current(start.live,e.live)||!e.live.action||!e.playback||start.playback!=e.playback||
    start.detail!=e.detail||start.part!=e.part||!e.timeline||!start.timeline||
    strcmp(start.timeline,e.timeline)||!asset.phaseName||!asset.bundleSha256)return empty;
 for(size_t i=0;i<sizeof spine_visuals/sizeof *spine_visuals;i++){
  const MosSpineRow *r=spine_visuals+i;
  if(e.detail!=r->detail||e.part!=r->part||!linked_name(e.look,r->model,r->identity)||
     !linked_name(start.look,r->model,r->identity)||strcmp(e.timeline,r->timeline)||
     strcmp(asset.bundleSha256,r->digest)||asset.phaseId!=r->phaseId||
     asset.skeletonId!=r->skeletonId||strcmp(asset.phaseName,r->phaseName))continue;
  return (MosSpineVisual){r->animation,r->animationId,r->layer,r->startMicros,r->durationMicros};
 }
 return empty;
}
typedef struct {
 const char *model,*identity,*digest,*timeline,*animation;
 int64_t skeleton,reference;
 int detail,part,layer,start,end,offset,period,lastChange;
} MosSequenceRow;
static const MosSequenceRow sequences[]={
#include "spine_sequences.inc"
};
MosSpineSample mos_spine_attack_at(MosClipEvent start,MosClipEvent e,MosSpineAsset a,int t){
 MosSpineSample empty={0};
 if(t<0||!current(start.live,e.live)||!e.live.action||!e.playback||start.playback!=e.playback||
    start.detail!=e.detail||start.part!=e.part||!e.timeline||!start.timeline||
    strcmp(start.timeline,e.timeline)||!a.bundleSha256||a.phaseId||(a.phaseName&&*a.phaseName))return empty;
 for(size_t i=0;i<sizeof sequences/sizeof *sequences;i++){
  const MosSequenceRow *r=sequences+i;
  if(e.detail!=r->detail||e.part!=r->part||t<r->start||t>=r->end||
     a.skeletonId!=r->skeleton||strcmp(a.bundleSha256,r->digest)||strcmp(e.timeline,r->timeline)||
     !linked_name(start.look,r->model,r->identity)||!linked_name(e.look,r->model,r->identity))continue;
  int pos=t-r->start+r->offset;
  if(r->period)pos%=r->period;
  if(pos>=r->lastChange)return empty;
  return (MosSpineSample){r->animation,r->reference,r->layer,pos,r->end};
 }
 return empty;
}
static MosClipSet usable(const int *counts,const uint32_t *allowed,int d){
 MosClipSet group={-1,0,0};
 if(!counts||!allowed||sr_attack_group_slot(d)<0||counts[d]<1||counts[d]>32)return group;
 uint32_t bits=allowed[d];
 if(counts[d]<32)bits&=(UINT32_C(1)<<counts[d])-1;
 if(!bits)return group;
 group.mask=bits;group.detail=d;
 for(;bits;bits&=bits-1)group.size++;
 return group;
}
MosWholeSkill mos_whole_select(MosWearer owner,const int *counts,const uint32_t *allowed,
                               int preferred,int tier,int coins){
 MosWholeSkill plan={owner,{-1,0,0}};
 if(!current(owner,owner)||!owner.action||sr_attack_group_slot(preferred)<0||coins<0||coins>128)return plan;
 plan.set=usable(counts,allowed,preferred);
 if(plan.set.size){plan.route=MOS_GENERIC;return plan;}
 if(tier>=1&&tier<=3){
  plan.set=usable(counts,allowed,6+tier);
  if(plan.set.size){plan.route=MOS_GENERIC;return plan;}
 }
 /* Only use a different group when the selected group has no ordinary attacks.
    Use the nearest validated length. Never borrow from a different wearer. */
 for(int slot=0;slot<SR_ATTACK_GROUP_COUNT;slot++){
  MosClipSet next=usable(counts,allowed,sr_attack_group_detail(slot));
  if(next.size&&(!plan.set.size||(coins&&abs(next.size-coins)<abs(plan.set.size-coins))))plan.set=next;
 }
 if(plan.set.size)plan.route=MOS_GENERIC;
 return plan;
}
const char *mos_stock_form(const char *currentModel,const char *look){
 const SrCounterpartForm *f=sr_counterpart_form(currentModel);
 if(!sr_counterpart_member(f,look))return NULL;
 if(!strcmp(currentModel,f->normal))return f->first;
 if(!strcmp(currentModel,f->alternate))return f->second;
 return NULL;
}
typedef struct {const char *model,*identity;int detail,count;uint32_t usable;} MosBodyRule;
static const MosBodyRule body_rules[]={
#include "wearer_masks.inc"
#include "stock_reserved.inc"
#include "stock_bound_slots.inc"
};
static uint32_t ordinary_mask(const char *target,int detail,int count,uint32_t live){
 if(!live||count<1||count>32)return 0;
 const MosPlayerModel *player=player_model(target,-1);
 if(player){
  const MosPlayerGroup *g=player_group(player,detail);
  if(!g||g->count!=count)return 0;
  live&=g->attacks;
  for(int j=0;j<count;j++)
   if(!mos_generic_attack(g->names[j]))live&=~(UINT32_C(1)<<j);
 }
 const MosBodyGroup *record=indexed_segment(target,detail);
 if(record){
  if(record->count!=count)return 0;
  /* Reject reserved timelines during selection, while another ordinary
     group (or the original skill) is still available. Never grant a bit. */
  for(int part=0;part<count;part++)
   if(!mos_generic_attack(record->names[part]))live&=~(UINT32_C(1)<<part);
 }
 const MosBodyGroup *body=shared_body(target,detail);
 if(body&&body->count!=count)return 0;
 for(size_t i=0;i<sizeof body_rules/sizeof *body_rules;i++){
  const MosBodyRule *r=body_rules+i;
  if(r->detail==detail&&(!strcmp(model_name(target),r->model)||!strcmp(target,r->identity)))
   return r->count==count?(live&r->usable):0;
 }
 return live;
}
static MosWholeSkill ordinary_stock(MosWearer owner,const char *target,const int *counts,
 const uint32_t *allowed,int requested,int tier,int coins,int preferTier){
 uint32_t filtered[SR_MOTION_CACHE]={0};
 for(int slot=0;slot<SR_ATTACK_GROUP_COUNT;slot++){
  int d=sr_attack_group_detail(slot);
  filtered[d]=ordinary_mask(target,d,counts[d],allowed[d]);
 }
 int preferred=preferTier&&tier>=1&&tier<=3&&usable(counts,filtered,6+tier).size?6+tier:requested;
 return mos_whole_select(owner,counts,filtered,preferred,tier,coins);
}
static MosWholeSkill choose_stock(MosWearer owner,const char *source,const char *target,
 const int *counts,const uint32_t *allowed,const uint32_t *ready,int requested,int tier,int coins){
 MosWholeSkill invalid={owner,{-1,0,0},MOS_UNAVAILABLE};
 if(!current(owner,owner)||!owner.action||!source||!*source||!target||!*target||!counts||!allowed||
    sr_attack_group_slot(requested)<0||coins<0||coins>128)return invalid;
 /* A numeric pool key alone cannot choose between distinct player prefabs. */
 if(strlen(target)==5&&!player_model(target,-1)&&player_model(target,0))return invalid;
 const char *form=mos_stock_form(source,target);
 if(form&&strcmp(form,target))return invalid; /* Counts belong to the previous model. */
 const SrChapterClip *clip=chapter_skill(source,target,requested);
 const MosVisualPair *visual=clip?NULL:visual_pair(source,target,requested);
 if(!clip){
  for(size_t i=0;i<sizeof scene_sources/sizeof *scene_sources;i++){
   const MosSpecialSource *s=scene_sources+i;
   if(requested==s->requested&&linked_name(source,s->source,s->sourceId)&&
      linked_name(target,s->target,s->targetId)){
    invalid.route=MOS_AUTHORED_ONLY;return invalid;
   }
  }
 }
 int exact=clip?clip->targetDetail:visual?visual->detail:sr_verified_paired_attack(counts,source,target,requested,-1);
 if(visual&&counts[exact]!=visual->count){
  invalid.route=MOS_AUTHORED_ONLY;invalid.set.detail=exact;return invalid;
 }
 if(clip&&counts[exact]!=clip->expectedCount){
  invalid.route=MOS_AUTHORED_ONLY;invalid.set.detail=exact;return invalid;
 }
 if(exact>=0){
  MosClipSet set=usable(counts,allowed,exact);
  if(counts[exact]<1||counts[exact]>32)return invalid;
  uint32_t all=counts[exact]==32?UINT32_MAX:(UINT32_C(1)<<counts[exact])-1;
  uint32_t prep=ready?ready[exact]&all:0;
  if(visual&&(prep||set.mask!=all)){
   invalid.route=MOS_AUTHORED_ONLY;invalid.set.detail=exact;return invalid;
  }
  if(prep&set.mask)return invalid;
  /* A same-number fallback is not an authored pairing. Check the distinction
     before allowing an unverified pose to bypass ordinary filtering. */
  if(!clip&&requested==exact&&requested>=7&&requested<=9&&!prep&&
     (!set.size||ordinary_mask(target,exact,counts[exact],set.mask)!=set.mask)){
   int reverse=0,explicitMapping=0;
   const SrCounterpart *pair=sr_find_counterpart(source,target,&reverse);
   if(pair){
    unsigned begin=pair->offset+(reverse?pair->forward:0),n=reverse?pair->reverse:pair->forward;
    for(unsigned i=begin;i<begin+n;i++)
     if(sr_counterpart_motions[i].source==requested)explicitMapping=1;
    if(!explicitMapping)
     return ordinary_stock(owner,target,counts,allowed,requested,tier,coins,0);
   }
  }
  /* A matching group number and length cannot prove an authored animation.
     Leave a special sequence intact if any attack slot needs its own director. */
  if(ordinary_mask(target,exact,counts[exact],set.mask)!=set.mask){
   invalid.route=MOS_AUTHORED_ONLY;invalid.set.detail=exact;return invalid;
  }
  if(set.size && (set.mask|prep)==all){
   MosWholeSkill selected={owner,set,MOS_PAIRED,prep};
   if(clip){
    selected.source=clip->source;selected.requested=requested;
   }
   if(visual){selected.source=visual->source;selected.requested=requested;}
   return selected;
  }
  /* Never compress an authored sequence across a transition, link or absent clip. */
  invalid.route=MOS_AUTHORED_ONLY;invalid.set.detail=exact;return invalid;
 }
 return ordinary_stock(owner,target,counts,allowed,requested,tier,coins,1);
}
MosWholeSkill mos_stock_skill(MosWearer owner,const char *source,const char *target,
 const int *counts,const uint32_t *allowed,const uint32_t *ready,int requested,int tier,int coins){
 MosWholeSkill selected=choose_stock(owner,source,target,counts,allowed,ready,requested,tier,coins);
 if(selected.set.size){
  const char *name=model_name(target);
  if(!name||!*name||strlen(name)>=sizeof selected.model)
   return (MosWholeSkill){owner,{-1,0,0},MOS_UNAVAILABLE};
  memcpy(selected.model,name,strlen(name)+1);
  selected.expected=counts[selected.set.detail];
  selected.coins=coins;
  /* A five-digit key can refer to several presented forms. Only pin
     actual prefab names or catalogued standalone form aliases. */
  const MosPlayerModel *actor=standalone_player(source);
  if(!actor&&strlen(source)!=5)actor=player_model(source,-1);
  if(actor){
   const MosPlayerGroup *g=player_group(actor,requested);
   selected.originGroup=g?(int)(g-player_groups)+1:-1;
  }
 }
 return selected;
}
int mos_prepare_part(const MosWholeSkill *plan,MosWearer live,int authoredPart){
 if(!plan||!current(plan->owner,live)||authoredPart<0||authoredPart>=32)return -1;
 return (plan->preparation&(UINT32_C(1)<<authoredPart))?authoredPart:-1;
}
int mos_is_preparation(const char *name){
 if(!sr_ordinary_timeline(name)||!sr_attack_timeline(name))return 0;
 const char *p=strstr(name,"_Timeline_");
 if(!p)return 0;
 p+=10;
 const char *end=strchr(p,'_');
 return sr_attack_name_token(p,end?(size_t)(end-p):strlen(p),"Ready");
}
int mos_whole_part(const MosWholeSkill *plan,MosWearer live,int order){
 if(!plan||!current(plan->owner,live)||order<0||order>=plan->set.size)return -1;
 for(int bit=0;bit<32;bit++){
  if((plan->set.mask&(UINT32_C(1)<<bit))&&order--==0)return bit;
 }
 return -1;
}
int mos_stock_part(const MosWholeSkill *plan,MosWearer live,const char *target,
                   int count,uint32_t attacks,int sourcePart,int order){
 if(!plan||!current(plan->owner,live)||!target||!*target||count<1||count>32||
    !plan->set.size||sourcePart<0||order<0||!live.action)return -1;
 uint32_t all=count==32?UINT32_MAX:(UINT32_C(1)<<count)-1;
 if(plan->route==MOS_GENERIC){
  attacks=ordinary_mask(target,plan->set.detail,count,attacks);
 }
 /* An unbound skill ends on its last eligible attack, even when it has
    fewer coins than the target. Map dense ranks before expanding the mask.
    A zero coin count means only the original slot order is known. */
 if(!plan->source&&(plan->route==MOS_GENERIC||plan->route==MOS_PAIRED)&&
    plan->coins>0){
  if(order>=plan->coins)return -1;
  order=sr_playback_index(order,plan->set.size,order==plan->coins-1);
 }
 if(plan->set.mask!=(attacks&all)||plan->expected!=count||!plan->model[0]||
    strcmp(plan->model,model_name(target)))return -1;
 if(plan->source){
  const MosVisualPair *v=visual_pair(plan->source,target,plan->requested);
  if(v)return plan->set.detail==v->detail&&count==v->count&&sourcePart<count?sourcePart:-1;
  if(sourcePart>=sr_chapter_source_count(plan->source,plan->requested))return -1;
  int mapped=sr_chapter_exact_part(plan->source,plan->model,plan->requested,sourcePart,
                                   plan->set.detail,count);
  if(mapped>=0)return mapped<count&&(attacks&(UINT32_C(1)<<mapped))?mapped:-1;
 }
 return mos_whole_part(plan,live,order);
}
static int pose_token(const char *t,size_t len){
 while(len&&((t[len-1]>='0'&&t[len-1]<='9')||t[len-1]==' '))len--;
 return sr_attack_name_token(t,len,"Idle")||sr_attack_name_token(t,len,"Standby")||
        sr_attack_name_token(t,len,"Default")||sr_attack_name_token(t,len,"Wait")||
        sr_attack_name_token(t,len,"Stand");
}
int mos_generic_attack(const char *name){
 if(!sr_ordinary_timeline(name)||!sr_attack_timeline(name))return 0;
 static const char *const reserved[]={
#include "player_nonattacks.inc"
  NULL
 };
 for(int i=0;reserved[i];i++)if(!strcmp(name,reserved[i]))return 0;
 /* This is the generic borrowing pool only. Authored phase/duel/link
    animations remain available to their own named actions. */
 for(const char *t=name;*t;){
  const char *end=strchr(t,'_');
  size_t len=end?(size_t)(end-t):strlen(t);
  if(pose_token(t,len)||
     sr_attack_name_token(t,len,"Start")||sr_attack_name_token(t,len,"Fail")||
     sr_attack_name_token(t,len,"Ready")||sr_attack_name_token(t,len,"Link")||
     sr_attack_name_token(t,len,"Summon")||
     sr_attack_name_token(t,len,"Duel"))return 0;
  if(!end)break;
  t=end+1;
 }
 return 1;
}
static int event_allowed(const char *event,const char *branch){
 static const char *const events[]={"OnDie_View","OnDeadVoice","OnRoundStart_View","OnRoundEnd_View",
  "OnBattleStart_View","OnStartDuel_View","OnWinDuel_View","OnLoseDuel_View",
  "OnStartBehaviour_View","OnEndBehaviour_View","OnGiveDamage_After_View","OnTakeDamage_After_View",
  "OnBreakVoice","OnSelectVoice","OnCommandEndVoice",
  /* Actual presentation events, regardless of the wearer's team. These
     names never imply that a kill, break, phase change or retreat happened. */
  "OnEnemyBreakVoice","OnKillVoice","OnEGOStartVoice","OnRetreat","OnUnRetreat",
  "OnDieOtherUnitVoice","PlayKillVoiceOnOtherUnitAction","PlayKillFirstSinnerVoice",
  "PlayTeamKillSkillVoice","PlayStageStartVoice","PlayBuffStackVoice",
  "PlayReturnToFieldVoice","PlayAdditionalAttackVoice","PlayGiveStickerVoice",
  "PlayFatherVoice","PlayFightWithMomVoice"};
 if(!event||!*event)return 0;
 for(size_t i=0;i<sizeof(events)/sizeof(*events);i++)if(!strcmp(event,events[i]))return 1;
 /* A phase transition or a conditional dialogue attempt alone does not imply
    playback. Require the resolved event key even on single-key paths. */
 static const char *const exact[]={
  "SpecialPatternVoice1st","SpecialPatternVoice2nd","OnStartPhase2Produce","TryPlay2PhaseVoice",
  "StartSecondPhase","PlaySupportRequestVoiceByForm","TryPlaySegmentSubtitleVoice",
  "PlayMelodyBodyArtVoice","PlayUlt1Voice","PlayCheerVoice","PlayAssistantDeadVoice",
  "TryPlayRoundStartVoice","PlayPlacentaDestroyedVoice",
  "PlayReactVoice","PlayCutInVoice","PlayVoiceSpecialStack","UseUniqueBattleStartVoice",
  "OnEGOEndSound","OnStartCommanderSkill_View","PlayUnitVoiceIf10315Unit",
  "TryPlayVoiceIfBuffetStage","TryPlayVoiceIfTargetUnit","PassiveVoice","PraiseForFather",
  "CallRecoverBreakByPassive","OnSuccessGimmick","OnChangePhase"
 };
 if(branch&&*branch)for(size_t i=0;i<sizeof exact/sizeof *exact;i++)if(!strcmp(event,exact[i]))return 1;
 return 0;
}
/* Keep a table-owned name. Several models share the same voice owner. */
static const char *voice_model(const char *look,unsigned owner){
 if(!owner||!look)return NULL;
 size_t lo=0,hi=sizeof sr_voice_aliases/sizeof *sr_voice_aliases;
 while(lo<hi){
  size_t mid=lo+(hi-lo)/2;
  int cmp=strcmp(look,sr_voice_aliases[mid].appearance);
  if(!cmp)return sr_voice_aliases[mid].owner==owner?model_name(sr_voice_aliases[mid].appearance):NULL;
  if(cmp<0)hi=mid;else lo=mid+1;
 }
 return NULL;
}
#include "speaker_owners.inc"
/* A script can cause another unit to speak. Only an explicitly attributed
   recording restricts the speaker; ordinary shared lines remain available. */
static int speaker_matches(unsigned owner,const char *key){
 if(!key||!*key)return 0;
 for(size_t j=0;j<sizeof exclusive_speakers/sizeof *exclusive_speakers;j++)
  if(!strcmp(exclusive_speakers[j].key,key))return owner==exclusive_speakers[j].owner;
 return 1;
}
static MosWearerLine member_line(MosWearer registered,const char *look,unsigned owner,const char *key){
 MosWearerLine empty={0};
 const char *model=voice_model(look,owner);
 int i=model&&speaker_matches(owner,key)?sr_voice_member_index(owner,key):-1;
 if(i<0||(!sr_voice_labels[i].audio&&!sr_voice_labels[i].bubble))return empty;
 return (MosWearerLine){owner,sr_voice_labels[i].key,sr_voice_labels[i].audio,
                        sr_voice_labels[i].bubble,registered,model};
}
/* Only match a concrete event already resolved for this speaker. A table
   prefix is not a playable key and does not authorize choosing a suffix. */
static int voice_literal(unsigned owner,const char *piece,size_t n,const char *key,size_t len){
 if(!n||!len||strpbrk(key,"{}"))return 0;
 if(n==len&&!memcmp(piece,key,n))return key[len-1]!='_';
 if(len<=n||memcmp(piece,key,n))return 0;
 if(piece[n-1]=='_'){
  const char *s=key+n;
  if(*s>='a'&&*s<='z')return !s[1]||(s[1]=='-'&&sr_voice_numbered_suffix(s+2));
  if(*s<'0'||*s>'9')return 0;
  for(;*s;s++){
   if(*s>='0'&&*s<='9')continue;
   if((*s!='-'&&*s!='_')||s[1]<'0'||s[1]>'9')return 0;
  }
  return 1;
 }
 for(size_t i=0;i<sizeof sr_voice_common_events/sizeof *sr_voice_common_events;i++){
  const char *common=sr_voice_common_events[i];
  if(strlen(common)!=n||memcmp(common,piece,n))continue;
  char suffix[24];
  int count=snprintf(suffix,sizeof suffix,"_%u_",owner);
  return count>0&&(size_t)count<sizeof suffix&&!strncmp(key+n,suffix,(size_t)count)&&
         sr_voice_numbered_suffix(key+n+count);
 }
 return 0;
}
MosWearerLine mos_worn_line(MosWearer registered,MosWearer live,const char *look,
                            const char *event,const char *branch){
 MosWearerLine empty={0};
 if(!current(registered,live)||!event_allowed(event,branch))return empty;
 unsigned owner=sr_voice_catalog_owner(look);
 const char *keys=owner?sr_voice_keys(owner,event):NULL;
 if(!keys||!*keys)return empty;
 const char *key=keys;
 if(branch){
  size_t len=strlen(branch);
  if(!len||strchr(branch,'|'))return empty;
  for(const char *p=keys;;){
   const char *end=strchr(p,'|');
   if(voice_literal(owner,p,end?(size_t)(end-p):strlen(p),branch,len))break;
   if(!end)return empty;
   p=end+1;
  }
  key=branch;
 }else if(strchr(keys,'|')||keys[strlen(keys)-1]=='_'||strpbrk(keys,"{}"))return empty;
 return member_line(registered,look,owner,key);
}
static unsigned confirmed_line(MosWearer live,const char *look,MosWearerLine line,unsigned confirmed){
 if(!current(line.subject,live)||!line.owner||!line.model||!speaker_matches(line.owner,line.key)||
    sr_voice_catalog_owner(look)!=line.owner||strcmp(model_name(look),line.model))return 0;
 int i=sr_voice_member_index(line.owner,line.key);
 if(i<0)return 0;
 unsigned channels=(line.audio&&sr_voice_labels[i].audio?MOS_AUDIO:0)|
                   (line.bubble&&sr_voice_labels[i].bubble?MOS_BUBBLE:0);
 return channels&confirmed;
}
unsigned mos_delivered(MosWearer live,const char *look,MosWearerLine line,unsigned confirmed){
 return line.playback?0:confirmed_line(live,look,line,confirmed);
}
/* A shared prefab can contain slots that have no body on the current sword.
   Without a visible rank, only the intersection of its variants is usable. */
static uint32_t visible_parts(const char *model,int form,int detail){
 if(!model)return 0;
 if(!strcmp(model,"11115_Outis_Middle_FatherAppearance")){
  /* Four visible ranks share one physical model. Never use pending rank. */
  if(form<0||form>3)return 0;
  if((detail>=7&&detail<=10)||detail==14)return form<3?UINT32_MAX:0;
  if((detail>=11&&detail<=13)||(detail>=15&&detail<=17)||detail==24||detail==37)
   return form==3?UINT32_MAX:0;
  return 0;
 }
 if(!strcmp(model,"1327_MiddleFinger_fatherAppearance")){
  if(form==-1)return sr_matthias_parts(0,detail)&sr_matthias_parts(1,detail)&sr_matthias_parts(2,detail);
  return form>=0&&form<3?sr_matthias_parts(form,detail):0;
 }
 if(!strcmp(model,"1327_MiddleFinger_father_Phase4Appearance"))
  return form==-1||form==0||form==3?sr_matthias_parts(3,detail):0;
 return UINT32_MAX;
}
static int visible_part(MosClipEvent e){
 return e.look&&e.part>=0&&e.part<32&&
        (visible_parts(model_name(e.look),e.displayedRank,e.detail)&(UINT32_C(1)<<e.part))!=0;
}
MosWearerLine mos_timeline_line(MosWearer registered,MosClipEvent e,const char *branch){
 MosWearerLine empty={0};
 if(!current(registered,e.live)||!e.live.action||!e.playback||!e.timeline||!*e.timeline||
    !e.look||!*e.look||!visible_part(e)||e.detail<0||(branch&&!*branch))return empty;
 const char *look=model_name(e.look);
 const char *key=NULL,*asset=NULL;
 for(size_t i=0;i<sizeof sr_chapter_cues/sizeof *sr_chapter_cues;i++){
  const SrChapterCue *cue=&sr_chapter_cues[i];
  if(cue->detail!=e.detail||cue->part!=e.part||strcmp(look,cue->appearance)||
     strcmp(e.timeline,cue->timeline))continue;
  /* The shared unsealing asset names only the first sword in its metadata.
     The visible outgoing rank, never the pending next phase, chooses the line. */
  const char *next=cue->key;
  if(!strcmp(look,"1327_MiddleFinger_fatherAppearance")&&
     !strcmp(cue->key,sr_matthias_unseal_cue(0))){
   next=sr_matthias_unseal_cue(e.displayedRank);
   if(!next)return empty;
   /* This variant is selected only by an observed exact event, never by rank alone. */
   if(e.displayedRank==1&&branch&&!strcmp(branch,"9SV-BAT3-06_2-01"))next="9SV-BAT3-06_2-01";
  }
  if(branch&&strcmp(next,branch))continue;
  if(key&&strcmp(key,next))return empty;
  key=next;asset=cue->timeline;
 }
 /* Stock clip display labels by themselves never initiate a line. The
    observed event key must match this form, slot and exact timeline. */
 if(!key&&branch){
  for(size_t i=0;i<sizeof linked_cues/sizeof *linked_cues;i++){
   const MosLinkedCue *c=linked_cues+i;
   if(c->detail==e.detail&&c->part==e.part&&linked_name(e.look,c->model,c->identity)&&
      !strcmp(c->timeline,e.timeline)&&!strcmp(c->key,branch)){
    key=c->key;asset=c->timeline;break;
   }
  }
 }
 if(!key)return empty;
 MosWearerLine line=member_line(registered,e.look,sr_voice_catalog_owner(e.look),key);
 if(!line.key)return empty;
 line.playback=e.playback;line.timeline=asset;line.detail=e.detail;
 line.part=e.part;line.displayedRank=e.displayedRank;
 return line;
}
unsigned mos_timeline_delivered(MosClipEvent e,MosWearerLine line,unsigned confirmed){
 if(!e.playback||e.playback!=line.playback||!line.timeline||!e.timeline||!visible_part(e)||
    e.detail!=line.detail||e.part!=line.part||e.displayedRank!=line.displayedRank||
    strcmp(e.timeline,line.timeline))return 0;
 return confirmed_line(e.live,e.look,line,confirmed);
}
MosStage mos_presented_stage(MosWearer live,const SrSgGroup *group,
 const SrSgStatus *status,const char *actual,int form,int previous){
 MosStage view={live,-1,-1,-1};
 if(!current(live,live)||!group||!group->enabled||!group->count||group->count>SR_SG_STAGES||
    !actual||!*actual||form<0||form>3)return view;
 int index=sr_sg_presented(group,actual,form,previous);
 if(index<0)return view;
 view.presented=index;view.form=form;
 memcpy(view.identity,group->stage[index].identity,sizeof view.identity);
 if(status&&(!status->chapterValid||(status->chapterPhase>=0&&status->chapterPhase<=3))&&
    (!status->nativeValid||(status->nativeStage>=0&&status->nativeStage<=1)))
  view.pending=sr_sg_select(group,status,index);
 return view;
}
MosBoundAction mos_skill_binding(MosStage stage,const char *source,
 int skill,int variant,int detail,int coins){
 MosBoundAction empty={0};
 if(stage.presented<0||!current(stage.live,stage.live)||!stage.live.action||!source)return empty;
 /* AP03 metadata alone cannot qualify a disabled or non-hitting timeline. */
 int approved=0;
 for(size_t i=0;i<sizeof mos_roles/sizeof *mos_roles;i++){
  const MosSkillRoleRow *r=mos_roles+i;
  if(r->use==MOS_ROUTE_BOUND&&r->skill==skill&&r->detail==detail&&r->coins==coins&&
     !strcmp(r->pool,stage.identity)&&!strcmp(r->source,source)){approved=1;break;}
 }
 if(!approved)return empty;
 for(size_t i=0;i<sizeof mos_bound_skills/sizeof *mos_bound_skills;i++){
  const MosBoundSkill *b=&mos_bound_skills[i];
  if(b->skill==skill&&b->variant==variant&&b->detail==detail&&b->coins==coins&&
     !strcmp(b->source,source)&&!strcmp(b->pool,stage.identity))
   return (MosBoundAction){b,stage.live,stage.presented,stage.form};
 }
 return empty;
}
int mos_bound_part(MosBoundAction action,MosStage stage,
 int part,const char *original,int count,uint32_t attacks,const char *worn){
 const MosBoundSkill *b=action.binding;
 if(!b||stage.presented<0||!current(action.registered,stage.live)||!stage.live.action||
    action.presented!=stage.presented||action.form!=stage.form||
    !original||!worn||!mos_generic_attack(original)||!mos_generic_attack(worn)||
    count!=b->count||count<1||count>32||part<0||part>=count||
    strcmp(b->pool,stage.identity)||strcmp(original,b->original[part])||
    strcmp(worn,b->worn[part]))return -1;
 uint32_t all=count==32?UINT32_MAX:(UINT32_C(1)<<count)-1;
 if((attacks&all)!=all)return -1;
 const SrChapterClip *clip=chapter_skill(b->source,b->pool,b->detail);
 if(clip&&(clip->targetDetail!=b->target||clip->expectedCount!=count))return -1;
 return part;
}
MosTransition mos_stock_transition(MosWearer registered,MosStage stage,const char *source,
 int skill,int detail,int part,const char *availableAsset){
 MosTransition empty={-1,-1};
 if(!current(registered,stage.live)||!registered.action||stage.presented<0||
    !source||!availableAsset||part<0||part>3||stage.form<0||stage.form>2)return empty;
 const char *raw=model_name(stage.identity);
 const SrChapterActor *actor=sr_chapter_actor(source,raw);
 if(!actor||actor->signal!=CH_SWORD||!sr_matthias_unwrap(source,raw,detail,skill))return empty;
 const MatthiasMotionRef *motion=sr_matthias_unwrap_motion(stage.form,part);
 if(!motion||!motion->count||strcmp(motion->asset,availableAsset)||
    motion->first+motion->count>sizeof sr_matthias_windows/sizeof *sr_matthias_windows||
    motion->effectFirst+motion->effectCount>sizeof sr_matthias_effects/sizeof *sr_matthias_effects)return empty;
 return (MosTransition){motion->detail,motion->part,motion->asset,motion->first,motion->count,
                        motion->effectFirst,motion->effectCount};
}
MosControllerLine mos_controller_line(MosWearer registered,MosControllerEvent e){
 MosControllerLine empty={0};
 if(!current(registered,e.live)||!e.live.action||!e.playback||!e.field||!e.key||!e.timeline)return empty;
 for(size_t i=0;i<sizeof controller_rows/sizeof *controller_rows;i++){
  const MosControllerRow *r=controller_rows+i;
  if(e.detail!=r->detail||e.part!=r->part||e.slot!=r->slot||
     !linked_name(e.look,r->model,r->identity)||strcmp(e.field,r->field)||
     strcmp(e.timeline,r->timeline)||strcmp(e.key,r->key)||memcmp(e.guid,r->guid,sizeof r->guid))continue;
  unsigned channels=(r->audio?MOS_AUDIO:0)|(r->bubble?MOS_BUBBLE:0);
  return (MosControllerLine){registered,e.playback,r->key,channels,r};
 }
 return empty;
}
unsigned mos_controller_delivered(MosControllerEvent e,MosControllerLine line,unsigned confirmed){
 if(!line.row||line.playback!=e.playback)return 0;
 MosControllerLine now=mos_controller_line(line.subject,e);
 return now.row==line.row&&line.key==now.key?confirmed&line.available&now.available:0;
}
const char *mos_front_change(MosFrontCursor *cursor,MosWearer registered,MosClipEvent e,int ordinal,int skinIndex){
 if(!cursor||!current(registered,e.live)||!e.live.action||!e.playback||!e.timeline||
    ordinal<0||ordinal!=cursor->next)return NULL;
 if(ordinal&&(!current(cursor->subject,e.live)||cursor->playback!=e.playback))return NULL;
 const MosFrontRow *first=NULL;
 for(size_t i=0;i<sizeof front_rows/sizeof *front_rows;i++){
  const MosFrontRow *r=front_rows+i;
  if(e.detail!=r->detail||e.part!=r->part||!linked_name(e.look,r->model,r->identity)||
     strcmp(e.timeline,r->timeline))continue;
  if(!r->ordinal)first=r;
  if(!first||r->ordinal!=ordinal||r->index!=skinIndex)continue;
  if(ordinal&&cursor->first!=first)return NULL;
  *cursor=(MosFrontCursor){registered,e.playback,first,ordinal+1};
  return r->skin;
 }
 return NULL;
}
static int visible_rank(MosStage stage){
 if(stage.form&&standalone_player(stage.identity))return -1;
 const char *model=model_name(stage.identity);
 if(!strcmp(model,"1327_MiddleFinger_father_Phase4Appearance"))return stage.form==0?3:-1;
 if(!strcmp(model,"1327_MiddleFinger_fatherAppearance"))return sr_matthias_rank(model,stage.form);
 return stage.form;
}
static int bind_stage(MosStage stage,MosClipEvent *e){
 if(stage.presented<0||stage.presented>=SR_SG_STAGES||stage.form<0||stage.form>3||
    !sr_sg_id_valid(stage.identity)||!current(stage.live,e->live)||!e->look||e->displayedRank< -1||
    !*e->look)return 0;
 const char *actual=stage_model(&stage);
 if(!actual||strcmp(actual,model_name(e->look)))return 0;
 int rank=visible_rank(stage);
 if(rank<0||(e->displayedRank>=0&&e->displayedRank!=rank))return 0;
 e->displayedRank=rank;
 return visible_part(*e);
}
MosStageAttack mos_stage_attack(MosStage s,const char *source,const int *counts,const uint32_t *allowed,
 const uint32_t *ready,int requested,int tier,int coins){
 MosStageAttack empty={0};
 if(!allowed||!counts||!sr_sg_id_valid(s.identity)||s.presented<0||s.presented>=SR_SG_STAGES||
    s.form<0||s.form>3||visible_rank(s)<0)return empty;
 uint32_t visible[SR_MOTION_CACHE]={0},preparation[SR_MOTION_CACHE]={0};
 const char *model=stage_model(&s);
 if(!model)return empty;
 for(int d=0;d<SR_MOTION_CACHE;d++){
  uint32_t mask=visible_parts(model,s.form,d);
  visible[d]=allowed[d]&mask;
  if(ready)preparation[d]=ready[d]&mask;
 }
 const char *target=stage_player(&s)?model:s.identity;
 MosWholeSkill plan=mos_stock_skill(s.live,source,target,counts,visible,ready?preparation:NULL,requested,tier,coins);
 /* On the fourth weapon S1/S2/S3 live in 11/12/13. Match tier before
    coin count, but never override an authored pairing or special action. */
 if(plan.route==MOS_GENERIC&&s.form==3&&tier>=1&&tier<=3&&requested==6+tier&&
    !strcmp(model,"11115_Outis_Middle_FatherAppearance")){
  int d=10+tier;
  uint32_t exact=ordinary_mask(target,d,counts[d],visible[d]);
  if(exact&&!(exact&preparation[d])){
   visible[d]=exact;
   MosClipSet set=usable(counts,visible,d);
   if(set.size){plan.set=set;plan.expected=counts[d];}
  }
 }
 return (MosStageAttack){plan,s.presented,s.form};
}
int mos_stage_attack_part(const MosStageAttack *p,MosStage s,int count,uint32_t attacks,int sourcePart,int order){
 if(!p||!p->skill.set.size||s.presented!=p->presented||s.form!=p->form||!sr_sg_id_valid(s.identity))return -1;
 const char *model=stage_model(&s);
 if(!model)return -1;
 return mos_stock_part(&p->skill,s.live,stage_player(&s)?model:s.identity,count,
     attacks&visible_parts(model,s.form,p->skill.set.detail),sourcePart,order);
}
static int match_attack(const MosWholeSkill *,const MosBoundAction *,const MosStage *,
 MosClipEvent,int,const char *,int,int,uint32_t,const MosBodyObservation *);
static int match_stage(const MosBodyObservation *observed,const MosStageAttack *p,MosStage s,MosClipEvent e,int sourcePart,
 const char *original,int order,int count,uint32_t attacks){
 if(!p||e.part<0||mos_stage_attack_part(p,s,count,attacks,sourcePart,order)!=e.part)return 0;
 return match_attack(&p->skill,NULL,&s,e,sourcePart,original,order,count,
     attacks&visible_parts(stage_model(&s),s.form,e.detail),observed);
}
int mos_stage_attack_matches(const MosStageAttack *p,MosStage s,MosClipEvent e,int sourcePart,
 const char *original,int order,int count,uint32_t attacks){
 return match_stage(NULL,p,s,e,sourcePart,original,order,count,attacks);
}
int mos_attack_matches(const MosWholeSkill *ordinary,const MosBoundAction *bound,
 const MosStage *stage,MosClipEvent actual,int sourcePart,const char *sourceTimeline,
 int order,int count,uint32_t attacks){
 return match_attack(ordinary,bound,stage,actual,sourcePart,sourceTimeline,order,count,attacks,NULL);
}
static int match_attack(const MosWholeSkill *ordinary,const MosBoundAction *bound,
 const MosStage *stage,MosClipEvent actual,int sourcePart,const char *sourceTimeline,
 int order,int count,uint32_t attacks,const MosBodyObservation *observed){
 if((!ordinary)==(!bound)||!actual.playback||!actual.look||!*actual.look||
    actual.part<0||actual.part>=count||!mos_generic_attack(actual.timeline)||
    !mos_generic_attack(sourceTimeline))return 0;
 if(stage ? !bind_stage(*stage,&actual) : !visible_part(actual))return 0;
 if(bound){
  return stage&&bound->binding&&bound->binding->target==actual.detail&&
         mos_bound_part(*bound,*stage,sourcePart,sourceTimeline,count,attacks,actual.timeline)==actual.part;
 }
 if(ordinary->originGroup){
  int id=ordinary->originGroup;
  if(id<1||(size_t)id>sizeof player_groups/sizeof *player_groups)return 0;
  const MosPlayerGroup *g=player_groups+id-1;
  if(sourcePart<0||sourcePart>=g->count||strcmp(sourceTimeline,g->names[sourcePart]))return 0;
  if(!(g->attacks&(UINT32_C(1)<<sourcePart))){
   /* Source-only cuts need the body clock's verified frame. A matching
      asset name alone cannot turn a windup into a generic strike. */
   if(!observed||!observed->clip.look||observed->clip.part!=sourcePart||
      observed->clip.detail!=g->detail||!current(actual.live,observed->clip.live)||
      actual.playback!=observed->clip.playback||
      player_group(player_model(observed->clip.look,-1),g->detail)!=g)return 0;
  }
 }
 const MosBodyGroup *shared=shared_body(actual.look,actual.detail);
 if(shared&&(shared->count!=count||strcmp(shared->names[actual.part],actual.timeline)))return 0;
 const MosBodyGroup *segment=indexed_segment(actual.look,actual.detail);
 if(segment&&(segment->count!=count||strcmp(segment->names[actual.part],actual.timeline)))return 0;
 const MosPlayerModel *player=player_model(actual.look,actual.displayedRank);
 if(player){
  if(player->forms>1&&actual.displayedRank>=0&&actual.displayedRank!=player->form&&
     (!stage||actual.displayedRank!=0||standalone_player(stage->identity)!=player))return 0;
  const MosPlayerGroup *g=player_group(player,actual.detail);
  if(!g||g->count!=count||strcmp(g->names[actual.part],actual.timeline))return 0;
 }
 if(ordinary->source){
  const MosVisualPair *v=visual_pair(ordinary->source,actual.look,ordinary->requested);
  if(v&&(sourcePart<0||sourcePart>=v->count||strcmp(sourceTimeline,v->from[sourcePart])||
         strcmp(actual.timeline,v->to[sourcePart])))return 0;
 }
 return ordinary->set.detail==actual.detail&&
        mos_stock_part(ordinary,actual.live,actual.look,count,attacks,sourcePart,order)==actual.part;
}
typedef struct {
 const char *model,*digest;
 int64_t animator,renderer;
 int begin,count;
 const char *shared;
} MosBodyModel;
typedef struct {
 int detail,part,start,end,offset,begin,count;
 int64_t timeline,binding,track,animation;
} MosBodyWindow;
typedef struct {int start,end;int64_t sprite;int first,layers;} MosBodyKey;
#include "player_frames.inc"
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
static const MosFollowSlot *follow_slot(int model,int detail,int part){
 size_t lo=0,hi=sizeof follow_slots/sizeof *follow_slots;
 while(lo<hi){
  size_t mid=lo+(hi-lo)/2;
  const MosFollowSlot *s=follow_slots+mid;
  if(s->model==model&&s->detail==detail&&s->part==part)return s;
  if(s->model<model||(s->model==model&&(s->detail<detail||
     (s->detail==detail&&s->part<part))))lo=mid+1;
  else hi=mid;
 }
 return NULL;
}
_Static_assert(sizeof body_models/sizeof *body_models==sizeof player_models/sizeof *player_models,"stock roster");
static MosBodyPlan body_select_from(MosStage s,const char *source,const int *counts,const uint32_t *allowed,
 const uint32_t *ready,int requested,int tier,int coins,const char *digest,const char *sharedDigest,
 const uint32_t *liveBindings,int observedSource){
 MosBodyPlan hold={0};
 if(!digest||!sr_sg_id_valid(s.identity))return hold;
 const MosPlayerModel *from=player_model(source,-1);
 const MosPlayerGroup *origin=player_group(from,requested);
 if(!origin||(!origin->attacks&&!observedSource)||!from||strcmp(source,from->model))return hold;
 const MosPlayerModel *player=stage_player(&s);
 if(!player)return hold;
 const MosBodyModel *m=body_models+(player-player_models);
 if(strcmp(m->model,player->model)||strcmp(m->digest,digest)||
    strcmp(m->shared,sharedDigest?sharedDigest:""))return hold;
 MosStageAttack first=mos_stage_attack(s,source,counts,allowed,ready,requested,tier,coins);
 if(!first.skill.set.size)return hold;
 uint32_t known[SR_MOTION_CACHE]={0},dynamic[SR_MOTION_CACHE]={0},usableBody[SR_MOTION_CACHE]={0};
 for(int i=m->begin;i<m->begin+m->count;i++){
  const MosBodyWindow *w=body_windows+i;
  const MosFollowSlot *row=follow_slot((int)(player-player_models),w->detail,w->part);
  if(!row||row->extra)continue;
  if(w->binding)known[w->detail]|=UINT32_C(1)<<w->part;
  else dynamic[w->detail]|=UINT32_C(1)<<w->part;
 }
 for(int i=0;i<SR_MOTION_CACHE;i++){
  uint32_t observed=liveBindings?liveBindings[i]:0;
  usableBody[i]=allowed[i]&(known[i]|(dynamic[i]&observed))&~(ready?ready[i]:0);
 }
 int d=first.skill.set.detail;
 if(first.skill.set.mask&~usableBody[d]){
  if(first.skill.route!=MOS_GENERIC||first.skill.source||first.skill.preparation)return hold;
  /* Reuse the original selection order. Never turn a rejected special scene
     into a fallback or reclassify a shortened sequence as an exact pair. */
  first=mos_stage_attack(s,source,counts,usableBody,ready,requested,tier,coins);
  if(!first.skill.set.size||first.skill.route!=MOS_GENERIC||first.skill.source)return hold;
  d=first.skill.set.detail;
 }
 if(first.skill.set.mask&~usableBody[d])return hold;
 return (MosBodyPlan){first,allowed[d],first.skill.set.mask&~known[d],(int)(from-player_models),requested};
}
static MosBodyPlan story_select(MosStage,const char *,const int *,const uint32_t *,const uint32_t *,
 int,int,int,const char *,const char *,const uint32_t *,int);
MosBodyPlan mos_body_select(MosStage s,const char *source,const int *counts,const uint32_t *allowed,
 const uint32_t *ready,int requested,int tier,int coins,const char *digest,const char *sharedDigest,
 const uint32_t *liveBindings){
 if(!stage_player(&s))return story_select(s,source,counts,allowed,ready,requested,tier,coins,digest,sharedDigest,liveBindings,0);
 return body_select_from(s,source,counts,allowed,ready,requested,tier,coins,digest,sharedDigest,liveBindings,0);
}
static const char *body_origin(const MosBodyPlan *p,int part){
 if(!p||!p->chosen.skill.set.size||p->sourceIndex<0||
    (size_t)p->sourceIndex>=sizeof player_models/sizeof *player_models)return NULL;
 const MosPlayerGroup *g=player_group(player_models+p->sourceIndex,p->sourceDetail);
 if(!g||part<0||part>=g->count||!(g->attacks&(UINT32_C(1)<<part)))return NULL;
 return mos_generic_attack(g->names[part])?g->names[part]:NULL;
}
int mos_body_source_matches(const MosBodyPlan *p,const char *sourceModel,int sourcePart,const char *original){
 const char *name=body_origin(p,sourcePart);
 return name&&sourceModel&&original&&!strcmp(player_models[p->sourceIndex].model,sourceModel)&&!strcmp(name,original);
}
int mos_body_part(const MosBodyPlan *p,MosStage s,int count,uint32_t attacks,uint32_t bound,
 int sourcePart,int order){
 if(!body_origin(p,sourcePart)||p->liveMask!=attacks||(p->requiredBindings&~bound))return -1;
 return mos_stage_attack_part(&p->chosen,s,count,p->chosen.skill.set.mask,sourcePart,order);
}
int mos_body_drawable(const MosBodyPlan *p,MosStage s,uint64_t playback,MosBodyObservation observed,
 int sourcePart,const char *sourceModel,const char *original,int order,int count,uint32_t attacks,uint32_t bound){
 if(!mos_body_source_matches(p,sourceModel,sourcePart,original)||observed.clip.part<0||
    mos_body_part(p,s,count,attacks,bound,sourcePart,order)!=observed.clip.part)return 0;
 return mos_stage_attack_drawable(&p->chosen,s,playback,observed,sourcePart,original,order,count,p->chosen.skill.set.mask);
}
#include "story_frames.inc"
_Static_assert(sizeof story_slots/sizeof *story_slots==sizeof story_windows/sizeof *story_windows,"story frame slots");
_Static_assert(sizeof story_node_frames/sizeof *story_node_frames==sizeof story_keys/sizeof *story_keys,"story pose IDs");
/* Validate physical output separately from logical skill order. */
static int drawable_pose(const MosTrackActivity *active,const MosNodePose *pose,const MosBodyObservation *source,
 const MosStageAttack *plan,MosStage s,uint64_t playback,MosBodyObservation o,int count,int64_t replayDirector){
 if(!playback||playback!=o.clip.playback||!o.digest||o.clipMicros<0||o.timelineMicros<0||
    !o.clip.look||!o.clip.timeline)return 0;
 const MosPlayerModel *player=stage_player(&s);
 const MosBodyWindow *windows=body_windows;
 const MosBodyKey *keys=body_keys;
 const MosBodyModel *m=NULL;
 const char *model=stage_model(&s);
 if(player)m=body_models+(player-player_models);
 else{
  /* A story donor needs its own resolved model and a known source group.
     Never use the numeric pool ID to stand in for the original performer. */
  /* A separately catalogued form can be form zero in its own pool
     while presenting a later rank. Never infer it from a pending switch. */
  /* Only a validated source body clock can supply a source-only cut. */
  if((source&&(!source->clip.look||source->clip.playback!=playback||
               !current(source->clip.live,o.clip.live)))||o.clip.displayedRank<0||o.clip.displayedRank!=visible_rank(s)||!model||strncmp(s.identity,"story_",6)||
     plan->skill.originGroup<=0||strcmp(o.clip.look,model))return 0;
  for(size_t i=0;i<sizeof story_models/sizeof *story_models;i++)
   if(!strcmp(model,story_models[i].model)){m=story_models+i;break;}
  windows=story_windows;
  keys=story_keys;
 }
 if(!model||!m||m->animator!=o.animator||o.boundAnimator!=m->animator||m->renderer!=o.renderer||strcmp(m->model,model)||
    strcmp(m->digest,o.digest)||strcmp(m->shared,o.sharedDigest?o.sharedDigest:""))return 0;
 for(int i=m->begin;i<m->begin+m->count;i++){
  const MosBodyWindow *w=windows+i;
  /* A shared timeline can retain its first-form name across weapon changes.
     Require the form of the actual track, even if the incoming plan is fresh. */
  if(!player&&(story_slots[i].form!=s.form||story_slots[i].count!=count||strcmp(story_slots[i].name,o.clip.timeline)))continue;
  int64_t director=player?0:story_slots[i].liveDirector;
  if(replayDirector){
   if(player||(director&&director!=replayDirector))continue;
   director=replayDirector;
  }
  if(w->detail>o.clip.detail)break;
  if(w->detail!=o.clip.detail||w->part!=o.clip.part||w->timeline!=o.timeline||
     (w->binding?w->binding:w->track)!=o.binding||w->track!=o.track||w->animation!=o.animation||
     w->start!=o.clipStartMicros||
     o.timelineMicros<w->start||o.timelineMicros>=w->end||
     o.timelineMicros-w->start+w->offset!=o.clipMicros)continue;
  if(director){
   if(!active||active->playing!=1||active->activeAndEnabled!=1||active->outputs!=1||
      active->director!=director||active->animator!=o.boundAnimator||active->timeline!=o.timeline||
      active->track!=o.track||active->animation!=o.animation||active->timelineMicros!=o.timelineMicros||
      active->playback!=playback||!current(active->owner,o.clip.live))return 0;
  }else if(active)return 0;
  int lo=w->begin,hi=lo+w->count;
  while(lo<hi){
   int mid=lo+(hi-lo)/2;
   const MosBodyKey *k=keys+mid;
   if(o.clipMicros<k->start)hi=mid;
   else if(o.clipMicros>=k->end)lo=mid+1;
   else{
    if(o.sprite!=k->sprite||o.layerCount!=k->layers||(k->layers&&!o.layers))return 0;
    int64_t node=player?0:story_node_frames[mid].frame;
    if(node){
     if(!pose||pose->activeCount!=1||pose->activeFrame!=node||o.sprite||k->layers>64||
        (k->layers<64&&(pose->visible>>k->layers)))return 0;
     uint64_t bodies=pose->visible&story_node_frames[mid].body;
     int allowed=0;
     for(int v=0;v<story_node_frames[mid].count;v++)
      if(bodies==story_node_masks[story_node_frames[mid].begin+v]){allowed=1;break;}
     if(!allowed)return 0;
    }else if(pose)return 0;
    /* Only a verified parts-only story key may have an empty primary.
       Require the live empty primary entry and every visible and hidden part. */
    if(!o.sprite&&(player||k->layers<3))return 0;
    int primary=0,visible=0;
    for(int j=0;j<k->layers;j++){
     const MosBodyLayer *part=(player?body_layers:story_layers)+k->first+j;
     if(o.layers[j].renderer!=part->renderer||o.layers[j].sprite!=part->sprite)return 0;
     if(!o.sprite){
      if(node&&!part->sprite&&(pose->visible&(UINT64_C(1)<<j)))return 0;
      primary+=part->renderer==o.renderer&&!part->sprite;
      visible+=part->sprite!=0;
     }
    }
    return o.sprite||(primary==1&&visible>=2);
   }
  }
 }
 return 0;
}
static int drawable_checked(const MosTrackActivity *active,const MosNodePose *pose,const MosBodyObservation *source,const MosStageAttack *plan,MosStage s,uint64_t playback,
 MosBodyObservation o,int sourcePart,const char *original,int order,int count,uint32_t attacks){
 if(!playback||playback!=o.clip.playback||!o.digest||o.clipMicros<0||o.timelineMicros<0||
    !match_stage(source,plan,s,o.clip,sourcePart,original,order,count,attacks))return 0;
 return drawable_pose(active,pose,source,plan,s,playback,o,count,0);
}
static int drawable_frame(const MosBodyObservation *source,const MosStageAttack *plan,MosStage s,uint64_t playback,
 MosBodyObservation o,int sourcePart,const char *original,int order,int count,uint32_t attacks){
 return drawable_checked(NULL,NULL,source,plan,s,playback,o,sourcePart,original,order,count,attacks);
}
int mos_stage_track_drawable(const MosStageAttack *plan,MosStage s,uint64_t playback,
 MosBodyObservation o,int sourcePart,const char *original,int order,int count,uint32_t attacks,
 MosTrackActivity activity){
 return drawable_checked(&activity,NULL,NULL,plan,s,playback,o,sourcePart,original,order,count,attacks);
}
int mos_stage_active_node_drawable(const MosStageAttack *plan,MosStage s,uint64_t playback,
 MosBodyObservation o,int sourcePart,const char *original,int order,int count,uint32_t attacks,
 MosTrackActivity activity,MosNodePose pose){
 return drawable_checked(&activity,&pose,NULL,plan,s,playback,o,sourcePart,original,order,count,attacks);
}
int mos_stage_node_drawable(const MosStageAttack *plan,MosStage s,uint64_t playback,
 MosBodyObservation o,int sourcePart,const char *original,int order,int count,uint32_t attacks,MosNodePose pose){
 return drawable_checked(NULL,&pose,NULL,plan,s,playback,o,sourcePart,original,order,count,attacks);
}
int mos_stage_attack_drawable(const MosStageAttack *plan,MosStage s,uint64_t playback,
 MosBodyObservation o,int sourcePart,const char *original,int order,int count,uint32_t attacks){
 return drawable_frame(NULL,plan,s,playback,o,sourcePart,original,order,count,attacks);
}
#include "body_follow.inc"
MosWearerLine mos_stage_line(MosWearer registered,MosStage stage,MosClipEvent event,const char *branch){
 if(!bind_stage(stage,&event))return (MosWearerLine){0};
 return mos_timeline_line(registered,event,branch);
}
unsigned mos_stage_delivered(MosStage stage,MosClipEvent event,MosWearerLine line,unsigned confirmed){
 if(!bind_stage(stage,&event))return 0;
 return mos_timeline_delivered(event,line,confirmed);
}
#include "speaker_event.inc"
typedef struct {
 const char *model,*identity,*digest,*timeline,*key;
 int detail,part,startMicros,slot,caption;
 uint32_t guid[4];
} MosFormCue;
#include "stock_form_cues.inc"
static int visible_clip(MosStage s,MosClipEvent c){
 return s.presented>=0&&s.presented<SR_SG_STAGES&&s.form>=0&&s.form<=3&&
        sr_sg_id_valid(s.identity)&&current(s.live,c.live)&&c.live.action&&c.playback&&
        c.look&&c.timeline&&c.displayedRank>=-1&&visible_rank(s)>=0&&
        (c.displayedRank<0||visible_rank(s)==c.displayedRank);
}
typedef struct {
 const char *source,*target,*pool,*fromDigest,*toDigest,*fromName,*toName,*original,*worn;
 int detail,part,start,end,offset;
 int64_t fromActor,fromTimeline,fromTrack,fromClip,toActor,toTimeline,toTrack,toClip;
 int frames;
 int64_t allowed[32];
} MosLinkWindow;
static const MosLinkWindow link_windows[]={
#include "stock_link_windows.inc"
};
#define MOS_WINDOW_COUNT (sizeof link_windows/sizeof *link_windows)
static int link_segment(const MosLinkWindow *r,MosStage s,MosLinkSegment e){
 return visible_clip(s,e.source)&&e.sourceDigest&&e.targetDigest&&e.targetModel&&
        e.sourceTimeline==r->fromTimeline&&e.source.part==r->part&&e.source.detail==r->detail&&
        !strcmp(s.identity,r->pool)&&!strcmp(e.source.look,r->source)&&
        !strcmp(e.targetModel,r->target)&&!strcmp(e.source.timeline,r->fromName)&&
        !strcmp(e.sourceDigest,r->fromDigest)&&!strcmp(e.targetDigest,r->toDigest);
}
MosLinkPlan mos_link_open(MosStage s,MosLinkSegment e){
 for(size_t i=0;i<MOS_WINDOW_COUNT;i++){
  const MosLinkWindow *r=link_windows+i;
  if(link_segment(r,s,e))return (MosLinkPlan){s.live,e.source.playback,s.presented,s.form,r};
 }
 return (MosLinkPlan){0};
}
static const MosLinkWindow *link_window(MosLinkPlan p,MosStage s,MosLinkObservation e){
 if(!p.first||!current(p.owner,s.live)||p.playback!=e.segment.source.playback||
    p.presented!=s.presented||p.form!=s.form||e.timeMicros<0)return NULL;
 const MosLinkWindow *found=NULL;
 int active=0;
 for(size_t i=0;i<MOS_WINDOW_COUNT;i++){
  const MosLinkWindow *r=link_windows+i;
  if(r==p.first)active=1;
  if(!active)continue;
  if(!link_segment(r,s,e.segment))break;
  if(e.animator!=r->fromActor||e.track!=r->fromTrack||e.animation!=r->fromClip||
     e.timeMicros<r->start||e.timeMicros>=r->end)continue;
  if(found)return NULL;
  found=r;
 }
 return found;
}
typedef struct {int start,end;int64_t sprite;} MosLinkFrame;
typedef struct {const char *digest,*name;int64_t actor,clip;int first,count;} MosLinkCurve;
#include "stock_link_frames.inc"
/* The target curve is in local clip time. The source director owns all
   other tracks, including the partner. Never extend a pose over a gap. */
static const MosLinkFrame *link_frame(const MosLinkWindow *r,int pos){
 for(size_t i=0;i<sizeof link_curves/sizeof *link_curves;i++){
  const MosLinkCurve *curve=link_curves+i;
  if(curve->clip!=r->toClip||curve->actor!=r->toActor||
     strcmp(curve->digest,r->toDigest)||strcmp(curve->name,r->worn))continue;
  for(int j=curve->first;j<curve->first+curve->count;j++){
   const MosLinkFrame *f=link_frames+j;
   if(pos<f->start)return NULL;
   if(pos<f->end)return f;
  }
  break;
 }
 return NULL;
}
static MosLinkSample link_sample(const MosLinkWindow *r,int t,MosLinkPlan p,int64_t *expected){
 if(!r)return (MosLinkSample){0};
 int pos=r->offset+(t-r->start);
 const MosLinkFrame *f=link_frame(r,pos);
 if(!f)return (MosLinkSample){0};
 int remaining=f->end-pos;
 int until=remaining<r->end-t?t+remaining:r->end;
 if(expected)*expected=f->sprite;
 return (MosLinkSample){r->worn,r->toActor,r->toTimeline,r->toTrack,r->toClip,pos,until,p,r};
}
MosLinkSample mos_link_at(MosLinkPlan p,MosStage s,MosLinkObservation e){
 return link_sample(link_window(p,s,e),e.timeMicros,p,NULL);
}
int mos_link_drawable(MosLinkPlan p,MosStage s,MosLinkObservation e,MosLinkSample a,int64_t sprite){
 const MosLinkWindow *r=link_window(p,s,e);
 if(!r||!sprite||a.window!=r||a.plan.first!=p.first||!current(a.plan.owner,s.live)||
    a.plan.playback!=p.playback||a.plan.presented!=p.presented||a.plan.form!=p.form)return 0;
 int64_t expected=0;
 MosLinkSample b=link_sample(r,e.timeMicros,p,&expected);
 if(!b.animation||sprite!=expected)return 0;
 if(a.animation!=b.animation||a.animatorId!=b.animatorId||a.timelineId!=b.timelineId||
    a.trackId!=b.trackId||a.animationId!=b.animationId||a.positionMicros!=b.positionMicros||
    a.untilMicros!=b.untilMicros)return 0;
 for(int i=0;i<r->frames;i++)if(r->allowed[i]==sprite)return 1;
 return 0;
}
static int same_segment(const MosFormCue *r,MosStage s,MosClipEvent c,const char *digest){
 if(c.detail!=r->detail||c.part!=r->part||strcmp(s.identity,r->identity)||
    strcmp(model_name(c.look),r->model)||strcmp(c.timeline,r->timeline)||
    !digest||strcmp(digest,r->digest))return 0;
 if(!strncmp(r->identity,"story_",6))return 1;
 const char *model=stage_model(&s);
 return model&&!strcmp(model,r->model)&&visible_parts(model,s.form,r->detail)!=0;
}
MosFormPlayback mos_form_open(MosStage s,MosClipEvent c,const char *digest){
 MosFormPlayback empty={0};
 if(!visible_clip(s,c)||!digest)return empty;
 for(size_t i=0;i<sizeof form_cues/sizeof *form_cues;i++){
  const MosFormCue *r=form_cues+i;
  if(!r->slot&&same_segment(r,s,c,digest))
   return (MosFormPlayback){s.live,c.playback,0,0,s.presented,s.form,r};
 }
 return empty;
}
MosControllerLine mos_form_marker(const MosFormPlayback *p,MosStage s,MosFormEvent e){
 MosControllerLine empty={0};
 if(!p||!p->first||!e.key||!visible_clip(s,e.clip)||!current(p->subject,s.live)||
    p->playback!=e.clip.playback||p->presented!=s.presented||p->form!=s.form)return empty;
 const MosFormCue *first=p->first;
 if(!same_segment(first,s,e.clip,e.digest))return empty;
 for(const MosFormCue *r=first;r<form_cues+sizeof form_cues/sizeof *form_cues;r++){
  if(r!=first&&!r->slot)break;
  if(e.startMicros!=r->startMicros||strcmp(e.key,r->key)||memcmp(e.guid,r->guid,sizeof r->guid))continue;
  /* A story form may use a shared voice with no unique numeric speaker.
     Its exact event and caption were verified against the stage contract. */
  if(!speaker_matches(sr_voice_catalog_owner(r->model),r->key))return empty;
  int i=!strncmp(r->identity,"story_",6)?sr_voice_label_index(r->key):
     sr_voice_member_index(sr_voice_catalog_owner(r->model),r->key);
  if(i<0)return empty;
  uint64_t bit=UINT64_C(1)<<r->slot;
  unsigned channels=(sr_voice_labels[i].audio&&!(p->audioDone&bit)?MOS_AUDIO:0)|
    (r->caption&&sr_voice_labels[i].bubble&&!(p->bubbleDone&bit)?MOS_BUBBLE:0);
  if(channels)return (MosControllerLine){s.live,p->playback,r->key,channels,r};
  break;
 }
 return empty;
}
unsigned mos_form_delivered(MosFormPlayback *p,MosStage s,MosFormEvent e,MosControllerLine line,unsigned confirmed){
 if(!confirmed||(confirmed&~(MOS_AUDIO|MOS_BUBBLE))||!line.row||
    !current(line.subject,s.live)||line.playback!=e.clip.playback)return 0;
 MosControllerLine now=mos_form_marker(p,s,e);
 if(now.row!=line.row||now.key!=line.key)return 0;
 unsigned ack=confirmed&now.available&line.available;
 const MosFormCue *r=now.row;
 uint64_t bit=UINT64_C(1)<<r->slot;
 if(ack&MOS_AUDIO)p->audioDone|=bit;
 if(ack&MOS_BUBBLE)p->bubbleDone|=bit;
 return ack;
}
#include "scene_speech.inc"
#include "follow_lines.inc"
#include "body_stream.inc"
#include "branch_motion.inc"
#include "windup.inc"
#include "contact_motion.inc"
MosPerformance mos_performance(MosStage stage,MosSkillRequest q){
 MosPerformance keep={0};
 if(!current(stage.live,stage.live)||!stage.live.action||stage.presented<0||!q.source||
    q.variant!=0||q.coins<1||q.coins>128)return keep;
 for(size_t i=0;i<sizeof mos_roles/sizeof *mos_roles;i++){
  const MosSkillRoleRow *r=mos_roles+i;
  if(r->skill!=q.skill||r->role!=q.role||r->coins!=q.coins||r->detail!=q.detail||
     strcmp(q.source,r->source)||strcmp(stage.identity,r->pool))continue;
  MosPerformance plan={stage.live,r,r->use,stage.presented,stage.form};
  if(q.role==MOS_GUARD||q.role==MOS_EVADE){
   plan.use=MOS_ROUTE_NATIVE_DEFENSE;
   return plan;
  }
  if(q.role!=MOS_ATTACK&&q.role!=MOS_COUNTER)return keep;
  /* A text/icon relation cannot override a verified different motion. */
  const SrChapterClip *exact=chapter_skill(r->source,r->pool,r->detail);
  if(exact&&exact->targetDetail!=r->target)return keep;
  if(r->use==MOS_ROUTE_BOUND){
   plan.bound=mos_skill_binding(stage,q.source,q.skill,q.variant,q.detail,q.coins);
   if(!plan.bound.binding||plan.bound.binding->target!=r->target||
      plan.bound.binding->donor!=r->donor)return keep;
  }
  return plan;
 }
 return keep;
}
MosVisualSlot mos_pick_visual(const MosPerformance *p,MosStage live,int part,
                              const char *original,int count,uint32_t attacks){
 MosVisualSlot empty={-1,-1,NULL};
 if(!p||!p->row||!current(p->subject,live.live)||!live.live.action||!original||
    live.presented!=p->presented||live.form!=p->form||strcmp(p->row->pool,live.identity)||
    count<1||count>32||part<0||part>=32||!mos_generic_attack(original))return empty;
 const MosSkillRoleRow *r=p->row;
 if(p->use==MOS_ROUTE_BOUND){
  const MosBoundSkill *b=p->bound.binding;
  if(!b||part>=b->count||mos_bound_part(p->bound,live,part,original,count,attacks,b->worn[part])!=part)return empty;
  return (MosVisualSlot){r->target,part,b->worn[part]};
 }
 if((p->use!=MOS_ROUTE_SLOT&&p->use!=MOS_ROUTE_FIT)||part>=r->count||count!=r->targets||
    strcmp(original,r->original[part]))return empty;
 uint32_t all=count==32?UINT32_MAX:(UINT32_C(1)<<count)-1;
 if((attacks&all)!=all)return empty;
 /* Fit by the rank of the source strike. An end hold or a prop-only
    timeline is not a strike and must not consume the finishing motion.
    Fixed slots and authored bindings still use their physical indices. */
 int rank=part,total=r->count;
 if(p->use==MOS_ROUTE_FIT){
  if(total>32)return empty;
  rank=total=0;
  for(int j=0;j<r->count;j++)if(mos_generic_attack(r->original[j])){
   if(j<part)rank++;
   total++;
  }
  if(rank>=total)return empty;
 }
 int target=sr_counterpart_fallback_part(rank,total,count,rank==total-1);
 if(target<0||target>=count||!mos_generic_attack(r->worn[target]))return empty;
 return (MosVisualSlot){r->target,target,r->worn[target]};
}
int mos_visual_matches(const MosPerformance *p,MosStage live,int part,
                       const char *original,int count,uint32_t attacks,MosClipEvent actual){
 if(!actual.playback||!actual.timeline||!bind_stage(live,&actual))return 0;
 MosVisualSlot slot=mos_pick_visual(p,live,part,original,count,attacks);
 return slot.timeline&&slot.detail==actual.detail&&slot.part==actual.part&&
        !strcmp(slot.timeline,actual.timeline);
}
