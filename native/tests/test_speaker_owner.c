#include "wearer_stage.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void){
 const char *key="9SV-BAT16-19",*parent="1331_RingFinger_FatherAppearance";
 const char *child="1336_RingFinger_Disciple_CastoffAppearance";
 MosWearer w={88,41,3,1,77};
 MosStage p={w,0,-1,0,"story_1331_RingFinger_FatherAppearance"};
 MosSpeechEvent event={w,41,parent,"OnEndBehaviour_View",key,0};
 MosSpeech bad=mos_speech_open(p,event);
 MosWearerLine autoLine=mos_worn_line(w,w,parent,event.event,NULL);
 MosWearerLine explicitLine=mos_worn_line(w,w,p.identity,event.event,key);
 MosWearerLine oldReceipt={1331,key,1,1,w,parent};
 unsigned ack=mos_speech_confirm(&bad,p,event,3);
 unsigned old=mos_delivered(w,parent,oldReceipt,3);
 printf("trigger default=%d explicit=%d committed=%u stale=%u\n",!!autoLine.key,!!explicitLine.key,ack,old);
 fflush(stdout);
#ifdef BEFORE
 assert(autoLine.key&&explicitLine.key&&ack==3&&old==3);
#else
 assert(!autoLine.key&&!explicitLine.key&&!bad.line.key&&!ack&&!old);
#endif
 MosStage c={w,1,-1,0,"story_1336_RingFinger_Disciple_CastoffAppearance"};
 event.model=child;event.event="PraiseForFather";
 assert(!mos_worn_line(w,w,child,event.event,NULL).key);
 MosSpeech voice=mos_speech_open(c,event);
 assert(voice.line.key&&voice.line.owner==1336&&voice.line.audio&&voice.line.bubble);
 assert(!mos_speech_confirm(&voice,p,event,3));
 assert(mos_speech_confirm(&voice,c,event,1)==1);
 assert(!mos_speech_confirm(&voice,c,event,1));
 MosStage changed=c;changed.live.appearanceGeneration++;
 assert(!mos_speech_confirm(&voice,changed,event,2));
 changed=c;changed.live.wearer++;
 assert(!mos_speech_confirm(&voice,changed,event,2));
 assert(mos_speech_confirm(&voice,c,event,3)==2);
 assert(!mos_speech_confirm(&voice,c,event,3));
 assert(mos_worn_line(w,w,parent,"PlayTeamKillSkillVoice","9SV-BAT15-05").audio);
 puts("speaker=1336 split audio + bubble, phase & owner isolation; father own line retained");
 return 0;
}
