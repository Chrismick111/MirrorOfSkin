#include "wearer_stage.h"
#include "voice_lookup.h"
#include "appearance_voice_catalog.h"
#include "speaker_scripts.inc"
#include <string.h>
#include <assert.h>
#include <stdio.h>
#define N(x) (sizeof(x)/sizeof(*(x)))
static MosWearer wearer={82,5,8,2,900};
static MosStage visible(const char *model){
 MosStage s={wearer,1,2,0,""};
 int len=snprintf(s.identity,sizeof s.identity,"story_%s",model);
 assert(len>6&&len<(int)sizeof s.identity);
 return s;
}
static void regression(void){
 const char *ward="1486_Warder_2pAppearance",*next="1487_Warder_3pAppearance";
 MosStage s=visible(ward);
 MosScriptSource src={1486,1485};
 MosSpeechEvent e={wearer,741,ward,"OnStartBehaviour_View","10SV-136",0};
 assert(!mos_speech_open(s,e).line.key);
 MosScriptSpeech p=mos_script_speech_open(s,e,src);
 assert(p.speech.line.key&&p.speech.line.owner==1486);
 assert(!mos_delivered(wearer,ward,p.speech.line,3));
 assert(!mos_speech_confirm(&p.speech,s,e,3));
 assert(!mos_script_speech_confirm(&p,s,e,src,5));
 assert(mos_script_speech_confirm(&p,s,e,src,2)==MOS_BUBBLE);
 assert(!mos_script_speech_confirm(&p,s,e,src,2));
 MosStage changed;MosSpeechEvent bad;MosScriptSource wrong;
#define NO(x) do{changed=s;bad=e;wrong=src;x;assert(!mos_script_speech_confirm(&p,changed,bad,wrong,3));assert(p.speech.delivered==2);}while(0)
 NO(wrong.unit++);NO(wrong.script++);NO(changed.live.phase++;bad.speaker=changed.live);
 NO(changed.live.wearer++;bad.speaker=changed.live);NO(bad.speaker.wearer++);
 NO(changed.live.action++;bad.speaker=changed.live);NO(changed.live.appearanceGeneration++;bad.speaker=changed.live);
 NO(changed.presented++);NO(bad.occurrence++);NO(bad.model=next);
 NO(changed=visible(next);bad.model=next;wrong.unit=1487);
 NO(bad.event=".ctor";bad.key="10SV-128_A");NO(bad.key="10SV-119");
 s.pending=-1;
 assert(mos_script_speech_confirm(&p,s,e,src,3)==MOS_AUDIO);
 assert(!mos_script_speech_confirm(&p,s,e,src,3));
 e.model=next;
 assert(!mos_script_speech_open(visible(next),e,src).speech.line.key);
 src.unit=1487;
 assert(mos_script_speech_open(visible(next),e,src).speech.line.key);
 e=(MosSpeechEvent){wearer,742,"1524_Jeanne3pAppearance","TryPlaySegmentSubtitleVoice","10SV-073-01",0};
 src=(MosScriptSource){1524,1522};s=visible(e.model);
 p=mos_script_speech_open(s,e,src);
 assert(p.speech.line.bubble&&!p.speech.line.audio);
 assert(!mos_script_speech_confirm(&p,s,e,src,1));
 assert(mos_script_speech_confirm(&p,s,e,src,3)==2);
 const char *invalid[]={NULL,"","10SV-076_","10SV-073|10SV-073-01","10SV-073-01x","10SV-073-{0}"};
 for(size_t i=0;i<N(invalid);i++){
  e.key=invalid[i];assert(!mos_script_speech_open(s,e,src).speech.line.key);
 }
 e=(MosSpeechEvent){wearer,743,"1325_Index_Disciple_NormalAppearance","PlayOtherUnitVoice","9SV-BAT4-01",0};
 src=(MosScriptSource){1337,1337};s=visible(e.model);
 assert(!mos_script_speech_open(s,e,src).speech.line.key);
 e.event="OnDie_View";e.key="9SV-BAT18-26";
 assert(mos_script_speech_open(s,e,src).speech.line.key);
 e=(MosSpeechEvent){wearer,744,"1423_RingFinger_FauvismeDocent_Wolf2pAppearance","OnStartBehaviour_View","9SV-EVENT1-BOSS-01",0};
 src=(MosScriptSource){1423,1422};s=visible(e.model);
 assert(!mos_script_speech_open(s,e,src).speech.line.key&&!mos_speech_open(s,e).line.key);
 e.model="1422_RingFinger_FauvismeDocent_WolfAppearance";
 assert(mos_speech_open(visible(e.model),e).line.key);
 e=(MosSpeechEvent){wearer,745,"1322_Pinky_FatherAppearance","OnChangePhase","9SV-BAT14-05",0};
 src=(MosScriptSource){1323,1323};s=visible(e.model);p=mos_script_speech_open(s,e,src);
 assert(p.speech.line.key);src.unit=9550;
 assert(mos_script_speech_open(s,e,src).speech.line.key&&!mos_script_speech_confirm(&p,s,e,src,3));
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 regression();
 int active=0,total=0,prior=0,audio=0,bubble=0;
 for(size_t i=0;i<N(speaker_scripts);i++){
  MosScriptSource src={speaker_scripts[i].unit,speaker_scripts[i].script};
  const char *model=speaker_scripts[i].model;
  MosStage s=visible(model);
  int count=0;
  for(int j=0;j<SR_VOICE_ROW_COUNT;j++){
   const SrVoiceRow *row=sr_voice_rows+j;
   if(row->boss!=src.script)continue;
   for(const char *k=row->keys;;){
    const char *end=strchr(k,'|');
    size_t len=end?(size_t)(end-k):strlen(k);
    char key[192]={0};assert(len<sizeof key);memcpy(key,k,len);
    MosSpeechEvent e={wearer,800+total,model,row->trigger,key,0};
    MosScriptSpeech p=mos_script_speech_open(s,e,src);
    if(p.speech.line.key){
     int idx=sr_voice_label_index(key);
     assert(idx>=0&&strcmp(row->trigger,".ctor")&&strncmp(row->trigger,"get_",4));
     unsigned flags=(sr_voice_labels[idx].audio?1:0)|(sr_voice_labels[idx].bubble?2:0);
     assert(flags&&mos_script_speech_confirm(&p,s,e,src,3)==flags);
     assert(!mos_script_speech_confirm(&p,s,e,src,3));
     MosScriptSource bad=src;bad.unit=0;assert(!mos_script_speech_open(s,e,bad).speech.line.key);
     bad=src;bad.script=sr_voice_catalog_owner(model);assert(!mos_script_speech_open(s,e,bad).speech.line.key);
     int direct=mos_speech_open(s,e).line.key!=NULL;
     printf("key %s %u %u %s %s %u %d\n",model,src.unit,src.script,row->trigger,key,flags,direct);
     prior+=direct;total++;count++;audio+=(flags&1)!=0;bubble+=(flags&2)!=0;
    }
    if(!end)break;
    k=end+1;
   }
  }
  active+=count>0;
 }
 printf("bindings=%zu active=%d events=%d prior=%d audio=%d bubble=%d\n",N(speaker_scripts),active,total,prior,audio,bubble);
 return 0;
}
