/* Exercise actual plan selection. The display grid, binding and frame
   readback are simulated from observed resource keys. */
#define main run_follow_suite
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
typedef struct {int hz,phase,changed,shortCount,stable,frames,voices,bubbles;} Check;
static Check cases[]={{60,0},{60,8333},{30,0},{120,0}};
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
static void examine(Check *test,MosBodyFollow plan,const MosFollowSlot *src,MosBodyFrame f){
 MosBodyPresentation schedule=mos_body_schedule(plan,test->hz,test->phase);
 assert(schedule.dialogue.follow.playback==plan.playback);
 if(schedule.insufficient){test->shortCount++;return;}
 if(!schedule.adjusted){test->stable++;return;}
 test->changed++;
 int64_t previous=0,original=0;int changed=0,last=-1,count=0;
 int end=follow_spans[src->first+src->count-1].end;
 for(int tick=0;;tick++){
  int instant=(int)((int64_t)tick*1000000/test->hz)+test->phase;
  if(instant>=end)break;
  const MosFollowSpan *s=NULL;
  for(int j=src->first;j<src->first+src->count;j++){
   const MosFollowSpan *h=follow_spans+j;
   if(h->start<=instant&&instant<h->end){s=h;break;}
  }
  if(!s)continue;
  f.source=source_at(src,s,instant,f.from.form);
  MosBodyPose old=mos_body_follow_at(&plan,f.from,f.visible,f.source,f.count,f.attacks,f.bound);
  assert(old.sprite&&(!original||original==old.sprite));original=old.sprite;
  MosBodyPose pose=mos_body_present_at(&schedule,&f);
  assert(pose.sprite&&pose.timelineMicros>=last);
  if(previous&&previous!=pose.sprite)changed++;
  previous=pose.sprite;last=pose.timelineMicros;count++;
  f.rendered=render(pose,f.visible.form);
  assert(mos_body_present_confirm(&schedule,&f));
  MosBodyFrame bad=f;bad.rendered.timelineMicros++;
  assert(!mos_body_present_confirm(&schedule,&bad)&&!mos_body_present_update(&schedule,&bad));
  bad=f;bad.source.clip.live.wearer++;assert(!mos_body_present_at(&schedule,&bad).sprite);
  bad=f;bad.visible.form++;assert(!mos_body_present_at(&schedule,&bad).sprite);
  bad=f;bad.source.clip.playback++;assert(!mos_body_present_confirm(&schedule,&bad));
  MosBodyPresentation mismatch=schedule;mismatch.targetDuration++;
  assert(!mos_body_present_at(&mismatch,&f).sprite);
  uint64_t due=mos_body_present_update(&schedule,&f);
  assert(!mos_body_present_update(&schedule,&f));
  for(int slot=0;due;slot++,due>>=1){
   if(!(due&1))continue;
   MosControllerLine l=mos_body_present_line(&schedule,&f,slot);
   assert(l.key&&l.available&MOS_AUDIO);
   assert(!mos_body_present_delivered(&schedule,&bad,slot,l,3));
   assert(!mos_body_present_delivered(&schedule,&f,slot,l,0));
   assert(mos_body_present_delivered(&schedule,&f,slot,l,MOS_AUDIO)==MOS_AUDIO);test->voices++;
   if(l.available&MOS_BUBBLE){
    assert(mos_body_present_delivered(&schedule,&f,slot,l,3)==MOS_BUBBLE);test->bubbles++;
   }
   assert(!mos_body_present_delivered(&schedule,&f,slot,l,3));
  }
 }
 assert(changed&&count>=2);test->frames+=count;
}
int main(void){
 int runs=0;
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
     assert(!mos_body_schedule(plan,0,0).dialogue.follow.playback);
     assert(!mos_body_schedule(plan,60,-1).dialogue.follow.playback);
     assert(!mos_body_schedule(plan,60,16667).dialogue.follow.playback);
    }
    int dest=plan.plan.chosen.skill.set.detail;
    MosBodyFrame frame={from,to,source,{0},counts[dest],mask[dest],mask[dest]};
    for(int test=0;test<(int)LEN(cases);test++)examine(cases+test,plan,src,frame);
    runs++;
   }
  }
 }
 for(int j=0;j<(int)LEN(cases);j++){
  Check r=cases[j];
  printf("hz=%d phase=%d pairs=%d unchanged_clock=%d corrected=%d insufficient=%d adjusted_frames=%d audio=%d bubble=%d\n",
   r.hz,r.phase,runs,r.stable,r.changed,r.shortCount,r.frames,r.voices,r.bubbles);
  assert(r.stable+r.changed+r.shortCount==runs&&r.changed&&r.frames&&r.voices);
 }
 assert(runs==322192&&cases[0].changed==871&&cases[0].shortCount==1040);
 return 0;
}
