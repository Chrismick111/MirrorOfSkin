#ifndef SR_POOL_KEY_H
#define SR_POOL_KEY_H

/* A single appearance may exist in multiple rules for the same sinner. */
static int sr_pool_same_key(const PoolRow *a, const PoolRow *b) {
 return a->sinner == b->sinner &&
        !strcmp(a->base_identity, b->base_identity) &&
        !strcmp(a->identity, b->identity)
#ifdef SR_POOL_HAS_GROUP_KEY
        && a->kind==b->kind && !strcmp(a->group_id,b->group_id)
#endif
        ;
}
#ifdef SR_POOL_HAS_GROUP_KEY
/* SRP5 playback is an entry preference, not an action exclusion. */
#define SR_PLAYBACK_PER_COIN 0x10000000u
#define SR_PLAYBACK_WHOLE 0x20000000u
#define SR_PLAYBACK_MASK (SR_PLAYBACK_PER_COIN | SR_PLAYBACK_WHOLE)

/* Match the owning sinner before admitting a new scoped candidate. */
static int sr_pool_scope_matches(const PoolRow *row){
 if(strlen(row->base_identity)!=5)return 0;
 unsigned id=0;
 for(int i=0;i<5;i++){
  char c=row->base_identity[i];
  if(c<'0'||c>'9')return 0;
  id=id*10+(unsigned)(c-'0');
 }
 return id/100==row->sinner;
}
/* Generated from the workbench's borrow_motion_trial entries. A playback
   override is per rule. Only reviewed bodies may also change attack route. */
static int sr_pool_direct_flags(const PoolRow *known,const PoolRow *row){
 const unsigned playback=SR_PLAYBACK_MASK,body=0x40000000u;
 unsigned a=known->excluded,b=row->excluded;
 if((b&playback)==playback)return 0;
 unsigned delta=(a^b)&~playback;
 if(!delta)return 1;
 if(delta!=(body|2u)||!row->story||(b&0x80000000u)||!(b&4u)||
    ((b&(body|2u))!=body&&(b&(body|2u))!=2u))return 0;
 static const struct {const char *identity,*model,*asset;} trials[]={
  {"story_8377_RoseHunter_VineAppearance","8377_RoseHunter_VineAppearance","SD_Abnormality/8377_RoseHunter_VineAppearance.prefab"},
  {"story_8628_SheepGeneratorAppearance","8628_SheepGeneratorAppearance","SD_Abnormality/8628_SheepGeneratorAppearance.prefab"}
 };
 for(unsigned i=0;i<sizeof(trials)/sizeof(trials[0]);i++)
  if(!strcmp(row->identity,trials[i].identity)&&!strcmp(row->appearance_name,trials[i].model)&&
     !strcmp(row->asset_key,trials[i].asset))return 1;
 return 0;
}
static int sr_pool_catalog_binding(const PoolRow *known,const PoolRow *row){
 if(strcmp(known->identity,row->identity)||known->story!=row->story||
    strcmp(known->asset_key,row->asset_key)||strcmp(known->appearance_name,row->appearance_name))return 0;
 if(row->kind==0&&known->kind==0&&!known->base_identity[0]&&!row->group_id[0]&&
    strncmp(row->asset_key,"Imported/",9)){
  if(row->base_identity[0]&&!sr_pool_scope_matches(row))return 0;
  return sr_pool_direct_flags(known,row);
 }
 /* Keep the original group and legacy scoped membership rules. */
 if(known->excluded!=row->excluded)return 0;
 if(!strcmp(known->base_identity,row->base_identity))return 1;
 if(known->base_identity[0]||!row->base_identity[0])return 0;
 if(row->kind==0&&row->weight==0)return 1;
 return row->kind==1&&known->kind==0&&row->group_id[0]&&sr_pool_scope_matches(row);
}
#endif
static int sr_pool_find_key(const PoolRow *rows, uint32_t count, const PoolRow *key) {
 for (uint32_t i = 0; i < count; ++i)
  if (sr_pool_same_key(&rows[i], key)) return (int)i;
 return -1;
}
#endif
