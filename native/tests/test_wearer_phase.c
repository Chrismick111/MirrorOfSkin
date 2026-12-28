#include <stdio.h>
#include "segment_latch.h"
int main(void){
 if(sr_attack_timeline("Doll_Idle_Timeline")||sr_attack_timeline("Doll_Standby_Timeline")||
    !sr_attack_timeline("Idlewild_S1_Timeline"))return 11;
 SrSegmentLatch latch={0};int counts[128]={0};uint32_t mask[128]={0};
 int d=9,p=0;counts[9]=3;mask[9]=7;
 sr_segment_scope(&latch,&d,&d,&p,1,1);
 if(!sr_segment_pick(&latch,0,0,NULL,counts,mask,0,0,0,&d,&p)||p!=0)return 2;
 mask[9]=6;
 int ok=sr_segment_pick(&latch,0,0,NULL,counts,mask,0,0,0,&d,&p);
 printf("same instance changed mask 7 -> 6, duplicate selection %d:%d\n",d,p);
 if(!ok||p!=1)return 3;
 int before=latch.builds;
 if(!sr_segment_pick(&latch,0,0,NULL,counts,mask,2,0,0,&d,&p)||p!=1||before!=latch.builds)return 4;
 mask[9]=0;counts[10]=2;mask[10]=2;
 if(!sr_segment_pick(&latch,1,0,NULL,counts,mask,0,0,0,&d,&p)||d!=10||p!=1)return 5;
 mask[10]=4;
 if(sr_segment_pick(&latch,1,0,NULL,counts,mask,0,0,0,&d,&p))return 6;
 counts[10]=32;mask[10]=UINT32_C(1)<<31;
 if(!sr_segment_pick(&latch,2,0,NULL,counts,mask,0,0,0,&d,&p)||p!=31)return 7;
 mask[10]=1;counts[10]=1;
 if(!sr_segment_pick(&latch,2,0,NULL,counts,mask,0,0,0,&d,&p)||p!=0)return 8;
 counts[10]=3;mask[10]=7;
 if(!sr_segment_pick(&latch,3,0,NULL,counts,mask,1,0,0,&d,&p)||p!=1)return 9;
 if(!sr_segment_scope(&latch,&d,&d,&p,2,1)||latch.planLength||latch.seen[3])return 10;
 puts("PASS sparse slots, empty phase, re-entry, 32-bit boundary, growth and stage reset");
 return 0;
}
