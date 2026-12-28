/* No sound output. Enumerate resolved catalog entries, never choose a suffix. */
#include "wearer_stage.h"
#include "voice_lookup.h"
#include "appearance_voice_catalog.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
#define N(a) (sizeof(a)/sizeof(*(a)))
static MosWearer live={9,201,12,1,0};
#ifndef OLD_POLICY
static void occurrence_test(void){
 MosStage s={live,1,2,0,"story_400005_Jiashichun_CultivationAppearance"};
 MosSpeechEvent e={live,77,"400005_Jiashichun_CultivationAppearance","PlayReactVoice","battle_react_400005_101",0};
 MosSpeech p=mos_speech_open(s,e);
 assert(p.line.audio&&p.line.bubble&&p.line.playback==77);
 assert(!mos_delivered(live,e.model,p.line,3));
 assert(!mos_speech_confirm(&p,s,e,4));
 MosStage bad=s;MosSpeechEvent stale=e;
#define REFUSE(x) do {bad=s;stale=e;x;assert(!mos_speech_confirm(&p,bad,stale,3));assert(!p.delivered);}while(0)
 REFUSE(bad.presented++);REFUSE(stale.speaker.wearer++);REFUSE(stale.occurrence++);
 REFUSE(stale.speaker.battle++);REFUSE(stale.speaker.action++);REFUSE(stale.speaker.phase++);
 REFUSE(bad.live.appearanceGeneration++);REFUSE(stale.model="400005");
 REFUSE(stale.key="battle_react_400005_102");REFUSE(stale.event="OnRoundStart_View");
 REFUSE(stale.form++);REFUSE(bad.form++);REFUSE(bad.live.wearer++;stale.speaker=bad.live);
 assert(!mos_speech_confirm(&p,s,e,0));
 assert(mos_speech_confirm(&p,s,e,2)==MOS_BUBBLE);
 assert(!mos_speech_confirm(&p,s,e,2));
 s.pending=-1;
 assert(mos_speech_confirm(&p,s,e,3)==MOS_AUDIO);
 assert(!mos_speech_confirm(&p,s,e,3));
 const char *reject[]={NULL,"","battle_react_400005_","battle_react_400005_0","battle_react_400005_101x",
   "battle_react_400005_101|battle_react_400005_102","battle_react_10710_1","battle_react_400005_{0}"};
 for(size_t i=0;i<N(reject);i++){stale=e;stale.key=reject[i];assert(!mos_speech_open(s,stale).line.key);}
 stale=e;stale.event=".ctor";assert(!mos_speech_open(s,stale).line.key);
 assert(!mos_worn_line(live,live,e.model,e.event,NULL).key);
 assert(!mos_worn_line(live,live,"10310","PlayReactVoice","battle_react_10310_1-{0}").key);
 assert(!mos_worn_line(live,live,"story_1337","PlayOtherUnitVoice","9SV-BAT4-01").key);
 s=(MosStage){live,0,-1,0,"10710"};
 e=(MosSpeechEvent){live,89,"10710_Heathclif_WHuntAppearance","PlayReactVoice","battle_react_10710_1",0};
 p=mos_speech_open(s,e);assert(p.line.audio);
 e.model="10710_Heathclif_WHunt_RideAppearance";
 assert(!mos_speech_open(s,e).line.key);
 e.form=s.form=1;
 assert(!mos_speech_confirm(&p,s,e,3));
 p=mos_speech_open(s,e);assert(p.line.audio&&mos_speech_confirm(&p,s,e,1));
 s=(MosStage){live,0,-1,1,"11016"};
 e=(MosSpeechEvent){live,90,"11016_Sinclair_Buffet_PerfectAppearance","OnEnemyBreakVoice","battle_enemy_break_11016_2",1};
 assert(mos_speech_open(s,e).line.audio);
 e.event="OnBreakVoice";assert(!mos_speech_open(s,e).line.key);
}
#endif
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
#ifndef OLD_POLICY
 occurrence_test();
#endif
 for(int r=0;r<SR_VOICE_ROW_COUNT;r++){
  const SrVoiceRow *v=sr_voice_rows+r;
  const char *look=NULL;
  for(size_t j=0;j<N(sr_voice_aliases);j++)if(sr_voice_aliases[j].owner==v->boss){
   look=sr_voice_aliases[j].appearance;
   if(strchr(look,'_')&&strncmp(look,"story_",6))break;
  }
  if(!look)continue;
  MosWearerLine autoLine=mos_worn_line(live,live,look,v->trigger,NULL);
  if(autoLine.key)printf("default %u %s %s %u %u\n",v->boss,v->trigger,autoLine.key,autoLine.audio,autoLine.bubble);
  for(size_t j=0;j<N(sr_voice_members);j++){
   if(sr_voice_members[j].owner!=v->boss)continue;
   unsigned k=sr_voice_members[j].label;
   const char *key=sr_voice_labels[k].key;
   MosWearerLine line=mos_worn_line(live,live,look,v->trigger,key);
   if(!line.key)continue;
   assert(!strcmp(line.key,key)&&line.owner==v->boss);
   assert(line.audio==sr_voice_labels[k].audio&&line.bubble==sr_voice_labels[k].bubble);
   assert(line.audio||line.bubble);
   printf("key %u %s %s %u %u\n",v->boss,v->trigger,key,line.audio,line.bubble);
  }
 }
 return 0;
}
