/* Synthetic source and draw observations against local serialized assets. */
#define MOS_STORY_FIXTURE_ONLY
#include "test_story_follow.c"
#include "switch_types.inc"
static int checked,negative,coverage[LEN(switch_poses)][4];
static void verify(MosSwitchInput in,int d,int tick,int duration){
 MosSwitchImage view=mos_switch_at(&in);
 MosBodyPose b=view.body;
 if(!b.model){printf("missing %s %d/%d t=%d\n",in.source.clip.look,in.source.clip.detail,in.source.clip.part,tick);fflush(stdout);}
 assert(b.model&&b.detail==d&&b.layerCount>=9&&b.layerCount<=11&&view.visible);
 int length=0;
 for(size_t k=0;k<LEN(switch_assets);k++)if(switch_assets[k].detail==d)length+=switch_assets[k].duration;
 int t=(int)((int64_t)tick*length/duration),seenFrame=0;
 for(size_t k=0;k<LEN(switch_assets);k++){
  const SwitchAsset *s=switch_assets+k;
  if(s->detail!=d)continue;
  if(t>=s->duration){t-=s->duration;continue;}
  assert(t==b.clipMicros&&s->animation==b.animation&&s->part==b.part&&s->timeline==b.timeline);
  for(int j=s->first;j<s->first+s->count;j++){
   const SwitchPose *p=switch_poses+j;
   if(t>=p->start&&t<p->end){
    assert(p->masks[in.variant]==view.visible&&view.rootCount==p->roots);
    coverage[j][in.variant]++;seenFrame++;
   }
  }
  break;
 }
 assert(seenFrame==1);
 MosBodyLayer layers[12]={0};int64_t roots[3]={0};
 memcpy(layers,b.layers,sizeof(*layers)*b.layerCount);memcpy(roots,view.roots,sizeof(*roots)*view.rootCount);
 MosSwitchDraw draw={owner,in.source.clip.playback,in.visible.presented,0,d,b.part,t,in.root,
  in.animator,in.renderer,b.animation,roots,view.rootCount,layers,b.layerCount,view.visible,1,1};
 assert(mos_switch_confirm(&in,&draw));checked++;
 if(tick)return;
#define BAD(expr) do{MosSwitchDraw a=draw;expr;assert(!mos_switch_confirm(&in,&a));negative++;}while(0)
 BAD(a.owner.wearer++);BAD(a.owner.phase++);BAD(a.owner.appearanceGeneration++);BAD(a.owner.action++);
 BAD(a.playback++);BAD(a.presented++);BAD(a.form++);BAD(a.detail++);BAD(a.part++);BAD(a.micros++);
 BAD(a.root++);BAD(a.animator++);BAD(a.renderer++);BAD(a.animation++);BAD(a.rootCount--);
 BAD(a.layerCount--);BAD(a.visible^=1);BAD(a.primaryHidden=0);BAD(a.exclusive=0);
 BAD(a.roots=NULL);BAD(a.layers=NULL);
 BAD(roots[0]++);roots[0]--;BAD(layers[0].sprite++);layers[0].sprite--;
 BAD(layers[0].renderer++);layers[0].renderer--;
#undef BAD
#define BAD(expr) do{MosSwitchInput a=in;expr;assert(!mos_switch_at(&a).body.model);negative++;}while(0)
 BAD(a.root++);BAD(a.variant=-1);BAD(a.variant=4);BAD(a.animator++);BAD(a.renderer++);BAD(a.digest="wrong");
 BAD(a.requested=12);BAD(a.source.clip.timeline="Idle");BAD(a.source.clip.playback=0);BAD(a.source.sprite++);
 BAD(a.source.track++);BAD(a.visible.live.wearer++);BAD(a.visible.identity[6]++);BAD(a.visible.form++);
 BAD(a.model="other");BAD(a.source.boundAnimator=0);
#undef BAD
}
int main(void){
 int last=-1,groups=0;
 const SwitchAsset *targetAsset=switch_assets;
 for(int z=0;z<(int)LEN(follow_slots);z++){
  const MosFollowSlot *s=follow_slots+z;
  const MosPlayerModel *p=player_models+s->model;
  int d=s->detail,fourth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!fourth&&(d<7||d>9))continue;
  if(last==128*s->model+d)continue;
  last=128*s->model+d;groups++;
  MosStage from={owner,0,-1,fourth?3:p->form};strcpy(from.identity,p->identity);
  MosStage to={owner,1,-1,0};strcpy(to.identity,targetAsset->identity);
  MosSwitchInput in={from,to,{0},targetAsset->model,targetAsset->digest,targetAsset->root,targetAsset->animator,targetAsset->renderer};
  for(int k=0;k<3;k++){
   in.requested=k?9+k:0;
   for(in.variant=0;in.variant<4;in.variant++){
    int samples=groups<=3?100:3;
    for(int j=0;j<samples;j++){
     int tick=(int)((int64_t)(s->total-1)*j/(samples-1));
     in.source=input_at(s,tick);in.source.clip.displayedRank=from.form;
     verify(in,k?9+k:(fourth?d-4:d),tick,s->total);
    }
   }
  }
 }
 assert(groups==618&&LEN(switch_assets)==6&&LEN(switch_poses)==21);
 for(size_t i=0;i<LEN(switch_poses);i++)for(int v=0;v<4;v++)assert(coverage[i][v]);
 printf("switch groups=%d slots=%d poses=%d variants=4 checked=%d negative=%d retail=NOT_RUN\n",
  groups,(int)LEN(switch_assets),(int)LEN(switch_poses),checked,negative);
 return 0;
}
