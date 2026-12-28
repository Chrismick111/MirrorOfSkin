#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "sinners_native.c"

/* Offline regression test for player-hosted AbnormalityAppearance guards.
   Real abnormality models must keep calling the original game overrides;
   player models must fall back to base CharacterAppearance callbacks. */

typedef struct { int id; } FakeClass;
typedef struct { void *methodPointer; } FakeMethod;
typedef struct { void *_battleUnitView; void *parts; } FakeApp;
typedef struct { void *_unitModel; void *_curAppearance; } FakeView;
typedef struct { int id; } FakeModel;
typedef struct { int id; } FakeParts;

static FakeClass kMono={1}, kCharApp={2}, kAbnApp={3}, k8166={4}, kModel={5}, kAbnModel={6}, kPlayerModel={7}, kParts={8};
static FakeApp appPlayer={0}, appEnemy={0}, appNormal={0};
static FakeView viewPlayer={0}, viewEnemy={0}, viewNormal={0};
static FakeModel modelPlayer={1}, modelEnemy={2};
static FakeParts parts={1};
static Skin skin={0};

static int refreshStateCalls,refreshEffectsCalls,baseChoiceCalls,viewOrigCalls;
static int baseAnimCalls,origAnimCalls,baseDamagedCalls,origDamagedCalls;
static int baseDeadCalls,origDeadCalls,origCorpseCalls;
static int partsInitCalls,partsResetCalls,partsFailReset;
static int lastAnim;
static void *lastTakeSkill,*lastTarget,*lastViewArg,*lastMiArg;

static void base_choice(void *self,void *mi){(void)mi;assert(self==&appPlayer||self==&appEnemy);baseChoiceCalls++;}
static void base_anim(void *self,int i,void *mi){(void)mi;assert(self==&appPlayer||self==&appEnemy);lastAnim=i;baseAnimCalls++;}
static void base_damaged(void *self,void *takeSkill,void *target,void *mi){(void)mi;lastTakeSkill=takeSkill;lastTarget=target;baseDamagedCalls++;}
static float base_dead(void *self,void *mi){(void)mi;(void)self;baseDeadCalls++;return 0.0f;}
static void orig_view(void *view,void *mi){lastViewArg=view;lastMiArg=mi;viewOrigCalls++;}
static void orig_8166_choice(void *self,void *mi){(void)mi;(void)self;viewOrigCalls++;}
static void orig_8166_anim(void *self,int i,void *mi){(void)mi;(void)self;lastAnim=i;origAnimCalls++;}
static void orig_8166_damaged(void *self,void *takeSkill,void *target,void *mi){(void)mi;lastTakeSkill=takeSkill;lastTarget=target;origDamagedCalls++;}
static float orig_8166_dead(void *self,void *mi){(void)mi;(void)self;origDeadCalls++;return 1.5f;}
static void orig_8166_corpse(void *self,void *mi){(void)mi;(void)self;origCorpseCalls++;}

static FakeMethod mi_base_choice={(void *)base_choice};
static FakeMethod mi_base_anim={(void *)base_anim};
static FakeMethod mi_base_damaged={(void *)base_damaged};
static FakeMethod mi_ab_dead={(void *)base_dead};
enum { INV_REFRESH_STATE=101, INV_REFRESH_EFFECTS, INV_PARTS_INIT, INV_PARTS_RESET };

static void *test_class(void *obj){
 if(obj==&appPlayer||obj==&appEnemy)return &k8166;
 if(obj==&appNormal)return &kCharApp;
 if(obj==&viewPlayer||obj==&viewEnemy||obj==&viewNormal)return &kCharApp;
 if(obj==&modelPlayer)return &kPlayerModel;
 if(obj==&modelEnemy)return &kAbnModel;
 if(obj==&parts)return &kParts;
 return &kCharApp;
}
static void *test_parent(void *klass){
 if(klass==&k8166)return &kAbnApp;
 if(klass==&kAbnApp)return &kCharApp;
 if(klass==&kCharApp)return &kMono;
 if(klass==&kAbnModel)return &kModel;
 if(klass==&kPlayerModel)return &kModel;
 return NULL;
}
static void *test_field(void *klass,const char *name){
 if(klass==&kCharApp&&!strcmp(name,"_battleUnitView"))return (void *)(uintptr_t)1;
 if(klass==&kCharApp&&!strcmp(name,"parts"))return (void *)(uintptr_t)2;
 return NULL;
}
static size_t test_offset(void *field){
 if(field==(void *)(uintptr_t)1)return offsetof(FakeApp,_battleUnitView);
 if(field==(void *)(uintptr_t)2)return offsetof(FakeApp,parts);
 return 0;
}
static void *test_method(void *klass,const char *name,int args){
 if(klass==&kParts&&!strcmp(name,"Init")&&args==1)return (void *)(uintptr_t)INV_PARTS_INIT;
 if(klass==&kParts&&!strcmp(name,"ResetParts")&&args==0)return (void *)(uintptr_t)INV_PARTS_RESET;
 return NULL;
}
static const char *test_class_name(void *klass){return klass==&kParts?"AbnormalityParts":klass==&kCharApp?"CharacterAppearance":"Other";}
static void *test_unbox(void *value){return value;}
static void *test_invoke(void *method,void *object,void **args,void **exception){
 *exception=NULL;
 uintptr_t id=(uintptr_t)method;
 if(id==INV_REFRESH_STATE){
  assert(object==&viewPlayer&&args&&args[0]==&modelPlayer);
  assert(*(uint8_t *)args[1]==0&&*(uint8_t *)args[2]==1);
  refreshStateCalls++;return NULL;
 }
 if(id==INV_REFRESH_EFFECTS){assert(object==&viewPlayer);refreshEffectsCalls++;return NULL;}
 if(id==INV_PARTS_INIT){
  assert(object==&parts&&args&&args[0]==&appPlayer);partsInitCalls++;return NULL;
 }
 if(id==INV_PARTS_RESET){
  assert(object==&parts&&partsInitCalls==1);
  if(partsFailReset){*exception=(void *)(uintptr_t)1;return NULL;}
  partsResetCalls++;return NULL;
 }
 assert(0);return NULL;
}

