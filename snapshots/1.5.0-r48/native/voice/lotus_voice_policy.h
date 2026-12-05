#ifndef SR_LOTUS_VOICE_POLICY_H
#define SR_LOTUS_VOICE_POLICY_H

enum LotusVariant { LotusNone, LotusStory, LotusMirror };
enum LotusDialogueKind { LotusDialogueStart=1, LotusDialogueFirstS7, LotusDialogueDeath, LotusDialogueRetreat };

static enum LotusVariant sr_lotus_variant(const char *base,const char *look){
 if(!base||!look||strncmp(base,"11015",5)||(base[5]&&base[5]!='_'))return LotusNone;
 if(!strcmp(look,"1318_Pinky_DiscipleAppearance"))return LotusStory;
 if(!strcmp(look,"1353_Pinky_DiscipleAppearance"))return LotusMirror;
 return LotusNone;
}
static int sr_lotus_story_key(const char *key){
 return key&&!strncmp(key,"9SV-BAT4-",9);
}
static const char *sr_lotus_dialogue_key(enum LotusDialogueKind beat){
 switch(beat){
 case LotusDialogueStart:return "9SV-BAT4-01";    /* 1338.PlayStageStartVoice */
 case LotusDialogueFirstS7:return "9SV-BAT4-03";  /* 1318.OnSelectUltimatePattern */
 case LotusDialogueDeath:return "9SV-BAT4-02";    /* 1338.OnDie_View */
 case LotusDialogueRetreat:return "9SV-BAT4-04";  /* 1318 scripted departure */
 }
 return NULL;
}
#endif
