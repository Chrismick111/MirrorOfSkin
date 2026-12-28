/* Contents from the local catalogue. Player and render observations simulated. */
#define MOS_STORY_FIXTURE_ONLY
#include "test_story_follow.c"
#include "spine_types.inc"
static int samples,rejects,labelOverrides,seenSlice[LEN(spine_slices)];
static void verify_pose(MosSpineInput in,int d,int tick,int length){
 MosSpinePicture p=mos_spine_follow_at(&in);
 assert(p.animation&&p.detail==d&&strcmp(p.animation,"idle")&&strcmp(p.animation,"skill3_2"));
 int dest=in.coins>1&&d==8&&!in.asset.phaseId&&in.order==in.coins-1;
 if(in.coins>1)assert(p.part==dest);
 if(in.asset.phaseId){
  assert(!strncmp(p.animation,"atk_lv2+skill",13)&&p.layer==1);
  assert(p.localMicros>=(d==10?400000:333300));
 }else{
  assert(p.layer==0);
  if(d==9){assert(!strcmp(p.animation,"skill3")&&p.referenceOverridesLabel);labelOverrides++;}
  if(d==10)assert(p.localMicros>=916667);
 }
 int total=0,matched=0;
 for(size_t i=0;i<LEN(spine_slices);i++){
  const SpineSlice *s=spine_slices+i;
  if(s->detail!=d||s->skeleton!=in.asset.skeletonId||(in.coins>1&&s->part!=dest))continue;
  total+=s->end-s->start;
 }
 int expected=(int)((int64_t)total*tick/length);
 for(size_t i=0;i<LEN(spine_slices);i++){
  const SpineSlice *s=spine_slices+i;
  if(s->detail!=d||s->skeleton!=in.asset.skeletonId||(in.coins>1&&s->part!=dest))continue;
  if(expected>=s->end-s->start){expected-=s->end-s->start;continue;}
  assert(p.localMicros==s->start+expected&&p.clip==s->clip&&p.track==s->track&&p.timelineId==s->asset&&
         p.reference==s->reference&&p.part==s->part&&!strcmp(p.animation,s->animation));
  seenSlice[i]++;matched++;break;
 }
 assert(matched==1);
 MosSpineDraw draw={owner,50,1,0,in.root,in.appearance,in.skin,in.component,in.asset.skeletonId,in.asset.phaseId,p,1,1,1};
 assert(mos_spine_follow_confirm(&in,&draw));samples++;
 if(tick)return;
#define BAD(expr) do{MosSpineDraw a=draw;expr;assert(!mos_spine_follow_confirm(&in,&a));rejects++;}while(0)
 BAD(a.owner.battle++);BAD(a.owner.wearer++);BAD(a.owner.action++);BAD(a.owner.phase++);
 BAD(a.owner.appearanceGeneration++);BAD(a.playback++);BAD(a.presented++);BAD(a.form++);
 BAD(a.root++);BAD(a.appearance++);BAD(a.skin++);BAD(a.component++);BAD(a.skeleton++);BAD(a.phase++);
 BAD(a.picture.animation="idle");BAD(a.picture.timeline="idle");BAD(a.picture.timelineId++);
 BAD(a.picture.track++);BAD(a.picture.clip++);BAD(a.picture.reference++);BAD(a.picture.detail++);
 BAD(a.picture.part++);BAD(a.picture.layer++);BAD(a.picture.localMicros++);
 BAD(a.picture.referenceOverridesLabel^=1);BAD(a.visible=0);BAD(a.outputs++);BAD(a.exclusive=0);
#undef BAD
#define BAD(expr) do{MosSpineInput a=in;expr;assert(!mos_spine_follow_at(&a).animation);rejects++;}while(0)
 BAD(a.model="other");BAD(a.root++);BAD(a.skin++);BAD(a.component++);BAD(a.appearance++);
 BAD(a.asset.skeletonId++);BAD(a.asset.phaseId++);BAD(a.asset.phaseName="Aztec_Circle_Phase_Lv3");
 BAD(a.asset.bundleSha256="wrong");BAD(a.visible.live.phase++);BAD(a.visible.live.action++);
 BAD(a.visible.identity[6]++);BAD(a.visible.form++);BAD(a.source.clip.timeline="Idle");BAD(a.source.sprite++);
 BAD(a.source.boundAnimator=0);BAD(a.source.clip.playback=0);BAD(a.requested=12);
 BAD(a.coins=33);BAD(a.order=a.coins);
 if(in.asset.phaseId){BAD(a.asset.phaseName=NULL);BAD(a.requested=11);}
#undef BAD
}
int main(void){
 int groups=0,previous=-1;
 assert(LEN(spine_slices)==17);
 const SpineSlice *targets[2]={spine_slices,spine_slices+4};
 assert(targets[0]->phase&&!targets[1]->phase);
 for(int i=0;i<(int)LEN(follow_slots);i++){
  const MosFollowSlot *s=follow_slots+i;
  const MosPlayerModel *p=player_models+s->model;
  int d=s->detail,special=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!special&&(d<7||d>9))continue;
  if(previous==128*s->model+d)continue;
  previous=128*s->model+d;groups++;
  MosStage from={owner,0,-1,special?3:p->form};strcpy(from.identity,p->identity);
  for(int j=0;j<2;j++){
   const SpineSlice *r=targets[j];
   MosStage to={owner,1,-1,0};strcpy(to.identity,r->identity);
   MosSpineInput in={from,to,{0},r->model,{r->digest,r->phaseName,r->phase,r->skeleton},r->root,r->appearance,r->skin,r->component,0,0,1};
   int tier=special?d-4:d;
   for(int mode=0;mode<4;mode++){
    in.coins=mode==0?1:3;in.order=mode==0?0:mode-1;
    int n=groups<=3?128:3;
    for(int t=0;t<n;t++){
     int tick=(int)((int64_t)(s->total-1)*t/(n-1));
     in.source=input_at(s,tick);in.source.clip.displayedRank=from.form;
     in.requested=0;verify_pose(in,tier,tick,s->total);
     if(groups<=3){
      in.requested=10;verify_pose(in,10,tick,s->total);
      if(j){in.requested=11;verify_pose(in,11,tick,s->total);}
     }
    }
   }
  }
 }
 assert(groups==618&&labelOverrides);
 for(size_t i=0;i<LEN(spine_slices);i++)assert(seenSlice[i]);
 printf("spine groups=%d slices=17 samples=%d rejected=%d actual_reference=%d game=NOT_RUN\n",groups,samples,rejects,labelOverrides);
 return 0;
}
