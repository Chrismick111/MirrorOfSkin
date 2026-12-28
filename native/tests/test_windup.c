/* Offline content bindings. No game engine. */
#include "branch_fixture.h"
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
static MosBodyObservation sample(const MosFollowSlot *s,const MosFollowSpan *v,int t,int form){
 int i=s->model,x=s->extra==1;
 const MosBodyWindow *w=(x?origin_windows:body_windows)+v->window;
 const MosBodyKey *k=(x?origin_keys:body_keys)+v->key;
 int rate=x?origin_half_rates[v->window]:2;
 MosBodyObservation o=observed((x?origin_models:body_models)+i,player_models+i,w,k,
                               w->offset+(int)((int64_t)(t-w->start)*rate/2));
 assert(o.timelineMicros==t);o.clip.displayedRank=form;
 return o;
}
static int available,oldLead,lead,hit,changed,draws,speech,bubbles,denied,delayed,shortage,retained,miss;
static int fallback,missing,sparse,skippedGap,shortSaved,shortDenied,lateStarts,coins=1,phase=0;
#ifndef BEFORE
static void fallback_test(MosBodyFollow q,MosBodyFrame f,int gap){
 MosWindup p=mos_skill_stream_open(q,&f,gap);
 assert(p.strike.maxGapMicros==gap&&!p.duration);
 MosBodyStream ref=mos_body_stream_open(q,gap);
 MosBodyPose a=mos_windup_at(&p,&f),b=mos_body_stream_at(&ref,&f);
 assert(a.sprite&&a.sprite==b.sprite&&a.part==q.target&&a.timeline==b.timeline);
 f.rendered=render(a,f.visible.form);
 assert(mos_windup_confirm(&p,&f));
 uint64_t bits=mos_windup_update(&p,&f);
 assert(bits==mos_body_stream_update(&ref,&f));
 for(int k=0;k<64;k++)if(bits&(UINT64_C(1)<<k)){
  MosControllerLine line=mos_windup_line(&p,&f,k);
  assert(line.key&&line.key==mos_body_stream_line(&ref,&f,k).key);
  assert(mos_windup_delivered(&p,&f,k,line,3)==line.available&&!mos_windup_delivered(&p,&f,k,line,3));
 }
 f.source.clip.live.appearanceGeneration++;
 assert(!mos_windup_at(&p,&f).sprite&&!mos_skill_stream_open(q,&f,gap).strike.maxGapMicros);
}
#endif
static void run(const MosFollowSlot *s,const MosBranchRow *r,int direct,int gap){
 const MosPlayerModel *src=player_models+s->model,*dst=player_models+r->model;
 const MosBodyModel *body=body_models+r->model;
 const MosPlayerGroup *g=group(dst,r->detail);
 MosStage from={owner,0,-1,src->form},to=stage(r,1);
 strcpy(from.identity,src->identity);
 if(s->detail==13)from.form=3;
 if(direct){to.form=0;strcpy(to.identity,"story_");strcat(to.identity,dst->model);}
 const MosFollowSpan *begin=follow_spans+s->first;
 MosBodyObservation source=sample(s,begin,begin->start,from.form);
 int counts[128]={0};uint32_t mask[128]={0},prep[128]={0},bound[128]={0};
 counts[r->detail]=g->count;mask[r->detail]=g->attacks;prep[r->detail]=1;bound[r->detail]=g->attacks|1;
 MosBodyFollow q=mos_body_follow_open(from,to,source,0,coins,counts,mask,prep,body->digest,body->shared,bound);
 if(!q.playback){assert(s->detail==13&&strcmp(src->identity,"11115"));retained++;return;}
 assert(q.target==(coins==1?g->count-1:1));
 MosBodyFrame f={from,to,source,frame(r,0),g->count,g->attacks,bound[r->detail]};
 f.rendered.clip.playback=source.clip.playback;f.rendered.clip.displayedRank=to.form;
 f.rendered.sprite=f.rendered.animation=0;
 MosBodyStream old=mos_body_stream_open(q,gap);
 MosBodyPose initial=mos_body_stream_at(&old,&f);
 assert(initial.sprite&&initial.part==q.target);
 oldLead+=!initial.part;available++;
#ifndef BEFORE
 if(direct){
  int a[128]={0};uint32_t bits[128]={0};
  for(int d=7;d<=8;d++){const MosPlayerGroup *v=group(dst,d);a[d]=v->count;bits[d]=v->attacks;}
  MosBodyFollow alt=mos_body_follow_open(from,to,source,0,coins,a,bits,NULL,body->digest,body->shared,bits);
  assert(alt.playback&&(alt.plan.chosen.skill.set.detail==8||alt.plan.chosen.skill.set.detail==7));
  int d=alt.plan.chosen.skill.set.detail;
  MosBodyFrame altFrame={from,to,source,{0},a[d],bits[d],bits[d]};
  fallback_test(alt,altFrame,gap);sparse++;
 }
 MosBodyFrame unbound=f;unbound.bound&=~1u;
 fallback_test(q,unbound,gap);missing++;
 MosWindup p=mos_skill_stream_open(q,&f,gap);
 if(!p.duration){fallback_test(q,f,gap);fallback++;}
 if(s->total<3*gap){assert(!p.duration);shortage++;return;}
 if(s->total<6*gap&&p.duration)shortSaved++;
 if(!p.duration&&s->total<6*gap){
  printf("held model=%d gap=%d total=%d\n",s->model,gap,s->total);
  shortDenied++;shortage++;return;
 }
 if(!p.duration){printf("declined %s %d => %s %d route=%d\n",src->model,s->detail,dst->model,r->detail,q.plan.chosen.skill.route);miss++;return;}
 assert(p.duration<=s->total/3);
 MosBodyFrame bad;
#define BAD(stmt) do{bad=f;stmt;assert(!mos_windup_open(q,&bad,gap).duration);denied++;}while(0)
 BAD(bad.rendered.timeline++);BAD(bad.rendered.track++);BAD(bad.rendered.boundAnimator++);
 BAD(bad.rendered.digest="wrong");BAD(bad.rendered.clip.playback++);BAD(bad.bound&=~1u);
 BAD(bad.source.clip.live.action++);BAD(bad.visible.live.appearanceGeneration++);BAD(bad.rendered.clip.part++);
 BAD(bad.from.live.wearer++);BAD(bad.visible.form++);BAD(bad.rendered.timelineMicros++);
 MosBodyFollow later=q;later.order=1;assert(!mos_windup_open(later,&f,gap).duration);
 if(coins>1){
  later=mos_body_follow_open(from,to,source,coins-1,coins,counts,mask,prep,body->digest,body->shared,bound);
  assert(later.playback&&later.target==g->count-1&&!mos_windup_open(later,&f,gap).duration);
 }
 MosWindup late=p;
 int skip=0,nd=0,nl=0,nh=0,distinct=0,ns=0,nb=0,t=begin->start+phase,prev=-1;
 int64_t first=0;
 MosControllerLine leadLine={0};
 for(int j=s->first;j<s->first+s->count;j++){
  const MosFollowSpan *span=follow_spans+j;
  if(t<span->start)t+=((span->start-t+gap-1)/gap)*gap;
  for(;t<span->end;t+=gap){
   f.source=sample(s,span,t,from.form);
   MosBodyPose pose=mos_windup_at(&p,&f);
   assert(pose.sprite&&pose.detail==r->detail);
   if(!pose.part){assert(!nh);nl++;}
   else{
    assert(pose.part==q.target);
    if(!nh)prev=-1;
    nh++;
    if(first&&first!=pose.sprite)distinct=1;
    if(!first)first=pose.sprite;
   }
   assert(pose.timelineMicros>=prev);prev=pose.timelineMicros;
   f.rendered=render(pose,to.form);
   bad=f;bad.rendered.sprite++;
   assert(!mos_windup_confirm(&p,&bad)&&!mos_windup_update(&p,&bad));
   bad=f;bad.visible.live.phase++;assert(!mos_windup_at(&p,&bad).sprite);
   bad=f;bad.rendered.clip.playback++;assert(!mos_windup_confirm(&p,&bad));
   assert(mos_windup_confirm(&p,&f));
   if(!pose.part&&nl==2){assert(!mos_windup_update(&late,&f));delayed++;}
   if(!nd&&phase)lateStarts++;
   if(!nd&&t-begin->start>=gap)skip=1;
   uint64_t bits=mos_windup_update(&p,&f);
   assert(!mos_windup_update(&p,&f));
   assert(mos_windup_confirm(&p,&f));
   if(pose.part&&leadLine.key)assert(!mos_windup_delivered(&p,&f,0,leadLine,3));
   for(int l=0;l<64;l++)if(bits&(UINT64_C(1)<<l)){
    MosControllerLine line=mos_windup_line(&p,&f,l);
    assert(line.key);
    if(!pose.part){leadLine=line;if(direct)assert(!strcmp(line.key,"battle_s3_11009_2_1"));}
    bad=f;bad.visible.live.wearer++;assert(!mos_windup_delivered(&p,&bad,l,line,3));
    assert(!mos_windup_delivered(&p,&f,l,line,5));
    unsigned a=mos_windup_delivered(&p,&f,l,line,1);
    unsigned b=mos_windup_delivered(&p,&f,l,line,2);
    assert((a|b)==line.available&&!mos_windup_delivered(&p,&f,l,line,3));
    if(!pose.part){ns+=!!a;nb+=!!b;}
   }
   nd++;
  }
 }
 if(!nl||!nh||!distinct){printf("motion miss %s -> %s %d %d %d %d\n",src->model,dst->model,gap,nl,nh,distinct);miss++;}
 if(r->model==162||r->model==161){
  assert(ns==!skip&&nb==!skip);
  skippedGap+=skip;
 }
 bad=f;bad.source=source;assert(!mos_windup_at(&p,&bad).sprite);
 lead+=!!nl;hit+=!!nh;changed+=distinct;draws+=nd;speech+=ns;bubbles+=nb;
#endif
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(int i=0;i<(int)LEN(branch_rows);i++){
  const MosBranchRow *r=branch_rows+i;
  if(r->role!=2||r->detail!=9||r->part)continue;
  for(int a=0;a<=(r->model==162);a++){
   int was=available,did=lead,sound=speech;
   for(int j=0;j<(int)LEN(follow_slots);j++){
    const MosFollowSlot *s=follow_slots+j;
    if((s->detail!=9&&s->detail!=13)||s->part)continue;
    run(s,r,a,16667);run(s,r,a,33334);
   }
   printf("%s direct=%d selected=%d lead=%d audio=%d\n",player_models[r->model].model,a,available-was,lead-did,speech-sound);
  }
 }
 printf("selected=%d old_ready=%d lead=%d hit=%d moved=%d frames=%d lead_audio=%d lead_bubble=%d rejected=%d late=%d too_short=%d retained=%d misses=%d\n",
        available,oldLead,lead,hit,changed,draws,speech,bubbles,denied,delayed,shortage,retained,miss);
 assert(available>100&&oldLead==0);
#ifndef BEFORE
 printf("short_saved=%d short_held=%d\n",shortSaved,shortDenied);
 assert(shortSaved);
 int count=available;
 for(int c=1;c<=4;c*=2){
  coins=c;
  for(int i=0;i<(int)LEN(branch_rows);i++){
   const MosBranchRow *r=branch_rows+i;
   if(r->role!=2||r->detail!=9||r->part)continue;
   for(int a=0;a<=(r->model==162);a++)for(int j=0;j<(int)LEN(follow_slots);j++){
    const MosFollowSlot *s=follow_slots+j;
    if((s->detail!=9&&s->detail!=13)||s->part)continue;
    int gap=c==1?16667:c==2?33334:41667;
    phase=gap-1;
    run(s,r,a,gap);
   }
  }
 }
 printf("skipped_early_dialogue_after_gap=%d\n",skippedGap);
 printf("offset_checks=%d displayed=%d total_miss=%d short_held=%d frames=%d\n",available-count,lateStarts,miss,shortage,draws);
 printf("automatic_fallback=%d missing_binding=%d sparse_11009=%d\n",fallback,missing,sparse);
 assert(fallback==shortage&&missing==available&&sparse>0);
 assert(!miss&&lead==hit&&hit==changed&&hit+shortage==available&&speech&&bubbles&&denied);
#endif
 return 0;
}
