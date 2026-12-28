#include "wearer_stage.h"
#include <stdio.h>
#include <assert.h>
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
typedef struct {const char *model,*digest;int64_t animator,renderer;int begin,count;const char *shared;} MosBodyModel;
typedef struct {int detail,part,start,end,offset,begin,count;int64_t timeline,binding,track,animation;} MosBodyWindow;
typedef struct {int start,end;int64_t sprite;int first,layers;} MosBodyKey;
#include "player_frames.inc"
#include "player_origin_frames.inc"
#define LEN(a) (sizeof(a)/sizeof *(a))
static const MosPlayerGroup *group(const MosPlayerModel *p,int d){
 for(int i=p->offset;i<p->offset+p->count;i++)if(player_groups[i].detail==d)return player_groups+i;
 return NULL;
}
static MosWearer owner={111,7,11,2,888};
static MosBodyObservation observed(const MosBodyModel *m,const MosPlayerModel *p,const MosBodyWindow *w,
 const MosBodyKey *key,int local){
 const MosPlayerGroup *g=group(p,w->detail);assert(g&&w->part<g->count);
 MosClipEvent e={owner,50,m->model,g->names[w->part],w->detail,w->part,p->form};
 int src=m==origin_models+(p-player_models);
 int rate=src?origin_half_rates[w-origin_windows]:2;
 int t=(int)(((int64_t)(local-w->offset)*2+rate-1)/rate);
 int cursor=w->offset+(int)((int64_t)t*rate/2);
 if(cursor>=key->end){t--;cursor=w->offset+(int)((int64_t)t*rate/2);}
 assert(t>=0&&cursor>=key->start&&cursor<key->end);
 return (MosBodyObservation){e,m->digest,m->animator,m->renderer,w->timeline,w->binding?w->binding:w->track,
  w->track,w->animation,key->sprite,w->start+t,cursor,w->start,m->animator,
  key->layers?(src?origin_layers:body_layers)+key->first:NULL,key->layers,m->shared};
}
static MosBodyObservation render(MosBodyPose r,int form){
 MosClipEvent e={owner,50,r.model,r.timelineName,r.detail,r.part,form};
 return (MosBodyObservation){e,r.digest,r.animator,r.renderer,r.timeline,r.binding,r.track,r.animation,
 r.sprite,r.timelineMicros,r.clipMicros,r.clipStartMicros,r.animator,r.layers,r.layerCount,r.sharedDigest};
}
static int opens,retained,gaps,confirmed,accepted,neg,layers,normal,groupCount,heldGroup,heldPart,slots,twins,seen[LEN(player_models)][128][32];
#define AT(src) mos_body_follow_at(&plan,from,to,(src),count,live,live)
#define CONFIRM(r) mos_body_follow_confirm(&plan,from,to,source,count,live,live,(r))
#define NO_SOURCE(change) do {MosBodyObservation bad=source;change;assert(!AT(bad).sprite);neg++;}while(0)
#define NO_TARGET(change) do {MosBodyObservation bad=draw;change;assert(!CONFIRM(bad));neg++;}while(0)
static int follow(int i,int index,int rank,int extra){
 const MosPlayerModel *p=player_models+i,*q=player_models+index;
 const MosBodyModel *m=(extra?origin_models:body_models)+i,*target=body_models+index;
 const MosBodyWindow *windows=extra?origin_windows:body_windows;
 const MosBodyKey *keys=extra?origin_keys:body_keys;
 MosStage from={owner,0,-1,p->form},to={owner,1,-1,rank};
 strcpy(from.identity,p->identity);strcpy(to.identity,q->identity);
 int counts[128]={0};uint32_t mask[128]={0};
 for(int j=q->offset;j<q->offset+q->count;j++){
  const MosPlayerGroup *g=player_groups+j;
  counts[g->detail]=g->count;mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
 }
 int passed=0;
 for(int wi=m->begin;wi<m->begin+m->count;wi++){
  const MosBodyWindow *w=windows+wi;
  if(!extra&&(w->detail!=7||w->part!=0))continue;
  const MosPlayerGroup *g=group(p,w->detail);
  if(extra){
   static int grouped[LEN(player_models)][128];
   if(!seen[i][w->detail][w->part]++){
    slots++;
    if(!g->attacks)heldPart++;
    if(!grouped[i][w->detail]++){groupCount++;if(!g->attacks)heldGroup++;}
    const MosBodyModel *donor=body_models+i;
    for(int x=donor->begin;x<donor->begin+donor->count;x++)
     assert(body_windows[x].detail!=w->detail||body_windows[x].part!=w->part);
   }
   MosBodyPlan ordinary=mos_body_select(to,p->model,counts,mask,NULL,w->detail,w->detail-6,g->count,
                                        target->digest,target->shared,mask);
   if(!(g->attacks&(1u<<w->part)))assert(!mos_body_source_matches(&ordinary,p->model,w->part,g->names[w->part]));
  }
  MosBodyObservation source=observed(m,p,w,keys+w->begin,keys[w->begin].start);
  MosBodyFollow plan=mos_body_follow_open(from,to,source,w->part,g->count,counts,mask,NULL,target->digest,target->shared,mask);
  opens++;
  if(!plan.playback){
   if(retained<8)printf("hold %s %d/%d to %s form %d\n",p->model,w->detail,w->part,q->model,rank);
   retained++;continue;
  }
  const int count=counts[plan.plan.chosen.skill.set.detail];
  uint32_t live=mask[plan.plan.chosen.skill.set.detail];
  assert(count>0&&plan.target>=0&&plan.target<count);
  for(int j=w->begin;j<w->begin+w->count;j++){
   const MosBodyKey *key=keys+j;
   for(int k=0;k<2;k++){
    source=observed(m,p,w,key,k?key->end-1:key->start);
    MosBodyPose pose=AT(source);
    if(!pose.sprite){
     if(gaps<6)printf("no pose %s d%d j%d to %s d%d j%d\n",p->model,w->detail,w->part,q->model,plan.plan.chosen.skill.set.detail,plan.target);
     gaps++;continue;
    }
    assert(!strcmp(pose.model,q->model)&&pose.part==plan.target);
    MosBodyObservation draw=render(pose,rank);
    assert(CONFIRM(draw));
    if(pose.alternateTrack){
     MosBodyObservation other=draw;
     other.track=other.binding=pose.alternateTrack;assert(CONFIRM(other));twins++;
     other.boundAnimator=0;assert(!CONFIRM(other));
     NO_TARGET(bad.track=pose.alternateTrack);
    }
    if(extra)confirmed++;else normal++;
    passed++;layers+=pose.layerCount>0;
    NO_SOURCE(bad.clip.playback++);NO_SOURCE(bad.clip.live.wearer++);NO_SOURCE(bad.clip.live.phase++);
    NO_SOURCE(bad.digest="wrong");NO_SOURCE(bad.timeline^=1);NO_SOURCE(bad.clip.timeline="Idle");
    NO_SOURCE(bad.boundAnimator=0);NO_SOURCE(bad.clipMicros++);NO_SOURCE(bad.sprite^=1);
    if(source.layerCount){NO_SOURCE(bad.layerCount--);NO_SOURCE(bad.layers=NULL);}
    NO_TARGET(bad.sprite^=1);NO_TARGET(bad.clip.playback++);NO_TARGET(bad.clip.live.action++);
    NO_TARGET(bad.timelineMicros++);NO_TARGET(bad.digest=NULL);NO_TARGET(bad.boundAnimator=0);
    NO_TARGET(bad.clip.live.appearanceGeneration++);NO_TARGET(bad.track^=1);
    if(pose.layerCount){NO_TARGET(bad.layerCount--);}
    if(!k){
     assert(!mos_body_follow_at(&plan,from,to,source,count,0,live).sprite);
     if(plan.plan.requiredBindings)assert(!mos_body_follow_at(&plan,from,to,source,count,live,0).sprite);
     MosStage later=from;later.form++;
     assert(!mos_body_follow_at(&plan,later,to,source,count,live,live).sprite);
     later=to;later.pending=0;assert(mos_body_follow_at(&plan,from,later,source,count,live,live).sprite==pose.sprite);
     later.presented++;assert(!mos_body_follow_at(&plan,from,later,source,count,live,live).sprite);
    }
   }
  }
  NO_SOURCE(bad.timelineMicros=w->end;bad.clipMicros=w->end-w->start+w->offset);
  if(!strcmp(p->identity,"10809")){
    NO_SOURCE(bad.timelineMicros=0;bad.clipMicros=0;bad.sprite=-3095999519570743743LL);
  }
 }
 return passed;
}
int main(void){
 int donors=0,targets=0,maid=0;
 for(int i=0;i<(int)LEN(player_models);i++)donors+=!!origin_models[i].count;
 for(int j=0;j<(int)LEN(player_models);j++){
  int any=0;
  for(int i=0;i<(int)LEN(player_models);i++){
   const MosPlayerModel *q=player_models+j;
   if(!strcmp(player_models[i].identity,"10809")&&!j)maid+=follow(i,j,q->form,0);
   if(!origin_models[i].count)continue;
   for(int rank=q->form;rank<=(!strcmp(q->identity,"11115")?3:q->form);rank++){
    int result=follow(i,j,rank,1);
    if(result)accepted++;
    any+=result;
   }
  }
  targets+=any>0;
 }
 printf("source_models=%d source_groups=%d source_parts=%d held_groups=%d held_parts=%d targets=%d combinations=%d opens=%d retained=%d\n",
 donors,groupCount,slots,heldGroup,heldPart,targets,accepted,opens,retained);
 printf("confirmed=%d no_pose=%d layered=%d rejects=%d ordinary=%d maid=%d\n",confirmed,gaps,layers,neg,normal,maid);
 printf("equivalent_target_bindings=%d\n",twins);
 return !(donors==37&&slots==56&&heldGroup==7&&heldPart==8&&targets==205&&layers&&maid&&twins&&!gaps&&!retained);
}
