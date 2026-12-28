#include "wearer_stage.h"
#include <assert.h>
#include <stdio.h>
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
typedef struct {const char *model,*digest;int64_t animator,renderer;int begin,count;const char *shared;} MosBodyModel;
typedef struct {int detail,part,start,end,offset,begin,count;int64_t timeline,binding,track,animation;} MosBodyWindow;
typedef struct {int start,end;int64_t sprite;int first,layers;} MosBodyKey;
#include "story_frames.inc"
#define LEN(a) (sizeof(a)/sizeof *(a))
#define LEGACY(v) mos_stage_attack_drawable(&plan,s,56,(v),z,g->names[z],z,count,mask)
static int sharedEdges,nodeEdges,variants,overlaps;
#define NORMAL_NODE(v,p) mos_stage_node_drawable(&plan,s,56,(v),z,g->names[z],z,count,mask,p)
#define BASIC(v) (pose.activeFrame?NODE(v,pose):LEGACY(v))
static int activityEdges;
#define DIRECT(v,a) mos_stage_track_drawable(&plan,s,56,(v),z,g->names[z],z,count,mask,a)
#ifdef BEFORE
#define ACTIVE(v,a) DIRECT(v,a)
#define NODE(v,p) NORMAL_NODE(v,p)
#else
#define COMBINED(v,a,p) mos_stage_active_node_drawable(&plan,s,56,(v),z,g->names[z],z,count,mask,a,p)
#define ACTIVE(v,a) (pose.activeFrame?COMBINED(v,a,pose):DIRECT(v,a))
#define NODE(v,p) (activity.director?COMBINED(v,activity,p):NORMAL_NODE(v,p))
#endif
#define DRAW(v) (activity.director?ACTIVE(v,activity):BASIC(v))
#define DENY(change) do{MosTrackActivity wrong=activity;change;assert(!ACTIVE(o,wrong));}while(0)
#define NO(change) do{MosBodyObservation bad=o; change; if(DRAW(bad))invalid++;neg++;}while(0)
static const struct {const char *model;int64_t sprite;} idle[]={
 {"1135_NLONL_ContemptSpiral_JiahuanAppearance",-9023219148691555917LL},
 {"1325_Index_discipleAppearance",321946839691750775LL},
 {"1347_Index_fatherAppearance",-6485022911864867300LL},
 {"1348_Index_father_Phase2Appearance",7827458543222865253LL},
 {"1355_Index_DiscipleAppearance",-7781713662971074131LL},
 {"8173_MaouHeathclif_RideAppearance",919880462900131971LL},
 {"40501_Meursault_KimSatGatBeforeAppearance",8143148606043244499LL},
 {"8372_Barber_NicoleAppearance",5008773238967235785LL},
 {"1126_BlackHand_Mao_JaroAppearance",7907358626701535994LL},
 {"1133_BlackHand_Mao_JaroAppearance",7907358626701535994LL},
 {"1135_NLONL_ContemptSpiral_JiahuanAppearance",169747655015138374LL},
 {"1137_JiaqiuAppearance",-6664095145167639362LL},
 {"1145_Thumb_LeiHengAppearance",-6503935308687505993LL},
 {"1306_Thumb_DiscipleAppearance",-8638114455660696914LL},
 {"1314_Thumb_FatherAppearance",7981248890625323757LL},
 {"1318_Pinky_DiscipleAppearance",-8624777858521879676LL},
 {"1322_Pinky_Father2pAppearance",2746243314169808143LL},
 {"1322_Pinky_Father2pAppearance",7530874341664397065LL},
 {"1325_Index_Disciple_NormalAppearance",-8684401979335529427LL},
 {"1331_RingFinger_FatherAppearance",7843661050640027214LL},
 {"1353_Pinky_DiscipleAppearance",4525247933057732477LL},
 {"1355_Index_Disciple_NormalAppearance",5039748569882526175LL},
 {"1422_RingFinger_FauvismeDocent_WolfAppearance",-8604868870500083401LL},
 {"1423_RingFinger_FauvismeDocent_Wolf2pAppearance",-2472133413659530972LL},
 {"1495_3F_ScissorsAppearance",-6384076074593998956LL},
 {"1584_PamelyAppearance",-3019383187244882088LL},
 {"400001_JiashichunAppearance",-3185609350887845567LL},
 {"400003_QueenOfHatred",242100299937087759LL},
 {"400005_Jiashichun_CultivationAppearance",-3185609350887845567LL},
 {"400038_LCD_AengduAppearance",-854074140296327120LL},
 {"8099_MiddleFinger_RicardoAppearance",-5346831112089226229LL},
 {"8105_AhabAppearance",8444379220892733350LL},
 {"8164_MaouHeathclif_DeadRabbitsAppearance",-3349339346360168269LL},
 {"8173_MaouHeathclif_Main2Appearance",2882162069655054354LL},
 {"8378_Priest_BossAppearance",2496420366053936874LL},
 {"8381_Dulcinea_BossAppearance",1590259451208899771LL},
 {"8630_DerSchutzeAppearance",-6107645798450582782LL},
 {"90126_Butler_W_1Appearance",-7917116977978798428LL},
 {"90126_Butler_W_1_v1Appearance",-7917116977978798428LL},
 {"90143_TCorp_EliteAppearance",4903620686073287723LL},
 {"90156_BloodfiendHunter_Mob_AAppearance",2717228434353910069LL},
 {"90157_BloodfiendHunter_Mob_BAppearance",7626044060724225623LL},
 {"91016_DeadRabbits_BossAppearance",-4696545194158611628LL},
 {"91018_CyborgFixer_Blood_SwordAppearance",-5858497977013643611LL},
};
static int idlePoses,stalePoses;
static const struct { const char *model;int count;MosBodyLayer layers[64]; } nonattack[]={
 {"1581_YunaAppearance",18,{{-8476966680296891128LL,0LL},{-7321869445983314680LL,0LL},{-6427644421350695672LL,0LL},{-4976623829052367608LL,0LL},{-4886056035627705080LL,0LL},{-4571842832618627832LL,0LL},{-4524250471196467960LL,0LL},{-4446815275298202360LL,0LL},{-3697508914861974264LL,0LL},{-3447574167981990648LL,-7210373917259376672LL},{-1041099664850756344LL,0LL},{-679563064814478072LL,0LL},{-332699087894094584LL,0LL},{1615440039498210568LL,4403004813267412262LL},{2280240488799591688LL,0LL},{3034871454884224264LL,0LL},{6075308760289172744LL,0LL},{7264271952837926152LL,-4324397648794219135LL}}},
 {"1581_YunaAppearance",18,{{-8476966680296891128LL,0LL},{-7321869445983314680LL,0LL},{-6427644421350695672LL,0LL},{-4976623829052367608LL,0LL},{-4886056035627705080LL,0LL},{-4571842832618627832LL,0LL},{-4524250471196467960LL,0LL},{-4446815275298202360LL,0LL},{-3697508914861974264LL,0LL},{-3447574167981990648LL,-4533475058824110201LL},{-1041099664850756344LL,0LL},{-679563064814478072LL,0LL},{-332699087894094584LL,0LL},{1615440039498210568LL,-1702545228731539671LL},{2280240488799591688LL,0LL},{3034871454884224264LL,0LL},{6075308760289172744LL,0LL},{7264271952837926152LL,-6165773558051356720LL}}},
};
static int layered,hidden,phased,splitEdges;
static int total,neg,invalid,passed,unmapped,idleChecks,dynamicChecks;
static int probe(const MosBodyModel *m,int wi){
 const MosBodyWindow *w=story_windows+wi;
 MosWearer wearer={88,7,31,1,9};
 MosStage s={wearer,0,-1,0,"story_"};
 static const struct {const char *identity,*name;} aliases[]={
#include "stock_appearance_aliases.inc"
 };
 strcat(s.identity,m->model);
 for(size_t a=0;a<LEN(aliases);a++)
  if(!strcmp(aliases[a].name,m->model)){
   assert(strlen(aliases[a].identity)<sizeof s.identity);
   strcpy(s.identity,aliases[a].identity);
  }
 s.form=story_slots[wi].form;
 int d=w->detail,count=story_slots[wi].count,counts[128]={0};
 uint32_t masks[128]={0},mask=(1u<<count)-1;
 counts[d]=count;masks[d]=mask;
 for(size_t i=0;i<LEN(player_models);i++){
  const MosPlayerModel *src=player_models+i;
  for(int j=src->offset;j<src->offset+src->count;j++){
   const MosPlayerGroup *g=player_groups+j;
   if(g->count!=count)continue;
   int requested=g->detail;
   if(d<=9&&requested!=d)continue;
   if(d>9&&(requested<7||requested>9))continue;
   int z=w->part;
   MosStageAttack plan=mos_stage_attack(s,src->model,counts,masks,NULL,requested,requested-6,count);
   if(d>9&&(plan.skill.route!=MOS_PAIRED||plan.skill.set.detail!=d))continue;
   MosClipEvent clip={wearer,56,m->model,story_slots[wi].name,d,z,!strcmp(m->model,"1327_MiddleFinger_father_Phase4Appearance")?3:s.form};
   if(!mos_stage_attack_matches(&plan,s,clip,z,g->names[z],z,count,mask))continue;
   for(int k=w->begin;k<w->begin+w->count;k++){
    const MosBodyKey *key=story_keys+k;
    for(int edge=0;edge<2;edge++){
     int t=edge?key->end-1:key->start;
     MosBodyObservation o={clip,m->digest,m->animator,m->renderer,w->timeline,w->binding?w->binding:w->track,w->track,w->animation,
        key->sprite,w->start+t-w->offset,t,w->start,m->animator,NULL,0,m->shared};
     MosTrackActivity activity={wearer,56,story_slots[wi].liveDirector,m->animator,w->timeline,w->track,w->animation,
         o.timelineMicros,1,1,1};
     MosNodePose pose={story_node_frames[k].frame,1,0};
     if(pose.activeFrame)pose.visible=story_node_masks[story_node_frames[k].begin];
     if(key->layers){
      assert(key->layers>1&&key->layers<=64&&key->first+key->layers<=LEN(story_layers));
      o.layers=story_layers+key->first;o.layerCount=key->layers;
      MosBodyLayer observed[64];
      memcpy(observed,o.layers,sizeof(*observed)*o.layerCount);
      NO(bad.layers=NULL);NO(bad.layerCount=0);NO(bad.layerCount--);
      int bodies=0;
      for(int a=0;a<o.layerCount;a++){
       if(a)assert(observed[a-1].renderer<observed[a].renderer);
       if(observed[a].renderer==m->renderer){assert(observed[a].sprite==key->sprite);bodies++;}
       hidden+=!observed[a].sprite;
       observed[a].sprite^=1;NO(bad.layers=observed);observed[a].sprite^=1;
       observed[a].renderer^=1;NO(bad.layers=observed);observed[a].renderer^=1;
      }
      assert(bodies==1);layered++;
      if(!key->sprite){
       int live=0;
       for(int a=0;a<o.layerCount;a++){
        live+=observed[a].sprite!=0;
        observed[a].sprite=0;
       }
       assert(live>=2);
       NO(bad.layers=observed);
       NO(bad.layers=NULL;bad.layerCount=0);
       NO(bad.sprite=123);
       NO(bad.renderer=o.layers[0].renderer==m->renderer?o.layers[1].renderer:o.layers[0].renderer);
       for(size_t p=0;p<LEN(nonattack);p++){
        if(strcmp(nonattack[p].model,m->model))continue;
        assert(o.layerCount==nonattack[p].count);
        for(int a=0;a<o.layerCount;a++)assert(o.layers[a].renderer==nonattack[p].layers[a].renderer);
        NO(bad.layers=nonattack[p].layers);idlePoses++;
       }
       if(pose.activeFrame){
        nodeEdges++;
#ifndef BEFORE
        assert(!LEGACY(o));
        for(int v=0;v<story_node_frames[k].count;v++){
         MosNodePose alternative=pose;
         alternative.visible=story_node_masks[story_node_frames[k].begin+v];
         assert(NODE(o,alternative));variants++;
        }
        int full=0;
        for(int v=0;v<story_node_frames[k].count;v++)
         full|=story_node_masks[story_node_frames[k].begin+v]==story_node_frames[k].body;
        if(!full){
         MosNodePose both=pose;both.visible=story_node_frames[k].body;
         assert(!NODE(o,both));overlaps++;
        }
        MosNodePose wrong=pose;
        wrong.activeFrame++;assert(!NODE(o,wrong));
        wrong=pose;wrong.activeCount=2;assert(!NODE(o,wrong));
        wrong.activeCount=0;assert(!NODE(o,wrong));
        wrong=pose;wrong.visible=0;assert(!NODE(o,wrong));
        wrong.visible=pose.visible&(~pose.visible+1);assert(!NODE(o,wrong));
        wrong.visible=UINT64_MAX;assert(!NODE(o,wrong));
        if(k>w->begin&&story_node_frames[k-1].frame!=pose.activeFrame){
         wrong=pose;wrong.activeFrame=story_node_frames[k-1].frame;assert(!NODE(o,wrong));
         NO(bad.layers=story_layers+story_keys[k-1].first;bad.layerCount=story_keys[k-1].layers);
        }
#endif
       }else if(k>w->begin&&story_keys[k-1].first!=key->first){
        assert(story_keys[k-1].layers==key->layers);
        NO(bad.layers=story_layers+story_keys[k-1].first);stalePoses++;
       }
       splitEdges++;
      }else{NO(bad.sprite=0);}
     }
     if(!key->layers){NO(bad.sprite=0);}
     if(!pose.activeFrame)assert(!NODE(o,pose));
     if(activity.director){
      assert(!LEGACY(o));
      if(pose.activeFrame){
       assert(!NORMAL_NODE(o,pose));assert(!DIRECT(o,activity));
      }
      DENY(wrong.director++);DENY(wrong.animator++);DENY(wrong.track++);
      DENY(wrong.timeline++);DENY(wrong.animation++);DENY(wrong.timelineMicros++);
      DENY(wrong.owner.wearer++);DENY(wrong.owner.appearanceGeneration++);DENY(wrong.owner.action++);
      DENY(wrong.owner.phase++);DENY(wrong.playback++);
      DENY(wrong.playing=0);DENY(wrong.activeAndEnabled=0);DENY(wrong.outputs=2);DENY(wrong.outputs=0);
      activityEdges++;
     }else{assert(!ACTIVE(o,activity));}
     if(*m->shared){
      NO(bad.sharedDigest=NULL);NO(bad.sharedDigest="");NO(bad.sharedDigest=m->digest);
      NO(bad.sharedDigest="changed");sharedEdges++;
     }else{NO(bad.sharedDigest=m->digest);}
     total++;passed+=!!DRAW(o);
     if(s.form){
      assert(s.form==2 && clip.displayedRank==s.form);
      phased++;
      for(int other=0;other<2;other++){
       MosStage old=s;
       MosStageAttack prior=plan;
       s.form=other;
       NO(bad.clip.displayedRank=other);
       plan=mos_stage_attack(s,src->model,counts,masks,NULL,requested,requested-6,count);
   if(d>9&&(plan.skill.route!=MOS_PAIRED||plan.skill.set.detail!=d))continue;
       MosClipEvent wrong=clip;wrong.displayedRank=other;
       assert(mos_stage_attack_matches(&plan,s,wrong,z,g->names[z],z,count,mask));
       NO(bad.clip.displayedRank=other);
       plan=prior;s=old;
      }
     }
     if(!w->binding){
      NO(bad.boundAnimator=0);NO(bad.binding=0);NO(bad.track=0);
      NO(bad.track=0;bad.binding=0;bad.boundAnimator=0);
      NO(bad.binding++;bad.track++);
      NO(bad.boundAnimator++;bad.animator++);
      dynamicChecks++;
     }
     for(size_t q=0;q<LEN(idle);q++)if(!strcmp(idle[q].model,m->model)){
      NO(bad.sprite=idle[q].sprite);idleChecks++;
     }
     NO(bad.clip.timeline="Other_Idle_Timeline");NO(bad.digest="changed");
     NO(bad.sprite++);NO(bad.boundAnimator++);NO(bad.renderer++);NO(bad.binding++);
     NO(bad.clip.live.wearer++);NO(bad.clip.playback++);NO(bad.clip.live.phase++);
     NO(bad.clip.displayedRank=-1);
     NO(bad.clip.displayedRank=clip.displayedRank?0:3);
     NO(bad.clip.displayedRank++);NO(bad.clip.live.appearanceGeneration++);
     NO(bad.clip.detail++);NO(bad.clip.part++);NO(bad.clip.look="Other");
     NO(bad.timeline++);NO(bad.track++);NO(bad.animation++);NO(bad.clipStartMicros++);
     NO(bad.timelineMicros++);NO(bad.clipMicros++);NO(bad.layerCount=1);
     NO(bad.timelineMicros=w->end;bad.clipMicros=w->end-w->start+w->offset);
     if(key->start>w->offset&&(k==w->begin||story_keys[k-1].end<key->start))
      NO(bad.clipMicros=key->start-1;bad.timelineMicros=w->start+bad.clipMicros-w->offset);
     if(k+1==w->begin+w->count||story_keys[k+1].start>key->end)
      NO(bad.clipMicros=key->end;bad.timelineMicros=w->start+bad.clipMicros-w->offset);
     int saved=plan.skill.originGroup;plan.skill.originGroup=0;NO((void)0);plan.skill.originGroup=saved;
    }
   }
   return 1;
  }
 }
 return 0;
}
int main(void){
 for(size_t i=0;i<LEN(story_models);i++){
  const MosBodyModel *m=story_models+i;
  int old=passed;assert(strlen(m->model)+7<=sizeof ((MosStage *)0)->identity);
  for(int j=m->begin;j<m->begin+m->count;j++)if(!probe(m,j)){
   printf("no_route %s %d/%d\n",m->model,story_windows[j].detail,story_windows[j].part);
   unmapped++;
  }
  printf("%s matched_edges=%d\n",m->model,passed-old);
 }
 printf("targets=%zu windows=%zu missing=%d edges=%d matched=%d negative=%d invalid=%d\n",
        LEN(story_models),LEN(story_windows),unmapped,total,passed,neg,invalid);
 printf("idle_evade_poses=%d stale_poses=%d\n",idlePoses,stalePoses);assert(idlePoses&&stalePoses);
 printf("variants=%d conflicts=%d\n",variants,overlaps);
 printf("shared_edges=%d\n",sharedEdges);assert(sharedEdges);
 printf("node_edges=%d\n",nodeEdges);assert(nodeEdges);
 printf("parts_only_edges=%d\n",splitEdges);assert(splitEdges);
 printf("phase_edges=%d\n",phased);assert(phased);
 printf("actual_idle_rejected=%d\n",idleChecks);assert(idleChecks>0);printf("conditional_edges=%d\n",dynamicChecks);
 printf("layered_edges=%d empty_layers=%d\n",layered,hidden);assert(layered&&hidden);
#ifdef BEFORE
 return !total||passed!=7682||invalid;
#else
 printf("activity_edges=%d\n",activityEdges);assert(activityEdges);
 return !total||total!=passed||invalid||unmapped;
#endif
}