int main(void){
 static void *apis[37]={0};api=apis;
 apis[API_OBJECT_CLASS]=test_class;apis[API_PARENT]=test_parent;
 apis[API_FIELD]=test_field;apis[API_FIELD_OFFSET]=test_offset;
 apis[API_METHOD]=test_method;apis[API_INVOKE]=test_invoke;
 apis[API_UNBOX]=test_unbox;apis[API_CLASS_NAME]=test_class_name;

 appPlayer._battleUnitView=&viewPlayer;appPlayer.parts=&parts;
 appEnemy._battleUnitView=&viewEnemy;
 viewPlayer._unitModel=&modelPlayer;viewPlayer._curAppearance=&appPlayer;
 viewEnemy._unitModel=&modelEnemy;viewEnemy._curAppearance=&appEnemy;
 viewNormal._unitModel=&modelPlayer;viewNormal._curAppearance=&appNormal;
 skin.app=&appPlayer;

 c_appearance=&kCharApp;c_abnormalityAppearance=&kAbnApp;c_abnormalityModel=&kAbnModel;
 g_appViewOffset=offsetof(FakeApp,_battleUnitView);
 g_viewModelOffset=offsetof(FakeView,_unitModel);
 g_viewAppearanceOffset=offsetof(FakeView,_curAppearance);
 g_playerAppearanceCompat=1;
 m_baseBeforeChoice=(void *)&mi_base_choice;
 m_baseAnimEvent=(void *)&mi_base_anim;
 m_baseDamagedAfter=(void *)&mi_base_damaged;
 m_abDeadEvent=(void *)&mi_ab_dead;
 m_viewRefreshState=(void *)(uintptr_t)INV_REFRESH_STATE;
 m_viewRefreshEffects=(void *)(uintptr_t)INV_REFRESH_EFFECTS;
 orig_viewAfterChoice=(void *)orig_view;
 orig_8166AfterChoice=(void *)orig_8166_choice;
 orig_8166AnimEvent=(void *)orig_8166_anim;
 orig_8166DamagedAfter=(void *)orig_8166_damaged;
 orig_8166DeadEvent=(void *)orig_8166_dead;
 orig_8166CorpseSack=(void *)orig_8166_corpse;

 /* Enemy 8166 keeps the exact original view callback. */
 guarded_view_after_choice(&viewEnemy,(void *)(uintptr_t)0x1234);
 assert(viewOrigCalls==1&&lastViewArg==&viewEnemy&&lastMiArg==(void *)(uintptr_t)0x1234);
 assert(refreshStateCalls==0&&refreshEffectsCalls==0&&baseChoiceCalls==0);
 /* Normal player appearances also keep the original view callback. */
 guarded_view_after_choice(&viewNormal,NULL);
 assert(viewOrigCalls==2&&refreshStateCalls==0&&baseChoiceCalls==0);
 /* Player-hosted AbnormalityAppearance runs RefreshState/RefreshEffects and
    the base callback instead of the enemy override. */
 guarded_view_after_choice(&viewPlayer,(void *)(uintptr_t)0x5678);
 assert(viewOrigCalls==2&&refreshStateCalls==1&&refreshEffectsCalls==1&&baseChoiceCalls==1);

 /* 8166 override hooks: player falls back to base; enemy calls original. */
 guarded_8166_after_choice(&appPlayer,NULL);assert(baseChoiceCalls==2&&viewOrigCalls==2);
 guarded_8166_after_choice(&appEnemy,NULL);assert(viewOrigCalls==3);
 guarded_8166_anim_event(&appPlayer,11,NULL);assert(baseAnimCalls==1&&lastAnim==11&&origAnimCalls==0);
 guarded_8166_anim_event(&appEnemy,13,NULL);assert(origAnimCalls==1&&lastAnim==13&&baseAnimCalls==1);
 void *skill=(void *)(uintptr_t)0x11,*target=(void *)(uintptr_t)0x22;
 guarded_8166_damaged_after(&appPlayer,skill,target,NULL);
 assert(baseDamagedCalls==1&&lastTakeSkill==skill&&lastTarget==target&&origDamagedCalls==0);
 guarded_8166_damaged_after(&appEnemy,skill,target,NULL);
 assert(origDamagedCalls==1&&lastTakeSkill==skill&&lastTarget==target);
 guarded_8166_corpse_sack(&appPlayer,NULL);assert(origCorpseCalls==0);
 guarded_8166_corpse_sack(&appEnemy,NULL);assert(origCorpseCalls==1);
 assert(guarded_8166_dead_event(&appPlayer,NULL)==0.0f&&baseDeadCalls==1&&origDeadCalls==0);
 assert(guarded_8166_dead_event(&appEnemy,NULL)==1.5f&&origDeadCalls==1);

 /* Safe player part init invokes Init(app) then ResetParts and contains failure. */
 initialize_abnormality_parts(&skin);
 assert(partsInitCalls==1&&partsResetCalls==1);
 partsFailReset=1;partsInitCalls=0;partsResetCalls=0;
 initialize_abnormality_parts(&skin);
 assert(partsInitCalls==1&&partsResetCalls==0);
 partsFailReset=0;
 puts("PASS player-hosted AbnormalityAppearance guards preserve enemy paths and adapt player paths");
 return 0;
}
