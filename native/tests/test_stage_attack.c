#include "wearer_stage.h"
#include <stdio.h>
#include <assert.h>

static const char *first[]={
 "MiddleFinger_father_Phase1_S6_Timeline_1","MiddleFinger_father_Phase1_S6_Timeline_2",
 "MiddleFinger_father_Phase1_S6_Timeline_3","MiddleFinger_father_Phase1_S6_Timeline_4"};
static const char *fourth[]={
 "MiddleFinger_father_Phase4_S3_Timeline_1","MiddleFinger_father_Phase4_S3_Timeline_2",
 "MiddleFinger_father_Phase4_S3_Timeline_3","MiddleFinger_father_Phase4_S6_Timeline_4"};
static const char *keys[]={"9SV-BAT3-06_1","9SV-BAT3-06_2","9SV-BAT3-06_2-01","9SV-BAT3-06_3"};
int main(int argc,char **argv){
 static SrSgConfig cfg;
 static unsigned char bytes[16+SR_SG_MAX*(64+sizeof(SrSgGroup))];
 assert(argc==2);
 FILE *f=fopen(argv[1],"rb");assert(f);
 size_t n=fread(bytes,1,sizeof bytes,f);assert(feof(f));fclose(f);
 assert(sr_sg_parse(&cfg,bytes,n));
 int idx=sr_sg_find_id(&cfg,"ch9_11115");assert(idx>=0);
 SrSgGroup *g=cfg.group+idx;assert(g->count==4);
 MosWearer w={55,21,19,0,432};
 int counts[128]={0};uint32_t allowed[128]={0};counts[12]=4;allowed[12]=15;
 int parts=0,utterances=0,stale=0;
 for(int rank=0;rank<4;rank++){
  SrSgStage *row=g->stage+rank;
  SrSgStatus status={0};status.chapterValid=1;status.chapterPhase=(rank+1)%4;
  MosStage s=mos_presented_stage(w,g,&status,row->identity,row->form,-1);
  assert(s.presented==rank&&s.pending==status.chapterPhase);
  MosStageAttack p=mos_stage_attack(s,"10101",counts,allowed,NULL,12,0,4);
  assert(p.skill.set.detail==12&&p.skill.set.mask==(rank?15u:7u));
  for(int j=0;j<4;j++){
   int part=mos_stage_attack_part(&p,s,4,15,j,j);
   assert(part==(rank==0&&j==3?2:j));
   MosClipEvent e={w,101+j,s.identity,rank==3?fourth[part]:first[part],12,part,rank};
   assert(mos_stage_attack_matches(&p,s,e,j,"Unit_S1_Timeline",j,4,15));
   assert(!mos_stage_attack_matches(&p,s,e,j,"Unit_Idle",j,4,15));
   assert(mos_stage_attack_part(&p,s,4,15^(1u<<part),j,j)<0);
   MosStage later=s;later.pending=-1;
   assert(mos_stage_attack_matches(&p,later,e,j,"Unit_S1_Timeline",j,4,15));
   for(int k=0;k<4;k++)if(k!=rank){
    later=mos_presented_stage(w,g,&status,g->stage[k].identity,g->stage[k].form,rank);
    assert(mos_stage_attack_part(&p,later,4,15,j,j)<0);
    MosClipEvent switched=e;switched.displayedRank=k;
    assert(!mos_stage_attack_matches(&p,s,switched,j,"Unit_S1_Timeline",j,4,15));stale++;
   }
   parts++;
  }
  for(int j=0;j<4;j++){
   MosClipEvent e={w,707,s.identity,first[0],12,0,rank};
   MosWearerLine line=mos_stage_line(w,s,e,keys[j]);
   int expected=j==0?0:j==3?2:1;
   if(expected!=rank){assert(!line.key);continue;}
   assert(line.key&&!strcmp(line.key,keys[j])&&line.audio&&line.bubble);
   assert(mos_stage_delivered(s,e,line,1)==1&&mos_stage_delivered(s,e,line,2)==2);
   e.playback++;assert(!mos_stage_delivered(s,e,line,3));utterances++;
  }
  if(rank<3){
   MosClipEvent cue={w,998,s.identity,first[3],12,3,rank};
   assert(!!mos_stage_line(w,s,cue,"9SV-BAT3-BR1-2-01").key==(rank!=0));
   const char *end=rank?first[3]:"MiddleFinger_father_Phase1_S4_Timeline_3";
   MosTransition t=mos_stock_transition(w,s,"11115",1111508,14,3,end);
   assert(t.asset&&t.clips&&t.detail==(rank?12:10)&&t.part==(rank?3:2));
  }
 }
 printf("sword_forms=4 coin_checks=%d wrong_rank_rejected=%d explicit_unseal_keys=%d\n",parts,stale,utterances);
 return parts!=16||stale!=48||utterances!=4;
}
