#include "wearer_stage.h"
#include <stdio.h>
#include <assert.h>
typedef struct {const char *model,*identity;int detail,count;const char *names[32];} SegmentGroup;
static const SegmentGroup cases[]={
#include "stock_segments.inc"
};
int main(void){
 unsigned exclusions=0;
 int exact=0,wrong=0,foreign=0,other=0,rejected=0,unselected=0,lion=0,rerouted=0;
 MosWearer live={5,2,7,3,111};
 for(size_t i=0;i<sizeof cases/sizeof *cases;i++){
  const SegmentGroup *g=cases+i;
  if(i){
   int c=strcmp(cases[i-1].model,g->model);
   assert(c<0||(c==0&&cases[i-1].detail<g->detail));
  }
  int d=g->detail,n=g->count;
  int counts[128]={0};uint32_t masks[128]={0};
  counts[d]=n;masks[d]=n==32?UINT32_MAX:((UINT32_C(1)<<n)-1);
  for(int alias=0;alias<2;alias++){
   const char *look=alias?g->identity:g->model;
   MosWholeSkill plan=mos_stock_skill(live,"10101",look,counts,masks,NULL,d,1,n);
   if(!plan.set.size){
    for(int j=0;j<n;j++)assert(!mos_generic_attack(g->names[j]));
    unselected+=n;
    const SegmentGroup *fallback=NULL;
    for(size_t h=0;h<sizeof cases/sizeof *cases;h++)
     if(!strcmp(g->model,cases[h].model)&&cases[h].detail==7)fallback=cases+h;
    assert(fallback&&d!=7);
    counts[7]=fallback->count;
    masks[7]=counts[7]==32?UINT32_MAX:((UINT32_C(1)<<counts[7])-1);
    plan=mos_stock_skill(live,"10101",look,counts,masks,NULL,d,0,n);
    assert(plan.set.size&&plan.set.detail==7);
    MosClipEvent e={live,77,look,fallback->names[0],7,0,-1};
    assert(mos_attack_matches(&plan,NULL,NULL,e,0,"YiSang_S1_Timeline",0,counts[7],masks[7]));
    counts[7]=0;masks[7]=0;rerouted++;
    continue;
   }
   assert(plan.set.detail==d);
   for(int j=0;j<n;j++){
    const char *source="YiSang_S1_Timeline";
    MosClipEvent e={live,77,look,g->names[j],d,j,-1};
#define MATCH() mos_attack_matches(&plan,NULL,NULL,e,j,source,j,n,masks[d])
    if(!strcmp(g->model,"1327_MiddleFinger_fatherAppearance")&&d==12&&j==3){
     assert(!MATCH());
     e.displayedRank=0;assert(!MATCH());
     e.displayedRank=1;
    }
    int result=MATCH();
    int hold=!strcmp(g->names[j],"Donquixote_Index_Disciple_Awaken_S2_Timeline_1 3");
    int fail=!strcmp(g->names[j],"Elder_2_S1_Timeline_Fail");
    if(hold||fail){
     assert(!result&&!(plan.set.mask&(1u<<j))&&!mos_generic_attack(e.timeline));
     int next=mos_stock_part(&plan,live,look,n,masks[d],j,j);
     assert(next>=0&&next<n&&next!=j&&(plan.set.mask&(1u<<next)));
     e.part=next;e.timeline=g->names[next];
     assert(MATCH());
     exclusions|=1u<<(alias*2+fail);
     continue;
    }
    if(!result){
     if(!alias)printf("held %s %d/%d %s generic=%d\n",g->model,d,j,e.timeline,mos_generic_attack(e.timeline));
     rejected++;continue;
    }
    exact++;
    e.live.phase++;assert(!MATCH());e.live=live;
    e.timeline="Unit_Idle_Timeline";assert(!MATCH());
    e.timeline="Unrelated_S1_Timeline";
    if(MATCH())foreign++;
    e.timeline=g->names[j];
    e.look="story_invalid";assert(!MATCH());e.look=look;
    uint32_t saved=masks[d];masks[d]^=UINT32_C(1)<<j;assert(!MATCH());masks[d]=saved;
    for(int k=0;k<n;k++){
     if(k==j||!strcmp(g->names[j],g->names[k])||!mos_generic_attack(g->names[k]))continue;
     e.timeline=g->names[k];other++;
     int accepted=MATCH();wrong+=accepted;
     if(!alias&&!strcmp(g->model,"99001_LionAppearance")&&d==9&&j==0&&k==1){
      lion++;
      printf("lion expected=%s observed=%s accepted=%d\n",g->names[j],e.timeline,accepted);
     }
    }
   }
  }
 }
 printf("aliases=2 exact=%d excluded=%d no_selection=%d foreign_accepted=%d other_cases=%d wrong_accepted=%d\n",exact,rejected,unselected,foreign,other,wrong);
 printf("reserved_group_fallbacks=%d protected_alias_bits=%u\n",rerouted,exclusions);
 return !lion||!exact||!other||foreign||wrong||rejected||!rerouted||exclusions!=15;
}
