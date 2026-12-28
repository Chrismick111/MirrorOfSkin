/* Cadence-specific presentation, computed once per segment. Preserve
   the normal clock if even one visible change would already be sampled. */
static int body_scale(int elapsed,int total,int duration){
 return (int)((int64_t)elapsed*duration/total);
}
static int scheduled_time(const MosBodyPresentation *p,int elapsed,int total,int duration){
 if(!p||!p->adjusted)return body_scale(elapsed,total,duration);
 if(p->sourceDuration!=total||p->targetDuration!=duration||
    p->first<0||p->first>=p->last||p->last>=total||p->begin<0||
    p->begin>=p->end||p->end>=duration)return -1;
 if(elapsed<p->first)return body_scale(elapsed,p->first,p->begin);
 if(elapsed<p->last)return p->begin+body_scale(elapsed-p->first,p->last-p->first,p->end-p->begin);
 return p->end+body_scale(elapsed-p->last,total-p->last,duration-p->end);
}
MosBodyPresentation mos_body_schedule(MosBodyFollow follow,int hz,int phaseMicros){
 MosBodyPresentation p={0};
 if(!follow.playback||hz<=0||hz>1000||phaseMicros<0||(int64_t)phaseMicros*hz>=1000000||
    follow.plan.sourceIndex<0||(size_t)follow.plan.sourceIndex>=sizeof player_models/sizeof *player_models)return p;
 const MosStageAttack *chosen=&follow.plan.chosen;
 if(!memchr(chosen->skill.model,0,sizeof chosen->skill.model))return p;
 const MosPlayerModel *model=player_model(chosen->skill.model,chosen->form);
 if(!model)return p;
 const MosFollowSlot *src=follow_slot(follow.plan.sourceIndex,follow.plan.sourceDetail,follow.part);
 const MosFollowSlot *dst=follow_slot((int)(model-player_models),chosen->skill.set.detail,follow.target);
 if(!src||!dst||dst->extra)return p;
 p.dialogue=mos_body_dialogue_open(follow);
 p.sourceDuration=src->total;p.targetDuration=dst->total;
 int64_t image=0;
 p.first=p.last=-1;
 for(int i=src->first;i<src->first+src->count;i++){
  const MosFollowSpan *s=follow_spans+i;
  int64_t lo=((int64_t)(s->start-phaseMicros)*hz+999999)/1000000;
  int64_t hi=((int64_t)(s->end-phaseMicros)*hz+999999)/1000000;
  for(int64_t frame=lo;frame<hi;frame++){
   int elapsed=s->elapsed+(int)(phaseMicros+frame*1000000/hz-s->start);
   int t=body_scale(elapsed,src->total,dst->total);
   const MosFollowSpan *sample=body_span(dst,t,1);
   if(!sample)return (MosBodyPresentation){0};
   int64_t id=body_keys[sample->key].sprite;
   if(!image){image=id;p.first=elapsed;p.begin=t;}
   if(id!=image)return p;
   p.last=elapsed;p.end=t;
  }
 }
 if(p.last<=p.first){p.insufficient=1;return p;}
 /* Pick a real, distinct held key, closest to either end of the observed
    range. Never use a one-microsecond tail as an alternate pose. */
 int before=-1,after=-1;
 for(int i=dst->first;i<dst->first+dst->count;i++){
  const MosFollowSpan *s=follow_spans+i;
  int width=s->end-s->start;
  if(width<1000000/60||body_keys[s->key].sprite==image)continue;
  int mid=s->elapsed+width/2;
  if(mid<p.begin)before=mid;
  if(mid>p.begin&&(after<0||llabs((int64_t)mid-p.end)<llabs((int64_t)after-p.end)))after=mid;
 }
 if(after>=0)p.end=after;
 else if(before>=0)p.begin=before;
 else return (MosBodyPresentation){0};
 p.adjusted=1;
 return p;
}
