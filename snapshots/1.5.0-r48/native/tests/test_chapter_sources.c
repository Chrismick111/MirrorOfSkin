#define main legacy_test_main
#include "test_camera_lifecycle.c"
#undef main

enum {ParseKeyword=271, HasKeyword, ReadStack, BindEffect, InitEffect, SelectEffect, FireVisible};
static Obj model,trail,effectState,fire;
static int keyword, heatStack, activeKey, armor, failed;
static int wireIndex,bindCalls,initCalls,stockTrailCalls;
static uint8_t boxedBool,wireReady;
static const char *label;

static void *same(void *p){return p;}
static void *object_class(void *obj){
 if(obj==&keyword)return (void *)43;
 if(obj==&model)return (void *)44;
 if(obj==&trail)return (void *)45;
 if(obj==&effectState)return (void *)46;
 return (void *)1;
}
static void *lookup_class(void *image,const char *ns,const char *name){
 if(!strcmp(name,"Enum"))return (void *)42;
 if(!strcmp(name,"BUFF_UNIQUE_KEYWORD"))return (void *)43;
 return NULL;
}
static void *method_iter(void *klass,void **iter){
 uintptr_t i=(uintptr_t)*iter;
 *iter=(void *)(i+1);
 if(klass==(void *)42)return i?NULL:(void *)ParseKeyword;
 if(klass==(void *)45)return i?NULL:(void *)BindEffect;
 if(klass==(void *)46)return i?NULL:(void *)SelectEffect;
 return klass==(void *)44?(i==0?(void *)HasKeyword:i==1?(void *)ReadStack:NULL):NULL;
}
static const char *method_name(void *method){
 if(method==(void *)ParseKeyword)return "Parse";
 if(method==(void *)BindEffect)return "InitAppearance";
 if(method==(void *)SelectEffect)return "SetEffectIndex";
 return method==(void *)HasKeyword?"HasActivatedBuff":"GetActivatedBuffStack";
}
static uint32_t param_count(void *method){
 if(method==(void *)BindEffect||method==(void *)SelectEffect)return 1;
 return method==(void *)ParseKeyword?3:2;
}
static void *param_type(void *method,uint32_t n){
 static const char *const parse[]={"System.Type","System.String","System.Boolean"};
 if(method==(void *)BindEffect)return (void *)"SD.CharacterAppearance";
 if(method==(void *)SelectEffect)return (void *)"System.Int32";
 return method==(void *)ParseKeyword?(void *)parse[n]:n?(void *)"System.Boolean":(void *)"BUFF_UNIQUE_KEYWORD";
}
static void *result_type(void *method){
 if(method==(void *)ParseKeyword)return (void *)"System.Object";
 if(method==(void *)BindEffect||method==(void *)InitEffect||method==(void *)SelectEffect)return (void *)"System.Void";
 return method==(void *)HasKeyword?(void *)"System.Boolean":(void *)"System.Int32";
}
static char *type_text(void *p){return p;}
static void release_text(void *p){}
static void *set_label(const char *text){label=text;return (void *)text;}
static void *lookup_method(void *klass,const char *name,int n){
 if(klass==(void *)46&&!n&&!strcmp(name,"Initialize"))return (void *)InitEffect;
 return fake_method(klass,name,n);
}
static void *lookup_field(void *klass,const char *name){
 if(!strcmp(name,"_unitModel")||!strcmp(name,"_burfState")||!strcmp(name,"isInitialize"))return (void *)3;
 if(!strcmp(name,"_characterAppearance")||!strcmp(name,"_currentEffectIndex"))return (void *)4;
 return fake_field(klass,name);
}
static void *field_type(void *field){return field==(void *)3?(void *)"System.Boolean":(void *)"System.Int32";}
static void *field_value(void *field,void *obj){
 assert(obj==&effectState);
 return field==(void *)3?(void *)&wireReady:(void *)&wireIndex;
}
static void *invoke_game(void *method,void *obj,void **args,void **exc){
 *exc=NULL;
 if(method==(void *)ParseKeyword){
  const char *const keys[]={"HeatingWireIshmael","BurningWoundYisang","Blandishment","FutureEyeOffRodion","SilverOpportunity","IronMaidenPersonality"};
  for(int i=0;i<6;i++)if(!strcmp(label,keys[i])){keyword=20+i;return &keyword;}
  return NULL;
 }
 if(method==(void *)BindEffect){
  assert(obj==&trail&&args[0]==&app);bindCalls++;
  trail.field[2]=(uintptr_t)&effectState;trail.field[3]=(uintptr_t)&app;return NULL;
 }
 if(method==(void *)InitEffect){assert(obj==&effectState);wireReady=1;initCalls++;return NULL;}
 if(method==(void *)SelectEffect){assert(obj==&effectState&&wireReady);wireIndex=1+*(int *)args[0];return NULL;}
 if(method==(void *)FireVisible){assert(obj==&fire);return &boxedBool;}
 assert(obj==&model&&*(uint8_t *)args[1]==1);
 if(failed){*exc=&model;return NULL;}
 if(method==(void *)ReadStack){assert(*(int *)args[0]==20);return &heatStack;}
 assert(method==(void *)HasKeyword);
 boxedBool=*(int *)args[0]==activeKey||(*(int *)args[0]==25&&armor);
 return &boxedBool;
}
static void stock_trail(void *effect,uint8_t active,void *method){
 assert(method==&manager);stockTrailCalls++;
 boxedBool=effect==&trail&&active&&wireIndex==2;
}

