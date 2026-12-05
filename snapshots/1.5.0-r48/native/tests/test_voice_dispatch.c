/* Exercise the production dispatch functions using a fake game view and stock
   method callbacks. No running game or mod installation is required. */
#undef NDEBUG
#include "sinners_native.c"
#include <assert.h>
typedef struct {void *klass,*cached,*appearance,*manager;} TestView;
typedef struct {void *klass,*monitor;int n;uint16_t chars[192];} TestString;
static TestString test_string(const char *text){
 TestString s={0};s.n=(int)strlen(text);
 for(int i=0;i<s.n;i++)s.chars[i]=(unsigned char)text[i];
 return s;
}
static void *object_class(void *o){return o;}
static void *no_parent(void *k){(void)k;return NULL;}
static void *field_named(void *k,const char *name){
 (void)k;
 if(!strcmp(name,"m_CachedPtr"))return (void *)offsetof(TestView,cached);
 if(!strcmp(name,"_voiceTable"))return (void*)1;
 if(!strcmp(name,"_curAppearance"))return (void *)offsetof(TestView,appearance);
 if(!strcmp(name,"_uiManager"))return (void *)offsetof(TestView,manager);
 return NULL;
}
static int field_offset(void *field){return (int)(uintptr_t)field;}
static int bubblesEnabled=1,textLookups,centerShown,languageMissing,allowCenter=1,dialogShown,dialogSuccess=1,managerDialogEnabled;
static const char *captionObserved;
static const char *expectedCaption="custom caption";
static int lastTextOwner;static float lastLength;static uint8_t lastCustom;
static int uiToken,lineToken,dialogToken,fieldToken,typeToken,voiceTableMissing;
static unsigned char reflectedFields[40];
static void *field_value(void *f,void *o){(void)o;return f==(void*)2?&dialogToken:(voiceTableMissing?NULL:&uiToken);}
static void *dialog_fields(void *klass,void **iterator){(void)klass;if(*iterator)return NULL;*iterator=(void*)1;return (void*)2;}
static unsigned dialog_field_flags(void *field){(void)field;return 0;}
static void *dialog_field_type(void *field){return field;}
static char *dialog_type_name(void *type){(void)type;char *p=malloc(32);strcpy(p,"BattleUI.Dialog.BattleDialog");return p;}
static void *mock_class(void *image,const char *ns,const char *name){(void)image;(void)ns;(void)name;return &uiToken;}
static void *mock_method(void *k,const char *name,int count){
 (void)k;(void)count;
 if(!strcmp(name,"CheckSpeechBubbleSystemEnabled"))return (void*)1;
 if(!strcmp(name,"GetVoiceTextData_SpeachBubble"))return (void*)2;
 if(!strcmp(name,".ctor"))return (void*)3;
 if(!strcmp(name,"TryPrintCenterSubtitle"))return (void*)4;
 if(!strcmp(name,"ShowDialog")&&k==&dialogToken&&count==4)return (void*)5;
 if(!strcmp(name,"ShowDialog")&&k==&uiToken&&count==3&&managerDialogEnabled)return (void*)10;
 if(!strcmp(name,"GetFields"))return (void*)6;
 if(!strcmp(name,"get_FieldType"))return (void*)7;
 if(!strcmp(name,"get_FullName"))return (void*)8;
 if(!strcmp(name,"GetValue"))return (void*)9;
 return NULL;
}
static void *new_strobj(const char *text){
 if(!strcmp(text,expectedCaption))captionObserved=expectedCaption;
 static TestString strings[8];static unsigned cursor;
 TestString *str=&strings[cursor++%8];
 *str=test_string(strlen(text)<180?text:"localized-text");return str;
}
static void *new_dialog(void *klass){(void)klass;return &lineToken;}
static void *mock_invoke(void *method,void *o,void **args,void **exc){
 (void)o;*exc=NULL;
 switch((uintptr_t)method){
 case 1:return &bubblesEnabled;
 case 2:++textLookups;lastTextOwner=*(int*)args[0];return languageMissing?NULL:new_strobj("native-localized");
 case 3:return NULL;
 case 4:++centerShown;lastLength=*(float*)args[2];lastCustom=*(uint8_t*)args[3];return &allowCenter;
 case 5:++dialogShown;lastLength=*(float*)args[1];lastCustom=*(uint8_t*)args[2];assert(!args[3]);return &dialogSuccess;
 case 6:assert(*(int*)args[0]==52);return reflectedFields;
 case 7:return &typeToken;
 case 8:return new_strobj("BattleUI.Dialog.BattleDialog");
 case 9:assert(args[0]==&uiToken);return &dialogToken;
 case 10:++dialogShown;lastLength=*(float*)args[1];lastCustom=*(uint8_t*)args[2];return NULL;
 default:return NULL;
 }
}
static unsigned roots;
static void *identity_type(void *p){(void)p;return &typeToken;}
static uintptr_t root_stub(void *o,int pinned){(void)pinned;++roots;return (uintptr_t)o;}
static void unroot_stub(uintptr_t h){assert(h&&roots);--roots;}
static int lastId,lastIndex,lastBlock,lastType,lookups,multiId;
static void *stock_lookup_path;
static int lookup_stub(void *path,int id,int index,void **key,void **out,void *mi){
 (void)mi;*key=path;*out=stock_lookup_path;lastId=id;lastIndex=index;++lookups;return 0;
}
static int stock_event;
static int stockBubbles,lastBubbleId;
static void stock_bubble(int id,void *key,float length,uint8_t custom,void *mi){
 (void)key;(void)length;(void)custom;(void)mi;stockBubbles++;lastBubbleId=id;
}
static void *add_stub(uintptr_t instance,int id,int type,float volume,uint8_t custom,float length,
                       void *alternate,uint8_t blocked,void *subtitle,uint8_t duck,uint8_t interrupt,void *mi){
 assert(instance==42&&volume==0.75f&&custom==1&&length==3.5f&&duck==0&&interrupt==1&&mi==NULL);
 (void)alternate;(void)subtitle;lastId=id;lastBlock=blocked;lastType=type;return &stock_event;
}
static void *multi_stub(int id,void *key,void *view,uint8_t special,uint8_t custom,float length,void *mi){
 assert(special==1&&custom==1&&length==3.5f&&mi==NULL&&view!=NULL);
 multiId=id;
 return voice_add_hook(42,id,7,0.75f,custom,length,key,0,NULL,0,1,NULL);
}
static int bank_description(void *event,void **desc){*desc=event;return 0;}
static int bank_event_path(void *desc,char *path,int cap,int *used){
 (void)desc;*used=snprintf(path,cap,"event:/Voice/battle_s2_11116_1_1")+1;return 0;
}
static int bank_event_guid(void *desc,GUID *id){(void)desc;memset(id,0,sizeof(*id));return 0;}
static int bank_event_by_guid(void *system,const GUID *id,void **desc){(void)id;*desc=system;return 0;}
static void wav_caption_fixture(Unit *unit,Skin *skin,TestView *view){
 const char look[]="WBImp_123456789012345678901234";
 const char hash[]="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
 wchar_t relative[192],path[2048];
 ImportedConfig imported={0};
 skin->imported=&imported;strcpy(skin->look,look);view->appearance=skin->app;
 LocalArtEntry art={0};
 strcpy(art.art.look,look);swprintf(art.art.file,256,L"%hs.bundle",hash);
 art.next=localArtEntries;localArtEntries=&art;
 const wchar_t pack[]=L"\u5916\u6765\u5916\u89c2\\wav_caption_fixture";
 assert(CreateDirectoryW(L"\u5916\u6765\u5916\u89c2",NULL)||GetLastError()==ERROR_ALREADY_EXISTS);
 assert(CreateDirectoryW(pack,NULL)||GetLastError()==ERROR_ALREADY_EXISTS);
 swprintf(path,2048,L"%ls\\%ls",pack,art.art.file);
 FILE *file=_wfopen(path,L"wb");assert(file);fclose(file);
 swprintf(path,2048,L"%ls\\%hs.voice.tsv",pack,look);
 file=_wfopen(path,L"wb");assert(file);
 fprintf(file,"11116\tbattle_s3_11116\t\tcustom caption\n"
              "11116\tbattle_s2_11116_1_1\t\tcustom caption\n");fclose(file);
 assert(addon_file_path(path,2048,L"Assets\\ImportedSkins"));
 swprintf(relative,192,L"Assets\\ImportedSkins\\%hs.loc",look);
 assert(addon_file_path(path,2048,relative));
 wchar_t *slash=wcsrchr(path,L'\\');*slash=0;
 wchar_t *assets=wcsrchr(path,L'\\');*assets=0;
 CreateDirectoryW(path,NULL);*assets=L'\\';
 CreateDirectoryW(path,NULL);*slash=L'\\';
 file=_wfopen(path,L"wb");assert(file);
 fprintf(file,"\xe5\xa4\x96\xe6\x9d\xa5\xe5\xa4\x96\xe8\xa7\x82/wav_caption_fixture/%s.bundle\n",hash);fclose(file);
 strcpy(unit->baseName,"10109_Yisang_RingFingerAppearance");
 TestString key=test_string("battle_s3_10109_1_1");
 int shown=centerShown,stock=stockBubbles;
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(centerShown==shown+1&&stockBubbles==stock&&lastLength==3.5f&&lastCustom==1);
 allowCenter=0;dialogSuccess=0;
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(stockBubbles==stock);
 allowCenter=1;dialogSuccess=1;
 Unit *second=&g_units[1];*second=*unit;
 TestView otherView=*view;otherView.appearance=NULL;second->view=&otherView;
 voiceView=second;
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(stockBubbles==++stock);
 memset(second,0,sizeof(*second));voiceView=NULL;
 key=test_string("battle_select_10109_1");
 shown=centerShown;
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(centerShown==shown&&stockBubbles==stock);
 key=test_string("battle_s3_10101_1_1");
 print_bubble_hook(10101,&key,3.5f,1,NULL);
 assert(stockBubbles==++stock);
 key=test_string("battle_stage_10109_1");
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(stockBubbles==stock);
 /* A late stock caption for a registered event is part of the earlier
    successful replacement. A different variant remains a separate cue. */
 const char exact[]="battle_s2_10109_1_1";
 ImportedWavEvent *record=&importedWavEvents[0];
 *record=(ImportedWavEvent){.unit=unit,.view=view,.app=skin->app};
 assert(imported_wav_read(skin,10109,exact,1,&record->caption));
 shown=centerShown;
 imported_wav_playing_caption(record);
 key=test_string(exact);
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(record->captionHandled&&centerShown==shown+1&&stockBubbles==stock);
 key=test_string("battle_s2_10109_1_2");
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 assert(centerShown==shown+1&&stockBubbles==stock);
 /* A new caption-only row may coexist with the same skin's playable
    legacy bank. Keep the bank event, and replace its caption independently. */
 VoiceLibrary library={.system=&stock_event,.captionsRead=1};
 VoiceCaption *bankText=calloc(1,sizeof(*bankText)+sizeof("legacy caption"));assert(bankText);
 strcpy(bankText->key,record->caption.key);strcpy(bankText->text,"legacy caption");
 bankText->owner=11116;library.captions=bankText;
 VoiceBinding binding={.owner=11116,.library=&library};strcpy(binding.look,skin->look);
 voiceBindings=&binding;
 hStudio_EventInstance_GetDescription=bank_description;hStudio_EventDescription_GetPath=bank_event_path;
 hStudio_EventDescription_GetID=bank_event_guid;hStudio_System_GetEventByID=bank_event_by_guid;
 PrivateVoiceEvent *bank=&privateVoiceEvents[0];
 *bank=(PrivateVoiceEvent){.u=unit,.view=view,.app=skin->app,.original=(void*)42,
                           .replacement=&stock_event,.binding=&binding};
 strcpy(bank->key,bankText->key);
 assert(voice_track_bank(unit,skin,(void*)42,record,0)==bank&&bank->replacement&&bank->captionBlocked);
 wcscpy(record->path,L"sample.wav");
 assert(!voice_track_bank(unit,skin,(void*)42,record,0));
 *record->path=0;
 registeringVoice=bank;registeringWav=record;
 record->captionHandled=0;record->captionFallback=0;
 shown=centerShown;stock=stockBubbles;key=test_string(exact);
 print_bubble_hook(10109,&key,3.5f,1,NULL);
 private_playing_caption(bank);
 assert(record->captionHandled&&centerShown==shown+1&&stockBubbles==stock);
 record->captionHandled=0;allowCenter=0;dialogSuccess=0;
 key=test_string(bankText->key);
 print_bubble_hook(11116,&key,3.5f,1,NULL);
 assert(!record->captionHandled&&record->captionFallback&&stockBubbles==stock+1&&bank->replacement);
 allowCenter=1;dialogSuccess=1;
 shown=centerShown;
 print_bubble_hook(11116,&key,3.5f,1,NULL);
 assert(centerShown==shown&&stockBubbles==stock+2);
 registeringVoice=NULL;registeringWav=NULL;voiceBindings=NULL;
 memset(bank,0,sizeof(*bank));free(bankText);
 hStudio_EventInstance_GetDescription=NULL;hStudio_EventDescription_GetPath=NULL;
 hStudio_EventDescription_GetID=NULL;hStudio_System_GetEventByID=NULL;
 memset(record,0,sizeof(*record));
 localArtEntries=art.next;skin->imported=NULL;view->appearance=NULL;
}
int main(void){
 static void *functions[37];api=functions;functions[API_OBJECT_CLASS]=object_class;
 functions[API_PARENT]=no_parent;functions[API_FIELD]=field_named;functions[API_FIELD_OFFSET]=field_offset;
 c_voiceGenerator=&uiToken;functions[API_CLASS]=mock_class;functions[API_METHOD]=mock_method;
 functions[API_FIELD_VALUE]=field_value;functions[API_INVOKE]=mock_invoke;functions[API_UNBOX]=object_class;
 functions[API_FIELD_TYPE]=dialog_field_type;functions[API_TYPE_NAME]=dialog_type_name;functions[API_FREE]=free;
 functions[API_CLASS_TYPE]=identity_type;functions[API_TYPE_OBJECT]=identity_type;
 functions[API_STRING_NEW]=new_strobj;functions[API_OBJECT_NEW]=new_dialog;
 functions[API_ROOT]=root_stub;functions[API_UNROOT]=unroot_stub;
 assert(voice_scan_dialog(&uiToken,dialog_fields,dialog_field_flags)==&dialogToken);
 *(uintptr_t*)(reflectedFields+24)=1;*(void**)(reflectedFields+32)=&fieldToken;
 assert(voice_reflect_dialog(&uiToken)==&dialogToken&&roots==0);
 Config config={0};config.enabled=1;config.heartbeat=GetTickCount();g_cfg=&config;
 int app;TestView view={0,&app,&app,&uiToken};Unit *u=&g_units[0];
 u->used=1;u->view=&view;strcpy(u->baseName,"10101_YiSang_BaseAppearance");
 Skin *skin=&u->skins[0];skin->used=1;skin->app=&app;skin->row=0;strcpy(skin->look,"10102_YiSang_7Appearance");
 g_rowCount=1;strcpy(g_rows[0].identity,"10103");strcpy(g_rows[0].appearance_name,"10103_Yisang_SwordGroupAppearance");
 assert(voice_worn_owner(u)==10102);
 orig_checkVoiceIndex=lookup_stub;orig_multiVoice=multi_stub;orig_addMultiVoice=add_stub;orig_printBubble=stock_bubble;
 /* Unrelated lines, ambiguous wearers and disabled replacement preserve the native bubble. */
 TestString stageLine=test_string("unrelated_stage_line");
 print_bubble_hook(10101,&stageLine,2.0f,0,NULL);assert(stockBubbles==1&&lastBubbleId==10101);
 g_units[1].used=1;g_units[1].view=&app;strcpy(g_units[1].baseName,u->baseName);
 print_bubble_hook(10101,&stageLine,2.0f,0,NULL);assert(stockBubbles==2);
 g_units[1].used=0;config.enabled=0;
 print_bubble_hook(10101,&stageLine,2.0f,0,NULL);assert(stockBubbles==3);
 config.enabled=1;
 TestString event=test_string("battle_select");void *key,*out;stock_lookup_path=&app;
 assert(voice_index_hook(&event,10101,2,&key,&out,NULL)==0);
 assert(lookups==1&&lastId==10102&&lastIndex==2&&key==&event&&out==&app);
 g_units[1].used=1;g_units[1].view=&app;strcpy(g_units[1].baseName,u->baseName);
 voice_index_hook(&event,10101,5,&key,&out,NULL);assert(lastId==10101);
 voiceView=u;voice_index_hook(&event,10101,5,&key,&out,NULL);assert(lastId==10102);
 voiceView=NULL;g_units[1].used=0;
 TestString donorKey=test_string("battle_select_10102_1");
 assert(voice_multi_hook(10102,&donorKey,&view,1,1,3.5f,NULL)==&stock_event);
 assert(lastId==10101&&!lastBlock&&lastType==7&&roots==0);
 assert(voice_add_hook(42,10102,7,0.75f,1,3.5f,&donorKey,1,NULL,0,1,NULL)==&stock_event);
 assert(lastId==10102&&lastBlock);
 voiceSegment=(VoiceSegment){u,skin,42};
 voice_add_hook(42,10102,7,0.75f,1,3.5f,&donorKey,1,NULL,0,1,NULL);
 assert(lastId==10101&&lastBlock&&u->voiceCueNext==0);
 voice_add_hook(42,10102,7,0.75f,1,3.5f,&donorKey,0,NULL,0,1,NULL);
 print_bubble_hook(10101,&donorKey,3.5f,1,NULL);
 assert(centerShown==1&&lastTextOwner==10102&&lastLength==3.5f&&lastCustom==1&&roots==0);
 assert(u->voiceCues[0].appearance==NULL&&u->voiceCueNext==1);
 /* The actual segment may request a subtitle again at a later clip boundary. */
 voice_add_hook(42,10102,7,0.75f,1,3.5f,&donorKey,0,NULL,0,1,NULL);
 assert(u->voiceCueNext==2&&u->voiceCues[1].appearance==skin->app&&!strcmp(u->voiceCues[1].key,"battle_select_10102_1"));
 languageMissing=1;
 int hasFallback=sr_voice_catalog_text(10102,"battle_select_10102_1")!=NULL;
 assert(voice_show_key(u,10102,"battle_select_10102_1",4.25f,0)==hasFallback);
 if(hasFallback)assert(lastLength==4.25f&&!lastCustom);
 allowCenter=0;
 managerDialogEnabled=1;
 assert(voice_show_key(u,10102,"battle_select_10102_1",4.25f,0)==hasFallback);
 if(hasFallback)assert(dialogShown==1&&lastLength==4.25f&&!lastCustom);
 managerDialogEnabled=0;
 allowCenter=1;
 bubblesEnabled=0;int prior=textLookups;
 assert(!voice_show_key(u,10102,"battle_select_10102_1",4.25f,0)&&textLookups==prior&&!roots);
 bubblesEnabled=1;
 /* The former priest-only caption path now uses this common localized path. */
 languageMissing=0;int beforePriest=centerShown;
 assert(voice_show_key(u,8378,"7SV-100",2.0f,0));
 assert(lastTextOwner==8378&&centerShown==beforePriest+1&&!roots);
 languageMissing=1;assert(!voice_show_key(u,8378,"7SV-100",2.0f,0));
 voiceTableMissing=1;assert(!voice_show_key(u,8378,"7SV-100",2.0f,0));voiceTableMissing=0;
 assert(!voice_show(NULL,8378,&donorKey,"7SV-100",2.0f,0,0));
 c_voiceGenerator=NULL;assert(!voice_show_key(u,8378,"7SV-100",2.0f,0));c_voiceGenerator=&uiToken;
 strcpy(skin->look,"UnmappedTransformedResource");assert(!voice_worn_owner(u));
 voice_index_hook(&event,10101,1,&key,&out,NULL);assert(lastId==0);
 ImportedConfig imported={0};skin->imported=&imported;
 strcpy(imported.layout,"10109_Yisang_RingFingerAppearance");voiceManifestRead=1;
 voice_index_hook(&event,10101,1,&key,&out,NULL);assert(lastId==10101);
 int nativeBubbleBefore=stockBubbles;
 TestString sourceLine=test_string("battle_select_10101_1");
 print_bubble_hook(10101,&sourceLine,2.0f,0,NULL);assert(stockBubbles==nativeBubbleBefore);
 strcpy(imported.layout,"UnknownLayout");
 voice_index_hook(&event,10101,1,&key,&out,NULL);assert(lastId==10101);
 VoiceLibrary lib={.captionsRead=1};
 VoiceCaption *cap=calloc(1,sizeof(*cap)+strlen(expectedCaption)+1);assert(cap);
 strcpy(cap->key,"battle_select_10109_1");strcpy(cap->text,expectedCaption);cap->owner=10109;lib.captions=cap;
 VoiceBinding binding={.owner=10109,.library=&lib};strcpy(binding.look,skin->look);voiceBindings=&binding;
 /* The bank binding alone must leave the game's original audio request intact. */
 voice_index_hook(&event,10101,1,&key,&out,NULL);assert(lastId==10101);
 assert(voice_multi_hook(10101,&sourceLine,&view,1,1,3.5f,NULL)==&stock_event);
 assert(multiId==10101&&lastId==10101);
 int beforeStock=stockBubbles;
 TestString unmatchedBank=test_string("battle_kill_10101_1");
 print_bubble_hook(10101,&unmatchedBank,2.0f,0,NULL);
 assert(stockBubbles==beforeStock);
 int bankShown=centerShown;
 print_bubble_hook(10101,&sourceLine,2.0f,0,NULL);
 assert(stockBubbles==beforeStock&&centerShown==bankShown+1);
 /* Late callbacks may find a unique source. A donor id alone supplies no
    evidence of which view requested this line. */
 assert(voice_unit_for_async_id(10101)==u);
 assert(!voice_unit_for_async_id(10109));
 TestView secondView={0,&app,&app};
 Unit *second=&g_units[1];*second=*u;second->view=&secondView;
 strcpy(second->baseName,"10102_YiSang_BaseAppearance");
 assert(!voice_unit_for_async_id(10109));
 memset(second,0,sizeof(*second));
 /* Native subtitle before or after the FMOD fallback, including equal source
    and donor ids. Each real event should print just once on its own view. */
 strcpy(u->baseName,"10109_Yisang_RingFingerAppearance");
 PrivateVoiceEvent *e=&privateVoiceEvents[0];
 *e=(PrivateVoiceEvent){.u=u,.view=&view,.app=&app,.binding=&binding};strcpy(e->key,cap->key);
 TestString selection=test_string(cap->key);
 int priorShown=centerShown;languageMissing=0;
 registeringVoice=e;
 print_bubble_hook(10109,&selection,3.5f,1,NULL);private_playing_caption(e);
 assert(e->captionHandled&&captionObserved&&centerShown==priorShown+1);
 e->captionHandled=0;private_playing_caption(e);print_bubble_hook(10109,&selection,3.5f,1,NULL);
 assert(e->captionHandled&&centerShown==priorShown+2);
 e->captionHandled=0;e->captionBlocked=1;private_playing_caption(e);
 assert(!e->captionHandled&&centerShown==priorShown+2);
 e->captionBlocked=0;allowCenter=0;dialogSuccess=0;
 beforeStock=stockBubbles;
 print_bubble_hook(10109,&selection,3.5f,1,NULL);
 allowCenter=1;dialogSuccess=1;priorShown=centerShown;
 private_playing_caption(e);
 assert(stockBubbles==beforeStock&&centerShown==priorShown);
 registeringVoice=NULL;
 /* Another view with the same source identity retains its own bubble. */
 *second=*u;second->view=&secondView;secondView.appearance=NULL;
 voiceView=second;
 print_bubble_hook(10109,&selection,3.5f,1,NULL);
 assert(stockBubbles==beforeStock+1&&centerShown==priorShown);
 voiceView=NULL;memset(second,0,sizeof(*second));
 /* A blank caption leaves the owned line silent while takeover is active. */
 cap->text[0]=0;e->muted=1;registeringVoice=e;
 print_bubble_hook(10109,&selection,3.5f,1,NULL);
 assert(stockBubbles==beforeStock+1&&centerShown==priorShown);
 registeringVoice=NULL;
 VoiceBinding other=binding;other.owner=10102;
 assert(!private_caption(&other,cap->key)&&!private_caption(&binding,"battle_kill_10109_1"));
 memset(e,0,sizeof(*e));voiceBindings=NULL;skin->imported=NULL;free(cap);
 wav_caption_fixture(u,skin,&view);
 view.appearance=NULL;voice_index_hook(&event,10101,1,&key,&out,NULL);assert(lastId==10101);
 assert(sr_voice_request(&view,8378,"OnDie_View")&&roots==1);
 assert(!sr_voice_request(&view,8378,"OnDie_View"));
 sr_voice_cancel_view(&view);assert(!roots&&!g_voicePendingCount);
 assert(sr_voice_request(&view,8378,"OnDie_View"));sr_voice_clear();assert(!roots);
 char tiny[3];assert(!sr_voice_single(8378,"OnDie_View",tiny,sizeof(tiny)));

 /* The timeline registration identifies a wearer even if two deployed views
    share one personality ID. A late registration cannot create a loose cue. */
 strcpy(u->baseName,"10115_YiSang_Index_FatherAppearance");
 strcpy(skin->look,"1347_Index_fatherAppearance");
 skin->chapterActor=sr_chapter_actor(u->baseName,skin->look);
 assert(skin->chapterActor&&voice_skin_owner(skin)==1347);
 view.appearance=&app;u->stageRevision=2;u->playbackGeneration=7;
 u->playback=(PlaybackContext){.unit=&view,.receiver=&app,.visible=&app,.chapterAction=ChapterActionAttack,
  .parentId=10115,.childId=1347,.generation=7,.appearanceRevision=2,.detail=7,.part=0,.status=PlaybackPlaying};
 strcpy(u->playback.donor,skin->look);
 TestString chapterKey=test_string("9SV-BAT17-BR1-1-03");
 const SrChapterCue *chapterCue=chapter_find_cue(&u->playback,"9SV-BAT17-BR1-1-03");
 assert(chapterCue);
 *second=*u;second->view=&secondView;secondView.appearance=NULL;
 voiceSegment=(VoiceSegment){u,skin,42,chapterCue,7};
 unsigned beforeCue=u->voiceCueNext;
 voice_add_hook(42,1347,7,0.75f,1,3.5f,&chapterKey,0,NULL,0,1,NULL);
 assert(u->voiceCueNext==beforeCue+1&&second->voiceCueNext==beforeCue);
 priorShown=centerShown;beforeStock=stockBubbles;languageMissing=0;
 print_bubble_hook(10115,&chapterKey,3.5f,1,NULL);
 print_bubble_hook(1347,&chapterKey,3.5f,1,NULL);
 assert(centerShown==priorShown+1&&stockBubbles==beforeStock&&lastTextOwner==1347);
 TestString otherLine=test_string("an_unrelated_native_line");
 print_bubble_hook(10115,&otherLine,3.5f,1,NULL);
 assert(stockBubbles==++beforeStock);
 multiHasView=1;multiRequestView=second;
 print_bubble_hook(10115,&chapterKey,3.5f,1,NULL);
 assert(stockBubbles==++beforeStock);
 multiHasView=0;multiRequestView=NULL;
 second->used=0;
 TestString wrongCoin=test_string("9SV-BAT17-BR1-1-01");
 print_bubble_hook(10115,&wrongCoin,3.5f,1,NULL);
 assert(stockBubbles==beforeStock&&centerShown==priorShown+1);
 /* A rejected timeline registration has a wearer but no accepted authored cue. */
 voiceSegment=(VoiceSegment){u,skin,43};
 print_bubble_hook(1347,&wrongCoin,3.5f,1,NULL);
 assert(stockBubbles==beforeStock&&centerShown==priorShown+1);
 print_bubble_hook(1347,&otherLine,3.5f,1,NULL);
 assert(stockBubbles==++beforeStock);
 voiceSegment=(VoiceSegment){u,skin,42,chapterCue,7};
 second->used=1;
 ++u->playbackGeneration;
 voice_add_hook(42,1347,7,0.75f,1,3.5f,&chapterKey,0,NULL,0,1,NULL);
 print_bubble_hook(10115,&chapterKey,3.5f,1,NULL);
 assert(u->voiceCueNext==beforeCue+1&&centerShown==priorShown+1&&stockBubbles==beforeStock);
 voiceSegment=(VoiceSegment){u,skin,42};
 voice_add_hook(42,1347,7,0.75f,1,3.5f,&chapterKey,0,NULL,0,1,NULL);
 assert(u->voiceCueNext==beforeCue+1);
 puts("PASS same-personality views, exact timeline subtitle ownership, duplicate and stale rejection");
 puts("Voice routing tests passed");return 0;
}
