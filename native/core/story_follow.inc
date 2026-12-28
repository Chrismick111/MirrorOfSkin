/* Story poses are sampled on the original player's attack clock. This table
   carries only validated intervals, never timings for combat or audio events. */
#define STORY_LEN(a) (sizeof(a)/sizeof *(a))
_Static_assert(STORY_LEN(story_samples)==STORY_LEN(story_keys),"incomplete story clock");
static int story_index(MosStage visible){
 if(!sr_sg_id_valid(visible.identity)||strncmp(visible.identity,"story_",6)||stage_player(&visible))return -1;
 const char *model=stage_model(&visible);
 if(!model||visible_rank(visible)<0)return -1;
 size_t lo=0,hi=STORY_LEN(story_models);
 while(lo<hi){
  size_t mid=lo+(hi-lo)/2;
  int cmp=strcmp(model,story_models[mid].model);
  if(!cmp)return (int)mid;
  if(cmp<0)hi=mid;else lo=mid+1;
 }
 return -1;
}
static int story_begin(int model){
 size_t lo=0,hi=STORY_LEN(story_ranges);
 while(lo<hi){
  size_t mid=lo+(hi-lo)/2;
  if(story_ranges[mid].model<model)lo=mid+1;else hi=mid;
 }
 return (int)lo;
}
static MosBodyPlan story_select(MosStage s,const char *source,const int *counts,const uint32_t *allowed,
 const uint32_t *ready,int requested,int tier,int coins,const char *digest,const char *shared,
 const uint32_t *bindings,int observed){
 MosBodyPlan hold={0};
 int index=story_index(s);
 if(index<0||!counts||!allowed||!source||!digest)return hold;
 const MosPlayerModel *from=player_model(source,-1);
 const MosPlayerGroup *group=player_group(from,requested);
 if(!from||!group||strcmp(source,from->model)||(!observed&&!group->attacks))return hold;
 const MosBodyModel *m=story_models+index;
 if(strcmp(digest,m->digest)||strcmp(shared?shared:"",m->shared))return hold;
 MosStageAttack first=mos_stage_attack(s,source,counts,allowed,ready,requested,tier,coins);
 if(!first.skill.set.size)return hold;
 uint32_t usableBody[SR_MOTION_CACHE]={0},required[SR_MOTION_CACHE]={0};
 for(int i=story_begin(index);i<(int)STORY_LEN(story_ranges)&&story_ranges[i].model==index;i++){
  int d=story_ranges[i].detail,part=story_ranges[i].part;
  int w=story_samples[story_ranges[i].first].window;
  if(story_slots[w].form!=s.form||counts[d]!=story_slots[w].count||
     !mos_generic_attack(story_slots[w].name))continue;
  uint32_t bit=UINT32_C(1)<<part;
  if(!(allowed[d]&bit)||(ready&&(ready[d]&bit)))continue;
  if(story_ranges[i].dynamic||story_slots[w].liveDirector){
   if(!bindings||!(bindings[d]&bit))continue;
   required[d]|=bit;
  }
  usableBody[d]|=bit;
 }
 int d=first.skill.set.detail;
 /* Only an observed source can use a missing picture. No ready, missing
    binding, unavailable part or authored change of form may be skipped. */
 if(observed&&first.skill.route==MOS_PAIRED&&!first.skill.preparation&&
    (first.skill.set.mask&~usableBody[d])&&bindings&&(!ready||!ready[d])){
  for(int z=0;story_replays[z].model>=0;z++){
   if(story_replays[z].model!=index||story_replays[z].detail!=d)continue;
   uint32_t gap=UINT32_C(1)<<story_replays[z].part;
   uint32_t donor=UINT32_C(1)<<story_replays[z].donor;
   if((first.skill.set.mask&(gap|donor))!=(gap|donor)||!(allowed[d]&gap)||
      !(usableBody[d]&donor)||!(bindings[d]&donor)||!mos_generic_attack(story_replays[z].title))continue;
   usableBody[d]|=gap;
   required[d]|=donor;
  }
 }
 if(first.skill.set.mask&~usableBody[d]){
  /* Do not shorten paired attacks or cross an authored preparation. */
  if(first.skill.route!=MOS_GENERIC||first.skill.source||first.skill.preparation)return hold;
  first=mos_stage_attack(s,source,counts,usableBody,ready,requested,tier,coins);
  if(!first.skill.set.size||first.skill.route!=MOS_GENERIC||first.skill.source)return hold;
  d=first.skill.set.detail;
 }
 if(first.skill.set.mask&~usableBody[d])return hold;
 return (MosBodyPlan){first,allowed[d],first.skill.set.mask&required[d],(int)(from-player_models),requested};
}
static MosStoryPose story_pose_at_time(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation src,int count,uint32_t attacks,uint32_t bound,int elapsed,int total,int contact){
 MosStoryPose none={0};
 if(!p||!p->playback||p->playback!=src.clip.playback||!current(from.live,visible.live)||
    p->fromStage!=from.presented||p->fromForm!=from.form||p->part!=src.clip.part||p->target<0||
    p->plan.sourceDetail!=src.clip.detail||p->plan.liveMask!=attacks||(p->plan.requiredBindings&~bound))return none;
 if(elapsed<0||elapsed>=total)return none;
 const MosPlayerModel *origin=player_model(src.clip.look,from.form);
 if(!origin||origin-player_models!=p->plan.sourceIndex)return none;
 int idx=story_index(visible);
 if(idx<0)return none;
 const MosStageAttack *chosen=&p->plan.chosen;
 if(mos_stage_attack_part(chosen,visible,count,chosen->skill.set.mask,p->part,p->order)!=p->target)return none;
 int d=chosen->skill.set.detail;
 int part=p->target,replay=-1;
 if(chosen->skill.route==MOS_PAIRED&&!chosen->skill.preparation){
  for(int z=0;story_replays[z].model>=0;z++){
   if(story_replays[z].model!=idx||story_replays[z].detail!=d||story_replays[z].part!=part)continue;
   int donor=story_replays[z].donor;
   uint32_t bit=UINT32_C(1)<<donor;
   if(!(chosen->skill.set.mask&bit)||!(attacks&bit)||!(bound&bit)||!(p->plan.requiredBindings&bit))return none;
   /* Check the requested slot against the original pairing. This is a plan,
      never a claim that its unplayable timeline was observed. */
   MosClipEvent request={visible.live,p->playback,story_models[idx].model,story_replays[z].title,
                         d,part,visible_rank(visible)};
   if(contact){
    /* contact_index verified the exact stock marker. This is not a
       general attack and must never authorize playback of a timeline. */
    const MosPlayerGroup *g=player_group(origin,src.clip.detail);
    if(!g||chosen->skill.source||chosen->skill.originGroup!=1+(int)(g-player_groups)||
       p->part<0||p->part>=g->count||strcmp(src.clip.timeline,g->names[p->part])||
       !bind_stage(visible,&request)||!mos_generic_attack(request.timeline))return none;
   }else if(!match_stage(&src,chosen,visible,request,p->part,src.clip.timeline,p->order,count,
                   chosen->skill.set.mask))return none;
   replay=z;part=donor;break;
  }
 }
 int i=story_begin(idx);
 for(;i<(int)STORY_LEN(story_ranges)&&story_ranges[i].model==idx;i++)
  if(story_ranges[i].detail==d&&story_ranges[i].part==part)break;
 if(i>=(int)STORY_LEN(story_ranges)||story_ranges[i].model!=idx)return none;
 int pos=body_scale(elapsed,total,story_ranges[i].total);
 if(replay>=0){
  pos=story_replays[replay].start+body_scale(elapsed,total,story_replays[replay].length);
  if(pos<0||pos>=story_ranges[i].total)return none;
 }
 int lo=story_ranges[i].first,hi=lo+story_ranges[i].count;
 while(lo<hi){
  int mid=lo+(hi-lo)/2;
  if(story_samples[mid].elapsed<=pos)lo=mid+1;else hi=mid;
 }
 if(lo==story_ranges[i].first)return none;
 int wi=story_samples[lo-1].window,ki=story_samples[lo-1].key;
 const MosBodyWindow *w=story_windows+wi;
 const MosBodyKey *k=story_keys+ki;
 int offset=pos-story_samples[lo-1].elapsed;
 int64_t director=story_slots[wi].liveDirector;
 if(replay>=0){
  if(w->animation!=story_replays[replay].animation||(director&&director!=story_replays[replay].director))return none;
  director=story_replays[replay].director;
 }
 if(offset<0||offset>=k->end-k->start||count!=story_slots[wi].count||visible.form!=story_slots[wi].form||
    ((!w->binding||director)&&!(bound&(UINT32_C(1)<<part))))return none;
 int local=k->start+offset;
 const MosBodyModel *m=story_models+idx;
 MosBodyPose body={m->model,m->digest,m->shared,story_slots[wi].name,d,part,
                   w->start+(local-w->offset),w->start,local,m->animator,m->renderer,w->timeline,
                   w->binding?w->binding:w->track,w->track,w->animation,k->sprite,
                   k->layers?story_layers+k->first:NULL,k->layers,0};
 return (MosStoryPose){body,director,story_node_frames[ki].frame,visible_rank(visible)};
}
MosStoryPose mos_story_follow_at(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation src,int count,uint32_t attacks,uint32_t bound){
 int elapsed,total;
 if(!p||!p->playback||!body_elapsed(from,src,&elapsed,&total))return (MosStoryPose){0};
 return story_pose_at_time(p,from,visible,src,count,attacks,bound,elapsed,total,0);
}
static int story_picture_matches(MosStoryPose sample,MosBodyObservation r,
 const MosTrackActivity *activity,const MosNodePose *pose){
 MosBodyPose expected=sample.body;
 if(!expected.model||!!sample.director!=!!activity||!!sample.activeFrame!=!!pose||
    (pose&&pose->activeFrame!=sample.activeFrame)||r.clip.displayedRank!=sample.displayedRank||
    r.clip.detail!=expected.detail||r.clip.part!=expected.part||r.track!=expected.track||
    r.animation!=expected.animation||r.timeline!=expected.timeline||r.timelineMicros!=expected.timelineMicros||
    r.clipStartMicros!=expected.clipStartMicros||r.clipMicros!=expected.clipMicros||r.sprite!=expected.sprite)return 0;
 return 1;
}
int mos_story_follow_confirm(const MosBodyFollow *p,MosStage from,MosStage visible,MosBodyObservation src,
 int count,uint32_t attacks,uint32_t bound,MosBodyObservation r,const MosTrackActivity *activity,const MosNodePose *pose){
 MosStoryPose sample=mos_story_follow_at(p,from,visible,src,count,attacks,bound);
 if(!story_picture_matches(sample,r,activity,pose))return 0;
 MosBodyPose expected=sample.body;
 if(expected.part!=p->target){
  if(!sample.director||!activity||!bind_stage(visible,&r.clip)||!r.clip.timeline||
     strcmp(r.clip.timeline,expected.timelineName)||!mos_generic_attack(r.clip.timeline))return 0;
  return drawable_pose(activity,pose,&src,&p->plan.chosen,visible,p->playback,r,count,sample.director);
 }
 return drawable_checked(activity,pose,&src,&p->plan.chosen,visible,p->playback,r,p->part,
                         src.clip.timeline,p->order,count,p->plan.chosen.skill.set.mask);
}
#undef STORY_LEN
#include "scene_follow.inc"
