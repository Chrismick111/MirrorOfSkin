/* Exercise actual plan selection. The display grid, binding and frame
   readback are simulated from observed resource keys. */
#define main run_follow_suite
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
static MosBodyObservation source_at(const MosFollowSlot *src,const MosFollowSpan *span,int t,int form){
 int i=src->model,x=src->extra==1;
 const MosBodyWindow *w=(x?origin_windows:body_windows)+span->window;
 const MosBodyKey *key=(x?origin_keys:body_keys)+span->key;
 int rate=x?origin_half_rates[span->window]:2;
 MosBodyObservation s=observed((x?origin_models:body_models)+i,player_models+i,w,key,
   w->offset+(int)((int64_t)(t-w->start)*rate/2));
 assert(s.timelineMicros==t);s.clip.displayedRank=form;
 return s;
}
typedef struct {
 int gap,phase,steps[6];
 int reference,corrected,miss,regressed,zero,single,replay,frames,invalid,voice,bubble,adjusted;
} Trial;
static Trial trials[]={
 {41667,35672,{41667,16667,23944,32442,11023,39600}},
 {33334,11000,{8333,21128,33334,12000,33333,17292}},
 {16667,15044,{16667,9029,7794,16667,16005,11120}},
 {50000,0,{16667,16666,50000,20834,33334,9030}}
};
static const MosFollowSlot *lookup[LEN(player_models)][128][32];
static int first_error;
static void examine(Trial *test,MosBodyFollow plan,const MosFollowSlot *src,MosBodyFrame f,int k){
 const MosFollowSlot *dst=lookup[k][plan.plan.chosen.skill.set.detail][plan.target];
 assert(dst&&!dst->extra);
 int tick=0,t=test->phase,n=0,changed=0;
 int64_t first=0;
 /* An independent reference for every pairing. Replay all stationary
    pairings plus moving selections that may lose their first or last pose. */
 int instants[2048],indexes[2048],natural[2048];
 for(int j=src->first;j<src->first+src->count;j++){
  const MosFollowSpan *s=follow_spans+j;
  for(;t<s->end;t+=test->steps[tick++%6]){
   if(t<s->start)continue;
   int u=(int)((int64_t)(s->elapsed+t-s->start)*dst->total/src->total);
   int h=dst->first;while(h+1<dst->first+dst->count&&follow_spans[h+1].elapsed<=u)h++;
   const MosFollowSpan *q=follow_spans+h;
   int64_t img=body_keys[q->key].sprite;
   if(first&&first!=img)changed=1;
   if(!first)first=img;
   assert(n<2048);
   instants[n]=t;indexes[n]=j;natural[n]=q->start+u-q->elapsed;n++;
  }
 }
 if(!n){test->zero++;return;}
 if(n==1)test->single++;
 if(changed)test->reference++;
 int later=0;
 for(int j=dst->first;j<dst->first+dst->count;j++){
  const MosFollowSpan *h=follow_spans+j;
  if(h->start>natural[0]&&h->end-h->start>=16666&&body_keys[h->key].sprite!=first)later++;
 }
 if(changed&&later&&n>4&&(src->model+k*31+src->part)%157!=0)return;
 test->replay++;
 MosBodyStream stream=mos_body_stream_open(plan,test->gap);
 assert(stream.dialogue.follow.playback);
 int region=-1,end=-1,expected=0;
 for(int j=src->first;j<src->first+src->count;j++){
  const MosFollowSpan *s=follow_spans+j;
  if(s->start!=end)region=s->start;
  end=s->end;
  if(end-region>=test->gap)expected=end-test->gap;
 }
 assert(stream.lastWindow==expected);
 int last=-1,adjust=0;
 int64_t seen=0;
 int motion=0;
 for(int z=0;z<n;z++){
  f.source=source_at(src,follow_spans+indexes[z],instants[z],f.from.form);
  MosBodyPose pose=mos_body_stream_at(&stream,&f);
  assert(pose.sprite&&pose.timelineMicros>=last);
  last=pose.timelineMicros;
  if(!z&&later)assert(last==natural[0]);
  if(!seen)seen=pose.sprite;
  motion|=seen!=pose.sprite;
  adjust|=last!=natural[z];
  f.rendered=render(pose,f.visible.form);
  if(z==0||last!=natural[z]){
   MosBodyStream copy=stream;
   MosBodyFrame bad=f;bad.rendered.sprite^=1;
   assert(!mos_body_stream_confirm(&stream,&bad)&&!mos_body_stream_update(&stream,&bad));
   bad=f;bad.visible.live.wearer++;assert(!mos_body_stream_at(&stream,&bad).sprite);
   bad=f;bad.visible.form++;assert(!mos_body_stream_at(&stream,&bad).sprite);
   bad=f;bad.source.clip.playback++;assert(!mos_body_stream_at(&stream,&bad).sprite);
   bad=f;bad.bound=0;
   if(!plan.plan.requiredBindings)bad.source.boundAnimator=0;
   assert(!mos_body_stream_at(&stream,&bad).sprite);
   assert(stream.dialogue.sourceTime==copy.dialogue.sourceTime&&stream.firstSprite==copy.firstSprite&&stream.moved==copy.moved);
   bad=f;bad.from.live.phase++;assert(!mos_body_stream_at(&stream,&bad).sprite);
   bad=f;bad.source.timelineMicros=follow_spans[src->first+src->count-1].end;
   assert(!mos_body_stream_at(&stream,&bad).sprite);
   test->invalid+=7;
  }
  uint64_t due=mos_body_stream_update(&stream,&f);
  assert(stream.dialogue.targetTime==last&&stream.dialogue.sourceTime==instants[z]&&stream.moved==motion);
  assert(mos_body_stream_confirm(&stream,&f)&&!mos_body_stream_update(&stream,&f));
  test->frames++;
  for(int slot=0;due;slot++,due>>=1){
   if(!(due&1))continue;
   MosControllerLine l=mos_body_stream_line(&stream,&f,slot);
   assert(l.key&&l.available);
   MosBodyFrame stale=f;stale.rendered.clip.live.phase++;
   assert(!mos_body_stream_delivered(&stream,&stale,slot,l,3));
   assert(!mos_body_stream_delivered(&stream,&f,slot,l,0));
   unsigned a=mos_body_stream_delivered(&stream,&f,slot,l,MOS_AUDIO);
   unsigned b=mos_body_stream_delivered(&stream,&f,slot,l,3);
   assert((a|b)==l.available&&!(b&MOS_AUDIO)&&!mos_body_stream_delivered(&stream,&f,slot,l,3));
   test->voice+=!!a;test->bubble+=!!b;
  }
 }
 if(n>=2){
  f.source=source_at(src,follow_spans+indexes[0],instants[0],f.from.form);
  assert(!mos_body_stream_at(&stream,&f).sprite);
  if(!motion){
   if(changed)test->regressed++;
   test->miss++;
   if(first_error++<10)printf("miss gap=%d source=%d target=%d n=%d lastWindow=%d first=%d end=%d\n",
     test->gap,(int)(src-follow_slots),(int)(dst-follow_slots),n,stream.lastWindow,instants[0],instants[n-1]);
  }else if(!changed)test->corrected++;
 }
 test->adjusted+=adjust;
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 int runs=0;
 for(int z=0;z<(int)LEN(follow_slots);z++){
  const MosFollowSlot *r=follow_slots+z;
  lookup[r->model][r->detail][r->part]=r;
 }
 for(size_t z=0;z<LEN(follow_slots);z++){
  const MosFollowSlot *src=follow_slots+z;
  int i=src->model,d=src->detail;
  const MosPlayerModel *p=player_models+i;
  int fourth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!fourth&&(d<7||d>9))continue;
  const MosFollowSpan *s=follow_spans+src->first;
  MosStage from={owner,0,-1,fourth?3:p->form};strcpy(from.identity,p->identity);
  MosBodyObservation source=source_at(src,s,s->start,from.form);
  for(size_t k=0;k<LEN(player_models);k++){
   const MosPlayerModel *q=player_models+k;
   const MosBodyModel *model=body_models+k;
   MosStage to={owner,1,-1,q->form};strcpy(to.identity,q->identity);
   int counts[128]={0};uint32_t mask[128]={0};
   for(int j=q->offset;j<q->offset+q->count;j++){
    const MosPlayerGroup *g=player_groups+j;
    counts[g->detail]=g->count;mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
   }
   for(;to.form<=(!strcmp(q->identity,"11115")?3:q->form);to.form++){
    MosBodyFollow plan=mos_body_follow_open(from,to,source,src->part,group(p,d)->count,
      counts,mask,NULL,model->digest,model->shared,mask);
    assert(plan.playback);
    if(!runs){
     assert(!mos_body_stream_open(plan,0).dialogue.follow.playback);
     assert(!mos_body_stream_open(plan,1000001).dialogue.follow.playback);
    }
    int dest=plan.plan.chosen.skill.set.detail;
    MosBodyFrame frame={from,to,source,{0},counts[dest],mask[dest],mask[dest]};
    for(int test=0;test<(int)LEN(trials);test++)examine(trials+test,plan,src,frame,(int)k);
    runs++;
   }
  }
 }

 assert(runs==322192);
 for(int j=0;j<(int)LEN(trials);j++){
  Trial r=trials[j];
  printf("gap=%d pairs=%d reference_moved=%d zero=%d single=%d full_replays=%d frames=%d adjusted=%d rescued=%d missed=%d regressed=%d invalid=%d audio=%d bubble=%d\n",
    r.gap,runs,r.reference,r.zero,r.single,r.replay,r.frames,r.adjusted,r.corrected,r.miss,r.regressed,r.invalid,r.voice,r.bubble);
  assert(r.reference+r.zero+r.single+r.corrected+r.miss-r.regressed==runs);
 }
 return first_error!=0;
}
