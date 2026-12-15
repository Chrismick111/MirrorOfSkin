#define main camera_test_main
#include "test_camera_lifecycle.c"
#undef main

static float stockGain;
static int registrations;
#ifdef SR_KIRA_VOICE_RUNTIME_H
static float preStartGain=1;
static int starts;
static int stock_desc(void *handle,void **desc){*desc=handle;return !handle;}
static int stock_path(void *desc,char *path,int size,int *used){
 uintptr_t handle=(uintptr_t)desc;
 const char *key=handle==201?"event:/Voice/battle_select_11115_1":
                 handle==202?"event:/Voice/battle_select_10101_1":
                 handle==203?"event:/Voice/battle_start_11115_1":
                 handle==101?"event:/Voice/battle_s3_10814_1_1":
                 handle==102?"event:/Voice/9SV-BAT13-BR2-1-01":
                 handle>=104?"event:/Voice/battle_s3_10814_1_2":"event:/SFX/Battle/10814_slash";
 *used=snprintf(path,size,"%s",key)+1;return *used>size;
}
static int stock_volume(void *handle,float gain){preStartGain=gain;return 0;}
static int stock_start(void *handle){starts++;return 0;}
static void kira_test_audio_api(void){
 kiraDescription=stock_desc;kiraPath=stock_path;orig_kiraStart=stock_start;orig_kiraVolume=stock_volume;
}
static void check_game_banks(const char *game){
 char path[1024];
 snprintf(path,sizeof(path),"%s/LimbusCompany_Data/Plugins/x86_64/fmodstudio.dll",game);
 HMODULE fmod=LoadLibraryA(path);assert(fmod);
 int (*create)(void **,unsigned)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_Create");
 int (*core)(void *,void **)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_GetCoreSystem");
 int (*output)(void *,int)=(void *)GetProcAddress(fmod,"FMOD5_System_SetOutput");
 int (*init)(void *,int,unsigned,unsigned,void *)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_Initialize");
 int (*load)(void *,const char *,unsigned,void **)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_LoadBankFile");
 int (*get)(void *,const char *,void **)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_GetEvent");
 int (*make)(void *,void **)=(void *)GetProcAddress(fmod,"FMOD_Studio_EventDescription_CreateInstance");
 int (*start)(void *)=(void *)GetProcAddress(fmod,"FMOD_Studio_EventInstance_Start");
 int (*update)(void *)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_Update");
 int (*release)(void *)=(void *)GetProcAddress(fmod,"FMOD_Studio_System_Release");
 void *system=NULL,*engine=NULL,*bank=NULL;
 assert(!create(&system,0x00020200)&&!core(system,&engine)&&!output(engine,2)&&!init(system,32,1,0,NULL));
 const char *const files[]={"Master.bank","Master.strings.bank","Master.assets.bank","Voice_Default_S7_3.bank","Voice_Default_S7_3.assets.bank"};
 for(unsigned i=0;i<sizeof(files)/sizeof(files[0]);i++){
  snprintf(path,sizeof(path),"%s/LimbusCompany_Data/StreamingAssets/Assets/Sound/FMODBuilds/Desktop/%s",game,files[i]);
  assert(!load(system,path,0,&bank));
 }
 assert(MH_Initialize()==MH_OK);
 orig_kiraStart=NULL;orig_kiraVolume=NULL;install_kira_voice_hooks();
 assert(g_hookCount==2);
 for(int i=0;i<g_hookCount;i++){assert(MH_CreateHook(g_targets[i],g_detours[i],g_originals[i])==MH_OK);assert(MH_EnableHook(g_targets[i])==MH_OK);}
 const char *const events[]={"event:/Voice/battle_s3_10814_1_1","event:/Voice/9SV-BAT13-BR2-1-01"};
 void *instances[2]={0};int sampled[2]={0};
 for(int i=0;i<2;i++){
  void *desc=NULL;assert(!get(system,events[i],&desc)&&!make(desc,&instances[i]));
  assert(voice_add_hook((uintptr_t)instances[i],10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL)==&owner);
  assert(stockGain==(i?0.8f:0)&&!start(instances[i]));
  float gain=-1;assert(!kiraGain(instances[i],&gain,NULL)&&gain==(i?1.0f:0));
 }
 for(int step=0;step<160;step++){
  assert(!update(system));Sleep(10);kira_voice_tick();
  for(int i=0;i<2;i++){KiraVoiceEvent *slot=kira_voice_find(instances[i]);if(slot&&slot->peak)sampled[i]=1;}
 }
 assert(!sampled[0]&&sampled[1]);
 assert(!release(system));assert(MH_Uninitialize()==MH_OK);
 puts("PASS installed game bank renders nonzero Kira samples and zero suppressed Ishmael samples in an isolated FMOD mixer");
}
#endif
static void *stock_add(uintptr_t handle,int id,int type,float volume,uint8_t custom,float length,
                       void *alternate,uint8_t blocked,void *subtitle,uint8_t duck,uint8_t interrupt,void *mi){
 assert(handle&&id==10814&&type==1&&length==1.5f&&duck==1);
 stockGain=volume;registrations++;
 return &owner;
}
#ifdef SR_KIRA_VOICE_RUNTIME_H
static void stock_view_instance(void *receiving,uintptr_t handle,void *mi){
 assert(receiving==&view&&mi==&manager);
 voice_add_hook(handle,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
}
static uintptr_t stock_create(void *path,uint8_t variant,void *mi){return 107u+variant;}
static char donorCreatePath[256];
static void *capture_donor_path(const char *text){
 snprintf(donorCreatePath,sizeof(donorCreatePath),"%s",text);return donorCreatePath;
}
static uintptr_t donor_create(void *path,uint8_t variant,void *mi){
 assert(path==(void *)donorCreatePath);return 202;
}
#endif

int main(int argc,char **argv){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;table[API_FIELD]=fake_field;
 table[API_FIELD_OFFSET]=fake_offset;
 Config settings={0};settings.enabled=1;settings.heartbeat=GetTickCount();g_cfg=&settings;
 view.field[0]=app.field[0]=1;view.field[13]=(uintptr_t)&app;
 Unit *unit=&g_units[0];unit->used=1;unit->view=&view;unit->baseApp=&foreign;
 strcpy(unit->baseName,"10814_Ishmael_MiddleFinger_DiscipleAppearacne");
 Skin *skin=&unit->skins[0];skin->used=1;skin->app=&app;
 strcpy(skin->look,"1328_MiddleFinger_discipleAppearance");
 g_rowCount=1;orig_addMultiVoice=stock_add;
 voiceView=unit;
 #ifdef SR_KIRA_VOICE_RUNTIME_H
 kira_test_audio_api();
 if(argc==2){check_game_banks(argv[1]);return 0;}
 #endif
 assert(voice_add_hook(101,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL)==&owner);
 assert(registrations==1&&stockGain==0);
 #ifdef SR_KIRA_VOICE_RUNTIME_H
 assert(kira_audio_start((void *)101)==0&&starts==1&&preStartGain==0);
 assert(kira_audio_volume((void *)101,0.6f)==0&&preStartGain==0);
 voice_add_hook(102,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0.8f&&kira_audio_volume((void *)102,0.6f)==0&&preStartGain==0.6f);
 assert(kira_audio_start((void *)102)==0&&starts==2&&preStartGain==0.6f);
 voice_add_hook(103,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0.8f);
 sr_ui_settings_apply(SR_UI_VOICE_CONFIGURED,"test");
 voice_add_hook(104,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0.8f);
 voiceView=NULL;multiHasView=1;
 voice_add_hook(104,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0.8f);
 multiHasView=0;
 sr_ui_settings_apply(SR_UI_VOICE_CONFIGURED|SR_UI_VOICE_ENABLED,"test");
 voiceHasView=1;
 voice_add_hook(105,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0.8f&&!kira_voice_find((void *)105));
 voiceHasView=0;
 voice_add_hook(105,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0&&kira_voice_find((void *)105)->view==&view);
 voiceView=unit;
 voice_add_hook(105,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0&&kira_voice_find((void *)105));
 voiceView=NULL;
 voice_add_hook(105,10814,1,0.8f,0,1.5f,NULL,0,NULL,1,0,NULL);
 assert(stockGain==0);
 orig_kiraViewInstance=stock_view_instance;
 kira_voice_view_instance_hook(&view,106,&manager);
 assert(stockGain==0&&kira_voice_find((void *)106)->view==&view);
 orig_kiraCreate=stock_create;voiceSegment=(VoiceSegment){unit,skin,106};
 multiHasView=1;multiRequestView=NULL;
 assert(kira_voice_create_hook(NULL,0,NULL)==107&&!kira_voice_find((void *)107));
 multiHasView=0;voiceHasView=1;
 assert(kira_voice_create_hook(NULL,1,NULL)==108&&!kira_voice_find((void *)108));
 voiceHasView=0;
 assert(kira_voice_create_hook(NULL,2,NULL)==109&&kira_voice_find((void *)109));
 Unit *foreignUnit=&g_units[1];foreignUnit->view=&foreign;
 assert(!kira_voice_track(foreignUnit,skin,(void *)109,"duplicate owner"));
 assert(kira_voice_find((void *)109)->view==&view);
 /* Combat triggers created through CreateVoiceInstance resolve through the
    wearer's own personality, so they must be re-pointed at the appearance. */
 {
  static Unit voiceSource;static Skin voiceDonor;
  strcpy(voiceSource.baseName,"11115_Sinclair_BaseAppearance");voiceSource.view=&view;
  voiceDonor.row=0;voiceDonor.app=&app;
  strcpy(voiceDonor.look,"10101_YiSang_BaseAppearance");
  KiraVoiceEvent sourceEvent={0};sourceEvent.kind=AppearanceSource;sourceEvent.suppress=1;
  assert(kira_voice_should_mute(&sourceEvent,(void *)1));
  api[API_STRING_NEW]=capture_donor_path;api[API_ROOT]=fake_root;api[API_UNROOT]=fake_unroot;
 orig_kiraCreate=donor_create;donorCreatePath[0]=0;
  uintptr_t mapped=kira_voice_donor_instance(&voiceSource,&voiceDonor,0,NULL,201);
  assert(mapped==202&&!strcmp(donorCreatePath,"event:/Voice/battle_select_10101_1"));
  KiraVoiceEvent *donorSlot=kira_voice_find((void *)202);
  assert(donorSlot&&donorSlot->kind==AppearanceDonor&&!donorSlot->suppress&&!kira_voice_should_mute(donorSlot,(void *)202));
  assert(kira_voice_donor_instance(&voiceSource,&voiceDonor,0,NULL,203)==0);
  api[API_STRING_NEW]=fake_string;
  puts("PASS combat triggers are re-pointed at the appearance and stay silent without a donor line");
 }
 puts("PASS production Add and native Start keep the source silent before start, preserve stock callback, donor gain, SFX, and the player's off setting");
 #endif
 return 0;
}
