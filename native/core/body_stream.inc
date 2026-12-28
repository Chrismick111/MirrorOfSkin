/* Follow actual rendered samples. Times below are authored timeline times,
   never wall time, gameplay time, or a synthetic rendering acknowledgement. */
MosBodyStream mos_body_stream_open(MosBodyFollow follow,int gap){
 MosBodyStream out={0};
 if(!follow.playback||gap<1||gap>1000000||follow.plan.sourceIndex<0||
    (size_t)follow.plan.sourceIndex>=sizeof player_models/sizeof *player_models)return out;
 const MosFollowSlot *src=follow_slot(follow.plan.sourceIndex,follow.plan.sourceDetail,follow.part);
 if(!src||!src->count)return out;
 out.dialogue=mos_body_dialogue_open(follow);
 out.maxGapMicros=gap;
 /* Find the last continuous source region guaranteed to contain a tick.
    Several small disjoint islands do not make a single long region. */
 int end=0;
 for(int j=src->first+src->count-1;j>=src->first;j--){
  const MosFollowSpan *s=follow_spans+j;
  if(j==src->first+src->count-1||s->end!=s[1].start)end=s->end;
  if(end-s->start>=gap){out.lastWindow=end-gap;break;}
 }
 return out;
}
static MosBodyPose stream_adjust(const MosBodyStream *p,const MosBodyFrame *f,MosBodyPose pose){
 MosBodyPose none={0};
 const MosBodyDialogue *d=&p->dialogue;
 const MosBodyFollow *q=&d->follow;
 int t=f->source.timelineMicros;
 int repeat=t==d->sourceTime;
 int clamp=repeat||pose.timelineMicros<d->targetTime;
 if(!clamp&&(p->moved||(p->firstSprite&&p->firstSprite!=pose.sprite)))return pose;
 const MosPlayerModel *m=stage_player(&f->visible);
 if(!m)return none;
 const MosFollowSlot *slot=follow_slot((int)(m-player_models),pose.detail,pose.part);
 if(!slot||slot->extra)return none;
 int pick=-1;
 if(clamp){
  /* Repeat, or an earlier adjustment was ahead of the normal clock. */
  const MosFollowSpan *prev=body_span(slot,d->targetTime,0);
  if(!prev)return none;
  if(pose.timelineMicros==d->targetTime)return pose;
  pick=prev->elapsed+d->targetTime-prev->start;
 }else{
  int before=-1,after=-1;
  for(int j=slot->first;j<slot->first+slot->count;j++){
   const MosFollowSpan *s=follow_spans+j;
   if(s->end-s->start<1000000/60||body_keys[s->key].sprite==pose.sprite||
      s->start<=d->targetTime)continue;
   if(s->start>pose.timelineMicros){after=j;break;}
   before=j;
  }
  /* On a late first observation, keep room for the final pose. Once
     confirmed, never rewind to a pose that is already behind us. */
  /* A skipped A-B-A must spend its last unconfirmed B now, before
     committing the returning A. Otherwise the cursor cannot go back. */
  if(after>=0&&(!p->firstSprite||t<p->lastWindow))return pose;
  int j=before;
  if(after>=0&&(before<0||follow_spans[after].start-pose.timelineMicros<
                          pose.timelineMicros-follow_spans[before].end))j=after;
  if(j<0)return pose;
  const MosFollowSpan *s=follow_spans+j;
  pick=s->elapsed+(s->end-s->start)/2;
 }
 return target_at_elapsed(NULL,q,f->visible,f->count,pick,slot->total);
}
MosBodyPose mos_body_stream_at(const MosBodyStream *p,const MosBodyFrame *f){
 MosBodyPose none={0};
 if(!p||!f||!p->maxGapMicros)return none;
 const MosBodyDialogue *d=&p->dialogue;
 const MosBodyFollow *q=&d->follow;
 int t=f->source.timelineMicros;
 if(t<d->sourceTime)return none;
 MosBodyPose pose=mos_body_follow_at(q,f->from,f->visible,f->source,f->count,f->attacks,f->bound);
 if(!pose.sprite)return none;
 return stream_adjust(p,f,pose);
}
int mos_body_stream_confirm(const MosBodyStream *p,const MosBodyFrame *f){
 return p&&f&&confirm_pose(mos_body_stream_at(p,f),&p->dialogue.follow,
                           f->visible,f->source,f->count,f->rendered);
}
static uint64_t stream_commit(MosBodyStream *p,const MosBodyFrame *f){
 if(f->source.timelineMicros<=p->dialogue.sourceTime)return 0;
 if(!p->firstSprite)p->firstSprite=f->rendered.sprite;
 else if(f->rendered.sprite!=p->firstSprite)p->moved=1;
 return collect_visible_lines(&p->dialogue,f);
}
uint64_t mos_body_stream_update(MosBodyStream *p,const MosBodyFrame *f){
 if(!p||!f||f->source.timelineMicros<=p->dialogue.sourceTime||!mos_body_stream_confirm(p,f))return 0;
 return stream_commit(p,f);
}
MosControllerLine mos_body_stream_line(const MosBodyStream *p,const MosBodyFrame *f,int slot){
 MosFormEvent e;
 if(!mos_body_stream_confirm(p,f)||!current_marker(&p->dialogue,f,slot,&e))return (MosControllerLine){0};
 return mos_form_marker(&p->dialogue.lines,f->visible,e);
}
unsigned mos_body_stream_delivered(MosBodyStream *p,const MosBodyFrame *f,int slot,
                                   MosControllerLine line,unsigned confirmed){
 MosFormEvent e;
 if(!mos_body_stream_confirm(p,f)||!current_marker(&p->dialogue,f,slot,&e))return 0;
 return mos_form_delivered(&p->dialogue.lines,f->visible,e,line,confirmed);
}
