#ifndef SR_VOICE_DISPATCH_H
#define SR_VOICE_DISPATCH_H
/* The stock lookup resolves an FMOD key. PrintSpeechBubble later identifies
   the deployed unit separately. Keep that unit id in the native event. */
static unsigned voice_source_id(const Unit *u){
 if(!u)return 0;
 char *end=NULL;
 unsigned long id=strtoul(u->baseName,&end,10);
 return end==u->baseName+5&&(!*end||*end=='_')?(unsigned)id:0;
}
static Skin *voice_worn_skin(Unit *u){
 if(!u||!u->view||!rfield(u->view,"m_CachedPtr"))return 0;
 Skin *skin=skin_for_app(u,rfield(u->view,"_curAppearance"));
 if(!skin||skin->row<0||(uint32_t)skin->row>=g_rowCount)return 0;
 return skin;
}
static unsigned voice_worn_owner(Unit *u){
 return voice_skin_owner(voice_worn_skin(u));
}
#include "hiro_voice.inc"
#include "imported_wav.inc"
static Unit *voice_unit(int id,void *view){
 if(!enabled_now()||cleanup_pending||g_quitting)return NULL;
 Unit *found=NULL;
 for(int i=0;i<SR_UNIT_MAX;i++){
  Unit *u=&g_units[i];
  if(!u->used||!u->view||(view?u->view!=view:voice_source_id(u)!=(unsigned)id))continue;
  if(found)return NULL;
  found=u;
 }
 return found;
}
/* Some game voice requests are delivered after the original view callback has
   returned. Resolve the character only when the id identifies one wearer. */
static Unit *voice_unit_for_async_id(int id){
 if(id<=0||!enabled_now()||cleanup_pending||g_quitting)return NULL;
 Unit *found=NULL;
 for(int i=0;i<SR_UNIT_MAX;i++){
  Unit *u=&g_units[i];
  if(!u->used||!u->view||voice_source_id(u)!=(unsigned)id)continue;
  if(found)return NULL;
  found=u;
 }
 return found;
}
#include "kira_voice_runtime.inc"
static void kira_voice_view_instance_hook(void *view,uintptr_t instance,void *mi){
 Unit *u=view?voice_unit(0,view):NULL;
 Skin *skin=voice_worn_skin(u);
 if(skin)kira_voice_track(u,skin,(void *)instance,"view-instance");
 ((void (*)(void *,uintptr_t,void *))orig_kiraViewInstance)(view,instance,mi);
}
static void *voice_dialog_method(void *object,int argc){
 return object?find_method(ui_class(object),"ShowDialog",argc):NULL;
}
/* Different game builds keep the per-unit dialog in differently named
   fields. Inspect only instance fields whose declared type names a dialog or
   bubble, then require the same ShowDialog method before using the object. */
static void *voice_scan_dialog(void *manager,void *(*fields)(void*,void**),unsigned (*flags)(void*)){
 if(!fields||!flags||!api[API_FIELD_TYPE]||!api[API_TYPE_NAME]||!api[API_FIELD_VALUE]||!api[API_FREE])return NULL;
 for(void *klass=ui_class(manager);klass;klass=ui_parent(klass)){
  void *iter=NULL,*field=NULL;unsigned scanned=0;
  while((field=fields(klass,&iter))&&scanned++<256){
   if(flags(field)&0x10)continue;
   void *type=((void *(*)(void*))api[API_FIELD_TYPE])(field);
   char *name=type?((char *(*)(void*))api[API_TYPE_NAME])(type):NULL;
   int candidate=name&&(strstr(name,"Dialog")||strstr(name,"Bubble"));
   if(name)((void (*)(void*))api[API_FREE])(name);
   if(!candidate)continue;
   void *value=((void *(*)(void*,void*))api[API_FIELD_VALUE])(field,manager);
   if(value&&(voice_dialog_method(value,4)||voice_dialog_method(value,3)))return value;
  }
 }
 return NULL;
}
/* WarpHook resolves obfuscated exports, so named il2cpp exports may not exist.
   Managed reflection uses the APIs already negotiated with the host. */
