#include <stdio.h>
#include <string.h>
#include "wearer_policy.h"
#include "wearer_stage.h"
#include "wearer_routes.h"
#include "wearer_routes.inc"
#include "wearer_skills.inc"
#include "playback_policy.h"
#include "chapter_nine_playback.h"
#include "chapter_forms.h"
#include "appearance_voice_catalog.h"
typedef struct {
 unsigned parent;
 const char *appearance;
 int detail,part;
 const char *timeline,*key;
} SrChapterCue;
#include "chapter_cues.inc"
#define COUNT(a) (sizeof(a)/sizeof(*(a)))
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL row=%d line=%d %s\n",row,__LINE__,#x);return 1;}}while(0)

static int check_stages(const char *name,MosWearer w){
 static SrSgConfig cfg;
 static unsigned char bytes[16+SR_SG_MAX*(64+sizeof(SrSgGroup))];
 int row=-1,shown=0,changes=0,lines=0,transitions=0,skills=0,parts=0,moved=0;
 int seen[COUNT(mos_bound_skills)]={0};
 int checked[COUNT(mos_roles)]={0},uses[5]={0},roles[5]={0},extra=0;
 int awakened=0,castoff=0,duplicateSlots=0,endHolds=0,normalThird=0;
 FILE *file=fopen(name,"rb");CHECK(file);
 size_t size=fread(bytes,1,sizeof bytes,file);
 CHECK(feof(file)&&!ferror(file));fclose(file);
 CHECK(sr_sg_parse(&cfg,bytes,size)&&cfg.count==18);
 for(row=0;row<(int)cfg.count;row++){
  SrSgGroup *g=&cfg.group[row];
  for(int i=0;i<(int)g->count;i++){
   SrSgStage *present=&g->stage[i];
   SrSgStatus s={0};
   MosStage stage=mos_presented_stage(w,g,&s,present->identity,present->form,-1);
   CHECK(stage.presented==i&&stage.pending==(g->count>1?-1:0));
   for(size_t k=0;k<COUNT(mos_roles);k++){
    const MosSkillRoleRow *r=mos_roles+k;
    if(strcmp(r->pool,stage.identity))continue;
    MosSkillRequest q={r->source,r->skill,0,r->detail,r->coins,r->role};
    MosPerformance plan=mos_performance(stage,q);
    if(!checked[k]++){uses[plan.use]++;roles[q.role]++;}
    q.role=r->role==MOS_ATTACK?MOS_COUNTER:MOS_ATTACK;
    CHECK(!mos_performance(stage,q).row);
    q.role=r->role;q.variant=1;
    CHECK(!mos_performance(stage,q).row);
    if(r->skill==1061406||r->skill==1061405){
     CHECK(plan.use==MOS_ROUTE_KEEP);continue;
    }
    if(r->skill==1011505){
     CHECK(plan.use==MOS_ROUTE_SLOT&&r->target==9&&r->coins==9&&r->targets==3);
     CHECK(!strcmp(r->worn[2],"Index_father_S3_Timeline_3"));
    }
    CHECK(plan.row&&plan.use==r->use);
    if(r->role==MOS_GUARD||r->role==MOS_EVADE){
     CHECK(plan.use==MOS_ROUTE_NATIVE_DEFENSE);
     CHECK(!mos_pick_visual(&plan,stage,0,"Unit_S2_Timeline_1",1,1).timeline);
     continue;
    }
    const MosBoundSkill *b=plan.bound.binding;
    int count=b?b->count:r->targets,n=b?b->count:r->count;
    int prior=-1;
    for(int p=0;p<n;p++){
     const char *src=b?b->original[p]:r->original[p];
     MosVisualSlot picked=mos_pick_visual(&plan,stage,p,src,count,UINT32_MAX);
     if(r->skill==1031406&&r->use==MOS_ROUTE_FIT){
      CHECK(n==3&&count==2);
      if(p==2){
       CHECK(!strcmp(src,"Donquixote_Index_Disciple_Awaken_S2_Timeline_1 3"));
       CHECK(!mos_generic_attack(src)&&!picked.timeline&&picked.part<0&&prior==1);
       MosClipEvent hold={w,74,stage.identity,r->worn[1],r->target,1,-1};
       CHECK(!mos_visual_matches(&plan,stage,p,src,count,UINT32_MAX,hold));
       endHolds++;continue;
      }
      CHECK(picked.part==p);
     }
     if(r->skill==1031406&&r->use==MOS_ROUTE_SLOT&&p==2){
      CHECK(n==3&&count==3&&picked.part==2);normalThird++;
     }
     CHECK(picked.timeline&&picked.detail==r->target&&picked.part>=prior&&picked.part>=0&&picked.part<count);
     CHECK(p!=0||picked.part==0);
     CHECK(p!=n-1||picked.part==count-1);
     prior=picked.part;
     MosClipEvent e={w,73,stage.identity,picked.timeline,picked.detail,picked.part,-1};
     CHECK(mos_visual_matches(&plan,stage,p,src,count,UINT32_MAX,e));
     e.timeline="Unit_Idle_Timeline";
     CHECK(!mos_visual_matches(&plan,stage,p,src,count,UINT32_MAX,e));
     CHECK(!mos_pick_visual(&plan,stage,p,src,count,0).timeline);
     CHECK(!mos_pick_visual(&plan,stage,p,"Wrong_S1",count,UINT32_MAX).timeline);
     MosStage stale=stage;stale.live.action++;
     CHECK(!mos_pick_visual(&plan,stale,p,src,count,UINT32_MAX).timeline);
     if(!b)extra++;
    }
   }
   if(!strcmp(cfg.id[row],"ch9_10314")||!strcmp(cfg.id[row],"ch9_10314_alt")){
    const char *base="10314_Donquixote_Index_DiscipleAppearance";
    const char *alt="10314_Donquixote_Index_Disciple_AwakenAppearance";
    CHECK(!mos_skill_binding(stage,base,1031407,0,9,4).binding);
    MosBoundAction third=mos_skill_binding(stage,alt,1031407,0,9,4);
    if(i==1){
     CHECK(third.binding&&third.binding->count==4&&third.binding->target==9);
     CHECK(!strcmp(third.binding->worn[3],"Index_Disciple_S3_Timeline_5"));
     CHECK(!mos_skill_binding(stage,alt,1031401,0,7,2).binding);
     awakened++;
    }else{
     CHECK(!third.binding);
     if(!strcmp(cfg.id[row],"ch9_10314_alt")){
      MosBoundAction first=mos_skill_binding(stage,base,1031401,0,7,2);
      CHECK(first.binding&&first.binding->count==2&&!strcmp(first.binding->worn[0],first.binding->worn[1]));
      duplicateSlots++;
     }
    }
   }
   if(!strcmp(cfg.id[row],"ch9_10215")&&i==1){
    CHECK(!mos_skill_binding(stage,"10215_Faust_Ring_DiscipleAppearance",1021509,0,10,2).binding);
    MosBoundAction fourth=mos_skill_binding(stage,"10215_Faust_Ring_Disciple_CastOffAppearance",1021509,0,10,2);
    CHECK(fourth.binding&&fourth.binding->target==12&&fourth.binding->count==2);
    castoff++;
   }
   CHECK(mos_presented_stage(w,g,&s,"story_unknown",0,i).presented<0);
   shown++;
   for(int j=0;j<(int)g->count;j++){
    s.chapterValid=1;s.chapterPhase=j;s.nativeValid=1;s.nativeStage=j>0;
    stage=mos_presented_stage(w,g,&s,present->identity,present->form,i);
    CHECK(stage.presented==i&&stage.pending==j);
    if(i!=j)changes++;
   }
   for(size_t j=0;j<COUNT(mos_bound_skills);j++){
    const MosBoundSkill *b=&mos_bound_skills[j];
    if(strcmp(b->pool,stage.identity))continue;
    MosBoundAction a=mos_skill_binding(stage,b->source,b->skill,b->variant,b->detail,b->coins);
    if(b->skill==1061405){CHECK(!a.binding);continue;}
    CHECK(a.binding&&a.binding->donor==b->donor&&a.binding->target==b->target);
    CHECK(!mos_skill_binding(stage,b->source,b->skill,999,b->detail,b->coins).binding);
    CHECK(!mos_skill_binding(stage,"other",b->skill,b->variant,b->detail,b->coins).binding);
    if(!seen[j]++){skills++;moved+=b->target!=b->detail;}
    for(int k=0;k<b->count;k++){
     const char *src=b->original[k],*dst=b->worn[k];
     MosClipEvent clip={w,99,stage.identity,dst,b->target,k,-1};
     CHECK(mos_attack_matches(NULL,&a,&stage,clip,k,src,k,b->count,UINT32_MAX));
     clip.detail++;
     CHECK(!mos_attack_matches(NULL,&a,&stage,clip,k,src,k,b->count,UINT32_MAX));
     CHECK(mos_bound_part(a,stage,k,src,b->count,UINT32_MAX,dst)==k);
     CHECK(mos_bound_part(a,stage,k,src,b->count,0,dst)<0);
     CHECK(mos_bound_part(a,stage,k,src,b->count,UINT32_MAX,"Unit_Idle_Timeline")<0);
     CHECK(mos_bound_part(a,stage,k,src,b->count,UINT32_MAX,"Other_S1_Timeline_1")<0);
     MosStage changed=stage;changed.live.action++;
     CHECK(mos_bound_part(a,changed,k,src,b->count,UINT32_MAX,dst)<0);
     changed=stage;changed.form++;
     CHECK(mos_bound_part(a,changed,k,src,b->count,UINT32_MAX,dst)<0);
     parts++;
    }
   }
   for(size_t j=0;j<COUNT(sr_chapter_cues);j++){
    const SrChapterCue *cue=&sr_chapter_cues[j];
    if(strcmp(cue->appearance,stage.identity+6))continue;
    MosClipEvent e={w,7,cue->appearance,cue->timeline,cue->detail,cue->part,-1};
    if(!strcmp(cue->appearance,"1327_MiddleFinger_fatherAppearance")&&
       cue->detail==12&&cue->part==3&&stage.form==0){
     CHECK(!mos_stage_line(w,stage,e,cue->key).key);
     continue;
    }
    const char *key=cue->key;
    if(!strcmp(key,"9SV-BAT3-06_1"))key=sr_matthias_unseal_cue(stage.form);
    MosWearerLine line=mos_stage_line(w,stage,e,key);
    CHECK(line.key&&!strcmp(line.key,key)&&mos_stage_delivered(stage,e,line,3));
    if(g->count>1){
     int next=(i+1)%g->count;
     SrSgStage *p=&g->stage[next];
     MosStage changed=mos_presented_stage(w,g,&s,p->identity,p->form,i);
     CHECK(!mos_stage_delivered(changed,e,line,3));
    }
    lines++;
   }
   if(strcmp(cfg.id[row],"ch9_11115")||i==3)continue;
   for(int part=0;part<4;part++){
    char asset[96];
    if(!i&&part==3)strcpy(asset,"MiddleFinger_father_Phase1_S4_Timeline_3");
    else snprintf(asset,sizeof asset,"MiddleFinger_father_Phase1_S6_Timeline_%d",part+1);
    MosTransition t=mos_stock_transition(w,stage,"11115",1111508,14,part,asset);
    CHECK(t.asset&&t.clips&&!strcmp(t.asset,asset));
    CHECK(t.detail==(!i&&part==3?10:12)&&t.part==(!i&&part==3?2:part));
    CHECK(!mos_stock_transition(w,stage,"11115",1111508,14,part,"Idle").asset);
    CHECK(!mos_stock_transition(w,stage,"11115",1111507,14,part,asset).asset);
    CHECK(!mos_stock_transition(w,stage,"10115",1111508,14,part,asset).asset);
    transitions++;
   }
  }
 }
 CHECK(transitions==12&&shown==33&&changes>0&&lines>0);
 CHECK(skills==41&&skills+1==(int)COUNT(mos_bound_skills));
 printf("role_counts attack=%d counter=%d guard=%d evade=%d\n",roles[1],roles[2],roles[3],roles[4]);
 printf("plans keep=%d defense=%d bound=%d slot=%d fit=%d new_part_cases=%d\n",uses[0],uses[1],uses[2],uses[3],uses[4],extra);
 CHECK(roles[1]==52&&roles[2]==3&&roles[3]==5&&roles[4]==5);
 CHECK(uses[0]==2&&uses[1]==10&&uses[2]==41&&uses[3]==5&&uses[4]==7);
 CHECK(awakened==2&&castoff==1&&duplicateSlots==1);
 CHECK(endHolds==2&&normalThird==2);
 printf("awakened_end_holds_rejected=%d normal_third_strikes_preserved=%d\n",endHolds,normalThird);
 printf("awakening_variants=%d castoff=%d shared_clip_distinct_slots=%d wrong_form=REJECTED\n",awakened,castoff,duplicateSlots);
 printf("skill_bindings=%d remapped_groups=%d presented_part_checks=%d\n",skills,moved,parts);
 printf("workbench_groups=%u stages=%d directed_switches=%d staged_cues=%d sword_motion_parts=%d\n",cfg.count,shown,changes,lines,transitions);
 return 0;
}
static int check_body(MosWearer w){
 static const struct {const char *model,*identity;int detail,count;uint32_t mask;} rules[]={
#include "wearer_masks.inc"
 };
 int row=-1,checks=0,reused=0,declined=0;
 for(row=0;row<(int)COUNT(rules);row++){
  int d=rules[row].detail,n=rules[row].count;
  uint32_t all=n==32?UINT32_MAX:(UINT32_C(1)<<n)-1;
  uint32_t good=rules[row].mask;
  CHECK(good!=all);
  for(int id=101;id<=112;id++){
   char src[16];snprintf(src,sizeof src,"%d01",id);
   for(int alias=0;alias<2;alias++){
    const char *target=alias?rules[row].identity:rules[row].model;
    int counts[128]={0};uint32_t live[128]={0};
    counts[d]=n; live[d]=all;
    MosWholeSkill a=mos_stock_skill(w,src,target,counts,live,NULL,d,0,4);
    if(good){
     CHECK(a.route==MOS_GENERIC&&a.set.mask==good);
     for(int coin=0;coin<4;coin++){
      int part=mos_stock_part(&a,w,target,n,all,coin,coin);
      CHECK(part>=0&&part<n&&(good&(UINT32_C(1)<<part)));
      reused++;
     }
     MosWearer next=w; next.phase++;
     CHECK(mos_stock_part(&a,next,target,n,all,0,0)<0);
     CHECK(mos_stock_part(&a,w,target,n,all,0,4)<0);
     CHECK(mos_stock_part(&a,w,target,n,all&~good,0,0)<0);
     CHECK(mos_stock_part(&a,w,target,n+1,all,0,0)<0);
    }else{
     CHECK(!a.set.size&&a.route==MOS_UNAVAILABLE);
     declined++;
    }
    live[d]=all&~good;
    for(size_t j=0;j<COUNT(rules);j++){
     if(!strcmp(rules[j].model,rules[row].model)&&!rules[j].mask){
      counts[rules[j].detail]=rules[j].count;
      live[rules[j].detail]=UINT32_MAX;
     }
    }
    CHECK(!mos_stock_skill(w,src,target,counts,live,NULL,d,0,4).set.size);
    /* Synthetic spare for this fallback test, not an asset of the model. */
    int other=34;
    counts[other]=1;live[other]=1;
    if(!strcmp(rules[row].identity,"10715")){
     /* A known player cannot borrow a fabricated group. Retry with its
        actual S1 group to exercise the same fallback and stale count. */
     CHECK(!mos_stock_skill(w,src,target,counts,live,NULL,d,0,4).set.size);
     other=7;counts[other]=3;live[other]=7;
    }
    a=mos_stock_skill(w,src,target,counts,live,NULL,d,0,4);
    CHECK(a.route==MOS_GENERIC&&a.set.detail==other);
    counts[d]++;live[d]=UINT32_MAX;
    a=mos_stock_skill(w,src,target,counts,live,NULL,d,0,4);
    CHECK(a.set.detail==other);
    checks++;
   }
  }
 }
 printf("body_groups=%zu source_alias_cases=%d valid_coin_slots=%d original_if_empty=%d\n",COUNT(rules),checks,reused,declined);
 return 0;
}
int main(int argc,char **argv){
 MosWearer w={51,222,8,4,113},old=w;old.phase--;
 int row,remaps=0,direct=0,ambiguous=0,audios=0,bubbles=0;
 row=-1;
 CHECK(check_body(w)==0);
 MosWearerLine aliasOnly=mos_worn_line(w,w,"story_1079","OnEndBehaviour_View",NULL);
 CHECK(aliasOnly.key&&!strcmp(aliasOnly.key,"7SV-BV-012"));
 CHECK(mos_delivered(w,"story_1079",aliasOnly,3)&&!mos_delivered(w,"1079",aliasOnly,3));
 CHECK(mos_worn_line(w,w,"story_1079","OnRoundStart_View","7SV-BV-010").key);
 int genericCounts[128]={0}; uint32_t valid[128]={0};
 genericCounts[8]=3;valid[8]=6;
 MosWholeSkill ordinary=mos_stock_skill(w,"10101","story_1306_Thumb_DiscipleAppearance",
                                        genericCounts,valid,NULL,8,2,2);
 MosClipEvent now={w,81,"1306_Thumb_DiscipleAppearance","Thumb_Disciple_S2_Timeline_2",8,1,-1};
 CHECK(!mos_attack_matches(&ordinary,NULL,NULL,now,0,"Source_S2_Timeline_1",0,3,6));
 now.timeline="Thumb_Disciple_S2_Timeline_2_1";
 CHECK(mos_attack_matches(&ordinary,NULL,NULL,now,0,"Source_S2_Timeline_1",0,3,6));
 CHECK(!mos_attack_matches(&ordinary,NULL,NULL,now,0,"Source_S2_Timeline_1",0,3,7));
 CHECK(!mos_attack_matches(&ordinary,NULL,NULL,now,0,"Source_S2_Timeline_1",0,4,6));
 now.look="1314_Thumb_FatherAppearance";
 CHECK(!mos_attack_matches(&ordinary,NULL,NULL,now,0,"Source_S2_Timeline_1",0,3,6));
 now.look="1306_Thumb_DiscipleAppearance";
 const char *badAssets[]={"Unit_Default","Unit_STANDBY2","unit_Wait_01","unit_Idle01",
                          "Unit_Stand","Unit_Reload_Timeline_2","Unit_Buff_Timeline","Unit_S1_Timeline_Ready",NULL};
 for(size_t i=0;i<COUNT(badAssets);i++){
  now.timeline=badAssets[i];
  CHECK(!mos_attack_matches(&ordinary,NULL,NULL,now,0,"Source_S2_Timeline_1",0,3,6));
 }
 CHECK(mos_generic_attack("WalkingPearl_S1_Timeline")&&mos_generic_attack("Crab_Hit_S1_Timeline_1"));
 printf("live_asset_policy=PASS invalid_assets=%u stale_mask_count_model=REJECTED\n",(unsigned)COUNT(badAssets));
 for(row=0;row<(int)COUNT(sr_chapter_clips);row++){
  const SrChapterClip *c=&sr_chapter_clips[row];
  int counts[128]={0},d=c->targetDetail;
  uint32_t attacks[128]={0};
  counts[7]=1;attacks[7]=1;
  counts[d]=c->expectedCount;
  uint32_t mask=attacks[d]=(1u<<counts[d])-1;
  char target[192],id[6]={0};
  snprintf(target,sizeof target,"story_%s",c->target);
  memcpy(id,c->source,5);
  for(int i=0;i<2;i++){
   const char *src=i?id:c->source;
   MosWholeSkill a=mos_stock_skill(w,src,target,counts,attacks,NULL,c->sourceDetail,1,3);
   CHECK(a.route==MOS_PAIRED&&a.set.detail==d&&a.model[0]&&a.source);
   int order=(c->targetIndex+1)%counts[d];
   CHECK(mos_stock_part(&a,w,target,counts[d],mask,c->sourceIndex,order)==c->targetIndex);
   CHECK(mos_stock_part(&a,w,c->target,counts[d],mask,c->sourceIndex,order)==c->targetIndex);
   CHECK(mos_stock_part(&a,w,target,counts[d],mask&~(1u<<c->targetIndex),c->sourceIndex,order)==-1);
   CHECK(mos_stock_part(&a,w,target,counts[d]+1,mask,c->sourceIndex,order)==-1);
   CHECK(mos_stock_part(&a,w,target,counts[d],mask,100,order)==-1);
   CHECK(mos_stock_part(&a,w,"story_other",counts[d],mask,c->sourceIndex,order)==-1);
   CHECK(mos_stock_part(&a,old,target,counts[d],mask,c->sourceIndex,order)==-1);
  }
  counts[d]--;
  CHECK(mos_stock_skill(w,c->source,target,counts,attacks,NULL,c->sourceDetail,1,3).route==MOS_AUTHORED_ONLY);
  remaps+=d!=c->sourceDetail;
 }
 printf("archive_exact_parts=%d different_detail=%d source_names_and_short_ids=PASS\n",row,remaps);
 for(row=0;row<(int)COUNT(sr_chapter_cues);row++){
  const SrChapterCue *c=&sr_chapter_cues[row];
  char alias[200];
  snprintf(alias,sizeof alias,"story_%s",c->appearance);
  MosClipEvent e={w,82,alias,c->timeline,c->detail,c->part,0};
  if(!strcmp(c->appearance,"1327_MiddleFinger_fatherAppearance")&&c->detail==12&&c->part==3){
   CHECK(!mos_timeline_line(w,e,c->key).key);
   e.displayedRank=1;
  }
  MosWearerLine v=mos_timeline_line(w,e,c->key);
  CHECK(v.key&&!strcmp(v.key,c->key)&&v.model&&!strcmp(v.model,c->appearance));
  CHECK(v.owner==sr_voice_catalog_owner(alias)&&v.subject.wearer==222);
  int k=sr_voice_member_index(v.owner,c->key);
  CHECK(k>=0&&v.audio==sr_voice_labels[k].audio&&v.bubble==sr_voice_labels[k].bubble);
  audios+=v.audio;bubbles+=v.bubble;
  int n=0;
  for(size_t i=0;i<COUNT(sr_chapter_cues);i++){
   const SrChapterCue *other=&sr_chapter_cues[i];
   n+=c->part==other->part&&c->detail==other->detail&&!strcmp(c->appearance,other->appearance)&&
      !strcmp(c->timeline,other->timeline);
  }
  MosWearerLine automatic=mos_timeline_line(w,e,NULL);
  if(n==1){CHECK(automatic.key&&!strcmp(automatic.key,v.key));direct++;}
  else{CHECK(!automatic.key);ambiguous++;}
  CHECK(!mos_timeline_line(w,e,"invalid").key&&!mos_timeline_line(old,e,c->key).key);
  CHECK(!mos_delivered(w,e.look,v,3));
  CHECK(!mos_timeline_delivered(e,v,0));
  CHECK(mos_timeline_delivered(e,v,1)==v.audio);
  CHECK(mos_timeline_delivered(e,v,2)==2*v.bubble);
  MosClipEvent bad=e; bad.playback++;
  CHECK(!mos_timeline_delivered(bad,v,3));
  bad=e;bad.live.wearer++;CHECK(!mos_timeline_delivered(bad,v,3));
  bad=e;bad.live.appearanceGeneration++;CHECK(!mos_timeline_delivered(bad,v,3));
  bad=e;bad.part++;CHECK(!mos_timeline_delivered(bad,v,3));
  bad=e;bad.timeline="Idle";CHECK(!mos_timeline_line(w,bad,c->key).key&&!mos_timeline_delivered(bad,v,3));
  bad=e;bad.live.action=0;CHECK(!mos_timeline_line(bad.live,bad,c->key).key);
  bad=e;bad.playback=0;CHECK(!mos_timeline_line(w,bad,c->key).key);
 }
 CHECK(row==368&&direct+ambiguous==row);
 printf("cue_rows=%d single_branch_rows=%d explicit_branch_rows=%d audio_rows=%d bubble_rows=%d\n",row,direct,ambiguous,audios,bubbles);
 const char *sword="1327_MiddleFinger_fatherAppearance",*last="story_1327_MiddleFinger_father_Phase4Appearance";
 CHECK(sr_voice_catalog_owner(sword)==1327&&sr_voice_catalog_owner(last)==1327);
 for(row=0;row<3;row++){
  MosClipEvent e={w,7,sword,"MiddleFinger_father_Phase1_S6_Timeline_1",12,0,row};
  MosWearerLine v=mos_timeline_line(w,e,NULL);
  CHECK(v.key&&!strcmp(v.key,sr_matthias_unseal_cue(row))&&mos_timeline_delivered(e,v,3)==3);
  CHECK(!mos_timeline_line(w,e,sr_matthias_unseal_cue((row+1)%3)).key);
  e.look=last; CHECK(!mos_timeline_delivered(e,v,3)&&!mos_timeline_line(w,e,NULL).key);
  e.look=sword;e.displayedRank=-1;CHECK(!mos_timeline_line(w,e,NULL).key&&!mos_timeline_delivered(e,v,3));
  e.displayedRank=3;CHECK(!mos_timeline_line(w,e,NULL).key);
 }
 printf("unseal_outgoing_ranks=3 late_confirmation=REJECTED same_owner_different_model=REJECTED\n");
 CHECK(argc==2);
 return check_stages(argv[1],w);
}
