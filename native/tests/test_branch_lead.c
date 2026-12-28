/* Start with a bound actor at t=0. The target may have an independently
   observed image before the source's first body key. No renderer is run. */
#include "branch_fixture.h"
static int pairs,events,voices,bubbles,lead,wrongInput,late,missed;
static const int steps[]={16667,8333,30109,12705,41667,17300};
static void special(const MosBranchRow *a,const MosBranchRow *b,int offset){
 MosBodyFrame f={stage(a,0),stage(b,1),frame(a,0),frame(b,0)};
 MosBranchPlay p=mos_branch_open(&f);
 if(!p.playback)return;
 pairs++;
 int found=0;
 for(int t=0,k=0;t<end(a);t+=steps[(k++ + offset)%6]){
  int y=(int)((int64_t)t*end(b)/end(a));
  f.source=frame(a,t);f.rendered=frame(b,y);
  int intro=t<branch_keys[a->first].start&&y>=branch_keys[b->first].start&&f.rendered.sprite!=0;
  if(intro||y<branch_keys[b->first].start){
   assert(!mos_branch_at(&p,&f).sprite&&!mos_branch_confirm(&p,&f));
   MosBodyFrame bad;
#define NO_EVENT(change) do{bad=f;change;MosBranchPlay tmp=p;assert(!mos_branch_update(&tmp,&bad));wrongInput++;}while(0)
   NO_EVENT(bad.rendered.sprite^=1);NO_EVENT(bad.rendered.animation++);
   if(intro){NO_EVENT(bad.rendered.clipMicros++);NO_EVENT(bad.rendered.clipStartMicros++);}
   NO_EVENT(bad.rendered.boundAnimator=0);NO_EVENT(bad.rendered.timeline++);
   NO_EVENT(bad.visible.form++);NO_EVENT(bad.from.live.phase++);NO_EVENT(bad.visible.live.wearer++);
   NO_EVENT(bad.source.clip.playback++);NO_EVENT(bad.source.timeline++);
   NO_EVENT(bad.source.sprite^=1);NO_EVENT(bad.source.animation^=1);
  }
  uint64_t due=mos_branch_update(&p,&f);
  assert(!mos_branch_update(&p,&f));
  for(int j=0;due;j++,due>>=1){
   if(!(due&1))continue;
   MosControllerLine l=mos_branch_line(&p,&f,j);assert(l.key&&l.row);events++;
   if(b->model==178&&b->detail==9&&a->model!=178){
    assert(!strcmp(l.key,"battle_s0_11107_1-04")&&y>=316667&&l.available==MOS_AUDIO);
    assert(!found);found++;
   }
   if(intro){
    assert(!strcmp(l.key,"battle_s0_11107_1-04")&&y>=316667);
    if(!offset)printf("lead %d -> %d t=%d mapped=%d key=%s available=%u\n",a->model,b->model,t,y,l.key,l.available);
    lead++;
    MosBodyFrame stale=f;stale.rendered.sprite^=1;
    assert(!mos_branch_delivered(&p,&stale,j,l,3));
    stale=f;stale.visible.live.wearer++;assert(!mos_branch_delivered(&p,&stale,j,l,3));
    MosBranchPlay back=mos_branch_open(&f);
    if(y>316667){assert(!mos_branch_update(&back,&f));late++;}
   }
   assert(!mos_branch_delivered(&p,&f,j,l,0));
   unsigned voice=mos_branch_delivered(&p,&f,j,l,MOS_AUDIO);
   unsigned bubble=mos_branch_delivered(&p,&f,j,l,3);
   assert((voice|bubble)==l.available&&!(bubble&MOS_AUDIO)&&!mos_branch_delivered(&p,&f,j,l,3));
   voices+=!!voice;bubbles+=!!bubble;
  }
 }
 if(b->model==178&&b->detail==9&&a->model!=178&&!found){
  if(!offset)printf("not observed source=%d target=%d\n",a->model,b->model);
  missed++;
 }
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(int start=0;start<6;start++)
  for(int i=0;i<(int)LEN(branch_rows);i++)for(int j=0;j<(int)LEN(branch_rows);j++)
   special(branch_rows+i,branch_rows+j,start);
 printf("pairs=%d events=%d audio=%d bubble=%d lead=%d invalid=%d late=%d missed=%d\n",
        pairs,events,voices,bubbles,lead,wrongInput,late,missed);
 return !!(missed||pairs!=180||events!=150||voices!=150||bubbles!=78||lead!=13||!late||!wrongInput);
}
