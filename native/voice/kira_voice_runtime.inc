#ifndef SR_KIRA_VOICE_RUNTIME_H
#define SR_KIRA_VOICE_RUNTIME_H

enum {KiraSource=1,KiraDonor,LotusSource,LotusDonor,AppearanceSource,AppearanceDonor};
typedef struct {
 void *instance,*description,*view,*battle,*action,*app,*meter;
 uint64_t generation;
 int skill,coin,detail,part,kind,suppress,started,active,peak;
 DWORD at;
 char key[120];
} KiraVoiceEvent;
static KiraVoiceEvent kiraVoice[192];
static SRWLOCK kiraVoiceLock=SRWLOCK_INIT;
static int (*kiraDescription)(void*,void**),(*kiraPath)(void*,char*,int,int*);
static int (*kiraState)(void*,int*),(*kiraGain)(void*,float*,float*),(*kiraGroup)(void*,void**);
static int (*kiraDSP)(void*,int,void**),(*kiraMeterOn)(void*,int,int),(*kiraMeterRead)(void*,VoiceMeter*,VoiceMeter*);
static int (*orig_kiraStart)(void*),(*orig_kiraVolume)(void*,float);
static void *m_kiraCreate,*orig_kiraCreate,*m_kiraViewInstance,*orig_kiraViewInstance;

static Skin *kira_voice_skin(Unit *u){
 if(voice_source_id(u)!=10814)return NULL;
 Skin *skin=voice_worn_skin(u);
 return skin&&!skin->imported&&!strcmp(skin->look,"1328_MiddleFinger_discipleAppearance")?skin:NULL;
}
static enum LotusVariant lotus_voice_variant(Unit *u,const Skin *skin){
 return u&&skin&&!skin->imported?sr_lotus_variant(u->baseName,skin->look):LotusNone;
}
static int donor_voice_kind(int kind){return kind==KiraDonor||kind==LotusDonor||kind==AppearanceDonor;}
static int kira_voice_type(const char *key){
 if(!strncmp(key,"9SV-BAT13-",10))return KiraDonor;
 return !strncmp(key,"battle",6)&&battle_voice_owner_field(key,10814)?KiraSource:0;
}
static int paired_voice_type(const char *key){
 int kira=kira_voice_type(key);
 if(kira)return kira;
 if(sr_lotus_story_key(key))return LotusDonor;
 return battle_voice_owner_field(key,11015)?LotusSource:0;
}
static const char *paired_voice_actor(int kind){
 return kind>=AppearanceSource?"Appearance":kind>=LotusSource?"Lotus":"Kira";
}
/* FMOD may start an already registered instance after the appearance has
   left the screen. Retire only the previous visible clone's borrowed voice. */
static void lotus_voice_changed(Unit *u,void *visible){
 struct {void *instance,*description;} playing[sizeof(kiraVoice)/sizeof(*kiraVoice)];
 unsigned count=0;
 AcquireSRWLockExclusive(&kiraVoiceLock);
 for(unsigned i=0;i<sizeof(kiraVoice)/sizeof(*kiraVoice);i++){
  KiraVoiceEvent *event=&kiraVoice[i];
  if(event->instance&&donor_voice_kind(event->kind)&&event->view==u->view&&event->app!=visible&&!event->suppress){
   event->suppress=1;
   if(event->started&&event->kind==LotusDonor){playing[count].instance=event->instance;playing[count++].description=event->description;}
  }
 }
 ReleaseSRWLockExclusive(&kiraVoiceLock);
 if(kiraDescription&&orig_kiraVolume)for(unsigned i=0;i<count;i++){
  void *description=NULL;
  if(!kiraDescription(playing[i].instance,&description)&&description==playing[i].description)
   orig_kiraVolume(playing[i].instance,0.0f);
 }
}
static int lotus_event_is_story(uintptr_t instance){
 if(!instance||!kiraDescription||!kiraPath)return 0;
 void *desc=NULL;char path[160];int used=0;
 return !kiraDescription((void *)instance,&desc)&&desc&&!kiraPath(desc,path,sizeof(path),&used)&&
        !strncmp(path,"event:/Voice/",13)&&sr_lotus_story_key(path+13);
}
static KiraVoiceEvent *kira_voice_find(void *instance){
 for(unsigned i=0;i<sizeof(kiraVoice)/sizeof(kiraVoice[0]);i++)
  if(kiraVoice[i].instance==instance)return &kiraVoice[i];
 return NULL;
}
/* Script events are not authored attack timeline clips. Keep the source
   channel whenever the original request reaches us without a replacement.
   The source key is chosen by the game, never by a hit or an animation tick. */
