#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include "segment_latch.h"

static void setup(int counts[128],uint32_t ordinary[128],double donor[128][32]){
 memset(counts,0,sizeof(int)*128);memset(ordinary,0,sizeof(uint32_t)*128);
 for(int d=0;d<128;d++)for(int i=0;i<32;i++)donor[d][i]=0;
}

int main(void){
 /* A new viewer within the same action must not reset the segment plan. */
 SrSegmentLatch scope={0};
 assert(sr_segment_scope(&scope,(void *)1,(void *)2,(void *)3,0,0)==1);
 assert(sr_segment_scope(&scope,(void *)1,(void *)4,(void *)3,0,0)==0);
 assert(sr_segment_scope(&scope,(void *)1,(void *)4,(void *)3,0,1)==1);
 int counts[128];uint32_t ordinary[128];double donor[128][32];
 SrSegmentLatch latch={0};

 /* A valid native request must win unchanged. */
 setup(counts,ordinary,donor);
 counts[7]=3;ordinary[7]=0x7;counts[8]=2;ordinary[8]=0x3;
 for(int i=0;i<3;i++)donor[7][i]=1;for(int i=0;i<2;i++)donor[8][i]=1;
 int detail=7,index=1;
 assert(sr_segment_pick(&latch,0,1,donor,counts,ordinary,1,0,&detail,&index));
 assert(detail==7&&index==1);

 /* Overflow stays inside the requested skill group: the source index cycles
    there instead of borrowing another skill's clip. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=7;index=1;
 counts[7]=2;ordinary[7]=0x3;counts[8]=3;ordinary[8]=0x7;
 for(int i=0;i<2;i++)donor[7][i]=1;for(int i=0;i<3;i++)donor[8][i]=1;
 assert(sr_segment_pick(&latch,0,1,donor,counts,ordinary,2,0,&detail,&index));
 assert(detail==7&&index==0);
 /* A multi-coin overflow also continues inside the same group. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=7;index=0;
 counts[7]=2;ordinary[7]=0x3;counts[8]=3;ordinary[8]=0x7;
 assert(sr_segment_pick(&latch,2,1,donor,counts,ordinary,0,0,&detail,&index));
 assert(detail==7&&index==0);

 /* Linked or missing clips are skipped inside the group before any borrowing. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=7;index=1;
 counts[7]=3;ordinary[7]=0x5;counts[8]=2;ordinary[8]=0x3;
 assert(sr_segment_pick(&latch,0,0,donor,counts,ordinary,1,0,&detail,&index));
 assert(detail==7&&index==2);

 /* A missing group picks the donor whose authored duration matches the source. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=12;index=0;
 counts[8]=2;ordinary[8]=0x3;counts[9]=2;ordinary[9]=0x3;
 donor[8][0]=1;donor[9][0]=2;
 assert(sr_segment_pick(&latch,0,2,donor,counts,ordinary,0,0,&detail,&index));
 assert(detail==9&&index==0);

 /* Without timing data the nearest group wins, then the lowest group number. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=8;index=0;
 counts[7]=1;ordinary[7]=0x1;counts[9]=1;ordinary[9]=0x1;
 assert(sr_segment_pick(&latch,0,0,donor,counts,ordinary,0,0,&detail,&index));
 assert(detail==7&&index==0);

 /* The donor clip follows the source index inside the chosen group too. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=12;index=0;
 counts[8]=3;ordinary[8]=0x7;counts[9]=2;ordinary[9]=0x3;
 donor[8][1]=2;donor[9][0]=100;donor[9][1]=100;
 assert(sr_segment_pick(&latch,0,2,donor,counts,ordinary,1,0,&detail,&index));
 assert(detail==8&&index==1);

 /* Repeated uses with the same source request resolve identically, whatever
    coin order or previous decisions happened before. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=12;index=0;
 counts[8]=2;ordinary[8]=0x3;counts[9]=2;ordinary[9]=0x3;
 donor[8][0]=1;donor[9][0]=2;
 int d1=detail,i1=index;
 assert(sr_segment_pick(&latch,0,2,donor,counts,ordinary,0,0,&d1,&i1));
 SrSegmentLatch second={0};int d2=12,i2=0;
 assert(sr_segment_pick(&second,0,2,donor,counts,ordinary,0,0,&d2,&i2));
 SrSegmentLatch third={0};int d3=12,i3=0;
 assert(sr_segment_pick(&third,1,2,donor,counts,ordinary,0,0,&d3,&i3));
 assert(d1==d2&&i1==i2&&d1==d3&&i1==i3);

 /* Linked timelines and non-attack details are never fallback candidates. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);detail=7;index=0;
 counts[17]=2;ordinary[17]=0x3;
 assert(!sr_segment_pick(&latch,0,1,donor,counts,ordinary,0,0,&detail,&index));

 /* Final coin always lands on a real authored part of the selected group. */
 setup(counts,ordinary,donor);sr_segment_clear(&latch);
 counts[9]=3;ordinary[9]=0x7;
 detail=9;index=0;
 assert(sr_segment_pick(&latch,3,0,donor,counts,ordinary,0,1,&detail,&index));
 assert(detail==9&&index==2);

 puts("PASS segment allocation: original request first, in-group overflow, stable donor by duration, final coin");
 return 0;
}
