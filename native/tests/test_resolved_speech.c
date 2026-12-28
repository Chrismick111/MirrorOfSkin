#include "wearer_stage.h"
#include <string.h>
#include <assert.h>
#include <stdio.h>
#include "resolved_speech.inc"
#define LEN(x) (sizeof(x)/sizeof(*(x)))
int main(void){
 int pairs=0,keys=0,audio=0,bubbles=0,rejected=0;
 for(size_t i=0;i<LEN(resolved_speech);i++){
  const char *model=resolved_speech[i].model,*event=resolved_speech[i].event,*key=resolved_speech[i].key;
  for(int who=0;who<2;who++){
   MosWearer w={123,751+who,11,1,0};
   MosStage s={w,1,2,0,""};
   int n=snprintf(s.identity,sizeof s.identity,"story_%s",model);assert(n>6&&n<(int)sizeof s.identity);
   MosSpeechEvent e={w,771,model,event,key,0};
   MosSpeech p=mos_speech_open(s,e);
   assert(!mos_worn_line(w,w,model,event,NULL).key);
   assert(!mos_worn_line(w,w,model,event,key).key);
   pairs++;
   if(p.line.key)keys++;
#ifdef BEFORE
   assert(!!p.line.key==(strcmp(event,"OnRoundStart")!=0));
#else
   assert(p.line.key&&!strcmp(p.line.key,key)&&p.line.owner==resolved_speech[i].owner);
   assert(p.line.audio==resolved_speech[i].audio&&p.line.bubble&&!p.delivered);
   assert(!mos_delivered(w,model,p.line,3));
   MosScriptSource src={p.line.owner,p.line.owner};
   assert(!mos_script_speech_open(s,e,src).speech.line.key);
   MosStage q;MosSpeechEvent bad;
#define INVALID(x) do{q=s;bad=e;x;assert(!mos_speech_open(q,bad).line.key);assert(!mos_speech_confirm(&p,q,bad,3));rejected++;}while(0)
   INVALID(bad.event=NULL);INVALID(bad.event=".ctor");INVALID(bad.key=NULL);INVALID(bad.key="");
   INVALID(bad.key="9SV-BAT7-03|9SV-BAT7-03-01");INVALID(bad.key="10SV-");INVALID(bad.key="10SV-089-2");
   INVALID(bad.speaker.wearer++);INVALID(bad.speaker.action++);INVALID(bad.occurrence=0);
   INVALID(bad.form=q.form=1);INVALID(q.live.appearanceGeneration++);INVALID(q.live.phase++);
   INVALID(bad.model="1336_RingFinger_Disciple_CastoffAppearance");
   INVALID(strcpy(q.identity,"story_1336_RingFinger_Disciple_CastoffAppearance");bad.model=q.identity);
   for(size_t j=0;j<LEN(resolved_speech);j++)if(i!=j){
    bad=e;bad.key=resolved_speech[j].key;
    assert(!mos_speech_confirm(&p,s,bad,3));rejected++;
   }
   bad=e;bad.occurrence++;assert(!mos_speech_confirm(&p,s,bad,3));
   q=s;q.presented++;assert(!mos_speech_confirm(&p,q,e,3));
   q=s;bad=e;q.live.wearer++;bad.speaker=q.live;assert(!mos_speech_confirm(&p,q,bad,3));
   assert(!mos_speech_confirm(&p,s,e,5)&&!p.delivered);
   s.pending=-1;
   if(!p.line.audio){
    assert(!mos_speech_confirm(&p,s,e,MOS_AUDIO)&&!p.delivered);
    assert(mos_speech_confirm(&p,s,e,3)==MOS_BUBBLE&&p.delivered==MOS_BUBBLE);
    assert(!mos_speech_confirm(&p,s,e,3));bubbles++;continue;
   }
   unsigned first=who?MOS_AUDIO:MOS_BUBBLE;
   assert(mos_speech_confirm(&p,s,e,first)==first&&!mos_speech_confirm(&p,s,e,first));
   assert(mos_speech_confirm(&p,s,e,3)==(3^first)&&p.delivered==3);
   assert(!mos_speech_confirm(&p,s,e,3));audio++;bubbles++;
#endif
  }
  printf("%s %s %s\n",model,event,key);
 }
 printf("records=%zu pairs=%d accepted=%d audio=%d bubble=%d refused=%d\n",LEN(resolved_speech),pairs,keys,audio,bubbles,rejected);
 assert(pairs==32);
#ifndef BEFORE
 assert(keys==pairs&&audio==30&&bubbles==keys&&rejected==960);
#endif
 return 0;
}