static void *voice_reflect_dialog(void *manager){
 if(!manager||!api[API_CLASS_TYPE]||!api[API_TYPE_OBJECT])return NULL;
 void *klass=ui_class(manager);
 void *raw=klass?((void *(*)(void*))api[API_CLASS_TYPE])(klass):NULL;
 void *type=raw?((void *(*)(void*))api[API_TYPE_OBJECT])(raw):NULL;
 uintptr_t tr=ui_root(type);if(!tr)return NULL;
 int bindingFlags=4|16|32,ok=0;void *args[]={&bindingFlags};
 void *get=find_method(ui_class(type),"GetFields",1);
 void *array=get?call_obj(get,type,args,&ok):NULL;uintptr_t ar=ui_root(array);
 void *result=NULL;
 if(ar&&ok){
  uintptr_t n=*(uintptr_t*)((char*)array+24);
  if(n<=256)for(uintptr_t i=0;i<n&&!result;i++){
   void *field=((void**)((char*)array+32))[i];if(!field)continue;
   void *getType=find_method(ui_class(field),"get_FieldType",0);
   void *fieldType=getType?call_obj(getType,field,NULL,&ok):NULL;
   uintptr_t fr=ui_root(fieldType);if(!fr)continue;
   void *getName=find_method(ui_class(fieldType),"get_FullName",0);
   void *name=getName?call_obj(getName,fieldType,NULL,&ok):NULL;
   char text[256];int candidate=ok&&name&&string_ascii(name,text,sizeof(text))&&
     (strstr(text,"Dialog")||strstr(text,"Bubble"));
   if(candidate){
    void *getValue=find_method(ui_class(field),"GetValue",1);void *va[]={manager};
    void *value=getValue?call_obj(getValue,field,va,&ok):NULL;
    if(ok&&value&&(voice_dialog_method(value,4)||voice_dialog_method(value,3)))result=value;
   }
   ui_unroot(fr);
  }
 }
 ui_unroot(ar);ui_unroot(tr);return result;
}
static void *voice_find_dialog(void *manager){
 if(!manager)return NULL;
 /* BattleUnitUIManager itself exposes the three-argument display method. */
 if(voice_dialog_method(manager,3))return manager;
 void *direct=rfield(manager,"_dialogUI");
 if(direct&&(voice_dialog_method(direct,4)||voice_dialog_method(direct,3)))return direct;
 HMODULE game=GetModuleHandleW(L"GameAssembly.dll");
 void *(*fields)(void*,void**)=(void*)GetProcAddress(game,"il2cpp_class_get_fields");
 unsigned (*flags)(void*)=(void*)GetProcAddress(game,"il2cpp_field_get_flags");
 void *dialog=voice_scan_dialog(manager,fields,flags);
 return dialog?dialog:voice_reflect_dialog(manager);
}
static void *voice_dialog_component(void *object){
 if(!object||!api[API_CLASS_TYPE]||!api[API_TYPE_OBJECT])return NULL;
 void *klass=((void *(*)(void*,const char*,const char*))api[API_CLASS])(g_game,"BattleUI.BattleUnit","BattleDialogUI");
 void *raw=klass?((void *(*)(void*))api[API_CLASS_TYPE])(klass):NULL;
 void *type=raw?((void *(*)(void*))api[API_TYPE_OBJECT])(raw):NULL;
 uintptr_t root=ui_root(type);if(!root)return NULL;
 void *get=find_method(ui_class(object),"GetComponentInChildren",2);int ok=0;
 uint8_t inactive=0;void *args[]={type,&inactive};
 void *component=get?call_obj(get,object,args,&ok):NULL;
 ui_unroot(root);
 return ok&&component&&voice_dialog_method(component,4)?component:NULL;
}
static int voice_show_text(void *view,int id,void *key,const char *literal,float length,uint8_t custom,int nativeCue,const char *override){
 if(!view||(!key&&!override)||!c_voiceGenerator)return 0;
 void *enabled=find_method(c_voiceGenerator,"CheckSpeechBubbleSystemEnabled",0);
 int enabledResult=enabled?call_bool(enabled,NULL,NULL):-2;
 if(enabledResult!=1){
  static unsigned logged;if(logged++<4){char m[128];snprintf(m,sizeof(m),"Imported bubble diagnostic: setting=%d",enabledResult);bootlog(m);}
  return 0;
 }
 Unit *wearer=voice_unit(0,view);
 VoiceBinding *binding=voice_binding(voice_worn_skin(wearer));
 const char *caption=override?override:binding&&binding->owner==(unsigned)id?private_caption(binding,literal):NULL;
 void *text=NULL;
 if(caption)text=make_string(caption);
 else{
  void *field=((void *(*)(void *,const char *))api[API_FIELD])(c_voiceGenerator,"_voiceTable");
  void *table=field?((void *(*)(void *,void *))api[API_FIELD_VALUE])(field,NULL):NULL;
  void *lookup=table?find_method(ui_class(table),"GetVoiceTextData_SpeachBubble",2):NULL;
  void *a[]={&id,key};int ok=0;
  text=lookup?call_obj(lookup,table,a,&ok):NULL;
  if(!ok||!text||*(int32_t *)((char *)text+16)<=0){
   const char *local=sr_voice_catalog_text((unsigned)id,literal);
   if(!local&&nativeCue)local=sr_voice_catalog_bubble(literal);
   if(!local||!*local)return 0;
   text=make_string(local);
  }
 }
 uintptr_t tr=ui_root(text);if(!tr)return 0;
 void *k=((void *(*)(void *,const char *,const char *))api[API_CLASS])(g_game,"BattleUI.Dialog","BattleDialogLine");
 void *ctor=k?find_method(k,".ctor",2):NULL;
 void *line=ctor?ui_new(k):NULL;uintptr_t lr=ui_root(line);
 void *effect=make_string("");uintptr_t er=ui_root(effect);
 int result=0,ctorOk=0,centerFound=0,managerFound=0,dialogFound=0,showFound=0;
 if(lr&&er){
  void *args[]={text,effect};
  if((ctorOk=call_exc(ctor,line,args))){
   void *ca[]={view,line,&length,&custom};
   void *center=find_method(c_voiceGenerator,"TryPrintCenterSubtitle",4);
   centerFound=center!=NULL;
   result=center&&call_bool(center,NULL,ca)==1;
   if(!result){
    void *manager=rfield(view,"_uiManager"),*dialog=voice_find_dialog(manager);
    if(!dialog)dialog=voice_dialog_component(manager);
    if(!dialog)dialog=voice_dialog_component(view);
    void *show=voice_dialog_method(dialog,4);
    managerFound=manager!=NULL;dialogFound=dialog!=NULL;showFound=show!=NULL;
    if(show){void *da[]={line,&length,&custom,NULL};result=call_bool(show,dialog,da)==1;}
    else{
     show=voice_dialog_method(dialog,3);showFound=show!=NULL;
     void *da[]={line,&length,&custom};result=show&&call_exc(show,dialog,da);
    }
   }
  }
 }
 if(!result){
  static unsigned logged;if(logged++<8){char m[200];snprintf(m,sizeof(m),"Imported bubble diagnostic: class=%d ctor=%d roots=%d/%d ctorOk=%d center=%d manager=%d dialog=%d show=%d",k!=NULL,ctor!=NULL,lr!=0,er!=0,ctorOk,centerFound,managerFound,dialogFound,showFound);bootlog(m);}
 }
 ui_unroot(er);ui_unroot(lr);ui_unroot(tr);return result;
}
static int voice_show(void *view,int id,void *key,const char *literal,float length,uint8_t custom,int nativeCue){
 return voice_show_text(view,id,key,literal,length,custom,nativeCue,NULL);
}
static int voice_show_key(Unit *u,unsigned owner,const char *key,float length,uint8_t custom){
 if(!key)return 0;
 void *str=make_string(key);uintptr_t root=ui_root(str);
 int shown=root&&voice_show(u->view,(int)owner,str,key,length,custom,0);
 ui_unroot(root);return shown;
}
static void private_caption_result(Unit *u,VoiceBinding *b,const char *key,int shown){
 char message[420];
 snprintf(message,sizeof(message),"Imported bubble: %s view=%p owner=%u revision=%.12s key=%s shown=%d",b->look,u->view,b->owner,b->library->revision,key,shown);
 bootlog(message);
}
static void private_playing_caption(PrivateVoiceEvent *e){
 if(!voice_takeover_enabled())return;
 if(e->captionBlocked||e->captionHandled||e->captionFallback||!private_caption(e->binding,e->key))return;
 int shown=voice_show_key(e->u,e->binding->owner,e->key,2.0f,0);
 e->captionHandled=shown;
 private_caption_result(e->u,e->binding,e->key,shown);
}
static int imported_wav_show_caption(Unit *unit,const ImportedWavAsset *asset,float length,uint8_t custom){
 int shown=voice_show_text(unit->view,(int)asset->owner,NULL,asset->key,length,custom,0,asset->text);
 char message[360];
 snprintf(message,sizeof(message),"Imported WAV bubble: view=%p owner=%u key=%s shown=%d",unit->view,asset->owner,asset->key,shown);
 bootlog(message);
 return shown;
}
static void imported_wav_playing_caption(ImportedWavEvent *event){
 if(!voice_takeover_enabled())return;
 /* An event-level fallback belongs to the game's subtitle cue, which can
    cover more than one recorded variant or clip in the same skill. */
 if(event->caption.rank<=1||event->captionBlocked||event->captionHandled||event->captionFallback||event->captionAttempted)return;
 event->captionAttempted=1;
 event->captionHandled=imported_wav_show_caption(event->unit,&event->caption,2.0f,0);
}
static _Thread_local Unit *voiceView;
static _Thread_local int voiceHasView;
static _Thread_local Unit *multiRequestView;
static _Thread_local int multiHasView;
static _Thread_local PrivateVoiceEvent *registeringVoice;
typedef struct {
 unsigned parent;
 const char *appearance;
 int detail,part;
 const char *timeline,*key;
} SrChapterCue;
#include "chapter_cues.inc"
static const SrChapterCue *chapter_find_cue(const PlaybackContext *p,const char *key){
 if(!p->parentId||!key||!*key||sr_lotus_variant(p->personality,p->donor)==LotusMirror)return NULL;
 for(unsigned i=0;i<sizeof(sr_chapter_cues)/sizeof(*sr_chapter_cues);i++){
  const SrChapterCue *cue=&sr_chapter_cues[i];
  if(cue->parent==p->parentId&&cue->detail==p->detail&&cue->part==p->part&&
     !strcmp(cue->appearance,p->donor)&&!strcmp(cue->key,key))return cue;
 }
 return NULL;
}
static int chapter_cue_owner(Unit *u,const Skin *skin,const PlaybackContext *p);
static int chapter_cue_owner(Unit *u,const Skin *skin,const PlaybackContext *p){
 return skin&&skin->chapterActor&&p->chapterAction!=ChapterActionNone&&p->unit==u->view&&
        p->receiver==skin->app&&p->visible==skin->app&&p->generation==u->playbackGeneration&&
        p->appearanceRevision==u->stageRevision&&p->unitModel==rfield(u->view,"_unitModel")&&
        p->battle==(u->chapterBattleModel?u->chapterBattleModel:u->matthiasBattleModel)&&
        p->status>=PlaybackReady&&p->status<=PlaybackPaused&&playback_action_current(u,p);
}
static const SrChapterCue *chapter_registered_cue(Unit *u,Skin *skin,uintptr_t instance){
 if(!instance||!u||!skin||!kiraDescription||!kiraPath)return NULL;
 PlaybackContext *p=&u->playback;
 if(!chapter_cue_owner(u,skin,p)||!p->asset||p->director!=rfield(skin->app,"_playableDirector")||
    p->asset!=playback_asset(p->director))return NULL;
 void *desc=NULL;char event[160];int bytes=0;
 if(kiraDescription((void *)instance,&desc)||!desc||kiraPath(desc,event,sizeof(event),&bytes)||
    strncmp(event,"event:/Voice/",13))return NULL;
 const SrChapterCue *cue=chapter_find_cue(p,event+13);
 return cue&&matthias_name_matches(p->asset,cue->timeline)?cue:NULL;
}
static int chapter_caption_current(Unit *u,const Skin *skin,const SrVoiceCue *cue){
 const PlaybackContext *p=&u->playback;
 return cue->generation==p->generation&&cue->appearanceRevision==p->appearanceRevision&&
        cue->battle==p->battle&&cue->action==p->action&&chapter_cue_owner(u,skin,p);
}
static int chapter_strict_caption(Unit *u,const Skin *skin){
 return skin&&skin->chapterActor&&!kira_voice_skin(u)&&sr_matthias_rank(skin->look,skin->internalStage)<0;
}
typedef struct {Unit *unit;Skin *skin;uintptr_t instance;const SrChapterCue *authored;unsigned generation;} VoiceSegment;
static _Thread_local VoiceSegment voiceSegment;
typedef struct {Unit *unit;void *app;const char *key;int shown;} LotusDialogueDispatch;
static _Thread_local LotusDialogueDispatch lotusDialogue;
static uintptr_t kira_voice_donor_instance(Unit *u,Skin *skin,uint8_t variant,void *mi,uintptr_t original){
 if(!u||!skin||skin->imported||!voice_takeover_enabled()||!original||!kiraDescription||!kiraPath)return 0;
 /* Kira and lotus appearances own dedicated voice banks and cues. */
 if(kira_voice_skin(u)||lotus_voice_variant(u,skin)!=LotusNone)return 0;
 void *desc=NULL;char full[192];int used=0;
 if(kiraDescription((void *)original,&desc)||!desc||kiraPath(desc,full,sizeof(full),&used)||
    strncmp(full,"event:/Voice/",13))return 0;
 const char *key=full+13;
 unsigned source=voice_source_id(u),donor=voice_skin_owner(skin);
 if(!source||!donor||donor==source||!battle_voice_speaker(key,source)||battle_voice_speaker(key,donor))return 0;
 /* Combat triggers such as select, break, kill and endcommand are resolved by
    the engine through the wearer's own personality, so the instance points at
    the wearer's recording. Recreate the appearance's own event so the skin
    speaks instead of the original sinner; without a matching event nothing is
    played (the old takeover policy). */
 const char *mapped=sr_voice_catalog_event_key(source,donor,key);
 if(!mapped||!sr_voice_catalog_audio(donor,mapped))return 0;
 char mappedPath[256];
 if(snprintf(mappedPath,sizeof(mappedPath),"event:/Voice/%s",mapped)>=(int)sizeof(mappedPath))return 0;
 void *str=make_string(mappedPath);uintptr_t root=str?ui_root(str):0;
 uintptr_t instance=root?((uintptr_t (*)(void *,uint8_t,void *))orig_kiraCreate)(str,variant,mi):0;
 if(root)ui_unroot(root);
 if(!instance){
  char line[384];snprintf(line,sizeof(line),"Appearance voice remap failed source=%u donor=%u event=%s -> %s",source,donor,key,mapped);bootlog(line);
  return 0;
 }
 kira_voice_track(u,skin,(void *)instance,"create-donor");
 char line[384];snprintf(line,sizeof(line),"Appearance voice remap source=%u donor=%u event=%s -> %s instance=%p",source,donor,key,mapped,(void *)instance);bootlog(line);
 return instance;
}
static uintptr_t kira_voice_create_hook(void *path,uint8_t variant,void *mi){
 Unit *u=multiHasView?multiRequestView:(voiceHasView||voiceView)?voiceView:voiceSegment.unit;
 Skin *skin=voice_worn_skin(u);
 uintptr_t instance=((uintptr_t (*)(void *,uint8_t,void *))orig_kiraCreate)(path,variant,mi);
 uintptr_t donor=kira_voice_donor_instance(u,skin,variant,mi,instance);
 if(donor)return donor;
 if(skin)kira_voice_track(u,skin,(void *)instance,"create");
 return instance;
}
static void print_bubble_hook(int32_t id,void *key,float length,uint8_t custom,void *mi){
 Unit *scope=registeringVoice?registeringVoice->u:(multiRequestView?multiRequestView:voiceView);
 if(registeringWav)scope=registeringWav->unit;
 int chapterLine=0;
 Unit *timelineUnit=voiceSegment.unit;
 int timelineScope=timelineUnit&&voiceSegment.skin&&(scope==timelineUnit||(!scope&&!multiHasView&&!voiceHasView))&&
                   ((unsigned)id==voice_source_id(timelineUnit)||(unsigned)id==voice_skin_owner(voiceSegment.skin));
 if(!voice_takeover_enabled()){
  unsigned source=voice_source_id(scope);
  unsigned owner=voice_worn_owner(scope);
  if(timelineScope||(scope&&owner&&owner!=source&&(unsigned)id==owner))return;
  ((void (*)(int,void *,float,uint8_t,void *))orig_printBubble)(id,key,length,custom,mi);
  return;
 }
 if(timelineScope){
  char literal[192];
  int haveKey=sr_voice_string_text(key,literal,sizeof(literal));
  if(haveKey&&voiceSegment.authored&&!strcmp(literal,voiceSegment.authored->key)){
   if(voiceSegment.generation!=timelineUnit->playbackGeneration||
      !chapter_cue_owner(timelineUnit,voiceSegment.skin,&timelineUnit->playback))return;
   scope=timelineUnit;chapterLine=1;
  }else if(haveKey&&voiceSegment.skin->chapterActor){
   /* A known donor cue offered by the wrong coin must not turn into a
      native bubble after the exact authored timing check has rejected it. */
   unsigned parent=voice_source_id(timelineUnit);
   for(size_t i=0;i<sizeof(sr_chapter_cues)/sizeof(*sr_chapter_cues);i++){
    const SrChapterCue *candidate=&sr_chapter_cues[i];
    if(candidate->parent==parent&&!strcmp(candidate->appearance,voiceSegment.skin->look)&&
       !strcmp(candidate->key,literal))return;
   }
  }
 }
 if(scope&&(id==11015||id==1318||id==1353)&&lotus_voice_variant(scope,voice_worn_skin(scope))==LotusMirror){
  char literal[192];
  if(sr_voice_string_text(key,literal,sizeof(literal))&&sr_lotus_story_key(literal))return;
 }
 Unit *wavUnit=scope?scope:((multiHasView||voiceHasView)?NULL:voice_unit(id,NULL));
 Skin *wavSkin=voice_worn_skin(wavUnit);
 char wavKey[192]={0};ImportedWavAsset wavCaption={0};
 if(wavSkin&&wavSkin->imported&&sr_voice_string_text(key,wavKey,sizeof(wavKey))&&
    imported_wav_read(wavSkin,voice_source_id(wavUnit),wavKey,1,&wavCaption)&&
    ((unsigned)id==voice_source_id(wavUnit)||(unsigned)id==wavCaption.owner)){
  ImportedWavEvent *event=NULL;
  int ambiguous=0;
  for(int i=0;i<32;i++){
   ImportedWavEvent *candidate=&importedWavEvents[i];
   if(candidate->unit!=wavUnit||candidate->view!=wavUnit->view||candidate->app!=wavSkin->app||
      strcmp(candidate->caption.key,wavCaption.key))continue;
   if(candidate==registeringWav){event=candidate;ambiguous=0;break;}
   if(event)ambiguous=1;
   event=candidate;
  }
  if(!ambiguous&&(!event||(!event->captionBlocked&&!event->captionFallback))){
   if(event&&event->captionHandled)return;
   int shown=imported_wav_show_caption(wavUnit,&wavCaption,length,custom);
   if(event){event->captionHandled=shown;event->captionFallback=!shown;}
   if(shown)return;
  }
 }
 Unit *u=scope?(voice_source_id(scope)==(unsigned)id||voice_worn_owner(scope)==(unsigned)id?scope:NULL):
               ((multiHasView||voiceHasView)?NULL:voice_unit(id,NULL));
 Skin *skin=voice_worn_skin(u);unsigned owner=voice_skin_owner(skin);
 char sourceKey[192];
 int sourceBubble=skin&&(unsigned)id==voice_source_id(u)&&
      (scope||(sr_voice_string_text(key,sourceKey,sizeof(sourceKey))&&
               battle_voice_speaker(sourceKey,(unsigned)id)));
 if(skin&&lotus_voice_variant(u,skin)!=LotusNone){
  char literal[192];
  if(sr_voice_string_text(key,literal,sizeof(literal))&&sr_lotus_story_key(literal)){
   if(lotus_voice_variant(u,skin)==LotusMirror)return;
   if(lotusDialogue.unit==u&&lotusDialogue.app==skin->app&&lotusDialogue.key&&!strcmp(lotusDialogue.key,literal)){
    if(!lotusDialogue.shown)lotusDialogue.shown=voice_show(u->view,1318,key,literal,length,custom,1);
    return;
   }
   /* Only the explicit story dialogue route may display these four expository lines. */
   if(sr_voice_catalog_bubble(literal)||!strncmp(literal,"9SV-BAT4-0",10))return;
  }
 }
 VoiceBinding *binding=voice_binding(skin);
 char incoming[192]={0},remapped[192];int bankCaption=0;
 if(binding&&sr_voice_string_text(key,incoming,sizeof(incoming))){
  const char *mapped=private_caption(binding,incoming)?incoming:sr_voice_catalog_event_key((unsigned)id,owner,incoming);
  if((!mapped||!private_caption(binding,mapped))&&
     battle_voice_remap(incoming,voice_source_id(u),owner,remapped,sizeof(remapped)))mapped=remapped;
  if(mapped&&private_caption(binding,mapped)){
   bankCaption=1;
   PrivateVoiceEvent *event=NULL;
   for(unsigned i=0;i<32;i++){
    PrivateVoiceEvent *e=&privateVoiceEvents[i];
    if(e->u!=u||e->view!=u->view||e->app!=skin->app||e->binding!=binding||strcmp(e->key,mapped))continue;
    if(e==registeringVoice){event=e;break;}
    if(!event||(LONG)(e->queued-event->queued)>0)event=e;
   }
   if(event&&event->captionHandled)return;
   if((scope||event||battle_voice_owner_field(incoming,voice_source_id(u)))&&
      !(event&&(event->captionBlocked||event->captionFallback))){
    int shown=voice_show_key(u,owner,mapped,length,custom);
    if(event)event->captionHandled=shown;
    private_caption_result(u,binding,mapped,shown);
    if(shown)return;
   }
   if(event)event->captionFallback=1;
  }
 }
 if(skin&&skin->imported){
  if(sourceBubble)return;
  unsigned source=voice_source_id(u);
  if(!bankCaption&&!*wavCaption.key&&source==(unsigned)id&&*wavKey&&battle_voice_owner_field(wavKey,source)&&
     (private_battle_caption_ready(binding)||imported_wav_has_channel(skin,source,1,NULL)))return;
  ((void (*)(int,void *,float,uint8_t,void *))orig_printBubble)(id,key,length,custom,mi);return;
 }
 int unmatchedChapterLine=timelineScope&&!chapterLine&&chapter_strict_caption(timelineUnit,voiceSegment.skin);
 if(skin&&!unmatchedChapterLine&&(owner!=(unsigned)id||chapterLine)){
  char literal[192];
  if(sr_voice_string_text(key,literal,sizeof(literal))){
   for(unsigned i=0;i<8;i++){
    /* Repeated lines can be authored on adjacent coins. Prefer the newest
       occurrence for this unit over any older entry with the same text key. */
    SrVoiceCue *cue=&u->voiceCues[(u->voiceCueNext-1-i)%8];
    if(cue->appearance==skin->app&&(DWORD)(GetTickCount()-cue->at)<30000&&!strcmp(cue->key,literal)){
     if(cue->generation&&!chapter_caption_current(u,skin,cue))return;
     if(cue->shown)return;
     if(!cue->generation)cue->appearance=NULL;
     int shown=voice_show(u->view,(int)owner,key,literal,length,custom,1);
     if(cue->generation){
      cue->shown=shown;
      char line[208];snprintf(line,sizeof(line),"chapter bubble view=%p gen=%u authored=%s shown=%d",u->view,cue->generation,literal,shown);
      bootlog(line);
     }
     if(shown||!cue->generation)return;
     break;
    }
   }
   const char *mapped=sr_voice_catalog_event_key((unsigned)id,owner,literal);
   if(mapped&&(voice_show_key(u,owner,mapped,length,custom)||!skin->chapterActor))return;
   /* An explicit source-owned line belongs to the appearance that requested it.
      Other native dialogue (including stage-specific lines) passes through. */
   if(!skin->chapterActor&&sr_voice_member_index((unsigned)id,literal)>=0)return;
  }
 }
 if(sourceBubble)return;
 ((void (*)(int,void *,float,uint8_t,void *))orig_printBubble)(id,key,length,custom,mi);
}
static int voice_common_event(const char *name){
 return !strncmp(name,"battle",6)&&(!strcmp(name,"battleentry")||!strcmp(name,"battle_select")||
   !strcmp(name,"battle_endcommand")||!strcmp(name,"battle_break")||!strcmp(name,"battle_enemy_break")||
   !strcmp(name,"battle_kill")||!strcmp(name,"battle_allydead")||!strcmp(name,"battle_dead")||
   !strcmp(name,"battle_loseduel")||!strcmp(name,"battle_start"));
}
/* Keep the exact requesting view through stock checks and index selection.
   Calls outside this scope still require an unambiguous deployed source id. */
