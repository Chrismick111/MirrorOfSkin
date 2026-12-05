#undef NDEBUG
#include <assert.h>
#include <stdio.h>
#include "core/playback_policy.h"
#include "story/chapter_nine_playback.h"
#include "story/chapter_forms.h"

int main(void){
 const char *base="1327_MiddleFinger_fatherAppearance";
 const char *fourth="1327_MiddleFinger_father_Phase4Appearance";
 for(int i=0;i<4;i++){
  assert(sr_chapter_sword_rank(sr_matthias_buffs[i])==i);
  assert(sr_sword_read_rank(1u<<i)==i);
  assert(sr_matthias_parts(i,7)==3);
  assert(sr_matthias_state(i==3?fourth:base,i,1)==sr_matthias_states[i][1]);
  assert(sr_matthias_state(i==3?fourth:base,i,0)==sr_matthias_states[i][0]);
  assert(sr_matthias_pose_clip(i,0)&&sr_matthias_pose_clip(i,1));
 }
 assert(strcmp(sr_matthias_pose_clip(0,0),sr_matthias_pose_clip(1,0)));
 assert(strcmp(sr_matthias_pose_clip(1,0),sr_matthias_pose_clip(1,1)));
 assert(sr_sword_read_rank(0)==-1&&sr_sword_read_rank(3)==1);
 assert(sr_sword_read_rank(5)==2&&sr_sword_read_rank(10)==3);
 assert(sr_matthias_confirmed_rank(-1,0,0,0)==0);
 assert(sr_matthias_confirmed_rank(-1,2,0,0)==0);
 assert(sr_matthias_confirmed_rank(-1,-1,0,0)==-1);
 assert(sr_matthias_confirmed_rank(0,1,0,0)==0); /* Ordinary S3 or a bare Buff write. */
 assert(sr_matthias_confirmed_rank(0,1,1,0)==1);
 assert(sr_matthias_confirmed_rank(0,2,1,1)==1); /* One real unwrap, one visual phase. */
 assert(sr_matthias_confirmed_rank(1,2,2,2)==1); /* Skill caused no native status change. */
 assert(sr_matthias_confirmed_rank(1,2,2,-1)==1); /* Missing read cannot prove the change. */
 SrChapterPhaseLock lock={0},other={0};
 assert(!sr_chapter_phase_observe(&lock,-1)&&sr_chapter_phase_rank(&lock)==-1);
 assert(sr_chapter_phase_observe(&lock,0)&&sr_chapter_phase_observe(&lock,1));
 assert(!sr_chapter_phase_observe(&lock,-1)&&!sr_chapter_phase_observe(&lock,0));
 assert(sr_chapter_phase_rank(&lock)==1&&lock.revision==2);
 assert(sr_matthias_shared_form(&lock,0)==1);
 assert(sr_chapter_phase_observe(&lock,2));
 assert(!sr_chapter_phase_observe(&lock,1)&&sr_chapter_phase_rank(&lock)==2);
 assert(sr_chapter_phase_observe(&lock,3)&&lock.revision==4);
 assert(sr_matthias_shared_form(&lock,2)==2);
 assert(sr_chapter_phase_observe(&other,0)&&sr_chapter_phase_rank(&other)==0);
 lock=(SrChapterPhaseLock){0};
 assert(sr_chapter_phase_observe(&lock,2)&&sr_chapter_phase_rank(&lock)==2&&lock.revision==1);
 assert(!sr_matthias_state(base,3,1)&&!sr_matthias_state("unrelated",0,1));
 assert(!sr_matthias_motion(0,12,3)&&sr_matthias_last_part(0,12)==2);
 assert(sr_chapter_motion_count(sr_matthias_parts(0,12),4)==3);
 assert(sr_chapter_motion_count(sr_matthias_parts(1,12),4)==4);
 assert(sr_chapter_motion_count(sr_matthias_parts(3,12),4)==4);
 assert(sr_chapter_motion_count(sr_matthias_parts(0,12),2)==2);
 assert(sr_chapter_motion_count(0,0)==0);
 for(int rank=0;rank<3;rank++){
  const MatthiasMotionRef *tail=sr_matthias_motion(rank,12,rank==0?2:3);
  assert(tail&&tail->count>1&&tail->effectCount>0);
 }
 assert(sr_matthias_unwrap("11115_Outis_Middle_FatherAppearance",base,14,1111508));
 assert(!sr_matthias_unwrap("11115_Outis_Middle_FatherAppearance",base,14,1111503));
 assert(!sr_matthias_unwrap("11115_Outis_Middle_FatherAppearance",base,14,0));
 assert(!sr_matthias_unwrap("11115_Outis_Middle_FatherAppearance",fourth,14,1111508));
 assert(!strcmp(sr_matthias_unseal_cue(0),"9SV-BAT3-06_1"));
 assert(!strcmp(sr_matthias_unseal_cue(1),"9SV-BAT3-06_2"));
 assert(!strcmp(sr_matthias_unseal_cue(2),"9SV-BAT3-06_3")&&!sr_matthias_unseal_cue(3));
 assert(!sr_matthias_unwrap("11115_Outis_Middle_FatherAppearance",base,14,1111509));
 assert(!sr_matthias_unwrap("11115_Outis_Middle_FatherAppearance",base,15,1111508));
 assert(!sr_matthias_unwrap("111150_OtherAppearance",base,14,1111508));
 for(int rank=0;rank<4;rank++)for(int part=0;part<4;part++){
  const MatthiasMotionRef *motion=sr_matthias_unwrap_motion(rank,part);
  assert(motion);
  if(rank==0&&part==3)assert(motion->detail==10&&motion->part==2);
  else assert(motion->detail==12&&motion->part==part);
 }
 const MatthiasMotionRef *held=sr_matthias_motion(1,12,2);
 unsigned found=0;
 for(unsigned i=0;i<held->count;i++){
  const MatthiasClipRef *clip=&sr_matthias_windows[held->first+i];
  if(!strcmp(clip->animation,"MiddleFinger_father_Phase2_S4")&&clip->postHold>1.25)found++;
 }
 assert(found);
 assert(sr_matthias_unwrap_end[2]>2.23&&sr_matthias_unwrap_end[3]>2.63);
 assert(sr_matthias_idle_motion(18,18)&&sr_matthias_idle_motion(0,18));
 assert(sr_matthias_idle_motion(18,0)&&sr_matthias_idle_motion(0,0));
 assert(!sr_matthias_idle_motion(4,0)&&!sr_matthias_idle_motion(18,17));
 puts("PASS R26 buff exclusivity, four appearance stages, rank-aware hit/idle, unwrap clip and effect coverage");
}