static const char *chapter_script_reply(Unit *u,Skin *skin,const char *key){
 if(!u||!skin||!key||strncmp(key,"battle_special_",15)||skin->imported||!skin->chapterActor||
    skin->chapterActor!=sr_chapter_actor(u->baseName,skin->look))return NULL;
 static const struct {
  unsigned source,owner;
  const char *look,*incoming,*reply;
 } lines[]={
  /* The generic successful evade. The other enemy variants require an
     opponent condition that a personality script does not establish. */
  {10916,1314,"1314_Thumb_FatherAppearance","battle_special_10916_1","9SV-BAT8-08"},
  {10916,1314,"1314_Thumb_FatherAppearance","battle_special_10916_1_2","9SV-BAT8-08"},
  {10916,1314,"1314_Thumb_FatherAppearance","battle_special_10916_1_3","9SV-BAT8-08"},
  {10916,1314,"1314_Thumb_FatherAppearance","battle_special_10916_1_4","9SV-BAT8-08"},
  {10916,1314,"1314_Thumb_FatherAppearance","battle_special_10916_1_5","9SV-BAT8-08"},
  /* PlayAdditionalAttackVoice has no verified donor equivalent. */
  {10916,1314,"1314_Thumb_FatherAppearance","battle_special_10916_9",""},
  {10716,1306,"1306_Thumb_DiscipleAppearance","battle_special_10716_4",""}
 };
 for(size_t i=0;i<sizeof(lines)/sizeof(lines[0]);i++)
  if(!strcmp(key,lines[i].incoming)&&!strcmp(skin->look,lines[i].look)&&
     voice_source_id(u)==lines[i].source&&voice_skin_owner(skin)==lines[i].owner)
   return lines[i].reply;
 return NULL;
}
/* Registration is the ownership boundary. Add and Start may arrive later. */
static int kira_voice_track(Unit *u,Skin *skin,void *instance,const char *route){
 if(!instance||!orig_kiraStart||!orig_kiraVolume||!kiraDescription)return 0;
 KiraVoiceEvent next={0};char path[160];int size=0;
 if(kiraDescription(instance,&next.description)||!next.description||
    kiraPath(next.description,path,sizeof(path),&size)||strncmp(path,"event:/Voice/",13))return 0;
 next.kind=paired_voice_type(path+13);
 if(strlen(path+13)>=sizeof(next.key))return 0;
 enum LotusVariant lotus=lotus_voice_variant(u,skin);
 AcquireSRWLockExclusive(&kiraVoiceLock);
 KiraVoiceEvent *slot=kira_voice_find(instance);
 if(slot&&slot->description==next.description){
  int suppress=(!u||slot->view==u->view)&&slot->suppress;
  ReleaseSRWLockExclusive(&kiraVoiceLock);return suppress;
 }
 if(!u||!skin){ReleaseSRWLockExclusive(&kiraVoiceLock);return 0;}
 if(((next.kind==LotusSource||next.kind==LotusDonor)&&lotus==LotusNone)||
    ((next.kind==KiraSource||next.kind==KiraDonor)&&!kira_voice_skin(u)))next.kind=0;
 if(!next.kind){
  unsigned source=voice_source_id(u),donor=voice_skin_owner(skin);
  if(battle_voice_speaker(path+13,source))next.kind=AppearanceSource;
  else if(donor!=source&&battle_voice_speaker(path+13,donor))next.kind=AppearanceDonor;
  else if(voiceRegistration.reply&&voiceRegistration.unit==u&&voiceRegistration.app==skin->app&&
          voiceRegistration.owner==(int)donor&&voiceRegistration.source==(int)source&&
          !strcmp(voiceRegistration.reply,path+13))next.kind=AppearanceDonor;
  else if(!strcmp(route,"source-timeline"))next.kind=AppearanceSource;
  else if(!strcmp(route,"timeline"))next.kind=AppearanceDonor;
  else {ReleaseSRWLockExclusive(&kiraVoiceLock);return 0;}
 }
 if(!slot)slot=kira_voice_find(NULL);
 if(!slot){ReleaseSRWLockExclusive(&kiraVoiceLock);return 0;}
 next.instance=instance;next.view=u->view;next.battle=u->chapterBattleModel;next.app=skin->app;next.at=GetTickCount();
 next.suppress=donor_voice_kind(next.kind)?
                !voice_takeover_enabled()||(lotus==LotusMirror):voice_takeover_enabled();
 if(next.kind==AppearanceSource&&path[13]=='b'&&chapter_script_reply(u,skin,path+13))
  next.suppress=0;
 const PlaybackContext *p=&u->playback;
 if(p->unit==u->view&&p->generation==u->playbackGeneration&&p->receiver==skin->app&&p->action){
  next.action=p->action;next.generation=p->generation;next.skill=p->skill;next.coin=p->coin;next.detail=p->detail;next.part=p->part;
 }else next.coin=-1;
 strcpy(next.key,path+13);*slot=next;
 ReleaseSRWLockExclusive(&kiraVoiceLock);
 char line[390];snprintf(line,sizeof(line),"%s voice register route=%s view=%p battle=%p app=%p action=%p gen=%llu skill=%d coin=%d group=%d:%d event=%s instance=%p suppress=%d",
  paired_voice_actor(next.kind),route,next.view,next.battle,next.app,next.action,(unsigned long long)next.generation,next.skill,next.coin,
  next.detail,next.part,next.key,next.instance,next.suppress);bootlog(line);
 return next.suppress;
}
static int kira_voice_snapshot(void *instance,KiraVoiceEvent *copy){
 if(!instance)return 0;
 AcquireSRWLockShared(&kiraVoiceLock);
 KiraVoiceEvent *slot=kira_voice_find(instance);if(slot)*copy=*slot;
 ReleaseSRWLockShared(&kiraVoiceLock);
 if(!slot)return 0;
 void *description=NULL;
 return !kiraDescription(instance,&description)&&description==copy->description;
}
static int kira_audio_volume(void *instance,float gain){
 KiraVoiceEvent event;
 if(kira_voice_snapshot(instance,&event)&&event.suppress)gain=0;
 return orig_kiraVolume(instance,gain);
}
static int kira_audio_start(void *instance){
 KiraVoiceEvent event;
 if(!kira_voice_snapshot(instance,&event))return orig_kiraStart(instance);
 if(!event.started&&donor_voice_kind(event.kind)&&!voice_takeover_enabled())event.suppress=1;
 int mute=event.suppress?orig_kiraVolume(instance,0):0;
 float gain=-1;
 if(kiraGain)kiraGain(instance,&gain,NULL);
 int result=orig_kiraStart(instance);
 AcquireSRWLockExclusive(&kiraVoiceLock);
 KiraVoiceEvent *slot=kira_voice_find(instance);
 if(slot&&slot->description==event.description){slot->started=!result;slot->suppress|=event.suppress;slot->at=GetTickCount();}
 ReleaseSRWLockExclusive(&kiraVoiceLock);
 char line[240];snprintf(line,sizeof(line),"%s voice start event=%s instance=%p suppress=%d pre_gain=%.5f mute_result=%d result=%d",
  paired_voice_actor(event.kind),event.key,instance,event.suppress,gain,mute,result);bootlog(line);
 return result;
}
static void kira_voice_tick(void){
 if(!orig_kiraStart||!kiraState)return;
 for(unsigned i=0;i<sizeof(kiraVoice)/sizeof(kiraVoice[0]);i++){
  KiraVoiceEvent event;
  AcquireSRWLockShared(&kiraVoiceLock);event=kiraVoice[i];ReleaseSRWLockShared(&kiraVoiceLock);
  if(!event.instance)continue;
  int state=0;void *description=NULL;
  int invalid=kiraDescription(event.instance,&description)||description!=event.description||kiraState(event.instance,&state);
  int ended=invalid||(state==2&&(event.active||(DWORD)(GetTickCount()-event.at)>5000));
  if(ended){
   AcquireSRWLockExclusive(&kiraVoiceLock);
   if(kiraVoice[i].instance==event.instance&&kiraVoice[i].at==event.at)memset(&kiraVoice[i],0,sizeof(kiraVoice[i]));
   ReleaseSRWLockExclusive(&kiraVoiceLock);
   if(event.started){char line[240];snprintf(line,sizeof(line),"%s voice end event=%s instance=%p peak_seen=%d invalid=%d",paired_voice_actor(event.kind),event.key,event.instance,event.peak,invalid);bootlog(line);}
   continue;
  }
  if(!event.started||state==2)continue;
  if(!event.active){
   AcquireSRWLockExclusive(&kiraVoiceLock);
   if(kiraVoice[i].instance==event.instance&&kiraVoice[i].at==event.at)kiraVoice[i].active=1;
   ReleaseSRWLockExclusive(&kiraVoiceLock);
  }
  if(event.kind>=AppearanceSource||event.peak||!kiraGroup||!kiraDSP||!kiraMeterOn||!kiraMeterRead)continue;
  void *group=NULL,*dsp=NULL;
  if(kiraGroup(event.instance,&group)||!group||kiraDSP(group,-2,&dsp)||!dsp)continue;
  if(event.meter!=dsp&&kiraMeterOn(dsp,0,1))continue;
  VoiceMeter meter={0};float peak=0;
  if(!kiraMeterRead(dsp,NULL,&meter))for(int ch=0;ch<meter.channels&&ch<32;ch++)peak=fmaxf(peak,meter.peak[ch]);
  AcquireSRWLockExclusive(&kiraVoiceLock);
  if(kiraVoice[i].instance==event.instance&&kiraVoice[i].at==event.at){kiraVoice[i].meter=dsp;if(peak>0.00001f)kiraVoice[i].peak=1;}
  ReleaseSRWLockExclusive(&kiraVoiceLock);
  if(peak>0.00001f){char line[240];snprintf(line,sizeof(line),"%s voice sample event=%s instance=%p suppress=%d peak=%.5f",paired_voice_actor(event.kind),event.key,event.instance,event.suppress,peak);bootlog(line);}
 }
}
#endif
