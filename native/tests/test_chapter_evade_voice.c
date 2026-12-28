/* Exercise production script dispatch -> create -> add -> volume/start and bubble.
   No game or audio hardware is involved. */
#define main prior_voice_dispatch_main
#include "test_voice_dispatch.c"
#undef main

static int mode,tries,donors,adds,played,failures,muted,registeredId,created,refuseKey;
static const char *tag;
static char eventKey[160],observed[160];
static float level;
static unsigned token=100;
static void *test_string_new(const char *text){
 if(refuseKey&&!strcmp(text,"9SV-BAT8-08"))return NULL;
 return new_strobj(text);
}
static int event_path(void *p,char *out,int cap,int *n){
 *n=snprintf(out,cap,"event:/Voice/%s",eventKey)+1;return *n>cap;
}
static int audio_gain(void *p,float g){level=g;return 0;}
static int audio_start(void *p){++played;muted+=level==0;strcpy(observed,eventKey);return 0;}
static uintptr_t create_event(void *path,uint8_t variant,void *mi){created++;return ++token;}
static void *add_event(uintptr_t inst,int id,int type,float gain,uint8_t custom,float length,
                       void *alt,uint8_t blocked,void *sub,uint8_t duck,uint8_t interrupt,void *mi){
 ++adds;registeredId=id;
 if(mode==2&&!strcmp(eventKey,"9SV-BAT8-08"))return NULL;
 kira_audio_volume((void*)inst,gain);
 kira_audio_start((void*)inst);
 return &stock_event;
}
static void *play_event(int id,void *key,void *view,uint8_t special,uint8_t custom,float length,void *mi){
 ++tries;donors+=id==1314;
 assert(sr_voice_string_text(key,eventKey,sizeof(eventKey)));
 if(mode==1&&id==1314)return NULL;
 uintptr_t inst=kira_voice_create_hook(key,0,NULL);
 void *result=voice_add_hook(inst,mode==4?10916:id,7,0.68f,custom,length,mode==4?NULL:key,0,NULL,0,1,NULL);
 if(result)print_bubble_hook(registeredId,key,length,custom,mi);
 return ((mode==3||mode==4)&&id==1314)?NULL:result;
}
static void check(int pass,const char *what){
 if(!pass){printf("FAIL %s %s key=%s tries=%d donors=%d plays=%d muted=%d id=%d stock=%d center=%d\n",tag,what,observed,tries,donors,played,muted,registeredId,stockBubbles,centerShown);failures++;}
}
static void exercise(TestView *view,const char *src,int fail,int donor,int expectedTries){
 tag=src;TestString key=test_string(src);mode=fail;
 tries=donors=adds=played=muted=registeredId=stockBubbles=centerShown=0;*observed=0;
 voice_multi_hook(10916,&key,view,1,0,2.0f,NULL);
 check(tries==expectedTries&&played==1&&!muted&&level==0.68f&&registeredId==10916,"single audible owner");
 check(!strcmp(observed,donor?"9SV-BAT8-08":src),"event");
 check(donor&&!languageMissing?(centerShown==1&&lastTextOwner==1314&&!stockBubbles):(stockBubbles==1&&lastBubbleId==10916&&!centerShown),"bubble");
 check(!roots&&!multiHasView&&!multiRequestView&&!voiceRegistration.key,"cleanup");
 printf("case=%s mode=%d event=%s attempts=%d registrations=%d starts=%d muted=%d source_bubble=%d donor_bubble=%d\n",src,fail,observed,tries,adds,played,muted,stockBubbles,centerShown);
}
int main(void){
 static void *fn[37];api=fn;fn[API_OBJECT_CLASS]=object_class;fn[API_PARENT]=no_parent;
 fn[API_FIELD]=field_named;fn[API_FIELD_OFFSET]=field_offset;fn[API_CLASS]=mock_class;fn[API_METHOD]=mock_method;
 fn[API_FIELD_VALUE]=field_value;fn[API_INVOKE]=mock_invoke;fn[API_UNBOX]=object_class;
 fn[API_STRING_NEW]=test_string_new;fn[API_OBJECT_NEW]=new_dialog;fn[API_ROOT]=root_stub;fn[API_UNROOT]=unroot_stub;
 c_voiceGenerator=&uiToken;Config cfg={.enabled=1,.heartbeat=GetTickCount()};g_cfg=&cfg;
 int app;TestView view={0,&app,&app,&uiToken};Unit *u=g_units;u->used=1;u->view=&view;
 strcpy(u->baseName,"10916_Rodion_Thumb_FatherAppearance");
 Skin *s=u->skins;s->used=1;s->app=&app;s->row=0;strcpy(s->look,"1314_Thumb_FatherAppearance");
 s->chapterActor=sr_chapter_actor(u->baseName,s->look);g_rowCount=1;
 assert(s->chapterActor&&voice_worn_owner(u)==1314&&sr_voice_catalog_audio(1314,"9SV-BAT8-08"));
 orig_multiVoice=play_event;orig_addMultiVoice=add_event;orig_printBubble=stock_bubble;
 orig_kiraStart=audio_start;orig_kiraVolume=audio_gain;orig_kiraCreate=create_event;
 kiraDescription=bank_description;kiraPath=event_path;
 const char *keys[]={"battle_special_10916_1","battle_special_10916_1_2","battle_special_10916_1_3","battle_special_10916_1_4","battle_special_10916_1_5"};
 for(int i=0;i<5;i++)exercise(&view,keys[i],0,1,1);
 exercise(&view,keys[1],1,0,2);exercise(&view,keys[1],2,0,2);
 exercise(&view,keys[1],3,1,1);exercise(&view,keys[1],4,1,1);
 languageMissing=1;exercise(&view,keys[2],0,1,1);languageMissing=0;
 refuseKey=1;exercise(&view,keys[1],0,0,1);refuseKey=0;
 exercise(&view,"battle_special_10916_9",0,0,1);
 sr_ui_settings_apply(SR_UI_VOICE_CONFIGURED,"off");exercise(&view,keys[2],0,0,1);
 sr_ui_settings_apply(SR_UI_VOICE_CONFIGURED|SR_UI_VOICE_ENABLED,"on");
 TestView other={0,&app,&app,&uiToken};exercise(&other,keys[1],0,0,1);
 /* Registration outside MultiVoice must never silence an unpaired dodge. */
 strcpy(eventKey,keys[1]);tag="create only";voiceView=u;
 uintptr_t inst=kira_voice_create_hook(NULL,0,NULL);voiceView=NULL;
 check(kira_voice_find((void*)inst)&&!kira_voice_find((void*)inst)->suppress,"direct fallback");
 strcpy(eventKey,"battle_special_10916_1_20");voiceView=u;
 inst=kira_voice_create_hook(NULL,0,NULL);voiceView=NULL;
 check(kira_voice_find((void*)inst)&&kira_voice_find((void*)inst)->suppress,"reject suffix lookalike");
 strcpy(u->baseName,"10716_Heathcliff_Thumb_DiscipleAppearance");
 strcpy(s->look,"1306_Thumb_DiscipleAppearance");s->chapterActor=sr_chapter_actor(u->baseName,s->look);
 assert(s->chapterActor&&voice_worn_owner(u)==1306);
 strcpy(eventKey,"battle_special_10716_4");voiceView=u;tag=eventKey;
 inst=kira_voice_create_hook(NULL,0,NULL);voiceView=NULL;
 check(kira_voice_find((void*)inst)&&!kira_voice_find((void*)inst)->suppress,"unmapped paired special");
 printf("failures=%d\n",failures);return failures!=0;
}
