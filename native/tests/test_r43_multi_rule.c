#define main prior_camera_tests
#include "test_camera_lifecycle.c"
#undef main

static void row(PoolRow *entry,unsigned sinner,const char *base,const char *identity,const char *rule){
 entry->sinner=sinner;
 entry->enabled=1;
 entry->weight=1;
 strcpy(entry->base_identity,base);
 strcpy(entry->identity,identity);
 strcpy(entry->asset_key,"assets/stock.prefab");
 strcpy(entry->appearance_name,"stockAppearance");
 strcpy(entry->rule_id,rule);
}
static void wire(unsigned char *buffer,const PoolRow *entry,size_t stride){
 memcpy(buffer,entry,344);
 memcpy(buffer+344,&entry->kind,4);
 memcpy(buffer+348,entry->group_id,64);
 if(stride==476)memcpy(buffer+412,entry->rule_id,64);
}
int main(void){
 static const char *ids[]={"11015","11115","10814"};
 static const unsigned sinners[]={110,111,108};
 unsigned char blob[16+3*476]={0};
 uint32_t header[]={SR_POOL_V5_MAGIC,6,3,476};
 memcpy(blob,header,16);
 for(int k=0;k<3;k++){
  char rule[16];
  snprintf(rule,sizeof(rule),"rule-%d",k);
  row(&g_rows[k],sinners[k],ids[k],ids[k],rule);
  wire(blob+16+k*476,&g_rows[k],476);
 }
 assert(sr_pool_v5_parse(reload_rows,SR_ROW_MAX,&g_rowCount,blob,sizeof(blob))&&g_rowCount==3);
 assert(!strcmp(reload_rows[0].rule_id,"rule-0")&&!strcmp(reload_rows[1].rule_id,"rule-1")&&
        !strcmp(reload_rows[2].rule_id,"rule-2"));
 unsigned char legacy[16+412]={0};
 uint32_t legacyHeader[]={SR_POOL_V5_MAGIC,5,1,412};
 memcpy(legacy,legacyHeader,16);wire(legacy+16,&g_rows[0],412);
 PoolRow old={0};uint32_t count=0;
 assert(sr_pool_v5_parse(&old,1,&count,legacy,sizeof(legacy))&&count==1&&!old.rule_id[0]);
 blob[16+412]='?';
 assert(!sr_pool_v5_parse(reload_rows,SR_ROW_MAX,&count,blob,sizeof(blob)));
 memcpy(reload_rows,g_rows,3*sizeof(PoolRow));

 for(int k=0;k<3;k++){
  Unit *u=&g_units[k];u->used=1;u->sinner=sinners[k];strcpy(u->baseName,ids[k]);
  rebuild_candidates(u);
  assert(u->ncand==1&&u->cand[0]==k);
 }
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;table[API_CLASS]=fake_lookup;
 table[API_FIELD]=fake_field;table[API_FIELD_OFFSET]=fake_offset;
 table[API_METHOD]=fake_method;table[API_INVOKE]=fake_invoke;
 static Obj views[3],receivers[3];
 for(int k=0;k<3;k++){
  Unit *u=&g_units[k];
  u->view=&views[k];u->playbackGeneration=10+k;
  views[k].field[0]=receivers[k].field[0]=1;
  views[k].field[13]=(uintptr_t)&receivers[k];
  Skin *skin=&u->skins[0];skin->row=k;skin->app=&receivers[k];skin->internalStage=k;
  assert(playback_arm_role(u,skin,skin->app,NULL,0,-1,-1,-1,NULL,ChapterActionHit)==10u+k);
 }
 for(int k=0;k<3;k++){
  const PlaybackContext *p=&g_units[k].playback;
  assert(p->unit==&views[k]&&p->receiver==&receivers[k]&&p->stage==k&&p->generation==10u+k);
  assert(!strcmp(p->ruleId,reload_rows[k].rule_id));
 }
 Unit *general=&g_units[3];
 general->used=1;general->view=&view;general->playbackGeneration=19;general->stageRevision=4;
 strcpy(general->baseName,"10104_YiSang_SpicebushFlowerAppearance");
 Skin *paired=&general->skins[0];paired->row=3;paired->app=&app;
 strcpy(paired->look,"8044_Camellia_AwakenAppearance");
 strcpy(g_rows[3].appearance_name,paired->look);
 strcpy(g_rows[3].identity,"story_8044_Camellia_AwakenAppearance");
 g_rowCount=4;
 assert(playback_arm_role(general,paired,paired->app,NULL,0,-1,-1,-1,NULL,ChapterActionHit)==19);
 assert(!strcmp(general->playback.relationId,"mos:10104:story_8044_Camellia_AwakenAppearance"));
 assert(!strcmp(general->playback.relationType,"NAMED_CORRESPONDENCE")&&general->playback.appearanceRevision==4);
 assert(!sr_action_correspondence("10105",g_rows[3].identity));
 memset(&g_rows[3],0,sizeof(g_rows[3]));g_rowCount=3;
 g_units[0].viewerActive=g_units[1].viewerActive=1;
 reload_rows[0].enabled=0;
 unsigned changed=reload_changed_sinners(reload_rows,g_rowCount);
 assert(changed==(1u<<(110-101))&&reload_waiting_for_action(changed));
 g_units[0].viewerActive=0;
 assert(!reload_waiting_for_action(changed)); /* Otis keeps playing through Sinclair's update. */

 row(&g_rows[3],110,"","fallback","");g_rowCount=4;
 g_rows[0].enabled=0;g_rows[0].weight=0;
 rebuild_candidates(&g_units[0]);
 assert(g_units[0].ncand==0); /* An explicit empty rule is authoritative. */
 g_rows[0].rule_id[0]=0;
 rebuild_candidates(&g_units[0]);
 assert(g_units[0].ncand==1&&g_units[0].cand[0]==3);
 assert(g_units[1].ncand==1&&g_units[2].ncand==1&&g_units[1].viewerActive);
 puts("PASS three independent action contexts and rule identities, legacy format, exact empty rule, reload boundary and unaffected viewer");
 return 0;
}
