#include "wearer_stage.h"
#include <stdio.h>
#include <assert.h>
typedef struct {
 const char *source,*target,*pool,*fromDigest,*toDigest,*fromName,*toName,*original,*worn;
 int detail,part,start,end,offset;
 int64_t fromActor,fromTimeline,fromTrack,fromClip,toActor,toTimeline,toTrack,toClip;
 int frames;
 int64_t allowed[32];
} Row;
static const Row windows[]={
#include "stock_link_windows.inc"
};
static void rejected(MosLinkPlan plan,MosStage stage,MosLinkObservation e,MosLinkSample done,int64_t sprite){
 assert(!mos_link_at(plan,stage,e).animation);
 assert(!mos_link_drawable(plan,stage,e,done,sprite));
}
int main(void){
 int forward=0,reverse=0,sprites=0,held=0,oscar=0;
 for(size_t i=0;i<sizeof windows/sizeof *windows;i++){
  const Row *r=windows+i;
  MosWearer w={433,22,9,2,101};
  MosStage stage={w,0,1,0};
  strcpy(stage.identity,r->pool);
  MosClipEvent clip={w,71,r->source,r->fromName,r->detail,r->part,0};
  MosLinkSegment segment={clip,r->fromDigest,r->toDigest,r->target,r->fromTimeline};
  MosLinkObservation live={segment,r->fromActor,r->fromTrack,r->fromClip,r->start};
  MosLinkPlan plan=mos_link_open(stage,segment);
  assert(plan.first);
  if(!strncmp(r->pool,"story_",6))forward++;else reverse++;
  int64_t frame=0;
  MosLinkSample sample={0};
  int first=-1;
  /* Probe all candidates, including ones from later in this same skill.
     Also check the microsecond immediately before/after each change. */
  int t=r->start;
  for(;;){
   live.timeMicros=t;
   MosLinkSample a=mos_link_at(plan,stage,live);
   int hits=0;int64_t id=0;
   for(int j=0;j<r->frames;j++){
    if(mos_link_drawable(plan,stage,live,a,r->allowed[j])){hits++;id=r->allowed[j];}
   }
   if(a.animation){
    assert(!strcmp(a.animation,r->worn)&&a.animationId==r->toClip&&a.timelineId==r->toTimeline);
    assert(a.positionMicros==r->offset+(t-r->start)&&a.animatorId==r->toActor&&a.trackId==r->toTrack);
    assert(a.untilMicros>t&&a.untilMicros<=r->end);
    assert(!strstr(a.animation,"Default")&&!strstr(a.animation,"Idle"));
    if(first<0){first=t;sample=a;frame=id;}
    sprites+=hits;
#ifndef BEFORE
    assert(hits==1);
#endif
    assert(!mos_link_drawable(plan,stage,live,a,0));
    assert(!mos_link_drawable(plan,stage,live,a,-1));
    MosLinkSample stale=a;stale.positionMicros++;
    assert(!mos_link_drawable(plan,stage,live,stale,id));
    stale=a;stale.untilMicros++;
    assert(!mos_link_drawable(plan,stage,live,stale,id));
   }else assert(!hits);
   if(t==r->end-1)break;
   int end=a.animation?a.untilMicros:r->end;
   t+=end-t>1000?1000:end-t>1?end-t-1:1;
  }
  if(first<0){held++;continue;}
  live.timeMicros=first;
  MosLinkObservation other=live;
#define INVALID(expr) do {other=live;expr;rejected(plan,stage,other,sample,frame);} while(0)
  INVALID(other.animator++);INVALID(other.track++);INVALID(other.animation++);
  INVALID(other.segment.source.look=r->target);INVALID(other.segment.targetModel=r->source);
  INVALID(other.segment.sourceDigest="stale");INVALID(other.segment.targetDigest=NULL);
  INVALID(other.segment.sourceTimeline++);INVALID(other.segment.source.timeline="Idle");
  INVALID(other.segment.source.detail++);INVALID(other.segment.source.part++);
  INVALID(other.segment.source.playback++);INVALID(other.segment.source.live.phase++);
  INVALID(other.segment.source.live.wearer++);INVALID(other.segment.source.live.action++);
  INVALID(other.segment.source.live.appearanceGeneration++);
  MosStage stale=stage;stale.presented++;rejected(plan,stale,live,sample,frame);
  stale=stage;stale.form++;rejected(plan,stale,live,sample,frame);
  stale=stage;stale.live.wearer++;other=live;other.segment.source.live=stale.live;
  MosLinkPlan fresh=mos_link_open(stale,other.segment);assert(fresh.first);
  assert(!mos_link_drawable(fresh,stale,other,sample,frame));
  other=live;other.timeMicros=r->end-1;
  MosLinkSample last=mos_link_at(plan,stage,other);
  assert(!last.animation||last.positionMicros==r->offset+r->end-r->start-1);
  if(first!=other.timeMicros)assert(!mos_link_drawable(plan,stage,other,sample,frame));
  other.timeMicros++;
  assert(!mos_link_drawable(plan,stage,other,last,frame));
  if(!strcmp(r->target,"1583_OscarAppearance")){
   assert(r->detail==11&&r->part==2);
   oscar++;
  }
 }
 printf("forward=%d reverse=%d samples=%d held=%d oscar=%d stale_and_foreign=REJECTED\n",forward,reverse,sprites,held,oscar);
 return !(forward==53&&reverse==53&&sprites&&held==4&&oscar==2);
}
