/* Tests pre-existing SRP5 stock slots against the caller's actual coin orders. */
#include "wearer_policy.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
static struct {char source[36];int requested,coins;} orders[8192];
int main(void){
 int n=0,models=0,wrong=0,original=0,routed=0,unsafe=0,checked=0;
 FILE *f=fopen("orders.txt","r");assert(f);
 while(n<8192&&fscanf(f,"%35s%d%d",orders[n].source,&orders[n].requested,&orders[n].coins)==3)n++;
 assert(feof(f)&&n);fclose(f);
 char name[128],id[128];int groups;
 f=fopen("cases.txt","r");assert(f);
 while(fscanf(f,"%127s%127s%d",id,name,&groups)==3){
  int counts[128]={0},bad[128]={0},good=0;
  uint32_t mask[128]={0};
  for(int j=0;j<groups;j++){
   int d,k,exclude;
   assert(fscanf(f,"%d%d%d",&d,&k,&exclude)==3&&d>=7&&d<=34&&k>0&&k<=32);
   counts[d]=k;bad[d]=exclude;
   mask[d]=k==32?UINT32_MAX:(UINT32_C(1)<<k)-1;
   good+=!exclude;
  }
  models++;
  int local=0;
  for(int alias=0;alias<2;alias++){
   const char *look=alias?name:id;
   for(int j=0;j<n;j++){
    MosWearer owner={1,(uint64_t)j+1,(uint64_t)models,0,1};
    int d=orders[j].requested,coins=orders[j].coins;
    MosWholeSkill p=mos_stock_skill(owner,orders[j].source,look,counts,mask,NULL,d,d<=9?d-6:0,coins);
    if(!p.set.size){original++;continue;}
    int chosen=p.set.detail;assert(chosen>=7&&chosen<=34);
    routed++;
    if(p.route==MOS_GENERIC&&bad[chosen])local++;
    for(int k=0;k<coins;k++){
     int part=mos_stock_part(&p,owner,look,counts[chosen],mask[chosen],k,k);
     if(part<0||part>=counts[chosen]||(p.route==MOS_GENERIC&&bad[chosen]))unsafe++;
     checked++;
    }
   }
   for(int d=7;d<=34;d++)if(counts[d]){
    MosWearer owner={100,7,1,0,4};
    MosWholeSkill p=mos_stock_skill(owner,"10101",look,counts,mask,NULL,d,0,counts[d]);
    if(!bad[d])assert(p.set.detail==d&&p.set.size==counts[d]);
    else if(p.set.size&&bad[p.set.detail])wrong++;
    if(good)assert(p.set.size);
   }
  }
  wrong+=local;
  printf("%s reserved_generic=%d\n",name,local);
 }
 assert(feof(f)&&models==3);fclose(f);
 printf("orders=%d alias_inclusive_requests=%d routed=%d kept=%d coins=%d bad_picks=%d wrong_including_direct=%d\n",n,2*models*n,routed,original,checked,unsafe,wrong);
 return wrong||unsafe||!routed||!original;
}
