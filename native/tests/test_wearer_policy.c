#include "../core/wearer_policy.c"
#include "wearer_policy.h"
#include "playback_policy.h"
#include "voice_lookup.h"
#include "appearance_voice_catalog.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static MosWearer live={1,42,7,2,77};
static void check_voice(void){
 MosWearerLine enemy=mos_worn_line(live,live,"story_1079","PlayKillVoiceOnOtherUnitAction",NULL);
 assert(enemy.owner==1079&&enemy.audio&&!strcmp(enemy.key,"7SV-BV-012"));
 MosWearer swapped=live;swapped.appearanceGeneration++;
 assert(!mos_delivered(swapped,"story_1079",enemy,3));
 assert(!mos_worn_line(live,live,"story_1079","OnKillVoice",NULL).key);
 assert(!mos_worn_line(live,live,"story_1079","PlayKillVoiceOnOtherUnitAction","7SV-BV-011").key);
 MosWearerLine line=mos_worn_line(live,live,"10312","OnEnemyBreakVoice",NULL);
 assert(line.key&&!strcmp(line.key,"battle_enemy_break_hysteric_10312_1"));
 assert(mos_delivered(live,"10312",line,1)==1&&mos_delivered(live,"10312",line,2)==2);
 assert(!mos_worn_line(live,live,"10711","OnUnRetreat",NULL).key);
 assert(mos_worn_line(live,live,"10711","OnUnRetreat","battle_special_10711_5_1").key);
 assert(!mos_worn_line(live,live,"10711","OnUnRetreat","battle_special_10711_4_1").key);
 assert(!mos_worn_line(live,live,"story_1331_RingFinger_FatherAppearance","PlayTeamKillSkillVoice",NULL).key);
 assert(!mos_worn_line(live,live,"story_1331_RingFinger_FatherAppearance","get__recoverBreakVoiceKey",NULL).key);
 printf("wearer_specific_kill=PASS break_audio_bubble=PASS retreat_order=PASS\n");
 const char *story="story_1135_NLONL_ContemptSpiral_JiahuanAppearance";
 MosWearerLine v=mos_worn_line(live,live,story,"OnWinDuel_View",NULL);
 assert(v.owner==1135 && v.key && !strcmp(v.key,"8SV-035") && v.audio && v.bubble);
 const char *thumb="story_1306_Thumb_DiscipleAppearance";
 assert(!mos_worn_line(live,live,thumb,"OnLoseDuel_View",NULL).key);
 assert(!mos_worn_line(live,live,thumb,"OnLoseDuel_View","9SV-BAT7-06").key);
 assert(!mos_worn_line(live,live,thumb,"OnLoseDuel_View","9SV-BAT7-02|9SV-BAT7-07").key);
 assert(!mos_worn_line(live,live,story,".ctor",NULL).key);
 assert(!mos_worn_line(live,live,story,"OnBattleStart_View","8SV-035").key);
 assert(!mos_worn_line(live,live,"story_1135","OnWinDuel_View",NULL).key);
 MosWearer other=live;other.wearer++;
 assert(!mos_delivered(other,story,v,3)&&!mos_delivered(live,thumb,v,3));
 assert(!mos_delivered(live,story,v,0));
 assert(mos_delivered(live,story,v,MOS_AUDIO)==MOS_AUDIO);
 assert(mos_delivered(live,story,v,MOS_BUBBLE)==MOS_BUBBLE);
 assert(!mos_worn_line(live,other,story,"OnWinDuel_View",NULL).key);
 other=live;other.phase++;
 assert(!mos_delivered(other,story,v,3));
 assert(!mos_worn_line(live,other,story,"OnWinDuel_View",NULL).key);
 other=live;other.battle++;
 assert(!mos_worn_line(live,other,story,"OnWinDuel_View",NULL).key);
 int eligible=0,aliases=0,unambiguous=0,bybranch=0;
 for(int j=0;j<SR_VOICE_ROW_COUNT;j++){
  const SrVoiceRow *row=sr_voice_rows+j;
  int found=0,supported=0,direct=0;
  for(size_t i=0;i<sizeof(sr_voice_aliases)/sizeof(*sr_voice_aliases);i++){
   const char *appearance=sr_voice_aliases[i].appearance;
   if(sr_voice_aliases[i].owner!=row->boss||strncmp(appearance,"story_",6))continue;
   found=1;
   MosWearerLine autoLine=mos_worn_line(live,live,appearance,row->trigger,NULL);
   if(autoLine.key){
    assert(!strchr(row->keys,'|') && autoLine.owner==row->boss && !strcmp(autoLine.key,row->keys));
    direct=1;
   }
   char tmp[4096];assert(strlen(row->keys)<sizeof(tmp));strcpy(tmp,row->keys);
   for(char *key=strtok(tmp,"|");key;key=strtok(NULL,"|")){
    MosWearerLine exact=mos_worn_line(live,live,appearance,row->trigger,key);
    if(!exact.key)continue;
    assert(!strcmp(exact.key,key)&&exact.owner==row->boss&&(exact.audio||exact.bubble));
    assert(sr_voice_member_index(exact.owner,key)>=0);
    supported=1;
   }
  }
  aliases+=found;eligible+=supported;unambiguous+=direct;bybranch+=supported&&!direct;
 }
 printf("voice_rows=%d story_alias_rows=%d available_event_rows=%d single_key=%d require_branch=%d\n",
        SR_VOICE_ROW_COUNT,aliases,eligible,unambiguous,bybranch);
}
static void slots(void){
 int counts[128]={0};uint32_t mask[128]={0};
 counts[9]=6; mask[9]=31;
 int old=sr_playback_index(3,counts[9],1);
 assert(old==5 && !(mask[9]&(1u<<old)));
 MosWholeSkill a=mos_whole_select(live,counts,mask,9,3,4);
 assert(a.set.size==5&&mos_whole_part(&a,live,sr_playback_index(3,a.set.size,1))==4);
 counts[9]=3;mask[9]=6;
 a=mos_whole_select(live,counts,mask,9,3,2);
 assert(mos_whole_part(&a,live,0)==1 && mos_whole_part(&a,live,1)==2);
 assert(mos_whole_part(&a,live,-1)==-1 && mos_whole_part(&a,live,2)==-1);
 MosWearer other=live;other.appearanceGeneration++;assert(mos_whole_part(&a,other,0)==-1);
 other=live;other.phase++;assert(mos_whole_part(&a,other,0)==-1);
 counts[9]=2;mask[9]=4;counts[7]=1;mask[7]=1;
 assert(mos_whole_select(live,counts,mask,9,3,2).set.detail==7);
 assert(!mos_whole_select(live,counts,mask,2,3,2).set.size);
 counts[7]=32;mask[7]=UINT32_C(1)<<31;
 a=mos_whole_select(live,counts,mask,7,1,1);
 assert(mos_whole_part(&a,live,0)==31);
 assert(!mos_generic_attack("Unit_Idle_Timeline")&&!mos_generic_attack("Unit_Duel_Win_Timeline"));
 assert(!mos_generic_attack("Unit_S1_Timeline_Ready")&&!mos_generic_attack("Unit_S1_Link_01"));
 assert(mos_generic_attack("B2_Dye_Guard_S4_Timeline_2")&&mos_generic_attack("Sinclair_Buffet_S2_Timeline"));
 printf("stock_reload_tail_old=%d new=4 sparse_ready=1,2 stage_reset=PASS\n",old);
 int forms=0;
 for(const SrCounterpartForm *f=sr_counterpart_forms;f->normal;f++){
  assert(!strcmp(mos_stock_form(f->alternate,f->first),f->second));
  assert(!strcmp(mos_stock_form(f->normal,f->second),f->first));
  assert(!mos_stock_form(f->normal,"invalid"));
  assert(mos_stock_skill(live,f->alternate,f->first,counts,mask,NULL,7,1,1).route==MOS_UNAVAILABLE);
  forms++;
 }
 counts[9]=3;mask[9]=7;counts[10]=1;mask[10]=1;
 a=mos_stock_skill(live,"10512","story_1145_Thumb_LeiHengAppearance",counts,mask,NULL,9,3,3);
 assert(a.route==MOS_PAIRED && a.set.detail==9 && mos_whole_part(&a,live,2)==2);
 counts[11]=3;mask[11]=7;
 a=mos_stock_skill(live,"10916","story_1314_Thumb_FatherAppearance",counts,mask,NULL,8,2,3);
 assert(a.route==MOS_PAIRED && a.set.detail==11);
 mask[11]=0;
 assert(mos_stock_skill(live,"10916","story_1314_Thumb_FatherAppearance",counts,mask,NULL,8,2,3).route==MOS_AUTHORED_ONLY);
 uint32_t ready[128]={0};ready[9]=1;mask[9]=6;
 a=mos_stock_skill(live,"11009_Sinclair_PhilipAppearance","story_1582_PhilipAppearance",counts,mask,ready,9,3,2);
 assert(a.route==MOS_PAIRED&&mos_prepare_part(&a,live,0)==0&&mos_prepare_part(&a,live,1)==-1);
 assert(mos_whole_part(&a,live,0)==1&&mos_whole_part(&a,live,1)==2);
 other=live;other.action++;assert(mos_prepare_part(&a,other,0)==-1&&mos_whole_part(&a,other,0)==-1);
 counts[9]=2;mask[9]=2;
 a=mos_stock_skill(live,"11009_Sinclair_Philip_AwakenAppearance","story_1587_Philip_AwakenAppearance",counts,mask,ready,9,3,1);
 assert(mos_prepare_part(&a,live,0)==0&&mos_whole_part(&a,live,0)==1);
 counts[8]=1;mask[8]=0;
 a=mos_stock_skill(live,"11015","story_1318_Pinky_DiscipleAppearance",counts,mask,ready,8,2,2);
 assert(a.route==MOS_GENERIC&&a.set.detail!=8);
 printf("dual_form_pairs=%d exact_counterpart_priority=PASS\n",forms);
}
static void catalog(void){
 static struct {char id[32];int detail,coins;} orders[4096];
 FILE *f=fopen("orders.txt","r");assert(f);
 int n=0,kinds[4]={0};
 while(n<4096&&fscanf(f,"%31s%d%d",orders[n].id,&orders[n].detail,&orders[n].coins)==3)n++;
 assert(feof(f)&&n>0);fclose(f);
 char line[2048],last[200]=""; int groups=0,invalid=0,alternatives=0,empty=0,oldtails=0,eligible=0,slots=0,holes=0;
 int counts[128]={0};uint32_t mask[128]={0},ready[128]={0};
 int preparations=0;
 while(fgets(line,sizeof line,stdin)){
  if(line[0]=='!'){
   char target[256];snprintf(target,sizeof target,"%s%s",line[1]=='P'?"":"story_",last);
   for(int j=0;j<n;j++){
    int req=orders[j].detail;
    MosWholeSkill choice=mos_stock_skill(live,orders[j].id,target,counts,mask,ready,req,req-6,orders[j].coins);
    if(choice.preparation){preparations++;assert(!(choice.set.mask&choice.preparation));}
    kinds[choice.route]++;
    if(choice.route==MOS_AUTHORED_ONLY||choice.route==MOS_UNAVAILABLE){
     printf("review route=%d id=%s source=%d coins=%d appearance=%s target=%d\n",
        choice.route,orders[j].id,req,orders[j].coins,last,choice.set.detail);
     continue;
    }
    assert(choice.set.size>0&&choice.set.detail>=0&&choice.set.detail<128);
    int first=mos_whole_part(&choice,live,0),tail=mos_whole_part(&choice,live,choice.set.size-1);
    assert(first>=0&&tail>=first&&tail<counts[choice.set.detail]);
    assert((mask[choice.set.detail]&(UINT32_C(1)<<first)) && (mask[choice.set.detail]&(UINT32_C(1)<<tail)));
   }
   for(int d=0;d<128;d++)if(counts[d]){
    groups++;
    if(!(mask[d]&(UINT32_C(1)<<(counts[d]-1))))oldtails++;
    MosWholeSkill plan=mos_whole_select(live,counts,mask,d,d-6,counts[d]);
    if(!plan.set.size){empty++;continue;}
    if(d!=plan.set.detail)alternatives++;
    for(int k=0;k<plan.set.size;k++){
     int part=mos_whole_part(&plan,live,k);
     if(part<0||part>=counts[plan.set.detail]||!(mask[plan.set.detail]&(UINT32_C(1)<<part)))invalid++;
     slots++;
    }
   }
   memset(counts,0,sizeof counts);memset(mask,0,sizeof mask);memset(ready,0,sizeof ready);last[0]=0;continue;
  }
  int d,p;char look[200],name[1024];assert(sscanf(line,"%199s %d %d %1023[^\r\n]",look,&d,&p,name)==4);
  assert(!last[0]||!strcmp(last,look));strcpy(last,look);
  assert(d>=0&&d<128&&p>=0&&p<32&&p>=counts[d]);
  holes+=p-counts[d];counts[d]=p+1;
  if(mos_generic_attack(name)){mask[d]|=UINT32_C(1)<<p;eligible++;}
  else if(mos_is_preparation(name))ready[d]|=UINT32_C(1)<<p;
 }
 assert(!last[0]&&groups>0&&!invalid);
 printf("separate_preparations=%d\n",preparations);
 printf("order_profiles=%d generic=%d paired=%d needs_authored=%d unavailable=%d\n",n,kinds[1],kinds[2],kinds[3],kinds[0]);
 printf("groups=%d allowed_entries=%d generic_tail_exclusions=%d different_group=%d no_generic=%d ordinals=%d invalid=%d holes=%d\n",
   groups,eligible,oldtails,alternatives,empty,slots,invalid,holes);
}
static void linked_test(void){
 int aligned=0,linked=0,bubbles=0,reserved=0;
 for(size_t i=0;i<sizeof shared_groups/sizeof *shared_groups;i++){
  const MosBodyGroup *g=shared_groups+i;
  int counts[128]={0},d=g->detail;
  uint32_t mask[128]={0},all=g->count==32?UINT32_MAX:(1u<<g->count)-1;
  counts[d]=g->count;mask[d]=all;
  MosWholeSkill one=mos_stock_skill(live,"10101",g->identity,counts,mask,NULL,d,0,1);
  assert(one.route==MOS_GENERIC);
  MosClipEvent tail={live,14,g->identity,g->names[g->count-1],d,g->count-1,-1};
  assert(mos_attack_matches(&one,NULL,NULL,tail,0,"Unit_S1_Timeline_1",0,g->count,all));
  assert(!mos_attack_matches(&one,NULL,NULL,tail,1,"Unit_S1_Timeline_1",1,g->count,all));
  MosWholeSkill a=mos_stock_skill(live,"10101",g->identity,counts,mask,NULL,d,0,g->count);
  assert(a.route==MOS_GENERIC);
  for(int j=0;j<g->count;j++){
   MosClipEvent e={live,15,g->identity,g->names[j],d,j,-1};
   assert(mos_attack_matches(&a,NULL,NULL,e,j,"Unit_S1_Timeline_1",j,g->count,all));
   e.timeline="Other_S1_Timeline_1";
   assert(!mos_attack_matches(&a,NULL,NULL,e,j,"Unit_S1_Timeline_1",j,g->count,all));
  }
  counts[d]++;
  assert(!mos_stock_skill(live,"10101",g->identity,counts,mask,NULL,d,0,1).set.size);
 }
 for(size_t i=0;i<sizeof linked_pairs/sizeof *linked_pairs;i++){
  const MosVisualPair *v=linked_pairs+i;
  int counts[128]={0},d=v->detail;
  uint32_t mask[128]={0},all=v->count==32?UINT32_MAX:(1u<<v->count)-1;
  counts[d]=v->count;mask[d]=all;
  for(int alias=0;alias<2;alias++){
   const char *src=alias?v->sourceId:v->source,*dst=alias?v->targetId:v->target;
   MosWholeSkill a=mos_stock_skill(live,src,dst,counts,mask,NULL,v->requested,1,v->count);
   assert(a.route==MOS_PAIRED&&a.set.detail==d&&a.source);
   for(int j=0;j<v->count;j++){
    MosClipEvent e={live,43,dst,v->to[j],d,j,-1};
    assert(mos_stock_part(&a,live,dst,v->count,all,j,0)==j);
    assert(mos_attack_matches(&a,NULL,NULL,e,j,v->from[j],0,v->count,all));
    assert(!mos_attack_matches(&a,NULL,NULL,e,j,v->from[(j+1)%v->count],0,v->count,all));
    e.timeline=v->to[(j+1)%v->count];
    assert(!mos_attack_matches(&a,NULL,NULL,e,j,v->from[j],0,v->count,all));
    e.timeline=v->to[j];e.live.phase++;
    assert(!mos_attack_matches(&a,NULL,NULL,e,j,v->from[j],0,v->count,all));
    aligned++;
   }
   counts[d]--;
   assert(!mos_stock_skill(live,src,dst,counts,mask,NULL,v->requested,1,3).set.size);
   counts[d]++;mask[d]=all&~1u;
   assert(!mos_stock_skill(live,src,dst,counts,mask,NULL,v->requested,1,3).set.size);
   mask[d]=all;
  }
 }
 for(size_t i=0;i<sizeof scene_sources/sizeof *scene_sources;i++){
  const MosSpecialSource *s=scene_sources+i;
  int counts[128]={0};uint32_t mask[128]={0};
  counts[7]=3;mask[7]=7;
  MosWholeSkill a=mos_stock_skill(live,s->sourceId,s->targetId,counts,mask,NULL,s->requested,1,1);
  assert(a.route==MOS_AUTHORED_ONLY&&!a.set.size);reserved++;
 }
 for(size_t i=0;i<sizeof linked_cues/sizeof *linked_cues;i++){
  const MosLinkedCue *c=linked_cues+i;
  for(int alias=0;alias<2;alias++){
   MosClipEvent e={live,33,alias?c->identity:c->model,c->timeline,c->detail,c->part,-1};
   assert(!mos_timeline_line(live,e,NULL).key);
   assert(!mos_timeline_line(live,e,"wrong").key);
   MosWearerLine v=mos_timeline_line(live,e,c->key);
   assert(v.key&&!strcmp(v.key,c->key)&&(v.audio||v.bubble));
   assert(mos_timeline_delivered(e,v,1)==v.audio);
   assert(mos_timeline_delivered(e,v,2)==2*v.bubble);
   assert(!mos_timeline_delivered(e,v,0));
   MosClipEvent other=e;other.live.appearanceGeneration++;
   assert(!mos_timeline_delivered(other,v,3)&&!mos_timeline_line(live,other,c->key).key);
   other=e;other.live.wearer++;assert(!mos_timeline_delivered(other,v,3));
   other=e;other.playback++;assert(!mos_timeline_delivered(other,v,3));
   other=e;other.part++;assert(!mos_timeline_delivered(other,v,3));
   other=e;other.timeline="Unit_Idle";assert(!mos_timeline_line(live,other,c->key).key);
   linked++;bubbles+=v.bubble;
  }
 }
 printf("matched_visual_cases=%d authored_sources=%d linked_cue_cases=%d bubble_cases=%d stale_playback=REJECTED\n",
        aligned,reserved,linked,bubbles);
}
static void scene_test(void){
 int cues=0,front=0;
 for(size_t i=0;i<sizeof controller_rows/sizeof *controller_rows;i++){
  const MosControllerRow *r=controller_rows+i;
  for(int alias=0;alias<2;alias++){
   MosControllerEvent e={live,95,alias?r->identity:r->model,r->field,r->timeline,r->key,r->slot};
   memcpy(e.guid,r->guid,sizeof e.guid);
   e.detail=r->detail;e.part=r->part;
   MosControllerLine v=mos_controller_line(live,e);
   assert(v.key&&v.available==3&&!strcmp(v.key,r->key));
   for(unsigned k=0;k<4;k++)assert(mos_controller_delivered(e,v,k)==k);
   MosControllerEvent x=e;x.live.wearer++;assert(!mos_controller_delivered(x,v,3));
   x=e;x.live.phase++;assert(!mos_controller_delivered(x,v,3));
   x=e;x.live.appearanceGeneration++;assert(!mos_controller_delivered(x,v,3));
   x=e;x.live.action++;assert(!mos_controller_delivered(x,v,3));
   x=e;x.playback++;assert(!mos_controller_delivered(x,v,3));
   x=e;x.look="story_1522";assert(!mos_controller_line(live,x).key);
   x=e;x.guid[1]^=1;assert(!mos_controller_delivered(x,v,3));
   x=e;x.field="_otherTimeline";assert(!mos_controller_line(live,x).key);
   x=e;x.timeline="Idle";assert(!mos_controller_line(live,x).key);
   x=e;x.slot++;assert(!mos_controller_line(live,x).key);
   x=e;x.detail++;assert(!mos_controller_line(live,x).key);
   x=e;x.part++;assert(!mos_controller_line(live,x).key);
   x=e;x.key="10SV-086";assert(!mos_controller_line(live,x).key);
   assert(!mos_worn_line(live,live,e.look,e.field,e.key).key);
   cues++;
  }
 }
 MosFrontCursor cursor={0};
 for(size_t i=0;i<sizeof front_rows/sizeof *front_rows;i++){
  const MosFrontRow *r=front_rows+i;
  if(!r->ordinal)cursor=(MosFrontCursor){0};
  MosClipEvent e={live,77,r->model,r->timeline,r->detail,r->part,-1};
  assert(!mos_front_change(&cursor,live,e,r->ordinal+1,r->index));
  assert(!mos_front_change(&cursor,live,e,r->ordinal,r->index+1));
  MosClipEvent x=e;x.live.phase++;assert(!mos_front_change(&cursor,live,x,r->ordinal,r->index));
  if(r->ordinal){
   x=e;x.playback++;assert(!mos_front_change(&cursor,live,x,r->ordinal,r->index));
   x=e;x.live.wearer++;assert(!mos_front_change(&cursor,x.live,x,r->ordinal,r->index));
  }
  const char *skin=mos_front_change(&cursor,live,e,r->ordinal,r->index);
  assert(skin&&!strcmp(skin,r->skin));
  assert(!mos_front_change(&cursor,live,e,r->ordinal,r->index));
  front++;
 }
 assert(cues>=12&&front>=5);
 printf("controller_alias_cases=%d front_changes=%d cross_phase_and_duplicate=REJECTED\n",cues,front);
}
static void short_pair_test(void){
 int counts[128]={0};uint32_t mask[128]={0};
 counts[8]=1;mask[8]=1;
 const char *queen="story_400003_QueenOfHatred";
 MosWholeSkill p=mos_stock_skill(live,"10312",queen,counts,mask,NULL,8,2,2);
 assert(p.route==MOS_PAIRED&&!p.source&&p.set.size==1);
 const char *originals[]={"Donquixote_Hatred_S2_Timeline_2","Donquixote_Hatred_S2_Timeline_1"};
 for(int i=0;i<2;i++){
  MosClipEvent e={live,800+i,queen,"QueenOfHatred_S2_Timeline_2",8,0,-1};
  assert(mos_stock_part(&p,live,queen,1,1,i,i)==0);
  assert(mos_attack_matches(&p,NULL,NULL,e,i,originals[i],i,1,1));
  e.timeline="QueenOfHatred_S1_Timeline_1";
  assert(!mos_attack_matches(&p,NULL,NULL,e,i,originals[i],i,1,1));
 }
 int verified=0;
 for(size_t i=0;i<sizeof catalog_groups/sizeof *catalog_groups;i++){
  const MosBodyGroup *g=catalog_groups+i;
  int c[128]={0};uint32_t m[128]={0};
  c[g->detail]=g->count;m[g->detail]=(UINT32_C(1)<<g->count)-1;
  MosWholeSkill a=mos_stock_skill(live,"10101",g->identity,c,m,NULL,g->detail,0,g->count);
  assert(a.set.detail==g->detail);
  for(int j=0;j<g->count;j++){
   MosClipEvent e={live,700+j,g->model,g->names[j],g->detail,j,-1};
   assert(mos_attack_matches(&a,NULL,NULL,e,j,"Unit_S1_Timeline",j,g->count,m[g->detail]));
   e.timeline="Other_S1_Timeline";
   assert(!mos_attack_matches(&a,NULL,NULL,e,j,"Unit_S1_Timeline",j,g->count,m[g->detail]));
   verified++;
  }
 }
 printf("exact_catalog_names=%d foreign=REJECTED\n",verified);
 assert(mos_stock_part(&p,live,queen,1,1,2,2)==-1);
 MosWearer stale=live;stale.phase++;
 assert(mos_stock_part(&p,stale,queen,1,1,1,1)==-1);
 assert(mos_stock_part(&p,live,queen,1,0,1,1)==-1);
 int tested=0,slots=0;
 for(size_t i=0;i<sizeof sr_counterparts/sizeof *sr_counterparts;i++){
  const SrCounterpart *pair=sr_counterparts+i;
  for(int reverse=0;reverse<2;reverse++){
   const char *src=reverse?pair->pool:pair->player,*dst=reverse?pair->player:pair->pool;
   for(int j=0;j<SR_ATTACK_GROUP_COUNT;j++){
    int d=sr_attack_group_detail(j);
    int k=sr_counterpart_lengths[reverse?pair->playerLengths:pair->storyLengths][j];
    counts[d]=k;mask[d]=k>31?UINT32_MAX:((UINT32_C(1)<<k)-1);
   }
   for(int j=0;j<SR_ATTACK_GROUP_COUNT;j++){
    int d=sr_attack_group_detail(j);
    if(!sr_counterpart_lengths[reverse?pair->storyLengths:pair->playerLengths][j])continue;
    MosWholeSkill v=mos_stock_skill(live,src,dst,counts,mask,NULL,d,0,8);
    if(v.route!=MOS_PAIRED||v.source||v.set.size>=8)continue;
    int k=v.set.detail;
    for(int coin=0;coin<8;coin++){
     int part=mos_stock_part(&v,live,dst,counts[k],mask[k],coin,coin);
     assert(part>=0&&part<counts[k]&&(mask[k]&(UINT32_C(1)<<part)));
     if(coin==7)assert(part==counts[k]-1);
     slots++;
    }
    tested++;
   }
  }
 }
 assert(tested>0);
 printf("paired_short_group_synthetic=%d slots=%d queen_10312_second_coin=OK\n",tested,slots);
}
static void phase_dialogue_test(void){
 const char *perfect="story_1517_Buffet_PerfectAppearance";
 const char *seg="story_1522_JeanneAppearance";
 assert(!mos_worn_line(live,live,perfect,"OnStartPhase2Produce",NULL).key);
 assert(!mos_worn_line(live,live,perfect,"OnStartPhase2Produce","10SV-067-01").key);
 MosWearerLine intro=mos_worn_line(live,live,perfect,"OnStartPhase2Produce","10SV-067");
 assert(intro.key&&intro.owner==1517&&intro.audio&&intro.bubble);
 assert(mos_delivered(live,perfect,intro,0)==0);
 assert(mos_delivered(live,perfect,intro,MOS_AUDIO)==MOS_AUDIO);
 assert(mos_delivered(live,perfect,intro,MOS_BUBBLE)==MOS_BUBBLE);
 assert(!mos_delivered(live,seg,intro,3));
 MosWearer other=live;other.phase++;
 assert(!mos_delivered(other,perfect,intro,3));
 assert(!mos_worn_line(live,other,perfect,"TryPlay2PhaseVoice","10SV-067-01").key);
 assert(mos_worn_line(other,other,perfect,"TryPlay2PhaseVoice","10SV-067-01").key);
 assert(!mos_worn_line(live,live,seg,"TryPlaySegmentSubtitleVoice",NULL).key);
 assert(mos_worn_line(live,live,seg,"TryPlaySegmentSubtitleVoice","10SV-073").key);
 MosWearerLine subtitle=mos_worn_line(live,live,seg,"TryPlaySegmentSubtitleVoice","10SV-073-01");
 assert(subtitle.key&&subtitle.bubble&&!subtitle.audio);
 assert(!mos_delivered(live,seg,subtitle,MOS_AUDIO));
 assert(mos_delivered(live,seg,subtitle,3)==MOS_BUBBLE);
 assert(!mos_worn_line(live,live,seg,"TryPlaySegmentSubtitleVoice","10SV-07").key);
 const char *form="story_11016_Sinclair_Buffet_PerfectAppearance";
 MosWearerLine support=mos_worn_line(live,live,form,"PlaySupportRequestVoiceByForm","battle_special_11016_11");
 assert(support.key&&support.owner==11016);
 assert(!mos_delivered(live,"11016_Sinclair_BuffetAppearance",support,3));
 assert(!mos_worn_line(live,live,form,"PlaySupportRequestVoiceByForm","battle_special_11016_4_").key);
 puts("phase_dialogue=OK exact_keys=REQUIRED same_owner_foreign_form=REJECTED");
}
static void sequence_test(void){
 assert(sizeof sequences/sizeof *sequences==2);
 for(size_t i=0;i<sizeof sequences/sizeof *sequences;i++){
  const MosSequenceRow *r=sequences+i;
  MosClipEvent s={live,458,r->identity,r->timeline,r->detail,r->part,-1},e=s;
  e.look=r->model;
  MosSpineAsset a={r->digest,NULL,0,r->skeleton};
  int hit=r->detail==8?1183333:583333;
  MosSpineSample v=mos_spine_attack_at(s,e,a,hit);
  assert(v.animation&&!strcmp(v.animation,"skill2_2")&&v.animationId==r->reference);
  assert(v.positionMicros==(r->detail==8?183333:583333)&&v.stopMicros==r->end);
  assert(!mos_spine_attack_at(s,e,a,-1).animation&&!mos_spine_attack_at(s,e,a,r->end).animation);
  assert(mos_spine_attack_at(s,e,a,0).animation);
  assert(!!mos_spine_attack_at(s,e,a,1000000).animation==(r->detail==8));
  MosClipEvent x=e;x.live.wearer++;assert(!mos_spine_attack_at(s,x,a,hit).animation);
  x=e;x.live.phase++;assert(!mos_spine_attack_at(s,x,a,hit).animation);
  x=e;x.live.action++;assert(!mos_spine_attack_at(s,x,a,hit).animation);
  x=e;x.live.appearanceGeneration++;assert(!mos_spine_attack_at(s,x,a,hit).animation);
  x=e;x.playback++;assert(!mos_spine_attack_at(s,x,a,hit).animation);
  x=e;x.part=1-e.part;assert(!mos_spine_attack_at(x,x,a,hit).animation);
  x=e;x.look="story_9572_Yinglong2pAppearance";assert(!mos_spine_attack_at(s,x,a,hit).animation);
  x=e;x.timeline="idle";assert(!mos_spine_attack_at(x,x,a,hit).animation);
  MosSpineAsset b=a;b.phaseId=5;assert(!mos_spine_attack_at(s,e,b,hit).animation);
  b=a;b.skeletonId++;assert(!mos_spine_attack_at(s,e,b,hit).animation);
  b=a;b.bundleSha256="wrong";assert(!mos_spine_attack_at(s,e,b,hit).animation);
 }
 puts("sequence_samples=2 loop_and_stop=OK wrong_part_or_owner=REJECTED");
}
static void spine_test(void){
 int count=0;
 for(size_t i=0;i<sizeof spine_visuals/sizeof *spine_visuals;i++){
  const MosSpineRow *r=spine_visuals+i;
  MosClipEvent s={live,457,r->identity,r->timeline,r->detail,r->part,-1},e=s;
  e.look=r->model;
  MosSpineAsset a={r->digest,r->phaseName,r->phaseId,r->skeletonId};
  MosSpineVisual v=mos_spine_visual(s,e,a);
  assert(v.animation&&!strcmp(v.animation,r->animation)&&v.animationId==r->animationId);
  assert(v.layer==r->layer&&v.durationMicros>0&&v.startMicros==r->startMicros);
  MosSpineAsset b=a;b.phaseId++;assert(!mos_spine_visual(s,e,b).animation);
  b=a;b.phaseName="other";assert(!mos_spine_visual(s,e,b).animation);
  b=a;b.skeletonId++;assert(!mos_spine_visual(s,e,b).animation);
  b=a;b.bundleSha256="wrong";assert(!mos_spine_visual(s,e,b).animation);
  MosClipEvent x=e;x.live.phase++;assert(!mos_spine_visual(s,x,a).animation);
  x=e;x.live.wearer++;assert(!mos_spine_visual(s,x,a).animation);
  x=e;x.playback++;assert(!mos_spine_visual(s,x,a).animation);
  x=e;x.detail++;assert(!mos_spine_visual(s,x,a).animation);
  x=e;x.part++;assert(!mos_spine_visual(s,x,a).animation);
  x=e;x.timeline="Idle";assert(!mos_spine_visual(s,x,a).animation);
  x=e;x.look="story_8505_RedBuddhaAppearance";assert(!mos_spine_visual(s,x,a).animation);
  count++;
 }
 printf("spine_visuals=%d stale_or_foreign=REJECTED\n",count);
}
int main(int argc,char **argv){
 short_pair_test();
 phase_dialogue_test();
 sequence_test();
 spine_test();
 slots();check_voice();linked_test();scene_test();
 if(argc==2&&!strcmp(argv[1],"--catalog"))catalog();
 else if(argc!=1)return 2;
 return 0;
}
