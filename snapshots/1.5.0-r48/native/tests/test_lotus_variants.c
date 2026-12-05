#define main previous_voice_main
#include "test_voice_dispatch.c"
#undef main

typedef struct {const char *event;float gain;int starts;} Sample;
static int registrations,utterances;
static float added_gain;
static Sample mirrorLine={"event:/Voice/9SV-BAT4-BR_3-01",1};
static Sample sourceLine={"event:/Voice/battle_s3_11015_1_7",1};
static Sample sfx={"event:/SFX/Battle/Slash",0.75f};
static Sample foreignVoice={"event:/Voice/battle_s3_11015_1_7",0.9f};
static int describe(void *instance,void **description){*description=instance;return 0;}
static int event_path(void *description,char *path,int cap,int *size){
 *size=snprintf(path,cap,"%s",((Sample*)description)->event)+1;return *size>cap;
}
static int gain(void *instance,float value){((Sample*)instance)->gain=value;return 0;}
static int start(void *instance){((Sample*)instance)->starts++;return 0;}
static uint8_t register_original(void *mixer,void *app,uintptr_t instance,void *segment,void *mi){
 registrations++;kira_audio_start((void *)instance);return 1;
}
static void *add_original(uintptr_t instance,int id,int type,float volume,uint8_t custom,float length,
                         void *alternate,uint8_t blocked,void *subtitle,uint8_t duck,uint8_t interrupt,void *mi){
 added_gain=volume;return &stock_event;
}
static void *story_dialogue_stub(int id,void *key,void *view,uint8_t special,uint8_t custom,float length,void *mi){
 assert(id==1318&&view==g_units[0].view&&length>0);
 utterances++;
 print_bubble_hook(id,key,length,custom,NULL);
 return &stock_event;
}
static void setup_view(Unit *u,Skin *skin,TestView *view,void *app,const char *look){
 u->used=1;u->view=view;u->baseApp=&uiToken;u->chapterBattleModel=&uiToken;u->stageRevision=8;
 strcpy(u->baseName,"11015_Sinclair_PinkyFinger_DiscipleAppearance");
 skin->used=1;skin->row=0;skin->app=app;strcpy(skin->look,look);
 skin->chapterActor=sr_chapter_actor(u->baseName,skin->look);
 view->cached=app;view->appearance=app;view->manager=&uiToken;
}

