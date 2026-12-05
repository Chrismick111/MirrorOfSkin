#define main previous_main
#include "test_camera_lifecycle.c"
#undef main

static int response_calls,expected_detail;
static void *response_receiver,*response_callback;
static void native_response(void *receiver,int detail,uint8_t a1,int index,uint8_t a3,void *cb,uint8_t a5,void *mi){
 assert(detail==expected_detail&&index==0&&a1==1&&a3==1&&a5==1);
 assert(cb==response_callback);
 response_calls++;response_receiver=receiver;
}
static void *native_motion(void *receiver,int detail,uint8_t exact,void *mi){
 assert(detail==expected_detail&&exact==1);
 return receiver;
}
static Unit *make_pair(int slot,Obj *body,Obj *base,Obj *unit,const char *identity,const char *look){
 Unit *u=&g_units[slot];
 u->used=1;u->view=unit;u->baseApp=base;u->sinner=(unsigned)atoi(identity)/100;u->last=0;
 u->stageRevision=5;u->stageShown=1;u->chapterBattleModel=&manager;
 strcpy(u->baseName,identity);
 Skin *skin=&u->skins[0];skin->used=1;skin->app=body;
 strcpy(skin->look,look);skin->chapterActor=sr_chapter_actor(identity,look);
 assert(skin->chapterActor);
 skin->chapterRole[2]=skin->chapterRole[3]=1;
 body->field[0]=base->field[0]=unit->field[0]=1;
 unit->field[13]=(uintptr_t)body;
 return u;
}
int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;
 table[API_CLASS]=fake_lookup;table[API_FIELD]=fake_field;table[API_FIELD_OFFSET]=fake_offset;
 table[API_METHOD]=fake_method;table[API_INVOKE]=fake_invoke;
 Config cfg={0};cfg.enabled=1;cfg.heartbeat=GetTickCount();g_cfg=&cfg;g_busy=1;
 defenseMotions[2]=defenseMotions[3]=1;g_rowCount=1;
 Unit *u=make_pair(0,&app,&foreign,&view,"10716_Heathcliff_Thumb_DiscipleAppearance","1306_Thumb_DiscipleAppearance");
 Unit *other=make_pair(1,&actorPivot,&enemyPivot,&controller,"10115_YiSang_Index_FatherAppearance","1347_Index_fatherAppearance");
 orig_changeMotion=native_response;orig_getMotion=native_motion;response_callback=&owner;
 expected_detail=3;
 assert(get_motion_hook(&foreign,3,1,NULL)==&app);
 change_motion_hook(&foreign,3,1,0,1,response_callback,1,NULL);
 assert(response_calls==1&&response_receiver==&app&&u->playback.callback==response_callback);
 assert(u->playback.chapterAction==ChapterActionGuard&&u->playback.parentId==10716&&u->playback.childId==1306);
 assert(u->playback.battle==&manager&&u->playback.appearanceRevision==5&&other->playback.generation==0);
 expected_detail=2;
 change_motion_hook(&enemyPivot,2,1,0,1,response_callback,1,NULL);
 assert(response_calls==2&&response_receiver==&actorPivot&&other->playback.chapterAction==ChapterActionEvade);
 assert(u->playback.chapterAction==ChapterActionGuard);
 other->skins[0].chapterRole[2]=-1;
 assert(get_motion_hook(&enemyPivot,2,1,NULL)==&enemyPivot);
 assert(chapter_native_guard_timing(1071605,12));
 assert(!chapter_native_guard_timing(1071606,12)&&!chapter_native_guard_timing(1071605,11));

 PlaybackContext *p=&other->playback;
 p->detail=7;p->part=0;p->status=PlaybackPlaying;
 const SrChapterCue *cue=chapter_find_cue(p,"9SV-BAT17-BR1-1-03");
 assert(cue&&!strcmp(cue->timeline,"Index_father_S1_Timeline_1"));
 assert(!chapter_find_cue(p,"9SV-BAT17-BR1-1-01"));
 p->part=1;assert(chapter_find_cue(p,"9SV-BAT17-BR1-1-01"));
 assert(!chapter_find_cue(p,"9SV-BAT17-BR1-1-03"));
 SrVoiceCue caption={.appearance=&actorPivot,.battle=&manager,.generation=p->generation,.appearanceRevision=5};
 assert(chapter_caption_current(other,&other->skins[0],&caption));
 assert(!chapter_caption_current(u,&u->skins[0],&caption));
 ++other->stageRevision;assert(!chapter_caption_current(other,&other->skins[0],&caption));
 --other->stageRevision;++other->playbackGeneration;
 assert(!chapter_caption_current(other,&other->skins[0],&caption));
 --other->playbackGeneration;other->chapterBattleModel=&enemyPivot;
 assert(!chapter_caption_current(other,&other->skins[0],&caption));
 puts("PASS paired Guard/Evade receiver, native callback, and per-unit battle/appearance/coin cue ownership");
 return 0;
}
