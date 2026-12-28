#define MOS_STORY_FIXTURE_ONLY
#include "test_story_follow.c"
typedef struct {int model,detail,part,stamp,limit;int64_t asset,track,marker;} ContactFixture;
static const ContactFixture marks[]={
#include "player_contact_slots.inc"
};
static const int duration[]={1416667,1450000,1450000,2083333};
static int countOK,retained,poses,liveChecks,negative,replayed;
#define BAD(expr) do{MosContactFrame bad=f;expr;assert(!mos_story_contact_confirm(&plan,&bad,activity,node));negative++;}while(0)
static void check(int i,const StoryCase *targetCase){
 const ContactFixture *mark=marks+i;
 const MosPlayerModel *p=player_models+mark->model;
 const MosBodyModel *m=body_models+mark->model,*t=story_models+targetCase->index;
 const MosPlayerGroup *g=group(p,mark->detail);
 int cnt[128]={0};uint32_t bits[128]={0};
 MosContactFrame f={0};
 MosBodyFrame *b=&f.frame;
 b->from=(MosStage){owner,0,-1,p->form};strcpy(b->from.identity,p->identity);
 b->visible=target(targetCase,cnt,bits);
 b->source.clip=(MosClipEvent){owner,50,p->model,g->names[mark->part],mark->detail,mark->part,p->form};
 b->source.animator=b->source.boundAnimator=m->animator;
 b->source.renderer=m->renderer;b->source.timeline=mark->asset;
 b->source.digest=m->digest;b->source.sharedDigest=m->shared;
 f.track=mark->track;f.marker=mark->marker;f.markerMicros=mark->stamp;f.durationMicros=duration[i];f.visibleBody=1;
#define OPEN(x) mos_story_contact_open(&(x),mark->part,g->count,cnt,bits,NULL,t->digest,t->shared,bits)
 MosStoryContact plan=OPEN(f);
 MosContactFrame changed=f;changed.marker++;assert(!OPEN(changed).follow.playback);
 changed=f;changed.frame.source.timelineMicros++;assert(!OPEN(changed).follow.playback);
 changed=f;changed.visibleBody=0;assert(!OPEN(changed).follow.playback);
 assert(!mos_body_follow_open(b->from,b->visible,b->source,mark->part,g->count,cnt,bits,NULL,t->digest,t->shared,bits).playback);
 if(!plan.follow.playback){
  printf("retain %s %d/%d -> %s\n",p->model,mark->detail,mark->part,b->visible.identity);
  assert(mark->model==116&&mark->detail==8&&mark->part<2&&
         (!strcmp(t->model,"8099_MiddleFinger_RicardoAppearance")||
          !strcmp(t->model,"8099_MiddleFinger_Ricardo_2Appearance")));
  retained++;return;
 }
 int d=plan.follow.plan.chosen.skill.set.detail;
 b->count=cnt[d];b->attacks=b->bound=bits[d];
 assert(!mos_story_follow_at(&plan.follow,b->from,b->visible,b->source,b->count,b->attacks,b->bound).body.model);
 int times[]={0,mark->stamp-1,mark->stamp,mark->stamp+1,mark->limit-1};
 for(int e=0;e<5;e++){
  b->source.timelineMicros=times[e];
  MosStoryPose sample=mos_story_contact_at(&plan,&f);
  if(!sample.body.model||sample.body.detail!=d){
   printf("no pose model=%d %s d=%d target=%d route=%d at=%d\n",mark->model,b->visible.identity,d,plan.follow.target,plan.follow.plan.chosen.skill.route,times[e]);
   assert(0);
  }
  if(sample.body.part!=plan.follow.target){
   assert(sample.director&&plan.follow.plan.chosen.skill.route==MOS_PAIRED);
   replayed++;
  }
  b->rendered=render(sample.body,sample.displayedRank);
  MosBodyObservation out=b->rendered;
  MosTrackActivity a={owner,50,sample.director,out.animator,out.timeline,out.track,out.animation,out.timelineMicros,1,1,1};
  MosNodePose n={sample.activeFrame,1,0};
  if(n.activeFrame){
   for(size_t k=0;k<LEN(story_node_frames);k++){
    if(story_node_frames[k].frame!=n.activeFrame||story_keys[k].layers!=out.layerCount||
       memcmp(story_layers+story_keys[k].first,out.layers,out.layerCount*sizeof *out.layers))continue;
    n.visible=story_node_masks[story_node_frames[k].begin];break;
   }
   assert(n.visible);
  }
  const MosTrackActivity *activity=sample.director?&a:NULL;
  const MosNodePose *node=sample.activeFrame?&n:NULL;
  assert(mos_story_contact_confirm(&plan,&f,activity,node));poses++;
  if(activity){a.outputs=2;assert(!mos_story_contact_confirm(&plan,&f,activity,node));a.outputs=1;liveChecks++;}
  if(node){n.activeCount++;assert(!mos_story_contact_confirm(&plan,&f,activity,node));n.activeCount--;}
  if(sample.body.part!=plan.follow.target){
   BAD(bad.frame.rendered.clip.part=plan.follow.target);
   BAD(bad.frame.bound=0);
  }
  BAD(bad.markerMicros++);BAD(bad.track++);BAD(bad.marker++);BAD(bad.visibleBody=0);
  BAD(bad.durationMicros++);BAD(bad.frame.source.clip.live.wearer++);
  BAD(bad.frame.source.digest="bad");BAD(bad.frame.source.clip.playback++);
  BAD(bad.frame.rendered.clip.playback++);BAD(bad.frame.rendered.clip.timeline="Idle");
  BAD(bad.frame.rendered.sprite++);BAD(bad.frame.rendered.clip.part++);
  BAD(bad.frame.visible.presented++);BAD(bad.frame.visible.live.phase++);BAD(bad.frame.attacks=0);
 }
 b->source.timelineMicros=mark->limit;assert(!mos_story_contact_at(&plan,&f).body.model);
 countOK++;
#undef OPEN
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(int i=0;i<(int)LEN(marks);i++)for(int j=0;j<(int)LEN(cases);j++)check(i,cases+j);
 printf("contact opened=%d retained=%d samples=%d live=%d negative=%d\n",countOK,retained,poses,liveChecks,negative);
 printf("replay_samples=%d\n",replayed);
 return !(countOK+retained==476&&countOK==472&&replayed==10&&poses==5*countOK&&liveChecks>0);
}
