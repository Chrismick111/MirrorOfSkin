/* No playback callbacks or retained caller pointers. Local IDs are meaningful
   only together with the bundle and current actor binding. */
#include "player_origin_frames.inc"
_Static_assert(sizeof origin_models/sizeof *origin_models==sizeof player_models/sizeof *player_models,"source roster");
static const MosFollowSpan *body_span(const MosFollowSlot *group,int time,int compressed){
 if(!group||time<0)return NULL;
 int lo=group->first,hi=lo+group->count;
 while(lo<hi){
  int mid=lo+(hi-lo)/2;
  const MosFollowSpan *span=follow_spans+mid;
  int begin=compressed?span->elapsed:span->start;
  if(time<begin)hi=mid;
  else if(time-begin>=span->end-span->start)lo=mid+1;
  else return span;
 }
 return NULL;
}
static int64_t alternate_track(int window){
 for(int j=0;follow_twins[j].primary>=0;j++)
  if(follow_twins[j].primary==window)return body_windows[follow_twins[j].alternative].track;
 return 0;
}
static int body_layers_match(MosBodyObservation o,const MosBodyKey *k,const MosBodyLayer *layers){
 if(o.layerCount!=k->layers||(k->layers&&!o.layers))return 0;
 for(int i=0;i<k->layers;i++){
  const MosBodyLayer *x=layers+k->first+i;
  if(x->renderer!=o.layers[i].renderer||x->sprite!=o.layers[i].sprite)return 0;
 }
 return 1;
}
static int source_tier(MosStage from,int d){
 if(from.form==3&&sr_sg_id_valid(from.identity)&&!strcmp(from.identity,"11115"))
  return d>=11&&d<=13?d-10:0;
 return d>=7&&d<=9?d-6:0;
}
typedef struct {int model,detail,part,start,end,stop;} MosHeldKey;
static const MosHeldKey held_keys[]={
#include "held.inc"
};
static const MosHeldKey *held_key(int model,int detail,int part){
 for(size_t i=0;i<sizeof held_keys/sizeof *held_keys;i++){
  const MosHeldKey *v=held_keys+i;
  if(model==v->model&&detail==v->detail&&part==v->part)return v;
 }
 return NULL;
}
static int body_time(MosStage from,MosBodyObservation o,int *elapsed,int *length,int holds){
 MosClipEvent c=o.clip;
 if(!c.playback||!c.live.action||!c.timeline||!o.digest||!o.sprite||!source_tier(from,c.detail)||
    !bind_stage(from,&c)||!mos_generic_attack(c.timeline))return 0;
 const MosPlayerModel *p=player_model(c.look,c.displayedRank);
 const MosPlayerGroup *g=player_group(p,c.detail);
 if(!p||!g||strcmp(p->model,c.look)||
    (strcmp(p->identity,from.identity)&&standalone_player(from.identity)!=p)||c.part<0||c.part>=g->count||
    strcmp(g->names[c.part],c.timeline))return 0;
 const MosFollowSlot *slot=follow_slot((int)(p-player_models),c.detail,c.part);
 if(!slot)return 0;
 /* Role 2 names two fully coincident cuts in the regular frame table.
    It remains source-only. The observed renderer decides the branch. */
 int ordinary=slot->extra!=1;
 if(ordinary&&!(g->attacks&(UINT32_C(1)<<c.part)))return 0;
 const MosBodyModel *m=(ordinary?body_models:origin_models)+(p-player_models);
 if(!m->count||m->animator!=o.animator||m->animator!=o.boundAnimator||m->renderer!=o.renderer||
    strcmp(m->model,c.look)||strcmp(m->digest,o.digest)||strcmp(m->shared,o.sharedDigest?o.sharedDigest:""))return 0;
 const MosHeldKey *tail=holds?held_key((int)(p-player_models),c.detail,c.part):NULL;
 int extended=tail&&o.timelineMicros>=tail->start;
 if(extended&&o.timelineMicros>=tail->end)return 0;
 const MosFollowSpan *s=extended?follow_spans+slot->first+slot->count-1:body_span(slot,o.timelineMicros,0);
 if(extended&&s->end!=tail->start)return 0;
 if(!s)return 0;
 const MosBodyWindow *w=(ordinary?body_windows:origin_windows)+s->window;
 const MosBodyKey *k=(ordinary?body_keys:origin_keys)+s->key;
 if(slot->extra==2&&o.track!=w->track){
  int other=-1;
  for(int i=0;follow_branches[i].primary>=0;i++)
   if(follow_branches[i].primary==s->window){other=follow_branches[i].alternative;break;}
  if(other<0)return 0;
  int index=s->key-w->begin;
  w=body_windows+other;
  if(index<0||index>=w->count||o.track!=w->track)return 0;
  k=body_keys+w->begin+index;
 }
 int halfRate=ordinary?2:origin_half_rates[s->window];
 int64_t local=((int64_t)o.timelineMicros-w->start)*halfRate/2+w->offset;
 if(!o.track||(w->track!=o.track&&(!ordinary||w->binding||alternate_track(s->window)!=o.track)))return 0;
 if(w->timeline!=o.timeline||w->animation!=o.animation||
    (w->binding?w->binding:o.track)!=o.binding||w->start!=o.clipStartMicros||
    k->sprite!=o.sprite||
    !body_layers_match(o,k,ordinary?body_layers:origin_layers))return 0;
 if(extended){
  /* Only a verified terminal sprite, still shown on its original track.
     Both the director's running local time and the clamped stop are valid. */
  if(halfRate!=2||k->end!=tail->stop||local<tail->stop||
     (o.clipMicros!=local&&o.clipMicros!=tail->stop))return 0;
 }else if(o.clipMicros!=local||local<k->start||local>=k->end)return 0;
 *elapsed=s->elapsed+(o.timelineMicros-s->start);*length=slot->total+(tail?tail->end-tail->start:0);
 return 1;
}
static int body_elapsed(MosStage from,MosBodyObservation o,int *elapsed,int *length){
 return body_time(from,o,elapsed,length,0);
}
static MosBodyFollow follow_start(int holds,MosStage from,MosStage visible,MosBodyObservation source,
 int order,int coins,const int *counts,const uint32_t *allowed,const uint32_t *ready,
 const char *digest,const char *sharedDigest,const uint32_t *bindings){
 MosBodyFollow hold={0};int pos,total;
 if(!current(from.live,visible.live)||order<0||order>=coins||!body_time(from,source,&pos,&total,holds))return hold;
 MosClipEvent c=source.clip;
 MosBodyPlan p=(!holds&&!stage_player(&visible)?story_select:body_select_from)(
                                 visible,c.look,counts,allowed,ready,c.detail,source_tier(from,c.detail),coins,
                                 digest,sharedDigest,bindings,1);
 if(!p.chosen.skill.set.size)return hold;
 int d=p.chosen.skill.set.detail;
 int j=mos_stage_attack_part(&p.chosen,visible,counts[d],p.chosen.skill.set.mask,c.part,order);
 if(j<0)return hold;
 return (MosBodyFollow){p,c.playback,from.presented,from.form,c.part,order,j};
}
MosBodyFollow mos_body_follow_open(MosStage from,MosStage visible,MosBodyObservation source,
 int order,int coins,const int *counts,const uint32_t *allowed,const uint32_t *ready,
 const char *digest,const char *sharedDigest,const uint32_t *bindings){
 return follow_start(0,from,visible,source,order,coins,counts,allowed,ready,digest,sharedDigest,bindings);
}
#include <stdlib.h>
#include "body_cadence.inc"
#include "story_follow.inc"
#include "switch_follow.inc"
#include "actor_follow.inc"
#include "spine_follow.inc"
#include "accent_follow.inc"
static MosBodyPose target_at_elapsed(const MosBodyPresentation *clock,const MosBodyFollow *p,
 MosStage visible,int count,int elapsed,int total);
