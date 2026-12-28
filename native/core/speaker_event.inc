#include "speaker_scripts.inc"
/* Team is deliberately not part of speaker identity. */
static const char *speech_model(const MosStage *s,MosSpeechEvent e){
 if(!e.occurrence||!e.key||!*e.key||!e.model||!*e.model||!current(s->live,e.speaker)||
    s->presented<0||s->presented>=SR_SG_STAGES||s->form<0||s->form>3||s->form!=e.form||
    !sr_sg_id_valid(s->identity)||visible_rank(*s)<0)return NULL;
 const char *model=stage_model(s);
 return model&&strchr(model,'_')&&!strcmp(model,model_name(e.model))?model:NULL;
}
/* The trigger alone is insufficient. Require an observed presentation on
   the exact visible model with its already resolved full recording key.
   The general line API and shared scripts intentionally cannot use this. */
#include "resolved_speech.inc"
static MosWearerLine resolved_line(MosStage s,MosSpeechEvent e,const char *model){
 MosWearerLine none={0};
 if(!e.event||!*e.event||s.form!=0||strncmp(s.identity,"story_",6))return none;
 unsigned owner=sr_voice_catalog_owner(e.model);
 for(size_t i=0;i<sizeof resolved_speech/sizeof *resolved_speech;i++){
  if(resolved_speech[i].owner!=owner||strcmp(resolved_speech[i].model,model)||
     strcmp(resolved_speech[i].event,e.event)||strcmp(resolved_speech[i].key,e.key))continue;
  const char *keys=sr_voice_keys(owner,e.event);
  size_t size=strlen(e.key);
  while(keys&&*keys){
   const char *end=strchr(keys,'|');
   if((end?(size_t)(end-keys):strlen(keys))==size&&!memcmp(keys,e.key,size))
   {
    MosWearerLine line=member_line(s.live,e.model,owner,e.key);
    if(!resolved_speech[i].audio)line.audio=0;
    return line;
   }
   keys=end?end+1:NULL;
  }
  return none;
 }
 return none;
}

/* An observed complete line, never a request to choose or synthesize a variant.
   A script-owned event always wins, including a branch that cannot be resolved. */
static MosSpeech standard_speech(MosStage s,MosSpeechEvent e,const char *model,unsigned owner){
 MosSpeech empty={0};
 if(!owner||!e.event||!*e.event||sr_voice_catalog_owner(s.identity)!=owner)return empty;
 if(!strncmp(s.identity,"story_",6)){
  if(s.form!=0)return empty;
 }else if(!stage_player(&s))return empty;
 static const struct {const char *event,*stem;} kinds[]={
  {"OnSelectVoice","battle_select"},{"OnCommandEndVoice","battle_endcommand"},
  {"OnBreakVoice","battle_break"},{"OnEnemyBreakVoice","battle_enemy_break"},
  {"OnKillVoice","battle_kill"},{"OnDeadVoice","battle_dead"}
 };
 for(size_t i=0;i<sizeof kinds/sizeof *kinds;i++){
  if(strcmp(kinds[i].event,e.event))continue;
  const char *stem=kinds[i].stem;
  if(!voice_literal(owner,stem,strlen(stem),e.key,strlen(e.key)))return empty;
  MosWearerLine line=member_line(s.live,e.model,owner,e.key);
  if(!line.key||strcmp(line.model,model))return empty;
  line.playback=e.occurrence;
  return (MosSpeech){line,kinds[i].event,s.presented,s.form,0};
 }
 return empty;
}

