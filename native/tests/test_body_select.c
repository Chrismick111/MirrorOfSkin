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
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
#define LEN(a) (sizeof(a)/sizeof *(a))
#define SELECT(digest,shared,bound) mos_body_select(s,src->model,counts,mask,NULL,d,d-6,coins,digest,shared,bound)
int main(void){
 int requests=0,blocked=0,kept=0,reduced=0,redirected=0,coinsChecked=0,missing=0,requires=0,models=0,origins=0,reserved=0;
 for(size_t i=0;i<LEN(player_models);i++){
  const MosPlayerModel *p=player_models+i;const MosBodyModel *m=body_models+i;
  assert(!strcmp(p->model,m->model));
  int counts[128]={0};uint32_t mask[128]={0},known[128]={0},direct[128]={0};
  for(int j=p->offset;j<p->offset+p->count;j++){
   const MosPlayerGroup *g=player_groups+j;counts[g->detail]=g->count;
   mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
  }
  uint32_t borrow[128]={0};
  for(size_t z=0;z<LEN(follow_slots);z++){
   const MosFollowSlot *r=follow_slots+z;
   if(r->model==(int)i&&!r->extra)borrow[r->detail]|=1u<<r->part;
  }
  for(int j=m->begin;j<m->begin+m->count;j++){
   const MosBodyWindow *v=body_windows+j;
   if(!(borrow[v->detail]&(1u<<v->part)))continue;
   known[v->detail]|=1u<<v->part;
   if(v->binding)direct[v->detail]|=1u<<v->part;
  }
  int used=0;
  for(int rank=p->form;rank<=(!strcmp(p->identity,"11115")?3:p->form);rank++){
   MosWearer owner={122,51,1,4,38};
   MosStage s={owner,0,-1,rank};strcpy(s.identity,p->identity);
   for(size_t k=0;k<LEN(player_models);k++){
    const MosPlayerModel *src=player_models+k;
    for(int j=src->offset;j<src->offset+src->count;j++){
     const MosPlayerGroup *original=player_groups+j;
     int d=original->detail,coins=original->count;if(d<7||d>9)continue;
     requests++;
     MosStageAttack baseline=mos_stage_attack(s,src->model,counts,mask,NULL,d,d-6,coins);
     MosBodyPlan result=SELECT(m->digest,m->shared,mask);
     if(!original->attacks){assert(!result.chosen.skill.set.size);origins++;continue;}
     if(k==0){
      assert(!SELECT("bad",m->shared,mask).chosen.skill.set.size);
      assert(!SELECT(m->digest,"wrong",mask).chosen.skill.set.size);
      MosBodyPlan unbound=SELECT(m->digest,m->shared,NULL);
      if(!unbound.chosen.skill.set.size)missing++;
      else assert(!(unbound.chosen.skill.set.mask&~direct[unbound.chosen.skill.set.detail]));
     }
     MosClipSet prev=baseline.skill.set,next=result.chosen.skill.set;
     if(!prev.size){assert(!next.size);blocked++;continue;}
     if(!next.size){assert(prev.mask&~known[prev.detail]);kept++;continue;}
     if(baseline.skill.route!=MOS_GENERIC||!(prev.mask&~known[prev.detail]))
       assert(next.detail==prev.detail&&next.mask==prev.mask&&baseline.skill.route==result.chosen.skill.route);
     assert(!(next.mask&~known[next.detail]));
     assert((next.mask&~direct[next.detail])==result.requiredBindings);
     if(prev.detail!=next.detail)redirected++;else if(prev.mask!=next.mask)reduced++;
     used=1;
     for(int order=0;order<coins;order++){
      int target=next.detail,c=counts[target];uint32_t all=mask[target];
      if(!(original->attacks&(1u<<order))||!mos_generic_attack(original->names[order])){
       assert(!mos_body_source_matches(&result,src->model,order,original->names[order]));
       assert(mos_body_part(&result,s,c,all,all,order,order)<0);
       reserved++;continue;
      }
      assert(mos_body_source_matches(&result,src->model,order,original->names[order]));
      assert(!mos_body_source_matches(&result,player_models[(k+1)%LEN(player_models)].model,order,original->names[order]));
      assert(!mos_body_source_matches(&result,src->model,order,"Other_S1_Timeline"));
      assert(!mos_body_source_matches(&result,src->model,coins,original->names[order]));
      int part=mos_body_part(&result,s,c,all,all,order,order);
      assert(part>=0&&part<c&&(known[target]&(1u<<part)));
      assert(mos_body_part(&result,s,c,all^1u,all,order,order)<0);
      assert(mos_body_part(&result,s,c+1,all,all,order,order)<0);
      if(result.requiredBindings){
       requires++;assert(mos_body_part(&result,s,c,all,0,order,order)<0);
      }
      MosStage stale=s;stale.live.appearanceGeneration++;
      assert(mos_body_part(&result,stale,c,all,all,order,order)<0);
      stale=s;stale.form=s.form?0:1;
      assert(mos_body_part(&result,stale,c,all,all,order,order)<0);
      coinsChecked++;
     }
    }
   }
  }
  models+=used;
 }
 printf("models=%d requests=%d already_blocked=%d retain_original=%d narrower=%d redirected=%d tested_coins=%d dynamic_checks=%d no_binding_examples=%d\n",
    models,requests,blocked,kept,reduced,redirected,coinsChecked,requires,missing);
 printf("source_groups_held=%d reserved_source_coins=%d\n",origins,reserved);
 return !(reduced&&redirected&&requires&&coinsChecked&&missing&&reserved);
}
