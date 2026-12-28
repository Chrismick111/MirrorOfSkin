/* This path projects only verified body keys onto a single source attack.
   Authoring markers and live attack masks remain unchanged. */
MosWindup mos_windup_open(MosBodyFollow q,const MosBodyFrame *f,int gap){
 MosWindup out={0};
 if(!f||!q.playback||q.part!=0||q.order!=0||q.target<1||gap<1||gap>1000000||
    f->rendered.clip.playback!=q.playback||f->rendered.timelineMicros!=0||
    f->rendered.sprite||f->rendered.animation||!(f->bound&1))return out;
 const MosWholeSkill *skill=&q.plan.chosen.skill;
 if(skill->route!=MOS_GENERIC||skill->source||skill->preparation||skill->set.mask&1||
    !mos_body_follow_at(&q,f->from,f->visible,f->source,f->count,f->attacks,f->bound).sprite)return out;
 int idx=branch_index(f->visible,f->rendered),elapsed,total;
 if(idx<0||!body_elapsed(f->from,f->source,&elapsed,&total)||elapsed>=gap)return out;
 const MosBranchRow *r=branch_rows+idx;
 if(r->role!=2||r->part||r->skill!=source_tier(f->from,q.plan.sourceDetail)||
    r->detail!=skill->set.detail||r->count<2||r->active<=0)return out;
 const MosFollowSlot *dst=follow_slot(r->model,r->detail,q.target);
 if(!dst||dst->extra||dst->total<=0)return out;
 /* Never spend more than a third of the available source body time.
    On short cuts one complete step of Ready is useful if the strike still
    owns at least two complete steps. Count guaranteed samples per source
    island. Crossing a blank does not guarantee a display tick. */
 int budget=(int)((int64_t)total*r->active/((int64_t)r->active+dst->total));
 if(budget>total/3)budget=total/3;
 if(total<3*gap)return out;
 int minimum=total>=6*gap?2*gap:gap;
 if(budget<minimum)budget=minimum;
 const MosFollowSlot *src=follow_slot(q.plan.sourceIndex,q.plan.sourceDetail,q.part);
 if(!src||!src->count)return out;
 int lower=-1,upper=-1,first=0,prior=-1;
 for(int i=0;i<src->count;i++){
  const MosFollowSpan *v=follow_spans+src->first+i;
  if(i+1<src->count&&v->end==v[1].start)continue;
  int end=v->elapsed+(v->end-v->start);
  if(end-first>=gap){
   if(lower<0)lower=first+gap;
   upper=end-first>=2*gap?end-2*gap:prior;
   prior=end-gap;
  }
  first=end;
 }
 if(lower<0||upper<lower||lower>total/3)return out;
 if(budget<lower)budget=lower;
 if(budget>upper)budget=upper;
 const MosBranchKey *k=branch_keys+r->first;
 for(int j=1;j<r->count;j++)
  if(k[j-1].end!=k[j].start||k[j].binding!=k->binding||k[j].track!=k->track)return out;
 out.strike=mos_body_stream_open(q,gap);
 if(!out.strike.maxGapMicros)return (MosWindup){0};
 out.lead=mos_body_dialogue_open(q);
 out.lead.lines=mos_form_open(f->visible,f->rendered.clip,f->rendered.digest);
 out.row=idx;out.duration=budget;out.opened=f->source.timelineMicros;
 return out;
}
MosWindup mos_skill_stream_open(MosBodyFollow q,const MosBodyFrame *f,int gap){
 MosWindup p=mos_windup_open(q,f,gap);
 if(p.duration||!f)return p;
 MosBodyStream strike=mos_body_stream_open(q,gap);
 if(mos_body_stream_at(&strike,f).sprite){
  p.strike=strike;
  p.opened=f->source.timelineMicros;
 }
 return p;
}
MosWindup mos_skill_stream_begin(const MosBodyFrame *f,int order,int coins,
 const int *counts,const uint32_t *allowed,const uint32_t *ready,const char *digest,
 const char *sharedDigest,const uint32_t *bindings,int gap){
 MosWindup none={0};
 if(!f||!counts||!allowed||gap<1||gap>1000000)return none;
 MosBodyFollow q=follow_start(1,f->from,f->visible,f->source,order,coins,counts,allowed,
                               ready,digest,sharedDigest,bindings);
 if(!q.playback)return none;
 int d=q.plan.chosen.skill.set.detail;
 if(d<0||d>=SR_MOTION_CACHE||counts[d]!=f->count||allowed[d]!=f->attacks)return none;
 const MosHeldKey *tail=held_key(q.plan.sourceIndex,q.plan.sourceDetail,q.part);
 if(!tail)return mos_skill_stream_open(q,f,gap);
 MosWindup p=mos_windup_open(q,f,gap);
 if(p.duration)return p;
 p.strike=mos_body_stream_open(q,gap);
 if(!p.strike.maxGapMicros)return none;
 /* Only extend the source. The target's attack permissions, frame ranges
    and cue table are unchanged. A missing readback returns an empty pose. */
 p.opened=f->source.timelineMicros;
 p.row=-1;
 const MosFollowSlot *slot=follow_slot(q.plan.sourceIndex,q.plan.sourceDetail,q.part);
 if(!slot||!slot->count)return none;
 const MosFollowSpan *first=follow_spans+slot->first,*last=first+slot->count-1;
 while(last>first&&last[-1].end==last->start)--last;
 if(tail->end-last->start>=gap)p.strike.lastWindow=tail->end-gap;
 return mos_windup_at(&p,f).sprite?p:none;
}

