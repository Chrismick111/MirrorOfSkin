#define main prior_camera_tests
#include "test_camera_lifecycle.c"
#undef main

static Obj otherView,otherBody,otherBase,actorViewer,otherViewer,action,otherAction;
static Obj lotusLogList,lotusLogs[3];
static int lotusLogCount=2;
static int deliveries,receivedDetail,receivedPart;
static void *receivedBody;

static void *r42_field(void *klass,const char *name){
 if(!strcmp(name,"_actor"))return (void *)6;
 if(!strcmp(name,"_coinLogs"))return (void *)20;
 return fake_field(klass,name);
}
static void *r47_method(void *klass,const char *name,int argc){
 if(!strcmp(name,"get_Count"))return (void *)200;
 if(!strcmp(name,"get_Item"))return (void *)201;
 if(!strcmp(name,"GetCoinLogIndex"))return (void *)202;
 if(!strcmp(name,"GetOriginCoinIndx"))return (void *)203;
 if(!strcmp(name,"IsReRolledCoin"))return (void *)204;
 return fake_method(klass,name,argc);
}
static void *r47_invoke(void *method,void *obj,void **args,void **exception){
 *exception=NULL;
 if(method==(void *)200){assert(obj==&lotusLogList);return &lotusLogCount;}
 if(method==(void *)201){assert(obj==&lotusLogList&&*(int *)args[0]<lotusLogCount);return &lotusLogs[*(int *)args[0]];}
 if((uintptr_t)method>=202&&(uintptr_t)method<=204)return &((Obj *)obj)->field[(uintptr_t)method-201];
 return fake_invoke(method,obj,args,exception);
}
static char *r47_type(void *method){return method==(void *)204?"System.Boolean":"System.Int32";}
static void *r47_passthrough(void *value){return value;}
static void r47_free(void *value){(void)value;}
static void receive(void *body,int detail,uint8_t a1,int part,uint8_t a3,void *callback,uint8_t a5,void *method){
 assert(a1==1&&a3==1&&a5==1&&callback==&controller&&method==&manager);
 deliveries++;receivedDetail=detail;receivedPart=part;receivedBody=body;
}
static Skin *pair(Unit *u,Obj *unit,Obj *body,Obj *base,Obj *viewer,Obj *log,const char *identity,const char *look){
 u->used=1;u->view=unit;u->baseApp=base;u->sinner=atoi(identity)/100;u->last=0;
 u->observedAction=log;u->observedViewer=viewer;u->observedCoinField=1;u->viewerActive=1;
 u->observedCoinOffset=15*sizeof(uintptr_t);u->chapterBattleModel=&manager;
 u->stageRevision=1;u->staticHidden=1;
 strcpy(u->baseName,identity);
 unit->field[0]=body->field[0]=base->field[0]=1;
 unit->field[13]=(uintptr_t)body;unit->field[14]=(uintptr_t)log;viewer->field[5]=(uintptr_t)unit;
 Skin *skin=&u->skins[0];skin->used=1;skin->app=body;
 strcpy(skin->look,look);skin->chapterActor=sr_chapter_actor(identity,look);
 assert(skin->chapterActor);
 return skin;
}
static void play(Unit *u,Skin *skin,int source,int sourcePart,int skill,int coin,int last,int detail,int part){
 ((Obj *)u->observedViewer)->field[15]=coin;
 int before=deliveries;
 assert(chapter_forward(u,skin,source,sourcePart,skill,u->observedAction,coin,last,1,1,
                       &controller,1,&manager)==skin->app);
 assert(deliveries==before+1&&receivedBody==skin->app&&receivedDetail==detail);
 if(part>=0)assert(receivedPart==part);
 assert(u->playback.action==u->observedAction&&u->playback.coin==coin&&
        u->playback.receiver==skin->app&&u->playback.appearanceRevision==u->stageRevision);
}