MosSpeech mos_speech_open(MosStage s,MosSpeechEvent e){
 MosSpeech empty={0};
 const char *model=speech_model(&s,e);
 if(!model)return empty;
 unsigned owner=sr_voice_catalog_owner(e.model);
 int idx=sr_voice_row_index(owner,e.event);
 if(idx<0)return standard_speech(s,e,model,owner);
 MosWearerLine line=mos_worn_line(s.live,e.speaker,e.model,e.event,e.key);
 if(!line.key)line=resolved_line(s,e,model);
 if(!line.key||strcmp(line.model,model))return empty;
 if(line.owner!=owner)return empty;
 line.playback=e.occurrence;
 return (MosSpeech){line,sr_voice_rows[idx].trigger,s.presented,s.form,0};
}
static unsigned speech_commit(MosSpeech *p,MosStage s,MosSpeechEvent e,MosSpeech live,unsigned channels){
 if(!p||!p->line.playback||p->line.playback!=e.occurrence||!current(p->line.subject,s.live)||
    p->presented!=s.presented||p->form!=s.form||!channels||(channels&~(MOS_AUDIO|MOS_BUBBLE)))return 0;
 if(!live.line.key||p->line.key!=live.line.key||p->event!=live.event||
    p->line.model!=live.line.model||p->line.owner!=live.line.owner||
    p->line.audio!=live.line.audio||p->line.bubble!=live.line.bubble)return 0;
 unsigned available=(live.line.audio?MOS_AUDIO:0)|(live.line.bubble?MOS_BUBBLE:0);
 unsigned accepted=available&channels&~p->delivered;
 p->delivered|=accepted;
 return accepted;
}
unsigned mos_speech_confirm(MosSpeech *p,MosStage s,MosSpeechEvent e,unsigned channels){
 if(!p||!channels||(channels&~(MOS_AUDIO|MOS_BUBBLE)))return 0;
 MosSpeech live=mos_speech_open(s,e);
 return speech_commit(p,s,e,live,confirmed_line(s.live,e.model,live.line,channels));
}
/* Resolve only a complete, emitted key. Unlike an owner lookup, the permission
   is scoped to this exact unit and model; it never expands the shared catalog. */
MosScriptSpeech mos_script_speech_open(MosStage s,MosSpeechEvent e,MosScriptSource source){
 MosScriptSpeech empty={0};
 const char *model=speech_model(&s,e);
 if(!model||!source.unit||!source.script||!event_allowed(e.event,e.key)||
    strpbrk(e.key,"|{}")||e.key[strlen(e.key)-1]=='_')return empty;
 for(size_t i=0;i<sizeof speaker_scripts/sizeof *speaker_scripts;i++){
  if(source.unit!=speaker_scripts[i].unit||source.script!=speaker_scripts[i].script||
     strcmp(model,speaker_scripts[i].model))continue;
  int idx=sr_voice_row_index(source.script,e.event);
  int k=sr_voice_label_index(e.key);
  if(idx<0||k<0||(!sr_voice_labels[k].audio&&!sr_voice_labels[k].bubble))return empty;
  size_t len=strlen(e.key);
  for(const char *p=sr_voice_rows[idx].keys;;){
   const char *end=strchr(p,'|');
   size_t n=end?(size_t)(end-p):strlen(p);
   if(n==len&&!memcmp(p,e.key,len))break;
   if(!end)return empty;
   p=end+1;
  }
  unsigned owner=sr_voice_catalog_owner(model);
  const char *canonical=voice_model(model,owner);
  if(!canonical||owner==source.script||!speaker_matches(owner,e.key))return empty;
  MosWearerLine line={owner,sr_voice_labels[k].key,sr_voice_labels[k].audio,
                      sr_voice_labels[k].bubble,s.live,canonical,e.occurrence};
  MosSpeech receipt={line,sr_voice_rows[idx].trigger,s.presented,s.form,0};
  return (MosScriptSpeech){receipt,source};
 }
 return empty;
}
unsigned mos_script_speech_confirm(MosScriptSpeech *p,MosStage s,MosSpeechEvent e,
                                   MosScriptSource source,unsigned channels){
 if(!p||p->source.unit!=source.unit||p->source.script!=source.script)return 0;
 return speech_commit(&p->speech,s,e,mos_script_speech_open(s,e,source).speech,channels);
}