static MosBodyPose body_pose_clock(int holds,const MosBodyPresentation *clock,const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound){
 MosBodyPose none={0};
 if(!p||!p->playback||p->playback!=source.clip.playback||!current(from.live,visible.live)||
    p->fromStage!=from.presented||p->fromForm!=from.form||p->part!=source.clip.part||p->target<0||
    p->plan.sourceDetail!=source.clip.detail||p->plan.liveMask!=attacks||(p->plan.requiredBindings&~bound))return none;
 int elapsed,total;
 if(!body_time(from,source,&elapsed,&total,holds))return none;
 const MosPlayerModel *origin=player_model(source.clip.look,from.form);
 if(!origin||origin-player_models!=p->plan.sourceIndex)return none;
 return target_at_elapsed(clock,p,visible,count,elapsed,total);
}
static MosBodyPose body_at_clock(const MosBodyPresentation *clock,const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound){
 return body_pose_clock(0,clock,p,from,visible,source,count,attacks,bound);
}
static MosBodyPose target_at_elapsed(const MosBodyPresentation *clock,const MosBodyFollow *p,
 MosStage visible,int count,int elapsed,int total){
 MosBodyPose none={0};
 if(total<=0||elapsed<0||elapsed>=total||p->target<0)return none;
 const MosStageAttack *a=&p->plan.chosen;
 int d=a->skill.set.detail;
 if(mos_stage_attack_part(a,visible,count,a->skill.set.mask,p->part,p->order)!=p->target)return none;
 const MosPlayerModel *actor=stage_player(&visible);
 const MosPlayerGroup *group=player_group(actor,d);
 if(!actor||!group||p->target>=group->count)return none;
 const MosBodyModel *m=body_models+(actor-player_models);
 const MosFollowSlot *slot=follow_slot((int)(actor-player_models),d,p->target);
 if(!slot||slot->extra)return none;
 int offset=scheduled_time(clock,elapsed,total,slot->total);
 const MosFollowSpan *s=body_span(slot,offset,1);
 if(!s)return none;
 const MosBodyWindow *w=body_windows+s->window;
 const MosBodyKey *k=body_keys+s->key;
 int t=s->start+(offset-s->elapsed);
 return (MosBodyPose){m->model,m->digest,m->shared,group->names[p->target],d,p->target,t,w->start,
    t-w->start+w->offset,m->animator,m->renderer,w->timeline,w->binding?w->binding:w->track,
    w->track,w->animation,k->sprite,k->layers?body_layers+k->first:NULL,k->layers,alternate_track(s->window)};
}
MosBodyPose mos_body_follow_at(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound){
 if(!stage_player(&visible)){
  MosStoryPose q=mos_story_follow_at(p,from,visible,source,count,attacks,bound);
  return q.director||q.activeFrame||!q.body.sprite?(MosBodyPose){0}:q.body;
 }
 return body_at_clock(NULL,p,from,visible,source,count,attacks,bound);
}
MosBodyPose mos_body_present_at(const MosBodyPresentation *p,const MosBodyFrame *f){
 if(!p||!f)return (MosBodyPose){0};
 return body_at_clock(p,&p->dialogue.follow,f->from,f->visible,f->source,f->count,f->attacks,f->bound);
}
static int confirm_pose(MosBodyPose expected,const MosBodyFollow *p,MosStage visible,
 MosBodyObservation source,int count,MosBodyObservation r){
 if(!expected.sprite||!r.clip.look||strcmp(r.clip.look,expected.model)||r.clip.part!=expected.part||
    r.clip.detail!=expected.detail||r.timelineMicros!=expected.timelineMicros||
    r.clipStartMicros!=expected.clipStartMicros||r.clipMicros!=expected.clipMicros||
    r.animation!=expected.animation||r.timeline!=expected.timeline||r.sprite!=expected.sprite)return 0;
 if(r.track==expected.track){
  if(r.binding!=expected.binding)return 0;
 }else if(!expected.alternateTrack||r.track!=expected.alternateTrack||r.binding!=r.track)return 0;
 return drawable_frame(&source,&p->plan.chosen,visible,p->playback,r,p->part,source.clip.timeline,
                                  p->order,count,p->plan.chosen.skill.set.mask);
}
static int confirm_clock(const MosBodyPresentation *clock,const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound,MosBodyObservation r){
 MosBodyPose expected=body_at_clock(clock,p,from,visible,source,count,attacks,bound);
 return confirm_pose(expected,p,visible,source,count,r);
}
int mos_body_follow_confirm(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound,MosBodyObservation r){
 if(!stage_player(&visible))
  return mos_story_follow_confirm(p,from,visible,source,count,attacks,bound,r,NULL,NULL);
 return confirm_clock(NULL,p,from,visible,source,count,attacks,bound,r);
}
int mos_body_present_confirm(const MosBodyPresentation *p,const MosBodyFrame *f){
 return p&&f&&confirm_clock(p,&p->dialogue.follow,f->from,f->visible,f->source,
                            f->count,f->attacks,f->bound,f->rendered);
}