int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;table[API_CLASS]=fake_lookup;
 table[API_FIELD]=r42_field;table[API_FIELD_OFFSET]=fake_offset;
 table[API_METHOD]=r47_method;table[API_INVOKE]=r47_invoke;
 table[API_RETURN_TYPE]=r47_passthrough;table[API_TYPE_NAME]=r47_type;
 table[API_FREE]=r47_free;table[API_UNBOX]=r47_passthrough;
 Config cfg={.enabled=1,.heartbeat=GetTickCount()};g_cfg=&cfg;
 g_rowCount=2;orig_changeMotion=receive;
 Unit *sinclair=&g_units[0],*yisang=&g_units[1];
 Skin *lotus=pair(sinclair,&view,&app,&foreign,&actorViewer,&action,
                  "11015_Sinclair_PinkyFinger_DiscipleAppearance","1353_Pinky_DiscipleAppearance");
 Skin *rien=pair(yisang,&otherView,&otherBody,&otherBase,&otherViewer,&otherAction,
                 "10115_YiSang_Index_FatherAppearance","1348_Index_father_Phase2Appearance");
 rien->row=1;
 strcpy(g_rows[0].rule_id,"mirror-lotus");
 strcpy(g_rows[1].rule_id,"rien-stage");
 strcpy(g_rows[0].identity,"story_1353_Pinky_DiscipleAppearance");
 strcpy(g_rows[0].appearance_name,lotus->look);
 strcpy(g_rows[1].identity,"story_1348_Index_father_Phase2Appearance");
 strcpy(g_rows[1].appearance_name,rien->look);
 lotus->motionCounts[8]=1;lotus->motionCounts[9]=2;lotus->motionCounts[10]=1;
 lotus->motionCounts[13]=1;lotus->motionCounts[15]=2;
 rien->motionCounts[8]=3;rien->motionCounts[9]=3;rien->motionCounts[10]=3;

 play(sinclair,lotus,8,0,1101502,0,0,9,0);
 play(yisang,rien,9,0,1011503,0,0,9,0);
 assert(!strcmp(sinclair->playback.ruleId,"mirror-lotus")&&!strcmp(yisang->playback.ruleId,"rien-stage"));
 assert(!strcmp(sinclair->playback.relationId,"mos:11015:story_1353_Pinky_DiscipleAppearance"));
 assert(!strcmp(yisang->playback.relationId,"mos:10115:story_1347_Index_fatherAppearance"));
 play(sinclair,lotus,8,1,1101502,1,0,9,1);
 /* The original weapon draw can legally select the same group and part again. */
 play(yisang,rien,9,0,1011503,1,0,9,0);
 play(sinclair,lotus,8,0,1101502,1,0,9,1); /* Reissued request uses the same clip. */
 play(sinclair,lotus,8,1,1101502,2,1,9,1); /* No jump to the unrelated S4. */
 play(yisang,rien,8,1,1011503,2,0,8,1);
 play(yisang,rien,9,2,1011503,3,1,9,2);
 int beforeDuplicate=deliveries;
 unsigned beforeGeneration=yisang->playbackGeneration;
 assert(chapter_forward(yisang,rien,8,0,1011503,&otherAction,3,1,1,1,
                       &controller,1,&manager)==rien->app);
 assert(deliveries==beforeDuplicate&&yisang->playbackGeneration==beforeGeneration);
 assert(yisang->playback.detail==9&&yisang->playback.part==2);
 strcpy(g_rows[1].rule_id,"rien-new");
 assert(!strcmp(sinclair->playback.ruleId,"mirror-lotus")&&!strcmp(yisang->playback.ruleId,"rien-stage"));
 assert(yisang->playback.chapterAction==ChapterActionAttack&&yisang->playback.childId==1348);
 assert(sinclair->playback.childId==1353);
 play(sinclair,lotus,7,0,1101501,0,0,15,0);
 play(sinclair,lotus,7,1,1101501,1,1,15,1);
 ++yisang->stageRevision;
 play(yisang,rien,9,0,1011503,1,0,9,0); /* New revision gets its own clip history. */
 assert(!strcmp(yisang->playback.ruleId,"rien-new"));

 wholeAttackMask=1u<<9;
 remember_attack_draw(sinclair,&action,&actorViewer,0,1);
 assert(reuse_attack_draw(sinclair,&action,&actorViewer,1));
 assert(!reuse_attack_draw(sinclair,&action,&otherViewer,1));
 assert(!reuse_attack_draw(sinclair,&otherAction,&actorViewer,1));
 play(sinclair,lotus,8,0,1101502,0,0,9,0);
 assert(sinclair->attackDrawRow==lotus->row); /* Latch the delivered body. */
 remember_attack_draw(yisang,&otherAction,&otherViewer,0,1);
 assert(reuse_attack_draw(yisang,&otherAction,&otherViewer,0));
 assert(!reuse_attack_draw(yisang,&otherAction,&otherViewer,1));
 remember_attack_draw(yisang,&otherAction,&otherViewer,1,0);
 assert(reuse_attack_draw(yisang,&otherAction,&otherViewer,0)&&attack_draw_row(yisang,0)==1);
 assert(reuse_attack_draw(yisang,&otherAction,&otherViewer,1)&&attack_draw_row(yisang,1)==0);
 assert(ch9_default_defense_slot("1354_RingFinger_DiscipleAppearance",1021504)==3);
 assert(ch9_default_defense_slot("1336_RingFinger_Disciple_CastoffAppearance",1021508)==2);
 assert(!ch9_default_defense_slot("1354_RingFinger_DiscipleAppearance",1021508));
 assert(ch9_default_defense_slot("1322_Pinky_Father2pAppearance",1041504)==2);
 assert(ch9_default_defense_slot("1348_Index_father_Phase2Appearance",1011504)==2);
 /* A separate action with two original coins and a stock reuse of the last.
    A third log is a fresh event even when the same delegate and asset are used. */
 static Obj lotusAction;
 sinclair->observedAction=&lotusAction;view.field[14]=(uintptr_t)&lotusAction;
 actorViewer.field[19]=(uintptr_t)&lotusLogList;
 for(int i=0;i<3;i++){
  lotusLogs[i].field[1]=i;
  lotusLogs[i].field[2]=i==0?0:1;
  lotusLogs[i].field[3]=i==2;
 }
 play(sinclair,lotus,8,1,1101502,0,0,9,0);
 assert(sinclair->playback.nativeCoin.log==&lotusLogs[0]);
 play(sinclair,lotus,8,0,1101502,1,1,9,1);
 beforeDuplicate=deliveries;
 beforeGeneration=sinclair->playbackGeneration;
 assert(chapter_forward(sinclair,lotus,8,0,1101502,&lotusAction,1,1,1,1,
                       &controller,1,&manager)==lotus->app);
 assert(deliveries==beforeDuplicate&&sinclair->playbackGeneration==beforeGeneration);
 lotusLogCount=3;
 play(sinclair,lotus,8,3,1101502,2,1,9,1);
 assert(sinclair->playbackGeneration!=beforeGeneration&&sinclair->playback.nativeCoin.log==&lotusLogs[2]&&
        sinclair->playback.nativeCoin.rerolled&&sinclair->playback.nativeCoin.origin==1);
 assert(!chapter_native_coin(sinclair,&lotusAction,1).log);
 assert(!chapter_native_coin(sinclair,&otherAction,2).log);
 puts("PASS stock Lien weapon repeats and stock Lotus conditional reuse have distinct coin ownership; duplicate deliveries suppressed");
 puts("PASS actual chapter receiver calls for mirror Lotus/Rien, repeat requests, revision and unit isolation, action draw scope");
 return 0;
}
