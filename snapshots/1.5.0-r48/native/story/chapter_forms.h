#ifndef SR_CHAPTER_FORMS_H
#define SR_CHAPTER_FORMS_H
#include <string.h>

static const char *const sr_matthias_buffs[]={
 "MiddleFatherSwordOneOutis","MiddleFatherSwordTwoOutis",
 "MiddleFatherSwordThreeOutis","MiddleFatherSwordFourOutis"
};
static enum SrChapterSignal sr_chapter_signal(const char *base,const char *group){
 if(!group||strncmp(group,"ch9_",4))return CH_NONE;
 const SrChapterActor *owner=sr_chapter_owner(base);
 return owner&&!strncmp(group+4,owner->base,5)&&(!group[9]||!strcmp(group+9,"_alt"))?owner->signal:CH_NONE;
}
static int sr_chapter_buff_rank(enum SrChapterSignal s,const char *key,int stack){
 if(s==CH_DON&&!strcmp(key,"Blandishment"))return 1;
 if(s==CH_FAUST&&!strcmp(key,"SilverOpportunity"))return 1;
 if(s==CH_MASK&&!strcmp(key,"BurningWoundYisang"))return 1;
 if(s==CH_WIRE&&!strcmp(key,"HeatingWireIshmael"))return stack>=1;
 if(s==CH_EYE&&!strcmp(key,"FutureEyeOffRodion"))return 1;
 if(s==CH_SWORD){
  if(!strcmp(key,"MiddleFatherSwordFourOutis"))return 3;
  if(!strcmp(key,"MiddleFatherSwordThreeOutis"))return 2;
  if(!strcmp(key,"MiddleFatherSwordTwoOutis"))return 1;
 }
 return 0;
}
static int sr_chapter_sword_rank(const char *key){
 for(int i=0;i<4;i++)if(!strcmp(key,sr_matthias_buffs[i]))return i;
 return -1;
}
static int sr_sword_read_rank(unsigned active){
 for(int i=3;i>=0;i--)if(active&(1u<<i))return i;
 return -1;
}
typedef struct { unsigned revision; int rank; } SrChapterPhaseLock;
static int sr_chapter_phase_rank(const SrChapterPhaseLock *lock){
 return lock->revision?lock->rank:-1;
}
static int sr_chapter_phase_observe(SrChapterPhaseLock *lock,int observed){
 if(observed<0||observed<=sr_chapter_phase_rank(lock))return 0;
 lock->rank=observed;
 lock->revision++;
 return 1;
}
static int sr_chapter_phase_update(SrChapterPhaseLock *phase,int observed,int persistent){
 if(persistent)return sr_chapter_phase_observe(phase,observed);
 if(observed<0||observed==sr_chapter_phase_rank(phase))return 0;
 phase->rank=observed;
 phase->revision++;
 return 1;
}
static int sr_matthias_confirmed_rank(int prior,int observed,int authorized,int beforeSkill){
 if(prior<0)return observed>=0?0:observed;
 if(observed<=prior)return observed;
 return authorized==prior+1&&beforeSkill>=0&&observed>=authorized&&observed>beforeSkill?authorized:prior;
}
static int sr_matthias_shared_form(const SrChapterPhaseLock *lock,int displayed){
 int rank=sr_chapter_phase_rank(lock);
 return rank>=0&&rank<3?rank:displayed;
}
static int sr_matthias_live_hit_rank(int rank){return rank==1||rank==2;}
static int sr_matthias_hit_phase_current(int rank,int displayed,int locked){
 return rank>=0&&rank<=3&&displayed==rank&&
        (locked==rank||(rank<3&&locked==rank+1));
}
static const char *sr_matthias_unseal_cue(int outgoing){
 static const char *const keys[]={"9SV-BAT3-06_1","9SV-BAT3-06_2","9SV-BAT3-06_3"};
 return outgoing>=0&&outgoing<3?keys[outgoing]:NULL;
}
typedef struct {unsigned char depth,clip,path[6];const char *animation;double preHold,postHold;} MatthiasClipRef;
typedef struct {const char *path;double at,end;} MatthiasEffectRef;
typedef struct {unsigned char rank,detail,part;unsigned short first,count,effectFirst,effectCount;const char *asset;} MatthiasMotionRef;
#include "matthias_motion_data.h"
static int sr_matthias_rank(const char *look,int rank){
 if(!strcmp(look,"1327_MiddleFinger_father_Phase4Appearance"))return 3;
 return !strcmp(look,"1327_MiddleFinger_fatherAppearance")&&rank>=0&&rank<3?rank:-1;
}
static const char *sr_matthias_state(const char *look,int rank,int hit){
 rank=sr_matthias_rank(look,rank);
 return rank<0?NULL:sr_matthias_states[rank][hit!=0];
}
static const char *sr_matthias_pose_clip(int rank,int hit){
 static const char *const idle[]={
  "MiddleFinger_father_Phase1_Default","MiddleFinger_father_Phase2_Default",
  "MiddleFinger_father_Phase3_Default","MiddleFinger_father_Phase4_Default"
 };
 return rank>=0&&rank<4?(hit?sr_matthias_hit_clips[rank]:idle[rank]):NULL;
}
static int sr_matthias_idle_motion(int requested,int played){
 return (requested==0||requested==18)&&(played==0||played==18);
}
static int sr_matthias_pose_slot(int detail){
 if(detail==0||detail==18)return 0;
 return detail==4?1:-1;
}
static unsigned sr_matthias_parts(int rank,int detail){
 return rank>=0&&rank<4&&detail>=0&&detail<128?sr_matthias_masks[rank][detail]:0;
}
static int sr_chapter_motion_count(unsigned authored,int assetCount){
 int valid=0;
 for(int i=0;i<assetCount&&i<32;i++)if(authored&(1u<<i))valid++;
 return authored?valid:assetCount;
}
static int sr_matthias_last_part(int rank,int detail){
 unsigned bits=sr_matthias_parts(rank,detail);
 for(int i=31;i>=0;i--)if(bits&(1u<<i))return i;
 return -1;
}
static const MatthiasMotionRef *sr_matthias_motion(int rank,int detail,int part){
 for(unsigned i=0;i<sizeof(sr_matthias_motions)/sizeof(*sr_matthias_motions);i++){
  const MatthiasMotionRef *motion=&sr_matthias_motions[i];
  if(rank==motion->rank&&detail==motion->detail&&part==motion->part)return motion;
 }
 return NULL;
}
static int sr_matthias_unwrap(const char *base,const char *look,int detail,int skill){
 return skill==1111508&&detail==14&&!strncmp(base,"11115",5)&&
        (base[5]=='_'||!base[5])&&!strcmp(look,"1327_MiddleFinger_fatherAppearance");
}
static const MatthiasMotionRef *sr_matthias_unwrap_motion(int rank,int part){
 if(rank==0&&part==3)return sr_matthias_motion(rank,10,2);
 return sr_matthias_motion(rank,12,part);
}
static int sr_chapter_visual_owns_target(const char *look,const char *target){
 return target&&look&&!strcmp(look,target);
}
typedef struct {const char *look,*klass;int count;} SrChapterVisual;
static const SrChapterVisual *sr_chapter_visual(const char *look){
 static const SrChapterVisual list[]={
  {"story_1327_MiddleFinger_fatherAppearance","CharacterAppearanceUB_a1c9p2_1",3},
  {"story_1328_MiddleFinger_discipleAppearance","CharacterAppearanceUB_1328",2},
  {"story_1318_Pinky_DiscipleAppearance","CharacterAppearanceUB_1318",2},
  {"story_1353_Pinky_DiscipleAppearance","CharacterAppearanceUB_1318",2},
  {"story_1314_Thumb_FatherAppearance","CharacterAppearanceUB_1314",2}
 };
 if(look)for(unsigned i=0;i<sizeof(list)/sizeof(list[0]);i++)if(!strcmp(look,list[i].look))return &list[i];
 return NULL;
}
#endif
