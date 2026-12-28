/* Opt-in per playback. All saved content pointers belong to static tables.
   Never execute the other director, advance gameplay or synthesize an ACK. */
MosBodyDialogue mos_body_dialogue_open(MosBodyFollow follow){
 MosBodyDialogue p={0};
 p.follow=follow;
 p.sourceTime=p.targetTime=-1;
 return p;
}
static int dialogue_picture(const MosBodyPresentation *clock,const MosBodyDialogue *p,const MosBodyFrame *f){
 return p&&f&&confirm_clock(clock,&p->follow,f->from,f->visible,f->source,
                                       f->count,f->attacks,f->bound,f->rendered);
}
static int current_marker(const MosBodyDialogue *p,const MosBodyFrame *f,int slot,MosFormEvent *e){
 if(!p||!f||slot<0||slot>=64||!(p->due&(UINT64_C(1)<<slot))||
    f->source.timelineMicros!=p->sourceTime||f->rendered.timelineMicros!=p->targetTime||
    !p->lines.first)return 0;
 const MosFormCue *first=p->lines.first;
 for(const MosFormCue *r=first;r<form_cues+sizeof form_cues/sizeof *form_cues;r++){
  if(r!=first&&!r->slot)break;
  if(r->slot!=slot)continue;
  *e=(MosFormEvent){f->rendered.clip,f->rendered.digest,r->key,r->startMicros};
  memcpy(e->guid,r->guid,sizeof e->guid);
  return 1;
 }
 return 0;
}
static int dialogue_marker(const MosBodyPresentation *clock,const MosBodyDialogue *p,const MosBodyFrame *f,int slot,MosFormEvent *e){
 return dialogue_picture(clock,p,f)&&current_marker(p,f,slot,e);
}
static uint64_t collect_visible_lines(MosBodyDialogue *p,const MosBodyFrame *f){
 int src=f->source.timelineMicros,now=f->rendered.timelineMicros;
 if(src<=p->sourceTime||now<p->targetTime)return 0;
 if(p->sourceTime<0)p->lines=mos_form_open(f->visible,f->rendered.clip,f->rendered.digest);
 int previous=p->targetTime;
 p->sourceTime=src;p->targetTime=now;p->due=0;
 const MosFormCue *first=p->lines.first;
 if(!first||previous==now||!same_segment(first,f->visible,f->rendered.clip,f->rendered.digest))return 0;
 const MosPlayerModel *actor=player_model(f->rendered.clip.look,f->visible.form);
 if(!actor)return 0;
 const MosFollowSlot *part=follow_slot((int)(actor-player_models),first->detail,first->part);
 const MosFollowSpan *span=body_span(part,now,0);
 if(!span||part->extra)return 0;
 /* Do not fire pre-roll, cues in missing body spans or a backlog from a
    prior cut. On initial presentation admit only this actual sprite span. */
 int earliest=span->start;
 if(previous>=0){
  while(span>follow_spans+part->first&&span->start>previous&&span[-1].end==span->start){
   --span;earliest=span->start;
  }
 }
 for(const MosFormCue *r=first;r<form_cues+sizeof form_cues/sizeof *form_cues;r++){
  if(r!=first&&!r->slot)break;
  if(r->slot>=0&&r->slot<64&&r->startMicros>=earliest&&r->startMicros>previous&&r->startMicros<=now)
   p->due|=UINT64_C(1)<<r->slot;
 }
 return p->due;
}
static uint64_t dialogue_update(const MosBodyPresentation *clock,MosBodyDialogue *p,const MosBodyFrame *f){
 return dialogue_picture(clock,p,f)?collect_visible_lines(p,f):0;
}
static MosControllerLine dialogue_line(const MosBodyPresentation *clock,const MosBodyDialogue *p,const MosBodyFrame *f,int slot){
 MosFormEvent e;
 if(!dialogue_marker(clock,p,f,slot,&e))return (MosControllerLine){0};
 return mos_form_marker(&p->lines,f->visible,e);
}
static unsigned dialogue_delivered(const MosBodyPresentation *clock,MosBodyDialogue *p,const MosBodyFrame *f,int slot,
                                     MosControllerLine line,unsigned confirmed){
 MosFormEvent e;
 if(!dialogue_marker(clock,p,f,slot,&e))return 0;
 return mos_form_delivered(&p->lines,f->visible,e,line,confirmed);
}
uint64_t mos_body_dialogue_update(MosBodyDialogue *p,const MosBodyFrame *f){
 return dialogue_update(NULL,p,f);
}
uint64_t mos_body_present_update(MosBodyPresentation *p,const MosBodyFrame *f){
 if(!p)return 0;
 return dialogue_update(p,&p->dialogue,f);
}
MosControllerLine mos_body_dialogue_line(const MosBodyDialogue *p,const MosBodyFrame *f,int slot){
 return dialogue_line(NULL,p,f,slot);
}
MosControllerLine mos_body_present_line(const MosBodyPresentation *p,const MosBodyFrame *f,int slot){
 if(!p)return (MosControllerLine){0};
 return dialogue_line(p,&p->dialogue,f,slot);
}
unsigned mos_body_dialogue_delivered(MosBodyDialogue *p,const MosBodyFrame *f,int slot,MosControllerLine line,unsigned confirmed){
 return dialogue_delivered(NULL,p,f,slot,line,confirmed);
}
unsigned mos_body_present_delivered(MosBodyPresentation *p,const MosBodyFrame *f,int slot,MosControllerLine line,unsigned confirmed){
 if(!p)return 0;
 return dialogue_delivered(p,&p->dialogue,f,slot,line,confirmed);
}
