/* Exercise only the existing offline motion delivery path with a fake viewer. */
#define main old_camera_main
#include "test_camera_lifecycle.c"
#undef main
static Obj actor,actionLog,model;
static int skill=1051204, calls, gotGroup,gotIndex, failures;
static void *testfield(void *cls,const char *name){
 if(!strcmp(name,"_actor"))return (void *)6;
 if(!strcmp(name,"_currentSkillModel"))return (void *)7;
 return fake_field(cls,name);
}
static void *model_class(void *obj){return obj==&model?&model:fake_class(obj);}
static void *method(void *cls,const char *name,int n){
 if(cls==&model&&!strcmp(name,"GetSkillID"))return (void *)150;
 return fake_method(cls,name,n);
}
static void *invoke(void *fn,void *obj,void **args,void **exc){
 if(fn==(void *)150){assert(obj==&model);*exc=NULL;return &skill;}
 return fake_invoke(fn,obj,args,exc);
}
static void *ptr(void *v){return v;}
static char *typename_for_test(void *v){return "System.Int32";}
static void noop(void *v){(void)v;}
static void receiver(void *body,int group,uint8_t a1,int part,uint8_t a3,void *cb,uint8_t a5,void *mi){
 assert(body==&app&&cb==&controller&&mi==&manager&&a1==1&&a3==1&&a5==1);
 ++calls;gotGroup=group;gotIndex=part;
}
static void query(int coin,int source,int wantGroup,int wantIndex){
 Unit *u=g_units;int before=calls;
 actor.field[15]=coin;u->coinIndex=coin;u->coinLast=coin==1;
 change_motion_hook(&app,10,1,source,1,&controller,1,&manager);
 assert(calls==before+1);
 printf("skill=%d coin=%d src=10:%d got=%d:%d expected=%d:%d\n",skill,coin,source,gotGroup,gotIndex,wantGroup,wantIndex);
 if(gotGroup!=wantGroup||gotIndex!=wantIndex)failures++;
}
int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=model_class;table[API_PARENT]=fake_parent;table[API_CLASS]=fake_lookup;
 table[API_FIELD]=testfield;table[API_FIELD_OFFSET]=fake_offset;
 table[API_METHOD]=method;table[API_INVOKE]=invoke;table[API_TYPE_NAME]=typename_for_test;
 table[API_RETURN_TYPE]=ptr;table[API_FREE]=noop;table[API_UNBOX]=ptr;
 Config cfg={.enabled=1,.heartbeat=GetTickCount()};g_cfg=&cfg;
 orig_changeMotion=receiver;g_rowCount=1;
 reset();Unit *u=g_units;Skin *s=&u->skins[0];
 u->used=1;u->view=&view;u->baseApp=&owner;u->sinner=105;u->last=0;
 u->observedAction=&actionLog;u->observedViewer=&actor;u->observedCoinField=u->viewerActive=1;
 u->observedCoinOffset=15*sizeof(uintptr_t);
 view.field[13]=(uintptr_t)&app;view.field[14]=(uintptr_t)&actionLog;
 actor.field[5]=(uintptr_t)&view;actor.field[6]=(uintptr_t)&model;
 strcpy(u->baseName,"10512_Meursault_LeiHengAppearance");s->used=1;s->app=&app;
 strcpy(s->look,"1145_Thumb_LeiHengAppearance");strcpy(g_rows[0].appearance_name,s->look);
 strcpy(g_rows[0].identity,"story_1145_Thumb_LeiHengAppearance");g_rows[0].story=1;g_rows[0].excluded=0x10000001u;
 u->coinKnown=u->coinDefense=1;u->coinMotion=10;u->coinTier=1;
 s->motionCounts[10]=1;s->motionCounts[13]=2;s->ordinaryClips[13]=3;
 assert(chapter_skill_id(u,&actionLog)==1051204);
 assert(sr_verified_paired_attack(s->motionCounts,paired_source(u,s),motion_identity(s),10,-1)==13);
 query(0,0,13,0);query(1,1,13,1);query(0,0,13,0);query(1,1,13,1);
 skill=1051203;query(0,0,10,0);skill=1051204;
 s->motionCounts[13]=1;query(0,0,10,0);s->motionCounts[13]=2;
 s->ordinaryClips[13]=1;query(0,0,10,0);s->ordinaryClips[13]=3;
 actor.field[5]=(uintptr_t)&foreign;query(0,0,10,0);actor.field[5]=(uintptr_t)&view;
 query(0,-1,10,-1);query(0,1,10,0);
 g_rows[0].excluded|=2;query(0,0,10,0);g_rows[0].excluded&=~2u;
 view.field[13]=(uintptr_t)&owner;query(0,0,10,0);view.field[13]=(uintptr_t)&app;
 u->preserveSpecial=1;query(0,0,10,0);u->preserveSpecial=0;
 u->coinMotion=9;query(0,0,10,0);u->coinMotion=10;
 query(0,0,13,0);query(1,1,13,1);
 strcpy(u->baseName,"10508_Meursault_KimSatGatAppearance");query(0,0,10,0);
 printf("total=%d failures=%d\n",calls,failures);return failures?2:0;
}