static void voice_view_hook(void *view,int event,uint8_t special,void *viewer,void *mi){
 Unit *previous=voiceView;
 int previousHasView=voiceHasView;
 voiceHasView=view!=NULL;
 voiceView=voice_unit(0,view);
 ((void (*)(void *,int,uint8_t,void *,void *))orig_setViewVoice)(view,event,special,viewer,mi);
 voiceView=previous;voiceHasView=previousHasView;
}
static int voice_index_hook(void *path,int id,int index,void **voiceId,void **outputPath,void *mi){
 typedef int (*Lookup)(void *,int,int,void **,void **,void *);
 if(!voice_takeover_enabled())return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 char event[128];
 int scoped=voiceView&&voice_source_id(voiceView)==(unsigned)id;
 if(!sr_voice_string_text(path,event,sizeof(event))||(!scoped&&strncmp(event,"battle_",7)&&strcmp(event,"battleentry")))
  return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 Unit *u=scoped?voiceView:voice_unit(id,NULL);Skin *skin=voice_worn_skin(u);unsigned donor=voice_skin_owner(skin);
 if(lotus_voice_variant(u,skin)!=LotusNone)return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 if(kira_voice_skin(u)&&!sr_voice_catalog_has_event(1328,event))
  return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 if(!skin||skin->imported||donor==(unsigned)id)return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 /* Keep an unknown stage-script event in its native context. For a recognized
    event, zero sends an ownerless costume through the stock missing-key path. */
 if(!scoped&&!voice_common_event(event)&&!sr_voice_catalog_has_event(donor,event)&&!sr_voice_catalog_has_event((unsigned)id,event))
  return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 if(skin->chapterActor&&!kira_voice_skin(u)&&!sr_voice_catalog_has_event(donor,event))
  return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 int result=((Lookup)orig_checkVoiceIndex)(path,(int)donor,index,voiceId,outputPath,mi);
 if(result!=0){
  char key[192];
  const char *only=NULL;
  if(index>0){
   snprintf(key,sizeof(key),"%s_%u_%d",event,donor,index);
   if(sr_voice_catalog_text(donor,key)&&!sr_voice_catalog_audio(donor,key))only=key;
  }else only=sr_voice_catalog_only_event(donor,event);
  if(only)voice_show_key(u,donor,only,2.0f,0);
  if(skin->chapterActor&&!kira_voice_skin(u))return ((Lookup)orig_checkVoiceIndex)(path,id,index,voiceId,outputPath,mi);
 }
 return result;
}
typedef struct {int owner,source;void *key;} VoiceRegistration;
static _Thread_local VoiceRegistration voiceRegistration;
static PrivateVoiceEvent *voice_track_bank(Unit *unit,Skin *skin,void *original,ImportedWavEvent *wav,int blocked){
 if(wav&&*wav->path)return NULL;
 int mapped=0;
 PrivateVoiceEvent *bank=private_voice_track_impl(unit,skin,original,&mapped);
 if(wav&&mapped)wav->suppress=0;
 if(bank){
  if(wav&&*wav->caption.key)bank->captionBlocked=1;
  else if(blocked>=0)bank->captionBlocked=blocked;
 }
 return bank;
}
static int matthias_unseal_native_voice(Unit *u,Skin *skin,uintptr_t instance){
 if(!skin||!instance||!sr_matthias_unwrap(u->baseName,skin->look,14,1111508))return 1;
 HMODULE lib=GetModuleHandleW(L"fmodstudio.dll");
 if(!lib)return 1;
 int (*describe)(void *,void **)=(void *)GetProcAddress(lib,"FMOD_Studio_EventInstance_GetDescription");
 int (*getPath)(void *,char *,int,int *)=(void *)GetProcAddress(lib,"FMOD_Studio_EventDescription_GetPath");
 void *desc=NULL;char path[192];int bytes=0;
 if(!describe||!getPath||describe((void *)instance,&desc)||!desc||
    getPath(desc,path,sizeof(path),&bytes)||strncmp(path,"event:/Voice/",13))return 1;
 int rank=0;
 for(;rank<3;rank++)if(!strcmp(path+13,sr_matthias_unseal_cue(rank)))break;
 if(rank==3)return 1;
 MatthiasUnseal *t=&u->matthiasUnseal;
 if((t->cueSeen|t->cueInFlight|t->tailCuePlayed)&(1u<<rank))return 0;
 PlaybackContext *p=&u->playback;
 void *director=rfield(skin->app,"_playableDirector"),*asset=playback_asset(director);
 int owned=p->generation==u->playbackGeneration&&p->receiver==skin->app&&p->action&&
           p->action==t->action&&t->app==skin->app&&p->skill==1111508&&p->detail==12&&p->part==0&&
           director&&director==p->director&&playback_action_current(u,p)&&
           ((asset&&asset==p->asset)||matthiasTransitionDispatch==u);
 int expected=owned?t->from:-1;
 if(!owned&&director_playing(skin->app)&&chapter_skill_id(u,u->observedAction)==1111508&&
    matthias_name_matches(asset,"MiddleFinger_father_Phase1_S6_Timeline_1"))
  expected=sr_matthias_rank(skin->look,skin->internalStage);
 if(expected<0||expected>=3)return 1;
 if(rank!=expected){
  char line[216];snprintf(line,sizeof(line),"Matthias UNSEAL_CUE_SKIPPED battle=%u view=%p cue=%s owned=%d actual=%d expected=%d",
   u->matthiasBattle,u->view,path+13,owned,rank,expected);bootlog(line);
  return 0;
 }
 return (int)(2u<<rank);
}
static uint8_t voice_timeline_hook(void *mixer,void *app,uintptr_t instance,void *segment,void *mi){
 typedef uint8_t (*Register)(void *,void *,uintptr_t,void *,void *);
 Unit *unit=enabled_now()&&!cleanup_pending&&!g_quitting?unit_for_app(app):NULL;
 Skin *skin=voice_worn_skin(unit);
 if(unit&&voice_source_id(unit)==11015&&app!=unit->baseApp){
  Skin *eventSkin=skin_for_app(unit,app);
  enum LotusVariant variant=lotus_voice_variant(unit,eventSkin);
  if(variant!=LotusNone&&(eventSkin!=skin||variant==LotusMirror||!voice_takeover_enabled())&&lotus_event_is_story(instance)){
   kira_voice_track(unit,eventSkin,(void *)instance,"rejected-timeline");
   AcquireSRWLockExclusive(&kiraVoiceLock);
   KiraVoiceEvent *event=kira_voice_find((void *)instance);
   if(event&&event->view==unit->view)event->suppress=1;
   ReleaseSRWLockExclusive(&kiraVoiceLock);
   return 0;
  }
 }
 if(skin&&(app==skin->app||app==unit->baseApp)){
  int muted=kira_voice_track(unit,skin,(void *)instance,app==skin->app?"timeline":"source-timeline");
  if(muted){
   KiraVoiceEvent event;
   if(kira_voice_snapshot((void *)instance,&event)&&donor_voice_kind(event.kind))return 0;
  }
 }
 int unsealVoice=matthias_unseal_native_voice(unit,skin&&skin->app==app?skin:NULL,instance);
 if(!unsealVoice)return 0;
 void *view=unit?unit->view:NULL;
 void *model=unit?unit->matthiasUnitModel:NULL;
 void *battle=unit?unit->matthiasBattleModel:NULL;
 unsigned unsealBit=(unsigned)unsealVoice>>1;
 if(unsealBit)unit->matthiasUnseal.cueInFlight|=unsealBit;
 VoiceSegment previous=voiceSegment;
 Skin *speaker=skin&&skin->app==app?skin:NULL;
 const SrChapterCue *cue=chapter_registered_cue(unit,speaker,instance);
 unsigned generation=cue?unit->playbackGeneration:0;
 voiceSegment=(VoiceSegment){unit,speaker,instance,cue,generation};
 PrivateVoiceEvent *previousEvent=registeringVoice;
 ImportedWavEvent *previousWav=registeringWav;
 registeringWav=voice_takeover_enabled()&&skin&&skin->app==app?imported_wav_track(unit,skin,(void*)instance):NULL;
 registeringVoice=voice_takeover_enabled()&&skin&&skin->app==app?voice_track_bank(unit,skin,(void*)instance,registeringWav,-1):NULL;
 uint8_t result=((Register)orig_registerAppearanceVoice)(mixer,app,instance,segment,mi);
 if(cue){
  char line[263];snprintf(line,sizeof(line),"chapter voice view=%p donor=%s gen=%u timeline=%s cue=%s accepted=%u",
   view,cue->appearance,generation,cue->timeline,cue->key,result);bootlog(line);
 }
 if(unsealBit&&unit->view==view&&unit->matthiasUnitModel==model&&unit->matthiasBattleModel==battle){
  unit->matthiasUnseal.cueInFlight&=~unsealBit;
  if(result){
   unit->matthiasUnseal.cueSeen|=unsealBit;
   int rank=sr_sword_read_rank(unsealBit);
   const char *cue=sr_matthias_unseal_cue(rank);
   char line[230];snprintf(line,sizeof(line),"Matthias UNSEAL_CUE_NATIVE battle=%u view=%p action=%p rank=%d voice=%s bubble=%s",
     unit->matthiasBattle,unit->view,rfield(view,"_currentActionLog"),rank,cue,cue);bootlog(line);
  }
 }
 if(!result&&registeringVoice)private_voice_end(registeringVoice);
 if(!result&&registeringWav&&registeringWav!=previousWav)imported_wav_end(registeringWav);
 registeringVoice=previousEvent;
 registeringWav=previousWav;
 voiceSegment=previous;
 return result;
}
static void *voice_add_hook(uintptr_t instance,int id,int type,float volume,uint8_t custom,float length,
                            void *alternate,uint8_t blocked,void *subtitle,uint8_t duck,uint8_t interrupt,void *mi){
 typedef void *(*Add)(uintptr_t,int,int,float,uint8_t,float,void *,uint8_t,void *,uint8_t,uint8_t,void *);
 if(voiceRegistration.owner==id&&voiceRegistration.key&&alternate==voiceRegistration.key)id=voiceRegistration.source;
 Unit *u=voiceSegment.unit;Skin *skin=voiceSegment.skin;
 if(voice_takeover_enabled()&&u&&skin&&!skin->imported&&instance&&voiceSegment.instance==instance){
  unsigned owner=voice_skin_owner(skin),source=voice_source_id(u);
  if(source&&((unsigned)id==source||(owner&&(unsigned)id==owner))){
   id=(int)source;
   char key[192];
   if(!blocked&&(sr_voice_string_text(subtitle,key,sizeof(key))||sr_voice_string_text(alternate,key,sizeof(key)))){
    int authored=voiceSegment.authored&&voiceSegment.generation==u->playbackGeneration&&
                 !strcmp(voiceSegment.authored->key,key)&&chapter_cue_owner(u,skin,&u->playback);
    int legacy=!voiceSegment.authored&&!chapter_strict_caption(u,skin);
    if(authored||legacy){
     SrVoiceCue *cue=&u->voiceCues[u->voiceCueNext++%8];
     *cue=(SrVoiceCue){.appearance=skin->app,.at=GetTickCount()};
     lstrcpynA(cue->key,key,sizeof(cue->key));
     if(authored){
      cue->battle=u->playback.battle;cue->action=u->playback.action;
      cue->generation=u->playback.generation;cue->appearanceRevision=u->playback.appearanceRevision;
     }
    }
   }
  }
 }
 Unit *requester=voiceSegment.instance==instance?(voiceSegment.skin?voiceSegment.unit:NULL):
                 (multiHasView?multiRequestView:voiceView);
 if(!requester&&!multiHasView&&!voiceHasView&&!voiceSegment.unit)requester=voice_unit_for_async_id(id);
 Unit *speaker=voiceSegment.instance==instance&&voiceSegment.unit?voiceSegment.unit:requester;
 Skin *paired=voice_worn_skin(speaker);
 if(paired||(!speaker&&instance)){
  /* Only zero the stock volume when this line is actually taken over. A plain
     appearance with nothing to replace keeps the game's own recording. */
  if(kira_voice_track(speaker,paired,(void *)instance,"add")&&kira_voice_will_mute((void *)instance))volume=0;
 }
 PrivateVoiceEvent *previousEvent=registeringVoice;
 ImportedWavEvent *previousWav=registeringWav;
 Skin *worn=voice_worn_skin(requester);
 registeringWav=voice_takeover_enabled()&&requester&&((voiceSegment.skin&&voiceSegment.instance==instance)||
              voice_source_id(requester)==(unsigned)id)?imported_wav_track(requester,worn,(void*)instance):NULL;
 registeringVoice=voice_takeover_enabled()&&requester?voice_track_bank(requester,worn,(void*)instance,registeringWav,blocked):NULL;
 if(registeringWav)registeringWav->captionBlocked=blocked;
 void *result=((Add)orig_addMultiVoice)(instance,id,type,volume,custom,length,alternate,blocked,subtitle,duck,interrupt,mi);
 if(!result&&registeringVoice&&registeringVoice!=previousEvent)private_voice_end(registeringVoice);
 if(!result&&registeringWav&&registeringWav!=previousWav)imported_wav_end(registeringWav);
 registeringVoice=previousEvent;
 registeringWav=previousWav;
 return result;
}
static void *voice_multi_dispatch(int id,void *key,void *view,uint8_t special,uint8_t custom,float length,void *mi){
 typedef void *(*Multi)(int,void *,void *,uint8_t,uint8_t,float,void *);
 Unit *u=view?voice_unit(id,view):NULL;
 Skin *skin=voice_worn_skin(u);unsigned owner=voice_skin_owner(skin),source=voice_source_id(u);
 if(!voice_takeover_enabled()){
  if(skin&&owner&&owner!=source&&(unsigned)id==owner)return NULL;
  if(skin&&lotus_voice_variant(u,skin)!=LotusNone){
   char line[192];
   if(sr_voice_string_text(key,line,sizeof(line))&&sr_lotus_story_key(line))return NULL;
  }
  return ((Multi)orig_multiVoice)(id,key,view,special,custom,length,mi);
 }
 char literal[192];
 enum LotusVariant lotus=lotus_voice_variant(u,skin);
 if(lotus!=LotusNone){
  if(((unsigned)id==source||id==1318||id==1353)&&sr_voice_string_text(key,literal,sizeof(literal))&&
     sr_lotus_story_key(literal)&&lotus==LotusMirror)return NULL;
  return ((Multi)orig_multiVoice)(id,key,view,special,custom,length,mi);
 }
 if(!skin||skin->imported||owner==source||!source||((unsigned)id!=source&&(unsigned)id!=owner)||!sr_voice_string_text(key,literal,sizeof(literal)))
  return ((Multi)orig_multiVoice)(id,key,view,special,custom,length,mi);
 const char *mapped=sr_voice_catalog_event_key(source,owner,literal);
 /* A donor's own explicit request is authoritative even for newly released lines. */
 if(!mapped&&(unsigned)id==owner)mapped=literal;
 if(!mapped){
  if(skin->chapterActor||kira_voice_skin(u))return ((Multi)orig_multiVoice)(id,key,view,special,custom,length,mi);
  if(sr_voice_member_index(source,literal)>=0)return NULL;
  return ((Multi)orig_multiVoice)(id,key,view,special,custom,length,mi);
 }
 void *str=strcmp(mapped,literal)?make_string(mapped):key;
 uintptr_t root=ui_root(str);if(!root)return NULL;
 VoiceRegistration previous=voiceRegistration;
 voiceRegistration=(VoiceRegistration){(int)owner,(int)source,str};
 void *result=((Multi)orig_multiVoice)((int)owner,str,view,special,custom,length,mi);
 voiceRegistration=previous;
 if(!result)voice_show(view,(int)owner,str,mapped,length,custom,1);
 ui_unroot(root);return result;
}
static void *voice_multi_hook(int id,void *key,void *view,uint8_t special,uint8_t custom,float length,void *mi){
 Unit *previous=multiRequestView;
 int previousHasView=multiHasView;multiHasView=view!=NULL;
 multiRequestView=view?voice_unit(id,view):NULL;
 void *result=voice_multi_dispatch(id,key,view,special,custom,length,mi);
 multiRequestView=previous;
 multiHasView=previousHasView;
 return result;
}
static int matthias_unseal_tail_voice_due(const Unit *u){
 const MatthiasUnseal *t=&u->matthiasUnseal;
 const PlaybackContext *p=&u->playback;
 int from=t->from;
 if(!sr_matthias_unseal_cue(from)||from!=sr_chapter_phase_rank(&u->matthiasPhase)||t->resolved<=from||
    !p->action||p->action!=t->action||!p->viewer||p->viewer!=t->viewer||p->unit!=u->view||
    p->receiver!=t->app||p->receiver!=p->visible||p->skill!=1111508||p->coin!=0||p->coinCount!=1||
    p->generation!=u->playbackGeneration||p->generation!=t->tailGeneration||p->status!=PlaybackPlaying||!p->advanced)return -1;
 /* The surviving original final coin has no first-coin voice track. */
 if(!(from==0?(p->detail==10&&p->part==2):(p->detail==12&&p->part==3)))return -1;
 double cueTime=from==2?0.15:17.0/60.0;
 return isfinite(p->lastClock)&&p->lastClock>=cueTime&&
  !((t->cueSeen|t->cueInFlight|t->tailCueAttempted)&(1u<<from))?from:-1;
}
static void matthias_unseal_tail_voice_tick(Unit *u){
 if(!voice_takeover_enabled())return;
 int from=matthias_unseal_tail_voice_due(u);
 if(from<0||!m_playMultiVoice)return;
 PlaybackContext *p=&u->playback;
 Skin *skin=voice_worn_skin(u);
 if(!skin||skin->app!=p->receiver||voice_skin_owner(skin)!=1327||
    !p->director||!p->asset||p->director!=rfield(p->receiver,"_playableDirector")||
    !playback_action_current(u,p)||p->asset!=playback_asset(p->director)||!director_playing(p->receiver))return;
 const char *cue=sr_matthias_unseal_cue(from);
 void *text=make_string(cue);uintptr_t root=ui_root(text);
 if(!root)return;
 MatthiasUnseal *t=&u->matthiasUnseal;
 void *action=p->action,*view=u->view,*battle=u->matthiasBattleModel;
 unsigned bit=1u<<from,serial=u->matthiasBattle;
 t->tailCueAttempted|=bit;t->cueInFlight|=bit;
 int owner=1327,ok=0;uint8_t special=0,custom=0;float length=2.0f;
 void *args[]={&owner,text,view,&special,&custom,&length};
 void *event=call_obj(m_playMultiVoice,NULL,args,&ok);
 if(u->view==view&&u->matthiasBattleModel==battle&&u->matthiasBattle==serial){
  t->cueInFlight&=~bit;
  if(ok&&event)t->tailCuePlayed|=bit;
  char line[212];snprintf(line,sizeof(line),
   "Matthias UNSEAL_CUE_TAIL battle=%u view=%p action=%p rank=%d cue=%s registered=%d",
   serial,view,action,from,cue,ok&&event);bootlog(line);
 }
 ui_unroot(root);
}
static void matthias_unseal_report_commit(Unit *u){
 MatthiasUnseal *t=&u->matthiasUnseal;
 if(!t->phasePending||g_timelineEndDepth)return;
 int phase=sr_chapter_phase_rank(&u->matthiasPhase),from=phase-1;
 const char *cue=sr_matthias_unseal_cue(from);
 Skin *skin=cue?voice_worn_skin(u):NULL;
 if(!skin||!sr_chapter_actor(u->baseName,skin->look)||sr_matthias_rank(skin->look,skin->internalStage)!=phase||
    presentation_busy(skin->app))return;
 unsigned bit=1u<<from;
 unsigned pending=t->phasePending;
 t->phasePending&=~(bit|(bit-1));
 if(!(pending&bit))return;
 int scoped=t->from==from&&t->action&&t->began;
 char line[322];snprintf(line,sizeof(line),
  "Matthias UNSEAL_COMMIT battle=%u view=%p from=%d phase=%d buff=%s expected_cue=%s body=%s elapsed_ms=%lu native_cue=%d tail_cue=%d",
  u->matthiasBattle,u->view,from,phase,sr_matthias_buffs[phase],cue,skin->look,
  scoped?(unsigned long)(GetTickCount()-t->began):0ul,!!(t->cueSeen&bit),!!(t->tailCuePlayed&bit));bootlog(line);
}
static void lotus_dialogue_queue(Unit *u,Skin *skin,enum LotusDialogueKind beat){
 if(!u||lotus_voice_variant(u,skin)!=LotusStory||!u->chapterBattleModel||!m_playMultiVoice)return;
 unsigned bit=1u<<beat;
 if(u->lotusVoiceBattle!=u->chapterBattleModel||u->lotusVoiceModel!=u->chapterModel){
  u->lotusVoiceSeen=0;u->lotusVoicePending=0;
  u->lotusVoiceBattle=u->chapterBattleModel;u->lotusVoiceModel=u->chapterModel;
 }
 if(u->lotusVoiceSeen&bit)return;
 u->lotusVoiceSeen|=bit;
 if(!voice_takeover_enabled())return;
 u->lotusVoicePending=beat;
 u->lotusVoiceApp=skin->app;u->lotusVoiceRevision=u->stageRevision;
 u->lotusVoiceAction=beat==LotusDialogueFirstS7?u->playback.action:NULL;
 u->lotusVoiceGeneration=beat==LotusDialogueFirstS7?u->playback.generation:0;
}
static void lotus_dialogue_pump(Unit *u){
 enum LotusDialogueKind beat=u->lotusVoicePending;
 if(!beat)return;
 u->lotusVoicePending=0;
 Skin *skin=voice_worn_skin(u);
 if(lotus_voice_variant(u,skin)!=LotusStory||!voice_takeover_enabled()||!orig_multiVoice||
    u->lotusVoiceBattle!=u->chapterBattleModel||u->lotusVoiceModel!=u->chapterModel||
    u->lotusVoiceApp!=skin->app||u->lotusVoiceRevision!=u->stageRevision)return;
 if(beat==LotusDialogueFirstS7&&(u->lotusVoiceAction!=u->playback.action||
    u->lotusVoiceGeneration!=u->playbackGeneration||!chapter_cue_owner(u,skin,&u->playback)))return;
 const char *key=sr_lotus_dialogue_key(beat);
 void *text=key?make_string(key):NULL;uintptr_t root=ui_root(text);
 if(!root)return;
 LotusDialogueDispatch previous=lotusDialogue;
 VoiceRegistration previousRegistration=voiceRegistration;
 Unit *previousView=multiRequestView;int hadView=multiHasView;
 lotusDialogue=(LotusDialogueDispatch){u,skin->app,key,0};
 voiceRegistration=(VoiceRegistration){1318,11015,text};
 multiRequestView=u;multiHasView=1;
 /* The stock 1318 calls use two-second text windows, and 1338's death
    helper passes 1.8 seconds for the line itself. */
 float length=beat==LotusDialogueStart?3.0f:beat==LotusDialogueDeath?1.8f:2.0f;
 void *event=((void *(*)(int,void *,void *,uint8_t,uint8_t,float,void *))orig_multiVoice)(1318,text,u->view,0,0,length,m_playMultiVoice);
 if(!lotusDialogue.shown&&voice_worn_skin(u)==skin&&u->lotusVoiceRevision==u->stageRevision)
  lotusDialogue.shown=voice_show(u->view,1318,text,key,length,0,1);
 char line[218];snprintf(line,sizeof(line),"Lotus story dialogue battle=%p view=%p cast=%p gen=%u key=%s accepted=%d shown=%d",
  u->lotusVoiceBattle,u->view,u->lotusVoiceAction,u->lotusVoiceGeneration,key,event!=NULL,lotusDialogue.shown);bootlog(line);
 multiRequestView=previousView;multiHasView=hadView;voiceRegistration=previousRegistration;lotusDialogue=previous;
 ui_unroot(root);
}
static void voice_pump(void){
 for(int i=0;i<SR_UNIT_MAX;i++)if(g_units[i].used&&g_units[i].lotusVoicePending)lotus_dialogue_pump(&g_units[i]);
 if(!voice_takeover_enabled()){
  sr_voice_clear();
  for(unsigned i=0;i<sizeof(privateVoiceEvents)/sizeof(*privateVoiceEvents);i++)
   if(privateVoiceEvents[i].original&&!privateVoiceEvents[i].started)private_voice_end(&privateVoiceEvents[i]);
  for(unsigned i=0;i<sizeof(importedWavEvents)/sizeof(*importedWavEvents);i++)
   if(importedWavEvents[i].original&&!importedWavEvents[i].channel)imported_wav_end(&importedWavEvents[i]);
  return;
 }
 if(!m_playMultiVoice||!g_voicePendingCount)return;
 DWORD now=GetTickCount();
 for(int i=0;i<SR_VOICE_PENDING;i++){
  if(InterlockedCompareExchange(&g_voiceLock,1,0))return;
  SrVoicePending p=g_voicePending[i];
  int ready=p.view&&((int32_t)(now-p.due)>=0);
  if(ready){memset(&g_voicePending[i],0,sizeof(p));InterlockedDecrement(&g_voicePendingCount);}
  InterlockedExchange(&g_voiceLock,0);
  if(!ready)continue;
  Unit *u=voice_unit((int)p.boss,p.view);
  if(u&&voice_worn_owner(u)==p.boss){
   int id=(int)p.boss;void *str=make_string(p.key);uintptr_t root=ui_root(str);
   uint8_t special=0,custom=0;float length=2.0f;
   if(root){
    void *args[]={&id,str,p.view,&special,&custom,&length};
    int ok=0;void *result=call_obj(m_playMultiVoice,NULL,args,&ok);
    if(!voicePairReady)voice_show(p.view,id,str,p.key,length,custom,1);
    char line[160];snprintf(line,sizeof(line),"voice: owner=%d key=%s native_event=%d",id,p.key,ok&&result);bootlog(line);
   }
   ui_unroot(root);
  }
  ui_unroot(p.viewRoot);
 }
}
#endif
