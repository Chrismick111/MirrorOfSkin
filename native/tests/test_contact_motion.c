/* Inspect real offline track IDs against every player target. No game or audio. */
#define main other_follow
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,stamp,limit;int64_t asset,track,marker;} TestContact;
static const TestContact cases[]={
#include "player_contact_slots.inc"
};
static int chosen,holds,stills,negative,frames,audio,bubbles,hit,closed;
static MosContactFrame sample(const TestContact *r,int to){
 const MosPlayerModel *p=player_models+r->model,*q=player_models+to;
 const MosBodyModel *m=body_models+r->model;
 MosContactFrame f={0};MosBodyFrame *b=&f.frame;
 b->from=(MosStage){owner,0,-1,p->form};strcpy(b->from.identity,p->identity);
 b->visible=(MosStage){owner,1,-1,q->form};strcpy(b->visible.identity,q->identity);
 b->source.clip=(MosClipEvent){owner,50,p->model,group(p,r->detail)->names[r->part],r->detail,r->part,p->form};
 b->source.animator=b->source.boundAnimator=m->animator;
 b->source.renderer=m->renderer;b->source.timeline=r->asset;
 b->source.digest=m->digest;b->source.sharedDigest=m->shared;
 f.track=r->track;f.marker=r->marker;f.markerMicros=r->stamp;f.durationMicros=r->limit;f.visibleBody=1;
 return f;
}
static void verify(const TestContact *r,int to,int hz){
 const MosPlayerModel *q=player_models+to;
 const MosBodyModel *m=body_models+to;
 int counts[128]={0};uint32_t mask[128]={0};
 for(int i=q->offset;i<q->offset+q->count;i++){
  const MosPlayerGroup *g=player_groups+i;
  counts[g->detail]=g->count;
  mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
 }
 MosContactFrame f=sample(r,to);
 MosBodyFrame *b=&f.frame;
 int coins=group(player_models+r->model,r->detail)->count;
 assert(!mos_generic_attack(b->source.clip.timeline));
 assert(!mos_body_follow_open(b->from,b->visible,b->source,r->part,coins,counts,mask,NULL,m->digest,m->shared,mask).playback);
#define OPEN(x) mos_contact_open(&(x),r->part,coins,counts,mask,NULL,m->digest,m->shared,mask)
 MosContactPlay p=OPEN(f);
 if(!p.dialogue.follow.playback){
  if(to!=r->model)printf("retained %d %d -> %d\n",r->model,r->part,to);
  holds++;return;
 }
 assert(to!=r->model);chosen++;
 MosContactFrame late=f;late.frame.source.timelineMicros=r->stamp;
 assert(!OPEN(late).dialogue.follow.playback);
 late=f;late.durationMicros--;
 assert(!OPEN(late).dialogue.follow.playback);
 int d=p.dialogue.follow.plan.chosen.skill.set.detail;
 if(hz==30)printf("map %d %d %d %d %d %d\n",r->model,r->part,r->limit,to,d,p.dialogue.follow.target);
 b->count=counts[d];b->attacks=b->bound=mask[d];
 if(p.cutMicros){
  assert(p.cutMicros>=41667&&r->limit-p.cutMicros>=41667);
  b->source.timelineMicros=p.cutMicros-1;
  MosBodyPose prior=mos_contact_at(&p,&f);
  b->source.timelineMicros=p.cutMicros;
  MosBodyPose next=mos_contact_at(&p,&f);
  assert(prior.sprite&&next.sprite&&prior.sprite!=next.sprite);
  if(hz==30)printf("cut %d %d %d %d %d %d\n",r->model,r->part,to,p.cutMicros,p.keyMicros,p.bodyDuration);
  for(int rate=24;rate<=30;rate+=6){
   int step=(1000000+rate-1)/rate;
   for(int phase=0;phase<step;phase++){
    b->source.timelineMicros=phase;
    assert(mos_contact_at(&p,&f).sprite==prior.sprite);
    int k=(int)(((int64_t)(r->limit-phase)*rate-1)/1000000);
    b->source.timelineMicros=phase+k*1000000/rate;
    assert(mos_contact_at(&p,&f).sprite==next.sprite);
   }
  }
  b->source.timelineMicros=0;
 }
 int64_t first=0;int changes=0;
 for(int frame=0;;frame++){
  int t=frame*1000000/hz;if(t>=r->limit)break;
  b->source.timelineMicros=t;
  MosBodyPose x=mos_contact_at(&p,&f);
  assert(x.sprite&&mos_generic_attack(x.timelineName)&&!strcmp(x.model,q->model));
  if(!first)first=x.sprite;
  changes+=x.sprite!=first;
  b->rendered=render(x,q->form);
  assert(mos_contact_confirm(&p,&f));frames++;
  uint64_t due=mos_contact_update(&p,&f);
  assert(!mos_contact_update(&p,&f));
  for(int k=0;due;k++,due>>=1){
   if(!(due&1))continue;
   MosControllerLine l=mos_contact_line(&p,&f,k);assert(l.key&&l.row);
   MosContactFrame stale=f;stale.frame.visible.live.phase++;
   assert(!mos_contact_delivered(&p,&stale,k,l,3));
   assert(!mos_contact_delivered(&p,&f,k,l,0));
   unsigned ok=mos_contact_delivered(&p,&f,k,l,3);
   assert(ok&&ok==l.available&&!mos_contact_delivered(&p,&f,k,l,3));
   audio+=!!(ok&MOS_AUDIO);bubbles+=!!(ok&MOS_BUBBLE);
  }
 }
 if(!changes){stills++;printf("static hz=%d %d/%d -> %d\n",hz,r->model,r->part,to);}
 b->source.timelineMicros=r->stamp;
 MosBodyPose x=mos_contact_at(&p,&f);assert(x.sprite);hit++;
 b->rendered=render(x,q->form);
 assert(mos_contact_confirm(&p,&f));
#define INVALIDATE(field) do{MosContactFrame bad=f;field;assert(!mos_contact_confirm(&p,&bad));assert(!mos_contact_update(&p,&bad));negative++;}while(0)
 INVALIDATE(bad.frame.source.timeline++);INVALIDATE(bad.frame.source.clip.playback++);
 INVALIDATE(bad.frame.source.boundAnimator=0);INVALIDATE(bad.frame.source.digest="stale");
 INVALIDATE(bad.frame.source.sharedDigest="wrong");INVALIDATE(bad.frame.source.clip.timeline="Idle");
 INVALIDATE(bad.frame.visible.form++);INVALIDATE(bad.frame.source.clip.live.phase++);
 INVALIDATE(bad.frame.visible.live.wearer++);INVALIDATE(bad.frame.from.presented++);
 INVALIDATE(bad.frame.rendered.sprite++);INVALIDATE(bad.frame.rendered.boundAnimator=0);
 INVALIDATE(bad.frame.rendered.timeline++);INVALIDATE(bad.frame.rendered.track++);
 INVALIDATE(bad.marker++);INVALIDATE(bad.track++);INVALIDATE(bad.markerMicros++);
 INVALIDATE(bad.visibleBody=0);INVALIDATE(bad.durationMicros++);INVALIDATE(bad.frame.attacks=0);
 b->source.timelineMicros=r->limit;
 assert(!mos_contact_at(&p,&f).sprite&&!OPEN(f).dialogue.follow.playback);closed++;
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 assert(!mos_contact_at(NULL,NULL).sprite);
 for(size_t i=0;i<LEN(cases);i++){
  int last=chosen;
  for(int hz=30;hz<=60;hz+=30)for(int t=0;t<(int)LEN(player_models);t++)verify(cases+i,t,hz);
  printf("source=%s part=%d accepted=%d\n",player_models[cases[i].model].model,cases[i].part,chosen-last);
 }
 printf("accepted=%d retained=%d static=%d frames=%d contact=%d closed=%d rejected=%d audio=%d bubble=%d\n",
         chosen,holds,stills,frames,hit,closed,negative,audio,bubbles);
 return !chosen||!audio||!bubbles||stills||chosen!=hit||hit!=closed;
}
