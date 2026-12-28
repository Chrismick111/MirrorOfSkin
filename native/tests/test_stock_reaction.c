#define main visible_attack_regression
#include "test_visible_attack.c"
#undef main

static uint8_t hasState=1;
static int mismatch,errors,queries;
static void *reaction_invoke(void *m,void *o,void **args,void **exc){
 if(m==(void*)205){
  assert(o==&stock&&*(int*)args[0]==0&&*(int*)args[1]==-201);
  *exc=errors?&stock:NULL;queries++;return &hasState;
 }
 if(mismatch&&m==(void*)102&&cachedDetail==4){static int fallback=0;*exc=NULL;return &fallback;}
 return clash_test_invoke(m,o,args,exc);
}
int main(void){
 open_test_profile();
 static void *table[40];api=table;table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;
 table[API_FIELD]=clash_test_field;table[API_FIELD_OFFSET]=fake_offset;table[API_METHOD]=clash_test_method;
 table[API_INVOKE]=reaction_invoke;table[API_ROOT]=root;table[API_UNROOT]=unroot;table[API_UNBOX]=unbox;
 Config cfg={0};cfg.enabled=1;cfg.heartbeat=GetTickCount();g_cfg=&cfg;
 Unit *u=&g_units[0];u->used=1;u->baseApp=&source;u->view=&view;u->last=0;u->sinner=101;
 view.fields[0]=(uintptr_t)&donor;donor.fields[1]=source.fields[1]=view.fields[1]=1;
 Skin *skin=u->skins;skin->used=1;skin->app=&donor;skin->go=&donorGo;
 strcpy(skin->look,"10101_YiSang_BaseAppearance");strcpy(u->baseName,skin->look);
 orig_changeMotion=change;orig_getMotion=motion;g_rowCount=1;
 m_getMotion=(void*)101;m_animatorHasState=(void*)205;matthiasHashesReady=1;matthiasHitHashes[0][1]=-201;
 donor.fields[4]=(uintptr_t)&stock;clashMotion.fields[4]=(uintptr_t)&clashList;
 cache_clash_roles(skin);
 assert(!skin->clashCount[4]&&skin->chapterRole[4]<0);
 if(hit_receiver(u,skin,&donor)!=&donor){
  puts("REPRO: visible stock Animator Damaged with zero timelines sent to hidden base");
  close_test_profile();return 41;
 }
 assert(hit_receiver(u,skin,&source)==&donor);
 for(int n=0;n<2;n++){
  void *from=n?&donor:&source;
  visible_watch_begin(u,skin,8,1);
  assert(route_visible_hit(from,1,-1,0,(void*)87,0,NULL));
  assert(calls==n+1&&lastReceiver==&donor&&lastDetail==4&&lastPart==-1&&lastCallback==(void*)87);
  assert(!visibleWatches[0].app&&view.fields[0]==(uintptr_t)&donor);
 }
 puts("PASS same-look hit after coin 2, both request origins, one delivery each, callback preserved");
 strcpy(skin->look,"10201_Faust_BaseAppearance");cache_clash_roles(skin);
 assert(hit_receiver(u,skin,&source)==&donor);
 hasState=0;assert(hit_receiver(u,skin,&donor)==&source);
 hasState=1;errors=1;assert(hit_receiver(u,skin,&source)==&source);errors=0;
 donor.fields[4]=0;assert(hit_receiver(u,skin,&donor)==&source);donor.fields[4]=(uintptr_t)&stock;
 mismatch=1;cache_clash_roles(skin);assert(hit_receiver(u,skin,&donor)==&source);mismatch=0;
 ImportedConfig empty={0};skin->imported=&empty;cache_clash_roles(skin);assert(hit_receiver(u,skin,&donor)==&source);
 skin->imported=NULL;skin->bundledPolicy=&empty;cache_clash_roles(skin);assert(hit_receiver(u,skin,&donor)==&source);
 skin->bundledPolicy=NULL;cache_clash_roles(skin);
 skin->chapterRole[4]=1;skin->clashCount[4]=1;hasState=0;assert(hit_receiver(u,skin,&source)==&donor);
 assert(queries>0);puts("PASS other persona, missing state/Animator, query failure, wrong slot, imported and bundled policy, timeline");
 close_test_profile();return 0;
}
