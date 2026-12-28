/* A contact marker identifies an authored source segment. It cannot make
   the cut eligible as a donor. The source keeps control of the whole scene. */
typedef struct {
 int model,detail,part,stamp,limit;
 int64_t asset,track,marker;
 int duration; /* Exact timeline length for short ordinary sources. */
} MosContactRow;
static const MosContactRow contact_rows[]={
#include "player_contact_slots.inc"
#include "short_contacts.inc"
};
static int contact_index(const MosContactFrame *f){
 if(!f||f->visibleBody!=1||!f->marker||!f->track||f->durationMicros<=f->markerMicros)return -1;
 const MosBodyFrame *b=&f->frame;
 MosBodyObservation o=b->source;
 MosClipEvent c=o.clip;
 if(!c.playback||!c.live.action||!c.timeline||!o.digest||!o.renderer||!o.animator||
    !current(b->from.live,b->visible.live)||!bind_stage(b->from,&c)||o.boundAnimator!=o.animator||
    o.timelineMicros<0||o.timelineMicros>=f->durationMicros)return -1;
 const MosPlayerModel *actor=stage_player(&b->from);
 const MosPlayerGroup *g=player_group(actor,c.detail);
 if(!actor||!g||c.part<0||c.part>=g->count||strcmp(actor->model,c.look)||
    strcmp(g->names[c.part],c.timeline))return -1;
 int model=(int)(actor-player_models);
 const MosBodyModel *m=body_models+model;
 if(o.animator!=m->animator||o.renderer!=m->renderer||strcmp(m->digest,o.digest)||
    strcmp(m->shared,o.sharedDigest?o.sharedDigest:""))return -1;
 for(int i=0;i<(int)(sizeof contact_rows/sizeof *contact_rows);i++){
  const MosContactRow *r=contact_rows+i;
  if(r->model==model&&r->detail==c.detail&&r->part==c.part&&o.timeline==r->asset&&
     f->track==r->track&&f->marker==r->marker&&f->markerMicros==r->stamp&&
     f->durationMicros>=r->limit&&o.timelineMicros<r->limit){
   if(!r->duration)return mos_generic_attack(c.timeline)?-1:i;
   /* A generic clip is never sufficient: only the exact stock short
      source plus its own observed track, marker and duration qualifies. */
   return f->durationMicros==r->duration&&mos_generic_attack(c.timeline)?i:-1;
  }
 }
 return -1;
}
MosContactPlay mos_contact_open(const MosContactFrame *f,int order,int coins,const int *counts,
 const uint32_t *allowed,const uint32_t *ready,const char *digest,const char *shared,const uint32_t *bound){
 MosContactPlay hold={0};int idx=contact_index(f);
 if(idx<0||order<0||order>=coins||!counts||!allowed||f->frame.source.timelineMicros!=0)return hold;
 const MosBodyFrame *b=&f->frame;
 MosClipEvent c=b->source.clip;
 MosBodyPlan plan=body_select_from(b->visible,c.look,counts,allowed,ready,c.detail,source_tier(b->from,c.detail),
                                    coins,digest,shared,bound,1);
 const MosWholeSkill *skill=&plan.chosen.skill;
 if(!skill->set.size||skill->source||skill->preparation||skill->route!=MOS_GENERIC||
    !strcmp(skill->model,c.look))return hold;
 int target=mos_stage_attack_part(&plan.chosen,b->visible,counts[skill->set.detail],skill->set.mask,c.part,order);
 if(target<0)return hold;
 MosBodyFollow follow={plan,c.playback,b->from.presented,b->from.form,c.part,order,target};
 MosContactPlay play={mos_body_dialogue_open(follow),idx,f->durationMicros,0,0,0};
 /* A two-pose donor can lose its only movement between display ticks.
    Preserve the authored order and total scene length. Only stretch a
    genuine held pose, never a sub-frame boundary artifact. */
 const MosPlayerModel *model=player_model(skill->model,plan.chosen.form);
 if(!model)return hold;
 const MosFollowSlot *dst=follow_slot((int)(model-player_models),skill->set.detail,target);
 if(!dst||dst->extra)return hold;
 if(contact_rows[idx].duration&&dst->count>=2){
  /* When just one image fills almost the entire cut, another genuine
     pose at one edge can disappear between display ticks. Retime that
     edge alone. No extension of the scene or change to source events. */
  const int width=50000,limit=contact_rows[idx].limit;
  const MosFollowSpan *s=follow_spans+dst->first;
  for(int j=0;j<dst->count;j++){
   int length=s[j].end-s[j].start;
   if((int64_t)length*limit<(int64_t)(limit-2*width)*dst->total)continue;
   for(int side=0;side<2;side++){
    int edge=side?dst->count-1:0;
    int span=s[edge].end-s[edge].start;
    if(span<1000000/60||body_keys[s[edge].key].sprite==body_keys[s[j].key].sprite)continue;
    if((int64_t)span*limit<(int64_t)width*dst->total){
     play.cutMicros=side?limit-width:width;
     play.keyMicros=side?dst->total-span:span;
     play.bodyDuration=dst->total;
    }
    break;
   }
   break;
  }
 }else if(dst->count==2){
  const MosFollowSpan *s=follow_spans+dst->first;
  const int width=(1000000+23)/24,limit=contact_rows[idx].limit;
  int key=s[1].elapsed;
  if(key>=1000000/60&&dst->total-key>=1000000/60&&limit>=2*width&&
     body_keys[s[0].key].sprite!=body_keys[s[1].key].sprite){
   int boundary=(int)(((int64_t)key*limit+dst->total-1)/dst->total);
   if(boundary<width||boundary>limit-width){
    play.cutMicros=boundary<width?width:limit-width;
    play.keyMicros=key;play.bodyDuration=dst->total;
   }
  }
 }
 return play;
}
MosBodyPose mos_contact_at(const MosContactPlay *p,const MosContactFrame *f){
 MosBodyPose none={0};
 if(!p||p->row<0||!p->dialogue.follow.playback||contact_index(f)!=p->row||
    p->duration!=f->durationMicros)return none;
 const MosBodyFrame *b=&f->frame;
 const MosBodyFollow *q=&p->dialogue.follow;
 const MosContactRow *r=contact_rows+p->row;
 if(q->playback!=b->source.clip.playback||q->fromStage!=b->from.presented||q->fromForm!=b->from.form||
    q->plan.sourceIndex!=r->model||q->plan.sourceDetail!=r->detail||q->part!=r->part||
    q->plan.liveMask!=b->attacks||(q->plan.requiredBindings&~b->bound))return none;
 if(r->duration&&b->source.timelineMicros<p->dialogue.sourceTime)return none;
 if(!p->cutMicros)return target_at_elapsed(NULL,q,b->visible,b->count,b->source.timelineMicros,r->limit);
 MosBodyPresentation clock={0};
 clock.sourceDuration=r->limit;clock.targetDuration=p->bodyDuration;
 clock.last=p->cutMicros;clock.end=p->keyMicros;clock.adjusted=1;
 return target_at_elapsed(&clock,q,b->visible,b->count,b->source.timelineMicros,r->limit);
}
int mos_contact_confirm(const MosContactPlay *p,const MosContactFrame *f){
 MosBodyPose x=mos_contact_at(p,f);
 if(!x.sprite)return 0;
 MosBodyObservation o=f->frame.rendered;
 MosClipEvent c=o.clip;
 if(!c.timeline||!o.digest||!bind_stage(f->frame.visible,&c)||
    c.playback!=p->dialogue.follow.playback||strcmp(x.model,c.look)||strcmp(x.timelineName,c.timeline)||
    x.part!=c.part||x.detail!=c.detail||!mos_generic_attack(c.timeline)||
    x.timelineMicros!=o.timelineMicros||x.clipMicros!=o.clipMicros||x.clipStartMicros!=o.clipStartMicros||
    x.timeline!=o.timeline||x.animation!=o.animation||x.sprite!=o.sprite||
    x.renderer!=o.renderer||x.animator!=o.animator||x.animator!=o.boundAnimator||
    strcmp(x.digest,o.digest)||strcmp(x.sharedDigest,o.sharedDigest?o.sharedDigest:"")||
    x.layerCount!=o.layerCount||(x.layerCount&&!o.layers))return 0;
 if(o.track!=x.track||o.binding!=x.binding){
  if(!x.alternateTrack||o.track!=x.alternateTrack||o.binding!=o.track)return 0;
 }
 for(int i=0;i<x.layerCount;i++)
  if(x.layers[i].renderer!=o.layers[i].renderer||x.layers[i].sprite!=o.layers[i].sprite)return 0;
 return 1;
}
uint64_t mos_contact_update(MosContactPlay *p,const MosContactFrame *f){
 return mos_contact_confirm(p,f)?collect_visible_lines(&p->dialogue,&f->frame):0;
}
MosControllerLine mos_contact_line(const MosContactPlay *p,const MosContactFrame *f,int slot){
 MosFormEvent e;
 if(!mos_contact_confirm(p,f)||!current_marker(&p->dialogue,&f->frame,slot,&e))return (MosControllerLine){0};
 return mos_form_marker(&p->dialogue.lines,f->frame.visible,e);
}
unsigned mos_contact_delivered(MosContactPlay *p,const MosContactFrame *f,int slot,
                               MosControllerLine line,unsigned confirmed){
 MosFormEvent e;
 if(!confirmed||(confirmed&~(MOS_AUDIO|MOS_BUBBLE))||!mos_contact_confirm(p,f)||
    !current_marker(&p->dialogue,&f->frame,slot,&e))return 0;
 return mos_form_delivered(&p->dialogue.lines,f->frame.visible,e,line,confirmed);
}

#include "story_contact.inc"
