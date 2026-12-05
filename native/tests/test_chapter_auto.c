#undef NDEBUG
#include "sinners_native.c"
#include <assert.h>
static void check_short_group(void){
 SYSTEM_INFO system;GetSystemInfo(&system);SIZE_T page=system.dwPageSize;
 char *pages=VirtualAlloc(NULL,2*page,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);
 assert(pages);DWORD old;assert(VirtualProtect(pages+page,page,PAGE_NOACCESS,&old));
 char *group=pages+page-sizeof("pair10710"),dest[64];strcpy(group,"pair10710");
 assert(sr_stage_source_commit(dest,0,-1,1,group)&&!strcmp(dest,group));
 VirtualFree(pages,0,MEM_RELEASE);
}
static void check_hunt_pool(Unit *u){
 const SrCounterpartForm *form=sr_counterpart_form("10710");
 assert(form);u->sinner=107;strcpy(u->baseName,form->normal);g_rowCount=3;
 for(int i=0;i<3;i++){
  PoolRow *r=&g_rows[i];memset(r,0,sizeof(*r));r->story=1;r->sinner=107;r->enabled=1;r->weight=1;
  strcpy(r->identity,i==0?form->first:i==1?form->second:"story_8380_SanchoAppearance");
  strcpy(r->appearance_name,r->identity+6);
 }
 rebuild_candidates(u);assert(u->ncand==2&&u->cand[0]==0&&u->cand[1]==1);
 strcpy(u->baseName,form->alternate);rebuild_candidates(u);assert(u->ncand==2);
 strcpy(g_rows[2].base_identity,"10710");rebuild_candidates(u);assert(!u->ncand);
}
int main(int argc,char **argv){
 assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);
 static unsigned char bytes[16+SR_SG_MAX*(64+sizeof(SrSgGroup))];
 size_t length=fread(bytes,1,sizeof(bytes),f);fclose(f);
 assert(sr_sg_parse(&g_stageGroups,bytes,length));
 const SrSgGroup *riens=&g_stageGroups.group[sr_sg_find_id(&g_stageGroups,"ch9_10115")];
 SrSgStatus phase={.hp=10,.maxhp=100,.chapterValid=1};
 assert(sr_sg_select(riens,&phase,0)==0); /* Enemy HP threshold is not a player event. */
 phase.chapterPhase=1;
 assert(sr_sg_select(riens,&phase,0)==1);
 SrChapterPhaseLock persistent={0},reversible={0};
 assert(sr_chapter_phase_update(&persistent,1,1));
 assert(!sr_chapter_phase_update(&persistent,0,1)&&!sr_chapter_phase_update(&persistent,-1,1));
 phase.chapterPhase=sr_chapter_phase_rank(&persistent);
 assert(sr_sg_select(riens,&phase,1)==1);
 const SrSgGroup *ren=&g_stageGroups.group[sr_sg_find_id(&g_stageGroups,"ch9_11015_alt")];
 phase.chapterPhase=1;
 assert(sr_sg_select(ren,&phase,0)==1&&ren->stage[1].form==1&&
        !strcmp(ren->stage[0].identity,ren->stage[1].identity));
 assert(sr_chapter_phase_update(&reversible,1,0)&&!sr_chapter_phase_update(&reversible,-1,0));
 assert(sr_chapter_phase_update(&reversible,0,0)&&sr_chapter_phase_rank(&persistent)==1);
 phase.chapterPhase=sr_chapter_phase_rank(&reversible);
 assert(sr_sg_select(ren,&phase,1)==0);
 const SrSgGroup *yori=&g_stageGroups.group[sr_sg_find_id(&g_stageGroups,"ch9_10415")];
 phase.chapterPhase=1;
 assert(sr_sg_select(yori,&phase,0)==0); /* The separate encounter's donor is selectable. */
 assert(ch9_exact_motion(1101503,"1318_Pinky_DiscipleAppearance",9)==13);
 assert(ch9_exact_motion(1101503,"1353_Pinky_DiscipleAppearance",9)==13);
 Unit *u=&g_units[0];u->stageWanted=-1;
 chapter_bind_phase(u,CH_MASK,(void *)1,(void *)2);
 sr_chapter_phase_update(&u->chapterPhase,1,1);u->chapterAt=350;
 u->nativeValid=1;u->nativeStage=1;u->nativeAppearance=(void *)4;
 u->stageWanted=u->wanted=5;
 chapter_bind_phase(u,CH_MASK,(void *)1,(void *)2);
 assert(sr_chapter_phase_rank(&u->chapterPhase)==1&&u->chapterAt==350&&u->nativeValid&&u->wanted==5);
 chapter_bind_phase(u,CH_MASK,(void *)1,NULL);
 assert(sr_chapter_phase_rank(&u->chapterPhase)==1&&u->chapterBattleModel==(void *)2);
 chapter_bind_phase(u,CH_MASK,(void *)1,(void *)3);
 assert(sr_chapter_phase_rank(&u->chapterPhase)==-1&&!u->chapterAt&&!u->nativeValid&&!u->nativeAppearance);
 assert(u->wanted==-1&&u->stageWanted==-1&&u->stageChoice==-1);
 unsigned matched=0;
 for(unsigned i=0;i<sizeof(sr_chapter_actors)/sizeof(sr_chapter_actors[0]);i++){
  const SrChapterActor *actor=&sr_chapter_actors[i];
  for(int k=0;k<4&&actor->look[k];k++){
   PoolRow *r=&g_rows[0];g_rowCount=1;memset(r,0,sizeof(*r));r->story=1;
   strcpy(r->appearance_name,actor->look[k]);snprintf(r->identity,sizeof(r->identity),"story_%s",actor->look[k]);
   strcpy(u->baseName,actor->base);stage_commit_source(u,0);
   assert(!strncmp(u->stageSource,"ch9_",4)&&!strncmp(u->stageSource+4,actor->base,5));
   if(!strncmp(r->appearance_name,"135",3)||!strcmp(r->appearance_name,"1322_Pinky_Father2pAppearance"))assert(strstr(u->stageSource,"_alt"));
   r->kind=1;strcpy(r->group_id,"merged_fixture");
   assert(!effective_stage_source(u,r));
   strcpy(r->group_id,"my_group");assert(!effective_stage_source(u,r));
   r->kind=0;strcpy(u->baseName,"10501");stage_commit_source(u,0);assert(!u->stageSource[0]);
   strcpy(u->baseName,actor->base);strcpy(r->appearance_name,"8380_SanchoAppearance");
   stage_commit_source(u,0);assert(!u->stageSource[0]);matched++;
  }
 }
 printf("Verified %u exact appearance pairings across 10 personalities\n",matched);
 for(const SrCounterpartForm *form=sr_counterpart_forms;form->normal;form++){
  PoolRow *r=&g_rows[0];memset(r,0,sizeof(*r));r->story=1;
  strcpy(u->baseName,form->normal);
  assert(paired_native_stage(form->normal,form->normal)==0);
  assert(paired_native_stage(form->normal,form->alternate)==1);
  assert(paired_native_stage(form->normal,"unrelated")==-1);
  char observed[144];snprintf(observed,sizeof(observed),"%s(Clone)",form->alternate);
  assert(paired_native_stage(form->normal,observed)==1);
  for(int phase=0;phase<2;phase++){
   strcpy(r->identity,phase?form->second:form->first);
   int reverse=0;
   const SrCounterpart *pair=sr_find_counterpart(form->normal,r->identity,&reverse);
   assert(pair&&!reverse);strcpy(r->appearance_name,pair->story);
   assert(!strcmp(effective_stage_source(u,r),form->group));
   int gi=sr_sg_find_id(&g_stageGroups,form->group);
   assert(gi>=0);SrSgStatus status={0};status.nativeValid=1;status.nativeStage=phase;
   assert(sr_sg_select(&g_stageGroups.group[gi],&status,1-phase)==phase);
   status.nativeValid=0;assert(sr_sg_select(&g_stageGroups.group[gi],&status,phase)==-1);
  }
  strcpy(u->baseName,"10501");assert(!effective_stage_source(u,r));
 }
 check_short_group();check_hunt_pool(u);
 u->sinner=107;g_rowCount=4;memset(g_rows,0,4*sizeof(*g_rows));
 for(unsigned i=0;i<g_rowCount;i++){strcpy(g_rows[i].identity,"fixture");g_rows[i].sinner=107;}
 g_rows[0].sinner=106;g_rows[1].kind=1;strcpy(g_rows[3].base_identity,"10710");
 assert(stage_target_row(u,"fixture","10710")==3);
 assert(stage_target_row(u,"fixture","10701")==2);
 assert(stage_target_row(u,"fixture","")==2);
 assert(stage_target_row(u,"missing","10710")==-1);
 puts("Native phase group names and Wild Hunt candidate selection passed");
 return 0;
}
