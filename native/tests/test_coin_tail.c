#include "wearer_stage.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {const char *model,*identity; int detail,count; const char *names[32];} Group;
static const Group groups[]={
#include "stock_segments.inc"
#include "stock_supplement.inc"
};
#define N(x) (sizeof(x)/sizeof(*(x)))
static int shortPlans,other,miss,extra,wrongClip,stale,ignored,sparse,paired,unknown;
static unsigned played;
static void test(const Group *g,const char *src,int coins,uint32_t mask,int form){
 int d=g->detail,n=g->count;
 MosStage s={{1,2,3,4,5},0,-1,form};
 assert(strlen(g->identity)<sizeof s.identity);
 strcpy(s.identity,g->identity);
 int counts[128]={0};uint32_t allowed[128]={0};
 counts[d]=n;allowed[d]=mask;
 MosStageAttack plan=mos_stage_attack(s,src,counts,allowed,NULL,d,d<=9?d-6:0,coins);
 MosWholeSkill p=plan.skill;
 if(!p.set.size||p.source){ignored++;return;}
 assert(p.set.detail==d&&(p.route==MOS_GENERIC||p.route==MOS_PAIRED));
 assert(!(p.set.mask&~mask));
 int rank[32],len=0;
 for(int j=0;j<n;j++)if(p.set.mask&(UINT32_C(1)<<j))rank[len++]=j;
 assert(len==p.set.size);
 if(!coins){
  for(int j=0;j<len;j++)assert(mos_stage_attack_part(&plan,s,n,mask,j,j)==rank[j]);
  assert(mos_stage_attack_part(&plan,s,n,mask,len,len)<0);
  unknown++;return;
 }
 if(p.route==MOS_PAIRED)paired++;
 if(len>coins)shortPlans++;else other++;
 if(len>coins&&len<n)sparse++;
 if(mos_stage_attack_part(&plan,s,n,mask,coins,coins)>=0)extra++;
 assert(mos_stage_attack_part(&plan,s,n,mask,0,-1)<0);
 for(int j=0;j<coins;j++){
  int expected=rank[j==coins-1?len-1:j%len];
  int part=mos_stage_attack_part(&plan,s,n,mask,j,j);
  if(part!=expected){
   if(miss<2)printf("%s d=%d coins=%d order=%d actual=%d expected=%d\n",g->model,d,coins,j,part,expected);
   miss++;
  }
  MosClipEvent e={s.live,100+j,g->identity,g->names[expected],d,expected,-1};
#define MATCH() mos_stage_attack_matches(&plan,s,e,j,"YiSang_S1_Timeline",j,n,mask)
  if(!MATCH())wrongClip++;
  e.timeline="Unit_Idle_Timeline";assert(!MATCH());
  e.timeline=g->names[expected];e.live.appearanceGeneration++;assert(!MATCH());
  e.live=s.live;e.live.wearer++;assert(!MATCH());
  MosStage later=s;later.form=(s.form+1)%4;
  if(mos_stage_attack_part(&plan,later,n,mask,j,j)>=0)stale++;
  later=s;later.live.phase++;
  if(mos_stage_attack_part(&plan,later,n,mask,j,j)>=0)stale++;
  if(mos_stage_attack_part(&plan,s,n,mask^(UINT32_C(1)<<expected),j,j)>=0)stale++;
  played++;
#undef MATCH
 }
}
int main(void){
 for(size_t i=0;i<N(groups);i++){
  const Group *g=groups+i;
  int n=g->count;assert(n>0&&n<=32);
  uint32_t mask=n==32?UINT32_MAX:(UINT32_C(1)<<n)-1;
  for(int coins=0;coins<=6;coins++){
   test(g,"10101",coins,mask,0);
   if(n>1)test(g,"10101",coins,mask&UINT32_C(0x55555555),0);
   if(!strncmp(g->model,"1145_",5))test(g,"10512",coins,mask,0);
   if(!strncmp(g->model,"8380_",5))test(g,"10310",coins,mask,0);
   if(!strcmp(g->model,"1327_MiddleFinger_fatherAppearance")){
    test(g,"10101",coins,mask,1);test(g,"10101",coins,mask,2);
   }
  }
 }
 printf("groups=%zu shorter=%d other=%d sparse_shorter=%d paired=%d unknown=%d skipped=%d checked=%u missed=%d extra=%d rejected_clip=%d stale=%d\n",
        N(groups),shortPlans,other,sparse,paired,unknown,ignored,played,miss,extra,wrongClip,stale);
#ifdef BEFORE
 return !miss||!extra;
#else
 return !shortPlans||!sparse||!other||!unknown||miss||extra||wrongClip||stale;
#endif
}
