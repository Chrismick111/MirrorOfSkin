#include "wearer_stage.h"
#include <stdio.h>
#include <string.h>
#include <assert.h>
typedef struct {const char *model,*identity; int detail,count; const char *names[32];} Group;
static const Group groups[]={
#include "stock_supplement.inc"
};
#define N(x) (sizeof(x)/sizeof(*(x)))
int main(void){
 int exact=0,wrong=0,foreign=0,misplaced=0,refused=0,held=0,checked=0;
 MosWearer owner={16,21,23,0,41};
 for(size_t i=0;i<N(groups);i++){
  const Group *g=groups+i;
  if(i){int cmp=strcmp(g[-1].model,g->model);assert(cmp<0||(cmp==0&&g[-1].detail<g->detail));}
  int d=g->detail,n=g->count;
  assert(n>=1&&n<=32&&d>0&&d<128);
  int counts[128]={0};uint32_t allowed[128]={0};
  counts[d]=n;allowed[d]=n==32?UINT32_MAX:((UINT32_C(1)<<n)-1);
  for(int alias=0;alias<2;alias++){
   const char *look=alias?g->identity:g->model;
   MosWholeSkill p=mos_stock_skill(owner,"10101",look,counts,allowed,NULL,d,1,n);
   if(!p.set.size){held+=n;continue;}
   assert(p.set.detail==d);
   for(int j=0;j<n;j++){
    int target=mos_stock_part(&p,owner,look,n,allowed[d],j,j);
    if(target<0){held++;continue;}
    assert(target<n);
    MosClipEvent e={owner,600+i,look,g->names[target],d,target,-1};
#define MATCH() mos_attack_matches(&p,NULL,NULL,e,j,"YiSang_S1_Timeline",j,n,allowed[d])
    if(!MATCH()){refused++;continue;}
    exact++;
    printf("exact %s %d %d %d\n",look,d,j,target);
    e.timeline="OtherUnit_S1_Timeline";
    foreign+=MATCH();
    e.timeline="Unit_Idle_Timeline";assert(!MATCH());
    for(int k=0;k<n;k++){
     if(!strcmp(g->names[k],g->names[target])||!mos_generic_attack(g->names[k]))continue;
     e.timeline=g->names[k];wrong+=MATCH();checked++;
    }
    e.timeline=g->names[target];e.live.phase++;assert(!MATCH());
    if(n<32){
     counts[d]=n+1;
     MosWholeSkill longer=mos_stock_skill(owner,"10101",look,counts,allowed,NULL,d,1,n);
     if(longer.set.size)misplaced++;
     counts[d]=n;
    }
#undef MATCH
   }
  }
 }
 printf("groups=%zu exact=%d held=%d rejected=%d foreign=%d different=%d wrong=%d excess_count=%d\n",
        N(groups),exact,held,refused,foreign,checked,wrong,misplaced);
 return !exact||!checked;
}
