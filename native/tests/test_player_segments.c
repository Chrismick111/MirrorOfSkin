#include "wearer_stage.h"
#include <stdio.h>
#include <assert.h>
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
#define LEN(a) (sizeof(a)/sizeof *(a))
static const MosPlayerGroup *find(const MosPlayerModel *p,int d){
 for(int i=0;i<p->count;i++)if(player_groups[p->offset+i].detail==d)return &player_groups[p->offset+i];
 return NULL;
}
int main(void){
 int groups=0,exact=0,foreign=0,noOffer=0,pairs=0,checked=0,retained=0,available=0;
 for(size_t i=0;i<LEN(player_models);i++){
  const MosPlayerModel *p=player_models+i;
  MosWearer w={1,19,23,7,91};
  int sword=!strcmp(p->identity,"11115");
  for(int rank=p->form;rank<=(sword?3:p->form);rank++){
  MosStage s={w,0,1,rank};strcpy(s.identity,p->identity);
  if(i){assert(strcmp(player_models[i-1].model,p->model)<0);assert(strcmp(player_models[i-1].identity,p->identity)<=0);}
  int counts[128]={0};uint32_t live[128]={0};
  for(int j=0;j<p->count;j++){
   const MosPlayerGroup *g=player_groups+p->offset+j;
   int d=g->detail,c=g->count;
   int local[128]={0};uint32_t mask[128]={0};
   local[d]=counts[d]=c;mask[d]=live[d]=c==32?UINT32_MAX:(1u<<c)-1;
   MosStageAttack a=mos_stage_attack(s,"unrelated",local,mask,NULL,d,0,c);
   if(p->forms>1){
    assert(!mos_stock_skill(w,"unrelated",p->identity,local,mask,NULL,d,0,c).set.size);
    MosStage invalid=s;invalid.form=p->forms;
    assert(!mos_stage_attack(invalid,"unrelated",local,mask,NULL,d,0,c).skill.set.size);
   }
   if(rank==p->form)groups++;
   if(sword&&g->attacks&&((d>=7&&d<=9)||(d>=11&&d<=13)))
    assert(!!a.skill.set.size==((d>=11)==(rank==3)));
   assert(!(a.skill.set.mask & ~g->attacks));
   if(!a.skill.set.size){noOffer++;continue;}
   for(int coin=0;coin<c;coin++){
    int part=mos_stage_attack_part(&a,s,c,live[d],coin,coin);
    assert(part>=0&&part<c&&(g->attacks&(1u<<part)));
    MosClipEvent e={w,3,p->model,g->names[part],d,part,rank};
    assert(mos_stage_attack_matches(&a,s,e,coin,"Original_S1_Timeline",coin,c,live[d]));
    MosStage later=s;later.pending=0;
    assert(mos_stage_attack_matches(&a,later,e,coin,"Original_S1_Timeline",coin,c,live[d]));
    later.form=1-s.form;
    assert(!mos_stage_attack_matches(&a,later,e,coin,"Original_S1_Timeline",coin,c,live[d]));
    exact++;
    for(int k=-1;k<c;k++){
     const char *other=k<0?"OtherUnit_S1_Timeline":g->names[k];
     if(!strcmp(other,g->names[part]))continue;
     e.timeline=other;
     assert(!mos_stage_attack_matches(&a,s,e,coin,"Original_S1_Timeline",coin,c,live[d]));
     foreign++;
    }
   }
  }
  int success=0;
  if(sword)for(int tier=1;tier<=3;tier++){
   MosStageAttack match=mos_stage_attack(s,"unrelated",counts,live,NULL,6+tier,tier,1);
   assert(match.skill.set.detail==(rank==3?10:6)+tier);
  }
  for(size_t src=0;src<LEN(player_models);src++){
   const MosPlayerModel *from=player_models+src;
   for(int d=7;d<=9;d++){
    const MosPlayerGroup *original=find(from,d);
    if(!original)continue;
    int coins=original->count;
    MosStageAttack a=mos_stage_attack(s,from->model,counts,live,NULL,d,d-6,coins);
    pairs++;
    if(!a.skill.set.size){retained++;continue;}
    const MosPlayerGroup *g=find(p,a.skill.set.detail);
    assert(g);
    for(int coin=0;coin<coins;coin++){
     if(!(original->attacks&(1u<<coin))||!mos_generic_attack(original->names[coin]))continue;
     int part=mos_stage_attack_part(&a,s,g->count,live[g->detail],coin,coin);
     assert(part>=0&&part<g->count&&(g->attacks&(1u<<part)));
     MosClipEvent e={w,7,p->model,g->names[part],g->detail,part,rank};
     assert(mos_stage_attack_matches(&a,s,e,coin,original->names[coin],coin,g->count,live[g->detail]));
     checked++;success=1;
    }
   }
  }
  if(!success)printf("no_attack=%s\n",p->model);
  if(sword)assert(success);
  if(rank==p->form)available+=success;
  }
 }
 printf("models=%zu available=%d groups=%d retained_groups=%d exact=%d foreign_rejected=%d cross_requests=%d retained=%d checked_attacks=%d\n",
   LEN(player_models),available,groups,noOffer,exact,foreign,pairs,retained,checked);
 return !exact||!foreign||!checked||groups!=LEN(player_groups);
}
