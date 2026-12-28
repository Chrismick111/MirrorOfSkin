#include "wearer_stage.h"
#include <assert.h>
#include <stdio.h>
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
typedef struct {const char *model,*digest;int64_t animator,renderer;int begin,count;const char *shared;} MosBodyModel;
typedef struct {int detail,part,start,end,offset,begin,count;int64_t timeline,binding,track,animation;} MosBodyWindow;
typedef struct {int start,end;int64_t sprite;int first,layers;} MosBodyKey;
#include "player_frames.inc"
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
#define LEN(a) (sizeof(a)/sizeof *(a))
#define ORIGIN "10101_YiSang_BaseAppearance"
#define DRAW(x) mos_body_drawable(&selected,s,56,(x),0,ORIGIN,"YiSang_S1_Timeline",0,g->count,bit,bit)
#define REJECT(x) do {MosBodyObservation bad=o; x;assert(!DRAW(bad));neg++;} while(0)
int main(void){
 MosWearer w={23,7,8,11,5};
 int sourceOnly=0;
 int actual=0,neg=0,models=0,gaps=0,kept=0,maid=0,conditional=0,layered=0,swords=0;
 for(size_t i=0;i<LEN(player_models);i++){
  const MosPlayerModel *p=player_models+i;
  const MosBodyModel *m=body_models+i;
  assert(!strcmp(m->model,p->model));
  int initial=actual;
  for(int wi=m->begin;wi<m->begin+m->count;wi++){
   const MosBodyWindow *v=body_windows+wi;
   MosStage s={w,0,1,p->form};strcpy(s.identity,p->identity);
   int d=v->detail;
   if(!strcmp(p->identity,"11115")&&d>=11)s.form=3;
   const MosPlayerGroup *g=NULL;
   for(int k=p->offset;k<p->offset+p->count;k++)if(player_groups[k].detail==d)g=player_groups+k;
   assert(g&&v->part>=0&&v->part<g->count);
   int counts[128]={0};uint32_t mask[128]={0};
   uint32_t bit=1u<<v->part;counts[d]=g->count;mask[d]=bit;
   assert(g->attacks&bit);
   MosStageAttack plan=mos_stage_attack(s,"unrelated",counts,mask,NULL,d,0,1);
   MosClipEvent e={w,56,m->model,g->names[v->part],d,v->part,s.form};
   int grant=mos_stage_attack_matches(&plan,s,e,0,"Source_S1_Timeline_1",0,g->count,bit);
   MosBodyPlan selected=mos_body_select(s,ORIGIN,counts,mask,NULL,7,1,1,m->digest,m->shared,mask);
   /* A valid stage slot can still be source-only. Neither a paired
      branch nor a special lead-in may be offered as a generic target. */
   int restricted=0;
   for(size_t slot=0;slot<LEN(follow_slots);slot++){
    const MosFollowSlot *f=&follow_slots[slot];
    if(f->model==(int)i&&f->detail==d&&f->part==v->part&&(f->extra==2||f->extra==3)){
     restricted=1;break;
    }
   }
   if(restricted){
    assert(grant&&!selected.chosen.skill.set.size);
    sourceOnly++;grant=0;
   }
   assert(!!selected.chosen.skill.set.size==grant);
   int prev=v->offset;
   for(int ki=v->begin;ki<v->begin+v->count;ki++){
    const MosBodyKey *key=body_keys+ki;
    assert(prev<=key->start&&key->start<key->end&&key->sprite);
    MosBodyObservation o={e,m->digest,m->animator,m->renderer,v->timeline,v->binding?v->binding:v->track,v->track,v->animation,key->sprite,v->start+(key->start-v->offset),key->start,v->start,m->animator};
    o.sharedDigest=m->shared;
    if(key->layers){
     assert(key->layers<=64&&key->first+key->layers<=LEN(body_layers));
     o.layers=body_layers+key->first;o.layerCount=key->layers;
    }
    if(!grant){assert(!DRAW(o));kept++;continue;}
    assert(DRAW(o));actual++;
    assert(!mos_body_drawable(&selected,s,55,o,0,ORIGIN,"YiSang_S1_Timeline",0,g->count,bit,bit));
    assert(!mos_body_drawable(&selected,s,56,o,0,ORIGIN,"YiSang_S1_Timeline",0,g->count,0,bit));
    assert(!mos_body_drawable(&selected,s,56,o,0,ORIGIN,"YiSang_S2_Timeline_1",0,g->count,bit,bit));
    assert(!mos_body_drawable(&selected,s,56,o,0,"10101","YiSang_S1_Timeline",0,g->count,bit,bit));
    if(!v->binding)assert(!mos_body_drawable(&selected,s,56,o,0,ORIGIN,"YiSang_S1_Timeline",0,g->count,bit,0));
    REJECT(bad.sharedDigest="wrong");
    if(*m->shared){REJECT(bad.sharedDigest=NULL);}
    if(key->layers){
     layered++;
     if(!strcmp(p->identity,"11115"))swords|=s.form==3?2:1;
     MosBodyLayer observed[64];
     memcpy(observed,o.layers,sizeof *observed*o.layerCount);
     REJECT(bad.layerCount--);REJECT(bad.layers=NULL);
     for(int j=0;j<o.layerCount;j++){
      if(j)assert(observed[j-1].renderer<observed[j].renderer);
      observed[j].sprite^=1;REJECT(bad.layers=observed);observed[j].sprite^=1;
      observed[j].renderer^=1;REJECT(bad.layers=observed);observed[j].renderer^=1;
     }
    }else{REJECT(bad.layerCount=1);}
    conditional+=!v->binding;
    REJECT(bad.boundAnimator=0);REJECT(bad.boundAnimator^=1);REJECT(bad.clipStartMicros++);
    if(prev<key->start){
     REJECT(bad.clipMicros--;bad.timelineMicros--);gaps++;
    }
    if(!strcmp(p->identity,"10809")&&d==7&&!v->part&&key->start==83333&&v->start==0){
     assert(key->sprite==7207522496157177639LL);
     REJECT(bad.clipMicros=0;bad.timelineMicros=0;bad.sprite=-3095999519570743743LL);
     REJECT(bad.sprite=-3095999519570743743LL);maid++;
    }
    REJECT(bad.animator^=1);REJECT(bad.renderer^=1);REJECT(bad.timeline^=1);
    REJECT(bad.binding^=1);REJECT(bad.track^=1);REJECT(bad.animation^=1);
    REJECT(bad.sprite^=1);REJECT(bad.clipMicros++);REJECT(bad.timelineMicros++);
    REJECT(bad.clip.playback++);REJECT(bad.clip.live.action++);REJECT(bad.clip.live.wearer++);
    REJECT(bad.clip.live.appearanceGeneration++);REJECT(bad.clip.live.phase++);
    REJECT(bad.clip.timeline="Idle");REJECT(bad.digest="bad");REJECT(bad.clip.part++);
    REJECT(bad.clip.displayedRank=s.form?0:1);
    REJECT(bad.timelineMicros=v->end;bad.clipMicros=v->end-v->start+v->offset);
    o.clipMicros=key->end-1;o.timelineMicros=v->start+(o.clipMicros-v->offset);
    assert(DRAW(o));
    prev=key->end;
   }
  }
  models+=actual!=initial;
 }
 printf("models=%d windows=%zu confirmed_intervals=%d reserved=%d rejected=%d leading_or_internal_gaps=%d maid_idle=%d\n",
  models,LEN(body_windows),actual,kept,neg,gaps,maid);
 printf("serialized=%d conditional_on_live_binding=%d\n",actual-conditional,conditional);
 printf("layered=%d sword_phases=%d\n",layered,swords);
 printf("source_only_windows=%d\n",sourceOnly);
 return !(sourceOnly==7&&actual&&gaps&&maid&&conditional&&layered&&swords==3&&actual+kept==LEN(body_keys));
}
