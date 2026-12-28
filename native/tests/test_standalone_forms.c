/* Compare the same prefab selected directly vs as a numbered form.
   Only the test harness supplies frame observations and delivery ACKs. */
#include "branch_fixture.h"
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
typedef struct {
 const char *model,*identity,*digest,*timeline,*key;
 int detail,part,startMicros,slot,caption;
 uint32_t guid[4];
} MosFormCue;
#include "stock_form_cues.inc"
static const struct {const char *id;int model;} aliases[]={
#include "player_form_aliases.inc"
};
static int plans,draws,wrong,lines,bubbles,stale,branches,early,sources,streamed,slim,slimMiss;
static int switched,contacts,retained;
static const struct {int model,detail,part,stamp,limit;int64_t asset,track,marker;} contact[]={
#include "player_contact_slots.inc"
};
static const struct {int model,detail;} sparse[]={
#include "standalone_sparse.inc"
};
static int omitted(int model,int detail){
 for(size_t j=0;j<LEN(sparse);j++)if(sparse[j].model==model&&(detail<0||sparse[j].detail==detail))return 1;
 return 0;
}
static const char *alias_for(int n){
 for(size_t i=0;i<LEN(aliases);i++)if(aliases[i].model==n)return aliases[i].id;
 return NULL;
}
static MosStage as_stage(int k,int direct,int pos){
 const MosPlayerModel *q=player_models+k;
 MosStage s={owner,pos,-1,direct?0:q->form};
 strcpy(s.identity,direct?alias_for(k):q->identity);
 return s;
}
static void check_lines(int k){
 MosStage visible=as_stage(k,1,1),natural=as_stage(k,0,1);
 MosFormPlayback p={0};
 for(size_t i=0;i<LEN(form_cues);i++){
  const MosFormCue *r=form_cues+i;
  if(strcmp(r->identity,visible.identity))continue;
  MosFormEvent e={{owner,397,r->model,r->timeline,r->detail,r->part,0},r->digest,r->key,r->startMicros};
  memcpy(e.guid,r->guid,sizeof e.guid);
  if(!r->slot)p=mos_form_open(visible,e.clip,r->digest);
  MosControllerLine l=mos_form_marker(&p,visible,e);
  assert(l.row&&l.key&&!strcmp(l.key,r->key));
  MosStage bad=visible;bad.form=1;
  MosFormEvent alt=e;alt.clip.displayedRank=1;
  if(mos_form_open(bad,alt.clip,r->digest).first)wrong++;
  assert(!mos_form_delivered(&p,natural,alt,l,3));
  bad=visible;bad.live.appearanceGeneration++;alt=e;alt.clip.live=bad.live;
  assert(!mos_form_delivered(&p,bad,alt,l,3));
  visible.pending=0;
  unsigned a=mos_form_delivered(&p,visible,e,l,MOS_AUDIO);
  unsigned b=mos_form_delivered(&p,visible,e,l,3);
  assert(a==MOS_AUDIO&&(a|b)==l.available&&!(b&MOS_AUDIO)&&!mos_form_delivered(&p,visible,e,l,3));
  lines++;bubbles+=!!b;
 }
}
static void check_switch(int k){
 SrSgGroup g={1,2};
 strcpy(g.stage[0].identity,player_models[k].identity);
 strcpy(g.stage[1].identity,alias_for(k));
 g.stage[1].count=1;g.stage[1].cond[0]=(SrSgCondition){4,0,1,0};
 SrSgStatus x={0};x.nativeValid=x.nativeStage=1;
 MosStage base=mos_presented_stage(owner,&g,&x,g.stage[0].identity,0,-1);
 assert(base.presented==0&&base.pending==1);
 MosStage shown=mos_presented_stage(owner,&g,&x,g.stage[1].identity,0,base.presented);
 x.nativeStage=0;
 MosStage ending=mos_presented_stage(owner,&g,&x,g.stage[1].identity,0,shown.presented);
 assert(shown.presented==1&&ending.presented==1&&ending.pending==0);
 MosWearer w=owner;w.appearanceGeneration++;
 MosStage returned=mos_presented_stage(w,&g,&x,g.stage[0].identity,0,ending.presented);
 assert(returned.presented==0&&returned.pending==0);
 for(size_t i=0;i<LEN(form_cues);i++){
  const MosFormCue *r=form_cues+i;
  if(r->slot||strcmp(r->identity,shown.identity))continue;
  MosFormEvent e={{owner,111,r->model,r->timeline,r->detail,r->part,0},r->digest,r->key,r->startMicros};
  memcpy(e.guid,r->guid,sizeof e.guid);
  assert(!mos_form_open(base,e.clip,r->digest).first);
  MosFormPlayback play=mos_form_open(shown,e.clip,r->digest);
  MosControllerLine l=mos_form_marker(&play,shown,e);assert(l.key);
  assert(mos_form_delivered(&play,ending,e,l,MOS_AUDIO)==MOS_AUDIO);
  assert(!mos_form_delivered(&play,returned,e,l,3));
  MosStage again=mos_presented_stage(w,&g,&x,g.stage[1].identity,0,0);
  e.clip.live=w;
  assert(!mos_form_marker(&play,again,e).row);
  MosFormPlayback fresh=mos_form_open(again,e.clip,r->digest);
  assert(!mos_form_delivered(&fresh,again,e,l,3));
  assert(mos_form_marker(&fresh,again,e).available==l.available);
  switched++;return;
 }
 assert(0);
}
static void check_contacts(int k){
 int counts[128]={0};uint32_t mask[128]={0};
 const MosPlayerModel *dst=player_models+k;
 for(int j=dst->offset;j<dst->offset+dst->count;j++){
  const MosPlayerGroup *g=player_groups+j;
  counts[g->detail]=g->count;mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
 }
 for(size_t j=0;j<LEN(contact);j++){
  int i=contact[j].model,d=contact[j].detail,part=contact[j].part;
  const MosBodyModel *m=body_models+i,*target=body_models+k;
  const MosPlayerGroup *g=group(player_models+i,d);
  MosContactFrame f={0};MosBodyFrame *b=&f.frame;
  b->from=as_stage(i,alias_for(i)!=NULL,0);b->visible=as_stage(k,1,1);
  b->source.clip=(MosClipEvent){owner,50,m->model,g->names[part],d,part,b->from.form};
  b->source.animator=b->source.boundAnimator=m->animator;
  b->source.renderer=m->renderer;b->source.timeline=contact[j].asset;
  b->source.digest=m->digest;b->source.sharedDigest=m->shared;
  f.track=contact[j].track;f.marker=contact[j].marker;f.markerMicros=contact[j].stamp;
  f.durationMicros=contact[j].limit;f.visibleBody=1;
  MosContactPlay p=mos_contact_open(&f,part,g->count,counts,mask,NULL,target->digest,target->shared,mask);
  if(i==k){assert(!p.dialogue.follow.playback);retained++;continue;}
  assert(p.dialogue.follow.playback);
  int detail=p.dialogue.follow.plan.chosen.skill.set.detail;
  b->count=counts[detail];b->attacks=b->bound=mask[detail];b->source.timelineMicros=f.markerMicros;
  MosBodyPose pose=mos_contact_at(&p,&f);assert(pose.sprite);
  b->rendered=render(pose,0);assert(mos_contact_confirm(&p,&f));
  b->visible=as_stage(k,0,1);assert(!mos_contact_at(&p,&f).sprite);
  contacts++;
 }
}
static void check_branch(void){
 for(size_t j=0;j<LEN(branch_rows);j++){
  const MosBranchRow *b=branch_rows+j;
  if(!alias_for(b->model))continue;
  for(size_t i=0;i<LEN(branch_rows);i++){
   const MosBranchRow *a=branch_rows+i;
   MosBodyFrame f={stage(a,0),as_stage(b->model,1,1),frame(a,0),frame(b,0)};
   f.rendered.clip.displayedRank=0;
   MosBranchPlay p=mos_branch_open(&f);
   if(!p.playback)continue;
   assert(a->role==b->role&&a->detail==b->detail&&a->variant==b->variant&&a->part==b->part&&a->skill==b->skill);
   int shown=0;
   for(int t=0;t<end(a);t+=16667){
    f.source=frame(a,t);f.rendered=frame(b,(int)((int64_t)t*end(b)/end(a)));
    f.rendered.clip.displayedRank=0;shown+=mos_branch_confirm(&p,&f);
    uint64_t due=mos_branch_update(&p,&f);
    for(int h=0;due;h++,due>>=1)if(due&1){
     MosControllerLine l=mos_branch_line(&p,&f,h);assert(l.key);
     MosBodyFrame old=f;old.visible=stage(b,1);old.rendered.clip.displayedRank=old.visible.form;
     assert(!mos_branch_delivered(&p,&old,h,l,3));
     assert(mos_branch_delivered(&p,&f,h,l,3)==l.available);
     if(!strcmp(l.key,"battle_s3_11009_2_1"))early++;
    }
   }
   assert(shown);branches++;
  }
 }
}
static void check(int k,const MosFollowSlot *slot,int restricted){
 int i=slot->model,d=slot->detail;
 const MosPlayerModel *p=player_models+i,*q=player_models+k;
 const MosFollowSpan *span=follow_spans+slot->first;
 const MosBodyWindow *w=(slot->extra==1?origin_windows:body_windows)+span->window;
 const MosBodyKey *key=(slot->extra==1?origin_keys:body_keys)+span->key;
 int rate=slot->extra==1?origin_half_rates[span->window]:2;
 MosBodyObservation s=observed((slot->extra==1?origin_models:body_models)+i,p,w,key,
                w->offset+(int)((int64_t)(span->start-w->start)*rate/2));
 MosStage from=as_stage(i,0,0),to=as_stage(k,1,1),numeric=as_stage(k,0,1);
 if(d>=11)from.form=s.clip.displayedRank=3;
 int counts[128]={0};uint32_t mask[128]={0};
 for(int j=q->offset;j<q->offset+q->count;j++){
  const MosPlayerGroup *g=player_groups+j;
  if(restricted&&omitted(k,g->detail))continue;
  counts[g->detail]=g->count;
  mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
 }
 const MosBodyModel *m=body_models+k;
#define START(F,T,S,D) mos_body_follow_open(F,T,S,slot->part,group(p,d)->count,counts,mask,NULL,D,m->shared,mask)
 MosBodyFollow ref=START(from,numeric,s,m->digest);
 MosBodyFollow plan=START(from,to,s,m->digest);
 if(restricted){
  slim++;if(!plan.playback){slimMiss++;return;}
 }else{
  plans++;assert(ref.playback);if(!plan.playback)return;
 }
 assert(ref.playback&&plan.target==ref.target&&plan.plan.chosen.skill.set.detail==ref.plan.chosen.skill.set.detail);
 int dest=plan.plan.chosen.skill.set.detail;assert(counts[dest]);
 MosBodyFrame f={from,to,s,{0},counts[dest],mask[dest],mask[dest]};
 MosBodyPose base=mos_body_follow_at(&ref,from,numeric,s,f.count,f.attacks,f.bound);
 MosBodyStream run=mos_body_stream_open(plan,33334);
 MosBodyPose pose=mos_body_stream_at(&run,&f);
 assert(pose.sprite&&base.sprite&&!strcmp(pose.model,q->model)&&pose.timeline==base.timeline);
 f.rendered=render(pose,0);
 assert(mos_body_stream_confirm(&run,&f));
 mos_body_stream_update(&run,&f);assert(run.firstSprite==pose.sprite);
 if(restricted)return;
 draws++;streamed++;
 MosBodyFrame bad=f;bad.visible=numeric;bad.rendered.clip.displayedRank=numeric.form;
 assert(!mos_body_stream_at(&run,&bad).sprite);
 bad=f;bad.rendered.clip.displayedRank=q->form;
 assert(!mos_body_stream_confirm(&run,&bad));
 bad=f;bad.visible.form=q->form;
 assert(!mos_body_stream_at(&run,&bad).sprite&&!START(from,bad.visible,s,m->digest).playback);
 bad=f;bad.rendered.digest="wrong";assert(!mos_body_stream_confirm(&run,&bad));
 bad=f;bad.rendered.clip.look=player_models[k-1].model;assert(!mos_body_stream_confirm(&run,&bad));
 bad=f;bad.visible.live.phase++;assert(!mos_body_stream_at(&run,&bad).sprite);
 bad=f;bad.visible.pending=2;assert(mos_body_stream_confirm(&run,&bad));
 assert(!START(from,to,s,"wrong").playback);
 bad=f;bad.visible.identity[6]='X';
 assert(!START(from,bad.visible,s,m->digest).playback);
 bad=f;
 strcpy(bad.visible.identity,"story_10101_YiSang_BaseAppearance");
 assert(!START(from,bad.visible,s,m->digest).playback);
 stale+=7;
 if(alias_for(i)){
  MosStage separate=as_stage(i,1,0);s.clip.displayedRank=0;
  MosBodyFollow reverse=START(separate,to,s,m->digest);
  assert(reverse.playback&&reverse.target==plan.target);
  assert(mos_body_follow_at(&reverse,separate,to,s,f.count,f.attacks,f.bound).sprite);
  assert(!mos_body_follow_at(&plan,separate,to,s,f.count,f.attacks,f.bound).sprite);
  sources++;
 }
#undef START
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(int k=0;k<(int)LEN(player_models);k++){
  if(!alias_for(k))continue;
  int start=draws;
  check_lines(k);check_switch(k);check_contacts(k);
  for(size_t j=0;j<LEN(follow_slots);j++){
   const MosFollowSlot *s=follow_slots+j;
   if((s->detail<7||s->detail>9)&&!(s->detail>=11&&s->detail<=13&&!strcmp(player_models[s->model].identity,"11115")))continue;
   check(k,s,0);
   if(omitted(k,-1))check(k,s,1);
  }
  printf("%s draws=%d\n",alias_for(k),draws-start);
 }
 check_branch();
 printf("switch=%d contacts=%d retained=%d\n",switched,contacts,retained);
 assert(switched==LEN(aliases)&&contacts+retained==LEN(aliases)*LEN(contact));
 printf("plans=%d draws=%d wrong_form_accepted=%d audio=%d bubble=%d stale=%d branches=%d early=%d reverse=%d streams=%d sparse=%d sparse_miss=%d\n",
        plans,draws,wrong,lines,bubbles,stale,branches,early,sources,streamed,slim,slimMiss);
 return !(plans==1549*8&&plans==draws&&!wrong&&lines==110&&bubbles&&branches&&early&&sources&&!slimMiss);
}
