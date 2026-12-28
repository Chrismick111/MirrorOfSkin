#include "wearer_stage.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
#define N(x) (sizeof(x)/sizeof(*x))
static const struct {const char *name;int model;} aliases[]={
#include "player_form_aliases.inc"
};
static int checked,legal,missing,foreign,wrong,extra,masked,invalid,stale,moved,aliasesTested;
static void check_group(const MosPlayerModel *p,const char *src,const MosPlayerGroup *g,int story){
 MosWearer w={1,2,3,4,5};
 MosStage s={w,0,-1,0,"10101"};
 if(story)strcpy(s.identity,"story_1079");
 int counts[128]={0};uint32_t allowed[128]={0};
 int n=counts[7]=story?2:1;
 uint32_t mask=allowed[7]=story?3:1;
 int d=g->detail;
 char owner[128];assert(strlen(src)<sizeof owner);strcpy(owner,src);
 MosStageAttack a=mos_stage_attack(s,owner,counts,allowed,NULL,d,d>=7&&d<=9?d-6:0,g->count);
 memset(owner,0,sizeof owner);
 if(!a.skill.set.size||a.skill.set.detail!=7||a.skill.source)return;
 if(src!=p->model)aliasesTested++;
 for(int j=0;j<g->count;j++){
  int part=mos_stage_attack_part(&a,s,n,mask,j,j);
  assert(part>=0&&part<n);
  const char *worn=story?(part?"Sancho_Berserk_S1_Timeline_2":"Sancho_Berserk_S1_Timeline_1"):"YiSang_S1_Timeline";
  MosClipEvent e={w,24,story?"1079_Sancho_BerserkAppearance":player_models[0].model,worn,7,part,0};
#define MATCH(index,name) mos_stage_attack_matches(&a,s,e,index,name,j,n,mask)
  int hit=MATCH(j,g->names[j]);
  assert(hit==mos_attack_matches(&a.skill,NULL,&s,e,j,g->names[j],j,n,mask));
  checked++;
  if((g->attacks&(UINT32_C(1)<<j))&&mos_generic_attack(g->names[j])){
   legal++;missing+=!hit;
  }else masked+=hit;
  const char *other=strcmp(g->names[j],"YiSang_S2_Timeline_2")?"YiSang_S2_Timeline_2":"YiSang_S3_Timeline_1";
  foreign+=MATCH(j,other);
  if(g->count>1&&strcmp(g->names[(j+1)%g->count],g->names[j]))wrong+=MATCH((j+1)%g->count,g->names[j]);
  extra+=MATCH(g->count,g->names[j]);
  invalid+=MATCH(j,"Unit_S1_Idle_Timeline");
  e.live.phase++;stale+=MATCH(j,g->names[j]);e.live=w;
  s.form++;moved+=MATCH(j,g->names[j]);s.form--;
#ifndef BEFORE
  MosStageAttack corrupt=a;corrupt.skill.originGroup=-1;
  assert(!mos_stage_attack_matches(&corrupt,s,e,j,g->names[j],j,n,mask));
  corrupt.skill.originGroup=INT32_MAX;
  assert(!mos_stage_attack_matches(&corrupt,s,e,j,g->names[j],j,n,mask));
#endif
#undef MATCH
 }
}
static void authored(void){
 const char *src="10715_Heathcliff_MiddleFinger_RicardoAppearance";
 const char *names[]={"story_8099_MiddleFinger_RicardoAppearance","story_8099_MiddleFinger_Ricardo_2Appearance"};
 MosWearer w={2,1,4,1,3};
 int counts[128]={0};uint32_t mask[128]={0};
 counts[8]=3;mask[8]=7;
 for(int k=0;k<2;k++){
  MosStage s={w,0,-1,0,""};strcpy(s.identity,names[k]);
  MosStageAttack a=mos_stage_attack(s,src,counts,mask,NULL,7,1,3);
  assert(a.skill.set.size==3&&a.skill.route==MOS_PAIRED);
  for(int j=0;j<3;j++){
   char original[100],worn[100];
   snprintf(original,sizeof original,"Heathcliff_MiddleFinger_Ricardo_S1_Timeline_%d",j+1);
   snprintf(worn,sizeof worn,"MiddleFinger_Ricardo%s_S2_Timeline_%d",k?"_2":"",j+1);
   MosClipEvent e={w,18,names[k]+6,worn,8,j,0};
   assert(mos_stage_attack_matches(&a,s,e,j,original,j,3,7));
   assert(!mos_stage_attack_matches(&a,s,e,j,"Heathcliff_MiddleFinger_Ricardo_S2_Timeline_3",j,3,7));
  }
  assert(mos_stage_attack(s,src,counts,mask,NULL,8,2,3).skill.route==MOS_AUTHORED_ONLY);
  assert(mos_stage_attack(s,src,counts,mask,NULL,12,0,1).skill.route==MOS_AUTHORED_ONLY);
 }
}
int main(void){
 for(size_t i=0;i<N(player_models);i++){
  const MosPlayerModel *p=player_models+i;
  for(int j=0;j<p->count;j++){
   const MosPlayerGroup *g=player_groups+p->offset+j;
   for(int t=0;t<2;t++)check_group(p,p->model,g,t);
   for(size_t a=0;a<N(aliases);a++)if(aliases[a].model==(int)i)check_group(p,aliases[a].name,g,1);
  }
 }
 authored();
 printf("models=%zu aliases=%d checked=%d legal=%d missing=%d foreign=%d wrong=%d extra=%d masked=%d idle=%d stale=%d moved=%d authored=6 protected=4 sizes=%zu/%zu\n",
 N(player_models),aliasesTested,checked,legal,missing,foreign,wrong,extra,masked,invalid,stale,moved,sizeof(MosWholeSkill),sizeof(MosStageAttack));
 if(!checked||!legal||missing||!aliasesTested||invalid||stale||moved)return 1;
#ifdef BEFORE
 return !foreign||!wrong||!extra;
#else
 return foreign||wrong||extra||masked;
#endif
}