static int strike_only(const MosWindup *p,const MosBodyFrame *f){
 return p&&f&&!p->duration&&p->row==0&&p->strike.maxGapMicros&&f->source.timelineMicros>=p->opened;
}
static const MosBranchRow *windup_row(const MosWindup *p){
 return p&&p->duration>0&&p->row>=0&&(size_t)p->row<sizeof branch_rows/sizeof *branch_rows?
        branch_rows+p->row:NULL;
}
MosBodyPose mos_windup_at(const MosWindup *p,const MosBodyFrame *f){
 if(p&&f&&!p->duration&&p->row==-1){
  const MosBodyStream *strike=&p->strike;
  if(!strike->maxGapMicros||f->source.timelineMicros<p->opened||
     f->source.timelineMicros<strike->dialogue.sourceTime)return (MosBodyPose){0};
  MosBodyPose a=body_pose_clock(1,NULL,&strike->dialogue.follow,f->from,f->visible,
                               f->source,f->count,f->attacks,f->bound);
  return a.sprite?stream_adjust(strike,f,a):a;
 }
 if(strike_only(p,f))return mos_body_stream_at(&p->strike,f);
 MosBodyPose keep={0};
 const MosBranchRow *r=windup_row(p);
 if(!r||!f||f->source.timelineMicros<p->opened||f->source.timelineMicros<p->lead.sourceTime||
    f->source.timelineMicros<p->strike.dialogue.sourceTime)return keep;
 const MosBodyFollow *q=&p->strike.dialogue.follow;
 int elapsed,total;
 if(stage_player(&f->visible)!=player_models+r->model||
    !mos_body_follow_at(q,f->from,f->visible,f->source,f->count,f->attacks,f->bound).sprite||
    !body_elapsed(f->from,f->source,&elapsed,&total)||total<=p->duration)return keep;
 if(elapsed>=p->duration){
  MosBodyPose hit=target_at_elapsed(NULL,q,f->visible,f->count,elapsed-p->duration,total-p->duration);
  return hit.sprite?stream_adjust(&p->strike,f,hit):keep;
 }
 if(!(f->bound&1)||p->strike.dialogue.sourceTime>=0)return keep;
 int t=branch_keys[r->first].start+body_scale(elapsed,p->duration,r->active);
 const MosBranchKey *k=branch_key(r,t);
 if(!k)return keep;
 const MosBodyModel *m=body_models+r->model;
 const MosPlayerGroup *g=player_group(player_models+r->model,r->detail);
 return (MosBodyPose){m->model,m->digest,m->shared,g->names[0],r->detail,0,t,k->clipStart,
      t-k->clipStart+k->offset,m->animator,m->renderer,r->timeline,k->binding?k->binding:k->track,
      k->track,k->animation,k->sprite};
}
int mos_windup_confirm(const MosWindup *p,const MosBodyFrame *f){
 if(strike_only(p,f))return mos_body_stream_confirm(&p->strike,f);
 MosBodyPose a=mos_windup_at(p,f);
 if(!a.sprite)return 0;
 if(!p->duration||a.part)return confirm_pose(a,&p->strike.dialogue.follow,f->visible,f->source,f->count,f->rendered);
 return f->rendered.clip.playback==p->strike.dialogue.follow.playback&&
        branch_index(f->visible,f->rendered)==p->row&&f->rendered.timelineMicros==a.timelineMicros&&
        branch_image(f->rendered,branch_key(branch_rows+p->row,a.timelineMicros));
}
uint64_t mos_windup_update(MosWindup *p,const MosBodyFrame *f){
 if(strike_only(p,f))return mos_body_stream_update(&p->strike,f);
 if(!mos_windup_confirm(p,f))return 0;
 if(!p->duration||f->rendered.clip.part){
  p->lead.due=0;
  return stream_commit(&p->strike,f);
 }
 MosBodyDialogue *d=&p->lead;
 int src=f->source.timelineMicros,t=f->rendered.timelineMicros;
 if(src<=d->sourceTime)return 0;
 int old=d->targetTime,previous=d->sourceTime;
 d->sourceTime=src;d->targetTime=t;d->due=0;
 const MosFormCue *first=d->lines.first;
 if(!first||!same_segment(first,f->visible,f->rendered.clip,f->rendered.digest))return 0;
 /* A verified zero-time binding can carry pre-roll speech to the first
    confirmed lead picture. Do not replay on late join or across a gap. */
 int limit=p->strike.maxGapMicros;
 if((old<0?src-p->opened>=limit:src-previous>limit)||t<=old)return 0;
 for(const MosFormCue *c=first;c<form_cues+sizeof form_cues/sizeof *form_cues;c++){
  if(c!=first&&!c->slot)break;
  if(c->slot>=0&&c->slot<64&&c->startMicros>old&&c->startMicros<=t)
   d->due|=UINT64_C(1)<<c->slot;
 }
 return d->due;
}
MosControllerLine mos_windup_line(const MosWindup *p,const MosBodyFrame *f,int slot){
 if(strike_only(p,f))return mos_body_stream_line(&p->strike,f,slot);
 if(!mos_windup_confirm(p,f))return (MosControllerLine){0};
 const MosBodyDialogue *d=(!p->duration||f->rendered.clip.part)?&p->strike.dialogue:&p->lead;
 MosFormEvent e;
 return current_marker(d,f,slot,&e)?mos_form_marker(&d->lines,f->visible,e):(MosControllerLine){0};
}
unsigned mos_windup_delivered(MosWindup *p,const MosBodyFrame *f,int slot,MosControllerLine line,unsigned channels){
 if(!channels||(channels&~(MOS_AUDIO|MOS_BUBBLE)))return 0;
 if(strike_only(p,f))return mos_body_stream_delivered(&p->strike,f,slot,line,channels);
 if(!mos_windup_confirm(p,f))return 0;
 MosBodyDialogue *d=(!p->duration||f->rendered.clip.part)?&p->strike.dialogue:&p->lead;
 MosFormEvent e;
 return current_marker(d,f,slot,&e)?mos_form_delivered(&d->lines,f->visible,e,line,channels):0;
}
