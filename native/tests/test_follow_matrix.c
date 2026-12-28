/* Exercise the actual public sampling API with captured stock keys on both
   sides. A resolved direct actor binding is a test input, never a game claim. */
#define main run_detailed_follow_cases
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
int main(void){
 int attempts=0,acceptedCount=0,none=0,denied=0,wrong=0,groups=0,aliases=0,sword=0;
 int previous=-1;
 for(size_t ii=0;ii<LEN(follow_slots);ii++){
  const MosFollowSlot *slot=follow_slots+ii;
  int i=slot->model,d=slot->detail;
  const MosPlayerModel *p=player_models+i;
  int fourth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!fourth&&(d<7||d>9))continue;
  if(previous==i*128+d)continue;
  previous=i*128+d;groups++;
  const MosFollowSpan *span=follow_spans+slot->first;
  const MosBodyWindow *v=(slot->extra==1?origin_windows:body_windows)+span->window;
  const MosBodyKey *key=(slot->extra==1?origin_keys:body_keys)+span->key;
  const MosBodyModel *m=(slot->extra==1?origin_models:body_models)+i;
  const MosPlayerGroup *g=group(p,d);
  MosStage from={owner,0,-1,fourth?3:p->form};
  strcpy(from.identity,p->identity);
  int rate=slot->extra==1?origin_half_rates[span->window]:2;
  MosBodyObservation source=observed(m,p,v,key,v->offset+(int)((int64_t)(span->start-v->start)*rate/2));
  assert(source.timelineMicros==span->start);
  source.clip.displayedRank=from.form;
  for(size_t k=0;k<LEN(player_models);k++){
   const MosPlayerModel *q=player_models+k;const MosBodyModel *t=body_models+k;
   MosStage to={owner,1,-1,q->form};strcpy(to.identity,q->identity);
   int counts[128]={0};uint32_t mask[128]={0};
   for(int j=q->offset;j<q->offset+q->count;j++){
    const MosPlayerGroup *target=player_groups+j;
    counts[target->detail]=target->count;
    mask[target->detail]=target->count==32?UINT32_MAX:(1u<<target->count)-1;
   }
   for(;to.form<=(!strcmp(q->identity,"11115")?3:q->form);to.form++){
    attempts++;
    MosBodyFollow plan=mos_body_follow_open(from,to,source,v->part,g->count,counts,mask,NULL,t->digest,t->shared,mask);
    if(!plan.playback){
     if(none<8)printf("no plan %s %d %d -> %s %d\n",p->model,d,v->part,q->model,to.form);
     none++;continue;
    }
    int chosen=plan.plan.chosen.skill.set.detail,count=counts[chosen];uint32_t live=mask[chosen];
    MosBodyPose pose=AT(source);
    if(!pose.sprite){denied++;continue;}
    MosBodyObservation draw=render(pose,to.form);
    if(!CONFIRM(draw)){
     if(wrong<8)printf("rejected %s %d %d -> %s %d %d\n",p->model,d,v->part,q->model,chosen,pose.part);
     wrong++;continue;
    }
    assert(!strcmp(q->model,pose.model)&&!strcmp(t->digest,pose.digest));
    if(fourth){
     MosStage old=from;old.form=0;
     assert(!mos_body_follow_at(&plan,old,to,source,count,live,live).sprite);sword++;
    }
    if(!slot->extra&&!k){
     for(int l=0;follow_twins[l].primary>=0;l++)if(follow_twins[l].primary==span->window){
      MosBodyObservation other=source;
      other.binding=other.track=body_windows[follow_twins[l].alternative].track;
      assert(AT(other).sprite==pose.sprite);other.binding=0;assert(!AT(other).sprite);aliases++;
     }
    }
    acceptedCount++;
   }
  }
 }
 printf("basic_groups=%d fourth_weapon_groups=%d attempts=%d confirmed=%d no_plan=%d no_pose=%d wrong=%d alternate_sources=%d fourth_weapon_checks=%d\n",
  groups-3,3,attempts,acceptedCount,none,denied,wrong,aliases,sword);
 return !(groups==618&&attempts==618*208&&acceptedCount==attempts&&sword==3*208&&aliases);
}
