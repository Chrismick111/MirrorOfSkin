#include "branch_fixture.h"
static int draws,kept,passed,blocked,early,spoken,captions,changedForms,wrong;
static void run(const MosBranchRow *a,const MosBranchRow *b){
 MosBodyFrame f={stage(a,0),stage(b,1),frame(a,0),frame(b,0)};
 MosBranchPlay p=mos_branch_open(&f);
 if(a->detail!=b->detail||a->part!=b->part||a->skill!=b->skill||a->variant!=b->variant||a->role!=b->role){
  assert(!p.playback);blocked++;return;
 }
 assert(p.playback);passed++;
 int shown=0,voice=0;
 int64_t first=0;int motion=0;
 for(int t=0;t<end(a);t+=1000){
  int mapped=(int)((int64_t)t*end(b)/end(a));
  f.source=frame(a,t);f.rendered=frame(b,mapped);
  assert(mos_branch_time(&p,&f)==mapped);
  MosBodyPose pose=mos_branch_at(&p,&f);
  if(!f.source.sprite||!f.rendered.sprite){
   assert(!pose.sprite&&!mos_branch_confirm(&p,&f));kept++;
  }else{
   assert(pose.sprite==f.rendered.sprite&&pose.timelineMicros==mapped&&pose.clipMicros==f.rendered.clipMicros);
   assert(mos_branch_confirm(&p,&f));draws++;shown++;
   if(!first)first=pose.sprite;
   motion+=first!=pose.sprite;
   MosBodyFrame bad=f;bad.rendered.sprite^=1;
   assert(!mos_branch_confirm(&p,&bad)&&!mos_branch_update(&p,&bad));
   bad=f;bad.source.sprite^=1;assert(!mos_branch_at(&p,&bad).sprite);
  }
  uint64_t due=mos_branch_update(&p,&f);
  assert(!mos_branch_update(&p,&f));
  for(int k=0;due;k++,due>>=1){
   if(!(due&1))continue;
   MosControllerLine l=mos_branch_line(&p,&f,k);
   assert(l.key&&l.available&MOS_AUDIO);spoken++;voice++;
   if(!strcmp(f.visible.identity,"11009")){
    assert(!strcmp(l.key,f.visible.form?"battle_s3_11009_2_1":"battle_s3_11009_1_1"));
    assert(!pose.sprite&&mapped>=(f.visible.form?150000:50000));early++;
    changedForms+=f.from.form!=f.visible.form&&!strcmp(f.from.identity,f.visible.identity);
   }
   MosBodyFrame bad=f;
#define INVALID(x) do{bad=f;x;assert(!mos_branch_line(&p,&bad,k).row);assert(!mos_branch_delivered(&p,&bad,k,l,3));wrong++;}while(0)
   INVALID(bad.visible.form++);INVALID(bad.visible.live.wearer++);INVALID(bad.from.presented++);
   INVALID(bad.rendered.digest="stale");INVALID(bad.source.clip.playback++);INVALID(bad.rendered.timeline++);
   INVALID(bad.rendered.track++);INVALID(bad.rendered.boundAnimator=0);INVALID(bad.visible.live.phase++);
   INVALID(bad.rendered.timelineMicros++);INVALID(bad.rendered.clip.timeline="Idle");
   assert(!mos_branch_delivered(&p,&f,k,l,0));
   assert(mos_branch_delivered(&p,&f,k,l,1)==MOS_AUDIO);
   if(l.available&MOS_BUBBLE){
    assert(mos_branch_delivered(&p,&f,k,l,3)==MOS_BUBBLE);captions++;
   }
   assert(!mos_branch_delivered(&p,&f,k,l,3));
  }
 }
 if(!motion)printf("missing motion %d -> %d d=%d j=%d shown=%d\n",a->model,b->model,b->detail,b->part,shown);
 assert(shown&&motion);
 if(!strcmp(f.visible.identity,"11009"))assert(voice==1);
 f.source=frame(a,end(a));assert(mos_branch_time(&p,&f)<0);
 f.source=frame(a,0);f.rendered=frame(b,0);assert(!mos_branch_update(&p,&f));
 f.rendered.boundAnimator=0;assert(!mos_branch_open(&f).playback);
}
static void cut_test(void){
 for(size_t i=0;i<LEN(branch_rows);i++){
  const MosBranchRow *r=branch_rows+i;
  if(strcmp(player_models[r->model].identity,"10512")||r->detail!=16)continue;
  MosBodyFrame f={stage(r,0),stage(r,1),frame(r,500000),frame(r,500000)};
  MosBranchPlay a=mos_branch_open(&f);
  assert(a.playback&&mos_branch_confirm(&a,&f)&&!mos_branch_update(&a,&f));
  MosBranchPlay b=a;
  f.source=f.rendered=frame(r,610000);
  assert(mos_branch_update(&a,&f)==1);
  assert(!strcmp(mos_branch_line(&a,&f,0).key,"battle_s4_10512_1"));
  f.source=f.rendered=frame(r,850000);
  assert(mos_branch_confirm(&b,&f)&&!mos_branch_update(&b,&f));
  assert(!mos_branch_line(&a,&f,0).key&&!mos_branch_line(&b,&f,0).key);
  puts("reload_marker_in_span=1 after_gap=0");
  return;
 }
 assert(0);
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 cut_test();
 static const char *const excluded[]={
#include "player_nonattacks.inc"
 };
 for(size_t i=0;i<LEN(excluded);i++)assert(!mos_generic_attack(excluded[i]));
 for(size_t i=0;i<LEN(branch_rows);i++){
  const MosBranchRow *r=branch_rows+i;
  assert(!mos_generic_attack(group(player_models+r->model,r->detail)->names[r->part]));
 }
 assert(!mos_generic_attack("A_S2_Timeline_2_fail")&&!mos_generic_attack("A_S2_Timeline_Start"));
 assert(mos_generic_attack("Starter_S2_Timeline_2")&&mos_generic_attack("A_S2_Timeline_4"));
 printf("reserved_numbered=%zu\n",LEN(excluded));
 for(size_t i=0;i<LEN(branch_rows);i++)for(size_t j=0;j<LEN(branch_rows);j++)run(branch_rows+i,branch_rows+j);
 printf("entries=%zu pairs=%d blocked=%d confirmed=%d gaps=%d early_philip=%d form_changes=%d audio=%d bubbles=%d rejects=%d\n",
   LEN(branch_rows),passed,blocked,draws,kept,early,changedForms,spoken,captions,wrong);
 return !(draws&&kept&&blocked&&changedForms==2&&early==8&&captions>=8);
}
