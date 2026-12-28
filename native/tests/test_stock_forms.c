#include "wearer_stage.h"
#include <stdio.h>
#include <string.h>

int main(void){
 const char *pool="story_1079",*model="1079_Sancho_BerserkAppearance";
 const char *skill="Sancho_Berserk_S1_Timeline_1";
 MosWearer w={5,2,7,3,111};
 int counts[128]={0};uint32_t masks[128]={0};
 counts[7]=2;masks[7]=3;
 MosWholeSkill p=mos_stock_skill(w,"10101",pool,counts,masks,NULL,7,1,2);
 MosStage stage={w,0,1,0,"story_1079"};
 MosClipEvent e={w,22,model,skill,7,0,0};
#define CHECK() mos_attack_matches(&p,NULL,&stage,e,0,"YiSang_S1_Timeline",0,2,3)
 int cross=CHECK();
 e.look=pool;int self=CHECK();
 e.timeline="Sancho_S1_Timeline_1";int foreign=CHECK();
 e.timeline="Sancho_Berserk_S1_Timeline_2";int wrong=CHECK();
 e.timeline=skill;e.live.phase++;int stale=CHECK();e.live=w;
 e.look="8380_SanchoAppearance";int other=CHECK();e.look=model;
 MosClipEvent cue=e;cue.look=pool;
 MosWearerLine line=mos_timeline_line(w,cue,"7SV-BV-013-1_1");
 unsigned both=mos_timeline_delivered(e,line,MOS_AUDIO|MOS_BUBBLE);
 unsigned audio=mos_timeline_delivered(e,line,MOS_AUDIO);
 unsigned bubble=mos_timeline_delivered(e,line,MOS_BUBBLE);
 e.live.wearer++;unsigned wrongUnit=mos_timeline_delivered(e,line,3);e.live=w;
 e.look="8380_SanchoAppearance";unsigned wrongVoice=mos_timeline_delivered(e,line,3);
 e.look=model;e.playback++;unsigned expired=mos_timeline_delivered(e,line,3);
 counts[13]=4;masks[13]=15;
 MosWholeSkill guard=mos_stock_skill(w,"10101",pool,counts,masks,NULL,13,0,4);
 counts[13]=0;masks[13]=0;
 counts[12]=1;masks[12]=1;
 MosWholeSkill scene=mos_stock_skill(w,"10101","story_400005_Jiashichun_CultivationAppearance",counts,masks,NULL,12,0,1);
 printf("cross=%d self=%d foreign=%d wrong_part=%d stale=%d other_form=%d speech=%u audio=%u bubble=%u wrong_wearer=%u wrong_voice=%u expired=%u guard=%d/%u scene=%d\n",
        cross,self,foreign,wrong,stale,other,both,audio,bubble,wrongUnit,wrongVoice,expired,guard.set.detail,guard.set.mask,scene.set.detail);
#ifdef BEFORE
 return !(!cross&&self&&foreign&&wrong&&!both&&scene.set.detail==12);
#else
 return !(cross&&self&&!foreign&&!wrong&&!stale&&!other&&both&&audio==(both&1)&&bubble==(both&2)&&
          !wrongUnit&&!wrongVoice&&!expired&&guard.set.detail==13&&guard.set.mask==8&&scene.set.detail==7);
#endif
}
