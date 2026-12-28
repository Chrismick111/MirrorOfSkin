/* Link against the same content library as the chapter tests. No game host. */
#include "wearer_policy.h"
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"matrix line=%d %s\n",__LINE__,#x);return 1;}}while(0)
int main(int argc,char **argv){
 int legacy=argc==2&&!strcmp(argv[1],"--installed-unsupported");
 CHECK(argc==1||legacy);
 static struct {char id[32];int d,coins;} orders[8192];
 int n=0,models=0,ordinary=0,paired=0,kept=0,missing=0,unsafe=0,checked=0,special=0,reserved=0;
 FILE *f=fopen("orders.txt","r");CHECK(f);
 while(n<8192&&fscanf(f,"%31s%d%d",orders[n].id,&orders[n].d,&orders[n].coins)==3)n++;
 CHECK(feof(f)&&n);fclose(f);
 f=fopen("looks.txt","r");CHECK(f);
 char target[128];int groups;
 while(fscanf(f,"%127s%d",target,&groups)==2){
  int counts[128]={0};uint32_t mask[128]={0},body[128]={0};
  int available=0;
  for(int j=0;j<groups;j++){
   int d,k;unsigned bits;
   CHECK(fscanf(f,"%d%d%u",&d,&k,&bits)==3);
   if(legacy)CHECK(!bits);
   CHECK(d>=7&&d<=34&&k>=1&&k<=32&&!counts[d]);
   counts[d]=k;mask[d]=k==32?UINT32_MAX:(1u<<k)-1;
   body[d]=bits;available|=!!bits;
  }
  models++;
  for(int j=0;j<n;j++){
   MosWearer w={1,(uint64_t)j+1,(uint64_t)models,0,1};
   int d=orders[j].d,coins=orders[j].coins;
   MosWholeSkill a=mos_stock_skill(w,orders[j].id,target,counts,mask,NULL,d,d<=9?d-6:0,coins);
   if(a.route==MOS_AUTHORED_ONLY){
    CHECK(!a.set.size);
    if(a.set.detail==-1||(a.set.detail>=0&&a.set.detail<128&&(mask[a.set.detail]&~body[a.set.detail]))){
     printf("keep_source %s %s %d->%d\n",orders[j].id,target,d,a.set.detail);
     reserved++;
    }
    kept++;continue;
   }
   if(a.route==MOS_UNAVAILABLE){if(available)missing++;else kept++;continue;}
   int chosen=a.set.detail;
   CHECK(chosen>=7&&chosen<=34&&counts[chosen]>0);
   if(a.route==MOS_PAIRED){
    paired++;
    if(a.set.mask&~body[chosen]){
     if(special<5)printf("authored_review %s %s %d->%d\n",orders[j].id,target,d,chosen);
     special++;
    }
    if(!a.source)for(int i=0;i<coins;i++){
     int part=mos_stock_part(&a,w,target,counts[chosen],mask[chosen],i,i);
     if(part<0||part>=counts[chosen]||!(body[chosen]&(1u<<part)))unsafe++;
     checked++;
    }
    continue;
   }
   CHECK(a.route==MOS_GENERIC);
   ordinary++;
   for(int i=0;i<coins;i++){
    int part=mos_stock_part(&a,w,target,counts[chosen],mask[chosen],i,i);
    if(part<0||part>=counts[chosen]||!(body[chosen]&(1u<<part))){
     if(unsafe<5)printf("rejected %s %s %d->%d/%d\n",orders[j].id,target,d,chosen,part);
     unsafe++;
    }
    checked++;
   }
  }
 }
 CHECK(feof(f)&&models>0);fclose(f);
 printf("orders=%d models=%d requests=%d ordinary=%d checked_coins=%d paired=%d paired_review=%d original=%d missing=%d invalid=%d\n",
  n,models,n*models,ordinary,checked,paired,special,kept,missing,unsafe);
 CHECK(ordinary+paired+kept+missing==n*models&&!unsafe&&!missing&&!special);
 if(legacy)CHECK(models==10&&kept==n*models&&!ordinary&&!paired);
 else CHECK(reserved>=3);
 return 0;
}