int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=object_class;table[API_PARENT]=no_parent;table[API_FIELD]=field_named;table[API_FIELD_OFFSET]=field_offset;
 table[API_CLASS]=mock_class;table[API_METHOD]=mock_method;table[API_FIELD_VALUE]=field_value;table[API_INVOKE]=mock_invoke;
 table[API_UNBOX]=object_class;table[API_STRING_NEW]=new_strobj;table[API_OBJECT_NEW]=new_dialog;
 table[API_ROOT]=root_stub;table[API_UNROOT]=unroot_stub;
 Config cfg={.enabled=1,.heartbeat=GetTickCount()};g_cfg=&cfg;g_rowCount=1;c_voiceGenerator=&uiToken;
 orig_printBubble=stock_bubble;orig_registerAppearanceVoice=register_original;
 orig_addMultiVoice=add_original;
 kiraDescription=describe;kiraPath=event_path;orig_kiraStart=start;orig_kiraVolume=gain;
 Unit *u=&g_units[0];Skin *skin=&u->skins[0];TestView view={0};int app;
 setup_view(u,skin,&view,&app,"1353_Pinky_DiscipleAppearance");
 assert(lotus_voice_variant(u,skin)==LotusMirror);
 assert(!voice_timeline_hook(NULL,&app,(uintptr_t)&mirrorLine,NULL,NULL));
 assert(!registrations&&!mirrorLine.starts);
 kira_audio_start(&mirrorLine);assert(mirrorLine.gain==0); /* a late stock start remains silent */
 assert(voice_timeline_hook(NULL,&app,(uintptr_t)&sourceLine,NULL,NULL));
 assert(sourceLine.starts==1&&sourceLine.gain==0);
 Sample unowned={"event:/Voice/battle_s3_11015_1_7",1};
 multiHasView=1;
 assert(voice_add_hook((uintptr_t)&unowned,11015,1,0.7f,0,1,NULL,0,NULL,0,0,NULL)==&stock_event);
 assert(!kira_voice_find(&unowned)&&added_gain==0.7f);
 multiHasView=0;
 assert(voice_timeline_hook(NULL,&app,(uintptr_t)&sfx,NULL,NULL));
 assert(sfx.starts==1&&sfx.gain==0.75f);
 TestString inherited=test_string("9SV-BAT4-03");
 voiceView=u;print_bubble_hook(11015,&inherited,3,0,NULL);
 print_bubble_hook(1318,&inherited,3,0,NULL);voiceView=NULL;
 orig_multiVoice=story_dialogue_stub;
 assert(!voice_multi_dispatch(1318,&inherited,&view,0,0,3,NULL));
 assert(!centerShown&&!stockBubbles);
 sr_ui_settings_apply(SR_UI_VOICE_CONFIGURED,"test");
 assert(voice_timeline_hook(NULL,&app,(uintptr_t)&foreignVoice,NULL,NULL));
 assert(foreignVoice.starts==1&&foreignVoice.gain==0.9f);
 TestString original=test_string("battle_s3_11015_1_7");
 voiceView=u;print_bubble_hook(11015,&original,3,0,NULL);voiceView=NULL;
 assert(stockBubbles==1);
 sr_ui_settings_apply(SR_UI_VOICE_CONFIGURED|SR_UI_VOICE_ENABLED,"test");
 voiceView=u;print_bubble_hook(11015,&original,3,0,NULL);voiceView=NULL;
 assert(stockBubbles==1);

 setup_view(u,skin,&view,&app,"1318_Pinky_DiscipleAppearance");
 assert(lotus_voice_variant(u,skin)==LotusStory);
 Sample story={"event:/Voice/9SV-BAT4-BR_3-01",0.6f};
 assert(voice_timeline_hook(NULL,&app,(uintptr_t)&story,NULL,NULL));
 assert(story.gain==0.6f&&story.starts==1);
 Sample noDonor={"event:/Voice/battle_s3_11015_1_8",0.8f};
 assert(voice_timeline_hook(NULL,&app,(uintptr_t)&noDonor,NULL,NULL));
 assert(noDonor.gain==0&&noDonor.starts==1);
 assert(kira_voice_find(&story));
 lotus_voice_changed(u,&app);assert(story.gain==0.6f);
 lotus_voice_changed(u,&foreignVoice);assert(story.gain==0&&story.starts==1&&sfx.gain==0.75f);
 m_playMultiVoice=(void *)9;orig_multiVoice=story_dialogue_stub;
 lotus_dialogue_queue(u,skin,LotusDialogueStart);lotus_dialogue_pump(u);
 assert(utterances==1&&centerShown==1&&lastTextOwner==1318&&roots==0);
 lotus_dialogue_queue(u,skin,LotusDialogueStart);lotus_dialogue_pump(u);
 assert(utterances==1&&centerShown==1);
 lotus_dialogue_queue(u,skin,LotusDialogueFirstS7);
 ++u->stageRevision;lotus_dialogue_pump(u);
 assert(utterances==1&&centerShown==1);
 setup_view(u,skin,&view,&app,"1353_Pinky_DiscipleAppearance");
 lotus_dialogue_queue(u,skin,LotusDialogueDeath);lotus_dialogue_pump(u);
 assert(utterances==1&&centerShown==1);
 int oldApp;
 Skin *old=&u->skins[1];*old=*skin;old->app=&oldApp;
 strcpy(old->look,"1318_Pinky_DiscipleAppearance");
 Sample late={"event:/Voice/9SV-BAT4-BR_3-01",1};
 int before=registrations;
 assert(!voice_timeline_hook(NULL,&oldApp,(uintptr_t)&late,NULL,NULL)&&registrations==before);
 kira_audio_start(&late);assert(late.gain==0);
 puts("PASS Lotus story audio and named bubble, mirror speech rejected, optional source mute, retained SFX, stale/duplicate dialogue rejected");
 return 0;
}
