/* Exercise the public costume path with the original, gapped source clocks. */
#define MOS_STORY_FIXTURE_ONLY
#include "test_story_follow.c"
#include "switch_types.inc"
static int poses,shortSlots,good,samples,rejected;
static const int64_t sprites[]={8726941340885139775LL,-6175330351677958798LL,8054647972625605967LL};

static void check_slot(MosCostumeInput in,const MosFollowSlot *s,int detail,int step){
 int count=0,left=0,prev=-1;
 for(int k=s->first;k<s->first+s->count;k++){
  const MosFollowSpan *v=follow_spans+k;
  if(v->start!=prev)left=0;
  left+=v->end-v->start;
  count+=left/step;left%=step;
  prev=v->end;
 }
 MosSwitchInput *a=&in.actor;
 a->source=input_at(s,0);a->source.clip.displayedRank=a->from.form;
 if(count<3){
  assert(!mos_switch_at_step(a,step).body.model);
  shortSlots++;return;
 }
 good++;
 for(int phase=0;phase<step;phase+=(step+3)/4){
  int next=0;
  for(int k=s->first;k<s->first+s->count;k++){
   const MosFollowSpan *v=follow_spans+k;
   int t=v->start+(phase-v->start%step+step)%step;
   for(;t<v->end;t+=step){
    int elapsed=v->elapsed+(t-v->start);
    a->source=input_at(s,elapsed);a->source.clip.displayedRank=a->from.form;
    MosSwitchImage pic=step==33334?mos_costume_at(&in).image:mos_switch_at_step(a,step);
    MosBodyPose b=pic.body;
    assert(b.model&&b.detail==detail&&!b.part&&b.layerCount==3&&!pic.rootCount&&!pic.roots&&pic.visible==7);
    assert(b.layers[0].sprite==-2970941670248695921LL&&b.layers[2].sprite==-4229525195105960265LL);
    assert(b.layers[1].renderer==8136352296093249910LL);
    if(next<3&&b.layers[1].sprite==sprites[next]){next++;poses++;}
    assert(next&&b.layers[1].sprite==sprites[next-1]);
    int local=b.clipMicros;
    assert(local>=0&&local<4916667);
    assert(next==(local<(detail==7?3616667:4066667)?1:local<4900000?2:3));
    int start=detail==7||local<4200000?0:local<4616667?4783333:5566667;
    int offset=start==0?0:start==4783333?4200000:4616667;
    assert(b.clipStartMicros==start&&b.timelineMicros==start+local-offset);
    assert(b.animation==(detail==7?7242053859948351328LL:!start?2396390938384195433LL:
            offset==4200000?-1237449170931097751LL:-6085061084083462295LL));
    MosBodyLayer layers[3];memcpy(layers,b.layers,sizeof layers);
    MosCostumeDraw draw={{owner,a->source.clip.playback,a->visible.presented,0,detail,0,local,
      a->root,a->animator,a->renderer,b.animation,NULL,0,layers,3,7,1,1}};
    assert(step==33334?mos_costume_confirm(&in,&draw):mos_switch_confirm_step(a,&draw.actor,step));samples++;
    if(step!=33334||phase||next!=1||elapsed>=step)continue;
#define BAD(x) do{MosCostumeDraw z=draw;x;assert(!mos_costume_confirm(&in,&z));rejected++;}while(0)
    BAD(z.actor.animation++);BAD(z.actor.owner.phase++);BAD(z.actor.playback++);BAD(z.actor.primaryHidden=0);
    BAD(z.actor.micros++);BAD(z.actor.exclusive=0);BAD(z.actor.visible^=1);BAD(z.actor.roots=&a->root);
    BAD(layers[1].sprite=5198582022667272752LL);layers[1]=b.layers[1];
    BAD(layers[0].renderer++);layers[0]=b.layers[0];
#undef BAD
#define BAD(x) do{MosSwitchInput z=*a;x;assert(!mos_switch_at(&z).body.model);rejected++;}while(0)
    BAD(z.variant=1);BAD(z.visible.live.wearer++);BAD(z.visible.form++);BAD(z.requested=9);
    BAD(z.digest="stale");BAD(z.source.track++);BAD(z.source.boundAnimator++);BAD(z.root++);
#undef BAD
   }
  }
  assert(next==3);
 }
}
static void check_step(int step){
 poses=shortSlots=good=samples=rejected=0;
 int last=-1,groups=0,usable=0,seen=0;
 for(int z=0;z<(int)LEN(follow_slots);z++){
  const MosFollowSlot *s=follow_slots+z;
  const MosPlayerModel *p=player_models+s->model;
  int d=s->detail,fourth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!fourth&&(d<7||d>9))continue;
  if(last!=128*s->model+d){last=128*s->model+d;groups++;seen=0;}
  MosStage from={owner,0,-1,fourth?3:p->form};strcpy(from.identity,p->identity);
  MosStage to={owner,1,-1,0};strcpy(to.identity,"story_8390_RealDon_1pAppearance");
  MosCostumeInput in={{from,to,{0},"8390_RealDon_1pAppearance",
   "64e572ab211049e7bd407669c62fa3ad29d346bbf89b46c85801096bfcc8e1bd",
   6037589256630923638LL,-41750926024740490LL,-8599470800420114058LL}};
  int before=good;
  check_slot(in,s,d==(fourth?11:7)?7:8,step);
  if(!seen&&good>before){usable++;seen=1;}
  if(z==0){
   in.actor.requested=8;check_slot(in,s,8,step);good--;
   const SwitchAsset *v=switch_assets;
   strcpy(in.actor.visible.identity,v->identity);
   in.actor.model=v->model;in.actor.digest=v->digest;in.actor.root=v->root;
   in.actor.animator=v->animator;in.actor.renderer=v->renderer;in.actor.requested=7;
   in.actor.source=input_at(s,0);in.actor.source.clip.displayedRank=from.form;
   MosSwitchImage im=mos_costume_at(&in).image;
   assert(im.rootCount>0&&im.roots&&im.body.layerCount>=9);
   MosCostumeDraw drawn={{owner,in.actor.source.clip.playback,to.presented,0,7,0,0,v->root,
    v->animator,v->renderer,im.body.animation,im.roots,im.rootCount,im.body.layers,im.body.layerCount,im.visible,1,1}};
   assert(!mos_switch_at_step(&in.actor,0).body.model&&!mos_switch_confirm_step(&in.actor,&drawn.actor,-1));
   assert(mos_costume_confirm(&in,&drawn));drawn.actor.roots=NULL;assert(!mos_costume_confirm(&in,&drawn));
  }
 }
 assert(groups==618&&good&&shortSlots&&poses==(good+1)*12&&(step!=33334||rejected));
 printf("part step=%d groups=%d usable=%d slots=%d insufficient=%d poses=%d samples=%d rejected=%d retail=NOT_RUN\n",
        step,groups,usable,good,shortSlots,poses,samples,rejected);
 if(step==11112)assert(usable==618);
}
int main(void){
 check_step(33334);check_step(16667);check_step(11112);return 0;
}
