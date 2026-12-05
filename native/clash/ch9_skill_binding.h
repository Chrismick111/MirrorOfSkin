#ifndef SR_CH9_SKILL_BINDING_H
#define SR_CH9_SKILL_BINDING_H

#include <string.h>

typedef struct {
 int sourceSkill, donorSkill;
 const char *appearance;
 int sourceMotion, donorMotion; /* -1 leaves defense or encounter-script routing in charge. */
} Ch9SkillBinding;

/* Explicit authored counterparts. Encounter variants can share a localized
   text ID while using their own static skill ID, icon and prefab. */
static const Ch9SkillBinding ch9SkillBindings[]={
 {1011505,134711,"1347_Index_fatherAppearance",9,7},
 {1021501,131901,"1319_RingFinger_DiscipleAppearance",7,7},
 {1021502,131904,"1319_RingFinger_DiscipleAppearance",8,10},
 {1021503,131905,"1319_RingFinger_DiscipleAppearance",9,11},
 {1021504,131906,"1319_RingFinger_DiscipleAppearance",-1,-1},
 {1021505,131901,"1319_RingFinger_DiscipleAppearance",7,7},
 {1021501,135401,"1354_RingFinger_DiscipleAppearance",7,7},
 {1021502,135404,"1354_RingFinger_DiscipleAppearance",8,10},
 {1021503,135405,"1354_RingFinger_DiscipleAppearance",9,11},
 {1021504,135406,"1354_RingFinger_DiscipleAppearance",-1,-1},
 {1021505,135401,"1354_RingFinger_DiscipleAppearance",7,7},
 {1021501,133601,"1336_RingFinger_Disciple_CastoffAppearance",7,7},
 {1021505,133601,"1336_RingFinger_Disciple_CastoffAppearance",7,7},
 {1021506,133604,"1336_RingFinger_Disciple_CastoffAppearance",8,10},
 {1021507,133605,"1336_RingFinger_Disciple_CastoffAppearance",9,11},
 {1021508,133606,"1336_RingFinger_Disciple_CastoffAppearance",-1,-1},
 {1021509,133607,"1336_RingFinger_Disciple_CastoffAppearance",10,12},
 {1031401,132501,"1325_Index_Disciple_NormalAppearance",7,7},
 {1031403,132503,"1325_Index_Disciple_NormalAppearance",9,9},
 {1031406,132507,"1325_Index_Disciple_NormalAppearance",8,8},
 {1031407,132508,"1325_Index_Disciple_NormalAppearance",9,9},
 {1031401,132501,"1325_Index_discipleAppearance",7,7},
 {1031405,132505,"1325_Index_discipleAppearance",7,10},
 {1031406,132507,"1325_Index_discipleAppearance",8,8},
 {1031407,132508,"1325_Index_discipleAppearance",9,9},
 {1031401,135501,"1355_Index_Disciple_NormalAppearance",7,7},
 {1031403,135503,"1355_Index_Disciple_NormalAppearance",9,9},
 {1031406,135507,"1355_Index_Disciple_NormalAppearance",8,8},
 {1031407,135508,"1355_Index_Disciple_NormalAppearance",9,9},
 {1031401,135501,"1355_Index_DiscipleAppearance",7,7},
 {1031405,135505,"1355_Index_DiscipleAppearance",7,10},
 {1031406,135507,"1355_Index_DiscipleAppearance",8,8},
 {1031407,135508,"1355_Index_DiscipleAppearance",9,9},
 {1041501,132202,"1322_Pinky_FatherAppearance",7,8},
 {1041503,132205,"1322_Pinky_FatherAppearance",9,11},
 {1041508,132209,"1322_Pinky_FatherAppearance",15,15},
 {1041501,132202,"1322_Pinky_Father2pAppearance",7,8},
 {1041506,132214,"1322_Pinky_Father2pAppearance",10,12},
 {1061401,133102,"1331_RingFinger_FatherAppearance",7,8},
 {1061402,133103,"1331_RingFinger_FatherAppearance",8,9},
 {1061403,133104,"1331_RingFinger_FatherAppearance",9,10},
 {1061404,133106,"1331_RingFinger_FatherAppearance",-1,-1},
 {1061405,133105,"1331_RingFinger_FatherAppearance",11,11},
 {1061406,133108,"1331_RingFinger_FatherAppearance",-1,-1},
 {1061407,133107,"1331_RingFinger_FatherAppearance",10,13},
 {1061408,133101,"1331_RingFinger_FatherAppearance",13,7},
 {1071601,130601,"1306_Thumb_DiscipleAppearance",7,7},
 {1071602,130602,"1306_Thumb_DiscipleAppearance",8,8},
 {1071603,130603,"1306_Thumb_DiscipleAppearance",9,9},
 {1071604,130605,"1306_Thumb_DiscipleAppearance",11,11},
 {1071605,130606,"1306_Thumb_DiscipleAppearance",-1,-1},
 {1071606,130604,"1306_Thumb_DiscipleAppearance",10,10},
 {1091601,131401,"1314_Thumb_FatherAppearance",7,7},
 {1091602,131405,"1314_Thumb_FatherAppearance",8,11},
 {1091603,131406,"1314_Thumb_FatherAppearance",9,12},
 {1091605,131403,"1314_Thumb_FatherAppearance",11,9},
 {1091606,131404,"1314_Thumb_FatherAppearance",12,10},
 {1091607,131407,"1314_Thumb_FatherAppearance",13,13},
 {1091608,131408,"1314_Thumb_FatherAppearance",-1,-1},
 {1101503,131807,"1318_Pinky_DiscipleAppearance",9,13},
 {1101504,131802,"1318_Pinky_DiscipleAppearance",-1,-1},
 {1101505,131801,"1318_Pinky_DiscipleAppearance",-1,-1},
 {1101503,135307,"1353_Pinky_DiscipleAppearance",9,13},
 {1101504,135302,"1353_Pinky_DiscipleAppearance",-1,-1},
 {1101505,135301,"1353_Pinky_DiscipleAppearance",-1,-1},
};

static const Ch9SkillBinding *ch9_skill_binding(const char *appearance,int sourceSkill){
 if(!appearance||!sourceSkill)return NULL;
 if(!strncmp(appearance,"story_",6))appearance+=6;
 for(size_t i=0;i<sizeof(ch9SkillBindings)/sizeof(*ch9SkillBindings);i++){
  const Ch9SkillBinding *binding=&ch9SkillBindings[i];
  if(binding->sourceSkill==sourceSkill&&!_stricmp(binding->appearance,appearance))
   return binding;
 }
 return NULL;
}

static int ch9_default_defense_slot(const char *appearance,int sourceSkill){
 if(!appearance)return 0;
 if(sourceSkill==1011504&&(!strcmp(appearance,"1347_Index_fatherAppearance")||
                           !strcmp(appearance,"1348_Index_father_Phase2Appearance")))return 2;
 if(sourceSkill==1041504&&(!strcmp(appearance,"1322_Pinky_FatherAppearance")||
                           !strcmp(appearance,"1322_Pinky_Father2pAppearance")))return 2;
 if(!ch9_skill_binding(appearance,sourceSkill))return 0;
 switch(sourceSkill){
 case 1021504:case 1101504:return 3; /* Guard */
 case 1021508:case 1061404:case 1091608:case 1101505:return 2; /* Evade */
 default:return 0;
 }
}
#endif
