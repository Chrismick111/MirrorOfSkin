/* Synthetic display observations, not engine playback. */
#define MOS_STORY_FIXTURE_ONLY
#include "test_story_follow.c"
#include "switch_types.inc"
#include "actor_types.inc"
static int sampled,rejected,sole,aliases,seenKeys[LEN(actor_frames)];
static void check_clip(MosCostumeInput in,int tier,int tick,int total){
 MosCostumePicture p=mos_costume_at(&in);
 MosBodyPose b=p.image.body;
 assert(b.model&&p.controller==in.controller&&p.requestedTier==tier);
 const ActorClip *c=NULL;
 for(size_t z=0;z<LEN(actor_clips);z++)
  if(actor_clips[z].controller==p.controller&&actor_clips[z].state==p.state)c=actor_clips+z;
 assert(c&&c->animation==b.animation&&b.detail==6+c->tier&&p.clipTier==c->origin);
 assert(!b.timeline&&!b.track&&!b.binding&&!b.part);
 if(!strncmp(b.model,"90001_",6)){
  assert(c->tier==1&&p.clipTier==1&&b.sprite&&b.layerCount==1);
  if(tier!=1)sole++;
 }else{
  assert(c->tier==tier&&p.clipTier==(tier==4?1:tier)&&!b.sprite&&b.layerCount==19);
  if(tier==4)aliases++;
 }
 int t=(int)((int64_t)tick*c->duration/total),found=0;
 for(int k=c->first;k<c->first+c->count;k++){
  if(actor_frames[k].start<=t&&t<actor_frames[k].end){
   seenKeys[k]++;found++;
   assert(actor_frames[k].mask==p.image.visible);
  }
 }
 assert(found==1&&b.clipMicros==t);
 MosBodyLayer layers[19];
 memcpy(layers,b.layers,sizeof(*layers)*b.layerCount);
 MosCostumeDraw draw={{owner,50,1,0,b.detail,0,t,c->root,c->animator,c->renderer,c->animation,
   NULL,0,layers,b.layerCount,p.image.visible,!b.sprite,1},c->controller,c->state,1};
 assert(mos_costume_confirm(&in,&draw));sampled++;
 if(tick)return;
#define REJECT(expr) do{MosCostumeDraw a=draw;expr;assert(!mos_costume_confirm(&in,&a));rejected++;}while(0)
 REJECT(a.controller++);REJECT(a.state++);REJECT(a.localClipEvaluated=0);
 REJECT(a.actor.playback++);REJECT(a.actor.owner.wearer++);REJECT(a.actor.owner.phase++);
 REJECT(a.actor.owner.appearanceGeneration++);REJECT(a.actor.owner.action++);
 REJECT(a.actor.detail++);REJECT(a.actor.animation++);REJECT(a.actor.micros++);
 REJECT(a.actor.visible^=1);REJECT(a.actor.primaryHidden^=1);REJECT(a.actor.layerCount--);
 REJECT(a.actor.exclusive=0);REJECT(layers[0].sprite++);layers[0].sprite--;
 REJECT(layers[b.layerCount-1].renderer++);layers[b.layerCount-1].renderer--;
#undef REJECT
#define REJECT(expr) do{MosCostumeInput q=in;expr;assert(!mos_costume_at(&q).image.body.model);rejected++;}while(0)
 REJECT(q.controller=0);REJECT(q.controller++);REJECT(q.actor.digest="drift");REJECT(q.actor.root++);
 REJECT(q.actor.model="mismatch");REJECT(q.actor.animator++);REJECT(q.actor.variant=-1);REJECT(q.actor.visible.form++);
 REJECT(q.actor.source.clip.timeline="Idle");REJECT(q.actor.source.clip.playback=0);REJECT(q.actor.requested=INT32_MIN);
 if(b.sprite){REJECT(q.actor.requested=8);REJECT(q.actor.requested=9);}
#undef REJECT
}
int main(void){
 int last=-1,skills=0;assert(LEN(actor_clips)==5&&LEN(actor_frames)==43);
 for(int z=0;z<(int)LEN(follow_slots);z++){
  const MosFollowSlot *s=follow_slots+z;int d=s->detail;
  const MosPlayerModel *p=player_models+s->model;
  int forth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!forth&&(d<7||d>9))continue;
  if(last==128*s->model+d)continue;
  last=128*s->model+d;skills++;
  MosStage from={owner,0,-1,forth?3:p->form},to={owner,1,-1,0};strcpy(from.identity,p->identity);
  for(int h=0;h<3;h++){
   const ActorClip *c=actor_clips+(h!=0);
   strcpy(to.identity,c->identity);
   MosCostumeInput in={{from,to,{0},c->model,c->digest,c->root,c->animator,c->renderer,h==2?10:0,0},c->controller};
   int n=skills<=3?120:3;
   for(int j=0;j<n;j++){
    int tick=(int)((int64_t)(s->total-1)*j/(n-1));
    in.actor.source=input_at(s,tick);in.actor.source.clip.displayedRank=from.form;
    check_clip(in,h==2?4:(forth?d-10:d-6),tick,s->total);
   }
  }
  const SwitchAsset *s0=switch_assets;
  strcpy(to.identity,s0->identity);
  MosCostumeInput input={{from,to,input_at(s,0),s0->model,s0->digest,s0->root,s0->animator,s0->renderer,0,0},0};
  input.actor.source.clip.displayedRank=from.form;
  MosCostumePicture sw=mos_costume_at(&input);
  MosBodyPose b=sw.image.body;
  assert(b.model&&!sw.state&&!sw.controller);
  MosCostumeDraw out={{owner,50,1,0,b.detail,0,0,s0->root,b.animator,b.renderer,b.animation,
    sw.image.roots,sw.image.rootCount,b.layers,b.layerCount,sw.image.visible,1,1},0,0,0};
  assert(mos_costume_confirm(&input,&out));out.state=1;assert(!mos_costume_confirm(&input,&out));
 }
 assert(skills==618&&aliases&&sole);
 for(size_t j=0;j<LEN(actor_frames);j++)assert(seenKeys[j]);
 printf("controllers=2 states=5 animations=4 keys=43 groups=%d samples=%d negative=%d sole=%d aliases=%d switch=%d game=NOT_RUN\n",skills,sampled,rejected,sole,aliases,skills);
 return 0;
}
