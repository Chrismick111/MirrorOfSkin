#ifndef SR_SEGMENT_LATCH_H
#define SR_SEGMENT_LATCH_H
#include <stdint.h>
#include <string.h>
#include <limits.h>
#define SR_VARIETY_COINS 128
static int sr_attack_group_slot(int detail){
 if(detail>=7&&detail<=16)return detail-7;
 return detail>=24&&detail<=34?detail-14:-1;
}
typedef struct {
 void *action,*viewer,*app;
 int stage,form;
 unsigned char seen[SR_VARIETY_COINS],groups[SR_VARIETY_COINS],indices[SR_VARIETY_COINS];
} SrSegmentLatch;
static void sr_segment_clear(SrSegmentLatch *s){memset(s,0,sizeof(*s));}
static int sr_segment_scope(SrSegmentLatch *s,void *action,void *viewer,void *app,int stage,int form){
 /* A skill can replace its viewer between coins. Keep the same action/app
    plan in that case; only a new action, appearance, stage or form starts
    over. A form swap keeps the same app but replaces the motion set, so
    reusing the previous form's plan would pick clips from the wrong set. */
 if(s->action==action&&s->app==app&&s->stage==stage&&s->form==form){s->viewer=viewer;return 0;}
 sr_segment_clear(s);s->action=action;s->viewer=viewer;s->app=app;s->stage=stage;s->form=form;return 1;
}
static int sr_ordinary_timeline(const char *name){
 if(!name||!*name)return 0;
 return !strstr(name,"_Link")&&!strstr(name,"_link")&&!strstr(name,"_LINK");
}
/* Pick the authored clip that starts at the requested source index and stays
   inside one skill group. The source index is part of the request, so the
   same skill always resolves to the same clip; when the target group is
   shorter, the index cycles inside that group instead of jumping to another
   skill. Only ordinary (non-link) timelines are playable stand-ins. */
static int sr_group_clip(const int counts[128],const uint32_t ordinary[128],int detail,int start){
 if(!counts||!ordinary||detail<0||detail>=128)return -1;
 int n=counts[detail];
 if(n<1||n>32||!ordinary[detail])return -1;
 int begin=start>0?start%n:0;
 for(int j=0;j<n;j++){
  int k=(begin+j)%n;
  if(ordinary[detail]&(UINT32_C(1)<<k))return k;
 }
 return -1;
}
/* The requested group is absent from this appearance. Choose one donor group
   deterministically: a clip whose authored duration matches the source wins,
   then the nearest group number, then the lowest clip. Uses counter, rotation
   and "least played" heuristics stay out so repeated skill uses look equal. */
static int sr_donor_group(const int counts[128],const uint32_t ordinary[128],
                          const double donor[128][32],int requested,double source,
                          int sourceIndex,int *outClip){
 int winner=-1,bestClip=-1,bestTimed=0,bestDistance=INT_MAX;
 double bestError=1e30;
 for(unsigned i=0;i<21;i++){
  int d=i<10?7+(int)i:14+(int)i;
  if(d==requested)continue;
  int clip=sr_group_clip(counts,ordinary,d,sourceIndex);
  if(clip<0)continue;
  int distance=d>requested?d-requested:requested-d;
  int timed=0;double error=0;
  if(source>0&&donor&&donor[d][clip]>0){
   double ratio=donor[d][clip]/source;
   if(ratio>=.67&&ratio<=1.5){timed=1;error=ratio>=1?ratio-1:1/ratio-1;}
  }
  int better=0;
  if(winner<0)better=1;
  else if(timed!=bestTimed)better=timed>bestTimed;
  else if(timed&&error<bestError-1e-9)better=1;
  else if((!timed||error<=bestError+1e-9)&&distance<bestDistance)better=1;
  if(better){bestTimed=timed;bestError=timed?error:0;bestDistance=distance;winner=d;bestClip=clip;}
 }
 if(winner>=0&&outClip)*outClip=bestClip;
 return winner;
}
/* Resolve one coin's playable slot. The mapping is a pure function of the
   appearance's clip table and the game's requested source slot/index, so the
   same skill group plays identically on every use. The per-coin cache only
   keeps duplicate callbacks for one coin on the same clip. */
static int sr_segment_pick(SrSegmentLatch *s,int coin,double source,
                           const double donor[128][32],const int counts[128],
                           const uint32_t ordinary[128],int sourceIndex,uint8_t last,
                           int *detail,int *index){
 if(coin<0||coin>=SR_VARIETY_COINS||!s||!detail||!index)return 0;
 int requested=*detail;
 /* The final coin must land on a real authored part of the selected group. */
 if(last&&requested>=0&&requested<128&&counts&&counts[requested]>0){
  *index=counts[requested]-1;
  s->seen[coin]=1;s->groups[coin]=(unsigned char)requested;s->indices[coin]=(unsigned char)*index;
  return 1;
 }
 if(!s->seen[coin]){
  int chosenDetail=-1,chosenIndex=-1;
  int clip=sr_group_clip(counts,ordinary,requested,sourceIndex);
  if(clip>=0){chosenDetail=requested;chosenIndex=clip;}
  else{
   int donorClip=-1;
   int d=sr_donor_group(counts,ordinary,donor,requested,source,sourceIndex,&donorClip);
   if(d<0)return 0;
   chosenDetail=d;chosenIndex=donorClip;
  }
  s->seen[coin]=1;s->groups[coin]=(unsigned char)chosenDetail;s->indices[coin]=(unsigned char)chosenIndex;
 }
 if(!s->groups[coin])return 0;
 *detail=s->groups[coin];*index=s->indices[coin];return 1;
}
#endif
