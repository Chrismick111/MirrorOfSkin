#include "wearer_stage.h"
#include "appearance_voice_catalog.h"
#include "voice_lookup.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define N(x) (sizeof(x)/sizeof(*x))
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
static int attempted,retained,accepted,audio,bubbles,wrong,models,without_script;
static const char *events[]={"OnBreakVoice","OnEnemyBreakVoice","OnSelectVoice","OnCommandEndVoice","OnKillVoice","OnDeadVoice"};
static void verify(const char *pool,const char *model,int form){
 unsigned owner=sr_voice_catalog_owner(model);
 if(!owner||sr_voice_catalog_owner(pool)!=owner)return;
 MosWearer w={9,55,77,2,0};
 MosStage s={w,0,1,form,""};
 assert(strlen(pool)<sizeof s.identity);
 strcpy(s.identity,pool);
 int initial=attempted;
 for(size_t j=0;j<N(events);j++){
  const char *stem=sr_voice_keys(11016,events[j]);
  assert(stem&&*stem&&!strchr(stem,'|'));
  char prefix[100];
  int n=snprintf(prefix,sizeof prefix,"%s_%u_",stem,owner);
  assert(n>0&&n<(int)sizeof prefix);
  for(size_t m=sr_voice_member_lower_bound(owner,0);m<N(sr_voice_members)&&sr_voice_members[m].owner==owner;m++){
   unsigned idx=sr_voice_members[m].label;
   const char *key=sr_voice_labels[idx].key;
   if(strncmp(key,prefix,(size_t)n)||!sr_voice_numbered_suffix(key+n))continue;
   MosSpeechEvent e={w,800,model,events[j],key,form};
   MosSpeech p=mos_speech_open(s,e);
   if(sr_voice_keys(owner,events[j])){
    if(owner!=11016){assert(!p.line.key);retained++;}
    else assert(p.line.key);
    continue;
   }
   attempted++;
   if(!strncmp(pool,"story_",6))without_script++;
#ifdef BEFORE
   assert(!p.line.key);
#else
   if(!p.line.key){printf("missing %s %s %s %d\n",pool,model,key,form);continue;}
   accepted++;
   unsigned mask=(sr_voice_labels[idx].audio?1:0)|(sr_voice_labels[idx].bubble?2:0);
   assert(mask&&!strcmp(key,p.line.key)&&p.line.owner==owner&&p.line.playback==800);
   assert(!mos_worn_line(w,w,model,e.event,key).key);
   MosStage other;MosSpeechEvent bad;
#define NEG(change) do{other=s;bad=e;change;assert(!mos_speech_open(other,bad).line.key);assert(!mos_speech_confirm(&p,other,bad,3));wrong++;}while(0)
   NEG(bad.event=events[j^1]);NEG(bad.key=stem);NEG(bad.event=NULL);NEG(bad.occurrence=0);
   NEG(bad.speaker.wearer++);NEG(bad.speaker.phase++);NEG(bad.speaker.appearanceGeneration++);
   NEG(bad.model="not_a_model");NEG(bad.form++);NEG(bad.key="battle_select_999999_1");
   NEG(bad.key="battle_kill_30501_1|battle_break_30501_1");NEG(bad.key="battle_select_400025_{0}");
   other=s;other.presented++;assert(!mos_speech_confirm(&p,other,e,3));
   other=s;other.live.wearer++;bad=e;bad.speaker=other.live;assert(!mos_speech_confirm(&p,other,bad,3));
   bad=e;bad.occurrence++;assert(!mos_speech_confirm(&p,s,bad,3));
   assert(!p.delivered&&!mos_speech_confirm(&p,s,e,4));
   assert(mos_speech_confirm(&p,s,e,1)==(mask&1));audio+=mask&1;
   assert(!mos_speech_confirm(&p,s,e,1));s.pending=-1;
   assert(mos_speech_confirm(&p,s,e,3)==(mask&2));bubbles+=!!(mask&2);
   assert(!mos_speech_confirm(&p,s,e,3)&&p.delivered==mask);
#endif
  }
 }
 models+=attempted>initial;
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(size_t i=0;i<N(player_models);i++){
  const MosPlayerModel *m=player_models+i;
  verify(m->identity,m->model,m->form);
 }
 for(size_t i=0;i<N(sr_voice_aliases);i++){
  const char *id=sr_voice_aliases[i].appearance;
  if(!strncmp(id,"story_",6)&&strchr(id+6,'_'))verify(id,id+6,0);
 }
 printf("models=%d story_requests=%d requests=%d accepted=%d audio=%d bubbles=%d preserved_special=%d invalid=%d\n",models,without_script,attempted,accepted,audio,bubbles,retained,wrong);
 assert(attempted>1000&&without_script>=30&&retained);
#ifndef BEFORE
 assert(accepted==attempted&&wrong==12*accepted&&audio&&bubbles&&audio>bubbles);
#endif
 return 0;
}