int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=object_class;table[API_PARENT]=fake_parent;table[API_CLASS]=lookup_class;
 table[API_CLASS_TYPE]=same;table[API_TYPE_OBJECT]=same;
 table[API_METHOD]=lookup_method;table[API_METHODS]=method_iter;table[API_METHOD_NAME]=method_name;
 table[API_PARAM_COUNT]=param_count;table[API_PARAM]=param_type;table[API_RETURN_TYPE]=result_type;
 table[API_FIELD]=lookup_field;table[API_FIELD_OFFSET]=fake_offset;
 table[API_FIELD_TYPE]=field_type;table[API_FIELD_VALUE]=field_value;
 table[API_FREE]=release_text;table[API_TYPE_NAME]=type_text;table[API_STRING_NEW]=set_label;
 table[API_ROOT]=fake_root;table[API_UNROOT]=fake_unroot;table[API_UNBOX]=same;table[API_INVOKE]=invoke_game;
 Unit *u=&g_units[0];u->observedModel=&model;
 assert(chapter_observe(u,CH_WIRE)==0);
 heatStack=2;assert(chapter_observe(u,CH_WIRE)==1);
 heatStack=1;assert(chapter_observe(u,CH_WIRE)==1);
 heatStack=0;assert(chapter_observe(u,CH_WIRE)==0);
 failed=1;assert(chapter_observe(u,CH_WIRE)==-1);failed=0;
 activeKey=21;assert(chapter_observe(u,CH_MASK)==1);
 activeKey=22;assert(chapter_observe(u,CH_MASK)==0&&chapter_observe(u,CH_DON)==1);
 activeKey=23;assert(chapter_observe(u,CH_EYE)==1);
 activeKey=24;assert(chapter_observe(u,CH_FAUST)==1);
 activeKey=0;assert(chapter_observe(u,CH_FAUST)==-1);
 armor=1;assert(chapter_observe(u,CH_FAUST)==0&&roots==0);
 puts("PASS native main-key Buff reads for wire 0/2/1/0, mask, Don, eye, and Faust armor");
 u->view=&view;u->playbackGeneration=7;
 u->matthiasPhase=(SrChapterPhaseLock){.revision=2,.rank=1};
 u->matthiasUnseal=(MatthiasUnseal){.from=1,.resolved=2,.action=&manager,.viewer=&owner,.app=&app,.tailGeneration=7};
 u->playback=(PlaybackContext){.unit=&view,.action=&manager,.viewer=&owner,.receiver=&app,.visible=&app,
  .skill=1111508,.coin=0,.coinCount=1,.detail=12,.part=3,.generation=7,.status=PlaybackPlaying,.advanced=1,.lastClock=.28};
 assert(matthias_unseal_tail_voice_due(u)==-1);
 u->playback.lastClock=.30;assert(matthias_unseal_tail_voice_due(u)==1);
 u->playback.coinCount=4;assert(matthias_unseal_tail_voice_due(u)==-1);
 u->playback.coinCount=1;u->playback.part=0;assert(matthias_unseal_tail_voice_due(u)==-1);
 u->playback.part=3;u->playback.skill=1111503;assert(matthias_unseal_tail_voice_due(u)==-1);
 u->playback.skill=1111508;u->playbackGeneration++;assert(matthias_unseal_tail_voice_due(u)==-1);
 u->playbackGeneration--;u->matthiasUnseal.tailCueAttempted=2;assert(matthias_unseal_tail_voice_due(u)==-1);
 u->matthiasUnseal.tailCueAttempted=0;u->matthiasUnseal.cueSeen=2;assert(matthias_unseal_tail_voice_due(u)==-1);
 puts("PASS final-coin-only line waits for authored time and rejects full, ordinary, stale and duplicate playback");
 Config cfg={0};cfg.enabled=1;cfg.heartbeat=GetTickCount();g_cfg=&cfg;
 u->used=1;strcpy(u->baseName,"10814_Ishmael_MiddleFinger_DiscipleAppearacne");
 app.field[0]=1;view.field[13]=(uintptr_t)&app;view.field[2]=(uintptr_t)&model;
 Skin *skin=&u->skins[0];skin->used=1;skin->app=&app;
 strcpy(skin->look,"1328_MiddleFinger_discipleAppearance");
 skin->wireEffectCount=1;skin->wireEffects[0]=(WireEffect){.effect=&trail,.state=&effectState,.fire=&fire};
 orig_wireEffectActive=stock_trail;m_getActiveInHierarchy=(void *)FireVisible;
 heatStack=2;chapter_wire_effect_active_hook(&trail,1,&manager);
 assert(wireIndex==2&&bindCalls==1&&initCalls==1&&stockTrailCalls==1&&boxedBool);
 chapter_wire_effect_active_hook(&foreign,1,&manager);
 assert(wireIndex==2&&bindCalls==1&&initCalls==1&&stockTrailCalls==2&&!boxedBool);
 chapter_wire_effect_active_hook(&trail,0,&manager);
 assert(wireIndex==2&&stockTrailCalls==3&&!boxedBool);
 heatStack=0;chapter_wire_effect_active_hook(&trail,1,&manager);
 assert(wireIndex==1&&bindCalls==1&&initCalls==1&&stockTrailCalls==4&&!boxedBool&&roots==0);
 skin->internalStage=1;
 failed=1;chapter_wire_effect_active_hook(&trail,1,&manager);failed=0;
 assert(wireIndex==1&&stockTrailCalls==5&&!boxedBool);
 view.field[2]=(uintptr_t)&foreign;
 heatStack=2;chapter_wire_effect_active_hook(&trail,1,&manager);
 assert(wireIndex==1&&stockTrailCalls==6&&!boxedBool&&roots==0);
 puts("PASS stock Fire1 selects r_2 with heat and r_1 at expiry, with one bind and original activation per request");
 puts("PASS failed Buff query or stale UnitModel leaves stock trail activation alone");
 return 0;
}
