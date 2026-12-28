/* Original timeline metadata. Display and response are offline simulations. */
#define main previous_body_tests
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,stamp,limit;int64_t asset,track,marker;int duration;} Short;
static const Short cases[]={
#include "short_contacts.inc"
};
static const struct {const char *name;int index;} aliases[]={
#include "player_form_aliases.inc"
};
static const struct {int model,detail;} omitted[]={
#include "standalone_sparse.inc"
};
static int adjusted;
static int selected,same,other,staticPose,visible,heard,readable,negative,calls,ended,signal;
static int contactGaps[][7]={{41667,16667,23944,32442,11023,39600,35672},{33334,8333,21128,12000,33333,17292,11000},
 {16667,9029,7794,16667,16005,11120,15044},{50000,16667,16666,20834,33334,9030,0}};
static void check(const Short *r,int target,int rank,const char *alias,int mode){
 const MosPlayerModel *a=player_models+r->model,*b=player_models+target;
 const MosBodyModel *src=body_models+r->model,*dst=body_models+target;
 MosContactFrame item={0};
 MosBodyFrame *f=&item.frame;
 f->from=(MosStage){owner,0,-1,a->form};strcpy(f->from.identity,a->identity);
 f->visible=(MosStage){owner,1,-1,rank};strcpy(f->visible.identity,alias?alias:b->identity);
 const MosPlayerGroup *g=group(a,r->detail);
 f->source.clip=(MosClipEvent){owner,51,a->model,g->names[r->part],r->detail,r->part,a->form};
 f->source.animator=f->source.boundAnimator=src->animator;f->source.renderer=src->renderer;
 f->source.timeline=r->asset;f->source.digest=src->digest;f->source.sharedDigest=src->shared;
 item.markerMicros=r->stamp;item.durationMicros=r->duration;item.visibleBody=1;
 item.marker=r->marker;item.track=r->track;
 int counts[128]={0};uint32_t masks[128]={0};
 for(int j=b->offset;j<b->offset+b->count;j++){
  const MosPlayerGroup *v=player_groups+j;counts[v->detail]=v->count;masks[v->detail]=v->attacks;
 }
 if(alias)for(int j=0;omitted[j].model>=0;j++)if(omitted[j].model==target){
  int d=omitted[j].detail;counts[d]=0;masks[d]=0;
 }
#define OPEN(X) mos_contact_open(&(X),r->part,g->count,counts,masks,NULL,dst->digest,dst->shared,masks)
 MosContactPlay p=OPEN(item);
 calls++;
#ifdef BEFORE
 assert(!p.dialogue.follow.playback);
#else
 if(target==r->model){assert(!p.dialogue.follow.playback);same++;return;}
 if(!p.dialogue.follow.playback){
  if(!mode)printf("declined %d %d %d -> %d/%d direct=%d\n",r->model,r->detail,r->part,target,rank,!!alias);
  other++;return;
 }
 selected++;adjusted+=!!p.cutMicros;
 int d=p.dialogue.follow.plan.chosen.skill.set.detail;
 f->count=counts[d];f->attacks=f->bound=masks[d];
 MosContactFrame bad;
#define INVALID(x) do{bad=item;x;assert(!OPEN(bad).dialogue.follow.playback&&!mos_contact_at(&p,&bad).sprite);negative++;}while(0)
 INVALID(bad.visibleBody=0);INVALID(bad.marker++);INVALID(bad.track++);INVALID(bad.durationMicros++);
 INVALID(bad.frame.source.timeline++);INVALID(bad.frame.source.digest="wrong");INVALID(bad.markerMicros++);
 INVALID(bad.frame.source.clip.timeline="Idle");INVALID(bad.frame.source.boundAnimator++);
 INVALID(bad.frame.source.clip.live.action++);INVALID(bad.frame.source.renderer++);
 bad=item;bad.frame.source.timelineMicros++;
 assert(!OPEN(bad).dialogue.follow.playback);
 bad=item;bad.frame.source.timelineMicros=r->stamp;
 assert(mos_contact_at(&p,&bad).sprite);signal++;
 int tick=0,change=0,prev=-1;
 int64_t first=0;
 for(int t=contactGaps[mode][6];t<r->limit;t+=contactGaps[mode][tick++%6]){
  f->source.timelineMicros=t;
  MosBodyPose x=mos_contact_at(&p,&item);
  assert(x.sprite&&x.timelineMicros>=prev&&mos_generic_attack(x.timelineName)&&!strcmp(x.model,b->model));
  prev=x.timelineMicros;
  if(!first)first=x.sprite;
  if(first!=x.sprite)change=1;
  f->rendered=render(x,rank);f->rendered.clip.playback=51;
  assert(mos_contact_confirm(&p,&item));visible++;
  bad=item;bad.frame.rendered.sprite++;assert(!mos_contact_update(&p,&bad));
  bad=item;bad.frame.visible.live.appearanceGeneration++;assert(!mos_contact_at(&p,&bad).sprite);
  bad=item;bad.frame.source.clip.playback++;assert(!mos_contact_at(&p,&bad).sprite);
  uint64_t due=mos_contact_update(&p,&item);
  assert(!mos_contact_update(&p,&item));
  if(t){bad=item;bad.frame.source.timelineMicros--;assert(!mos_contact_at(&p,&bad).sprite);}
  for(int slot=0;due;due>>=1,slot++)if(due&1){
   MosControllerLine line=mos_contact_line(&p,&item,slot);
   assert(line.key&&line.available);
   bad=item;bad.frame.visible.live.wearer++;assert(!mos_contact_delivered(&p,&bad,slot,line,3));
   assert(!mos_contact_delivered(&p,&item,slot,line,5));
   unsigned sound=mos_contact_delivered(&p,&item,slot,line,1);
   unsigned bubble=mos_contact_delivered(&p,&item,slot,line,2);
   assert((sound|bubble)==line.available&&!mos_contact_delivered(&p,&item,slot,line,3));
   heard+=!!sound;readable+=!!bubble;
  }
 }
 if(!change){if(staticPose<8)printf("still %d -> %d /%d clock %d\n",r->model,target,rank,mode);staticPose++;}
 f->source.timelineMicros=r->limit;
 assert(!mos_contact_at(&p,&item).sprite&&!mos_contact_update(&p,&item));ended++;
#endif
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(int k=0;k<(int)LEN(cases);k++){
  int prior=selected;
  for(int j=0;j<(int)LEN(player_models);j++)for(int z=0;z<4;z++){
   const MosPlayerModel *b=player_models+j;
   for(int a=b->form;a<=(!strcmp(b->identity,"11115")?3:b->form);a++)check(cases+k,j,a,NULL,z);
   for(int a=0;a<(int)LEN(aliases);a++)if(aliases[a].index==j)check(cases+k,j,0,aliases[a].name,z);
  }
  printf("source=%d d=%d part=%d selected=%d\n",cases[k].model,cases[k].detail,cases[k].part,selected-prior);
 }
 printf("adjusted=%d\n",adjusted);
 printf("cases=%d selected=%d original=%d other=%d stationary=%d pictures=%d onset=%d stop=%d rejected=%d voice=%d bubble=%d\n",
        calls,selected,same,other,staticPose,visible,signal,ended,negative,heard,readable);
 assert(calls==(int)LEN(cases)*216*4);
#ifndef BEFORE
 assert(!other&&!staticPose&&selected&&ended==selected&&signal==selected&&heard&&readable&&negative);
#endif
 return 0;
}
