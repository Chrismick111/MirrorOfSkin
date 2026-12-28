/* Stock data in a deterministic offline host. No renderer, audio or retail claims. */
#define main stock_player_tests
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
#include "story_frames.inc"
typedef struct {const char *identity;int index,form,count[3];uint32_t valid[3];} StoryCase;
static const StoryCase cases[]={
 {"story_1079",0,0,{2,2,1},{3,3,1}},
 {"story_1126_BlackHand_Mao_JaroAppearance",1,0,{1,1,2},{1,1,3}},
 {"story_1133_BlackHand_Mao_JaroAppearance",2,0,{1,1,2},{1,1,3}},
 {"story_1135_NLONL_ContemptSpiral_JiahuanAppearance",3,0,{2,2,3},{3,3,7}},
 {"story_1136_NLONL_DerSchutze_GuboAppearance",4,0,{1,1,2},{1,1,3}},
 {"story_1137_JiaqiuAppearance",5,0,{2,2,2},{3,3,3}},
 {"story_1145_Thumb_LeiHengAppearance",6,0,{2,3,3},{3,7,7}},
 {"story_1223_KnightOfDespairAppearance",7,0,{3,3,4},{5,7,9}},
 {"story_1306_Thumb_DiscipleAppearance",8,0,{2,3,3},{3,6,7}},
 {"story_1314_Thumb_FatherAppearance",9,0,{2,2,2},{3,3,3}},
 {"story_1318_Pinky_DiscipleAppearance",10,0,{0,0,2},{0,0,3}},
 {"story_1319_RingFinger_DiscipleAppearance",11,0,{2,2,3},{3,3,7}},
 {"story_1322_Pinky_Father2pAppearance",12,0,{2,3,1},{3,7,1}},
 {"story_1322_Pinky_FatherAppearance",13,0,{2,3,1},{3,7,1}},
 {"story_1325_Index_Disciple_NormalAppearance",14,0,{2,3,2},{3,7,3}},
 {"story_1325_Index_discipleAppearance",15,0,{3,2,4},{7,1,15}},
 {"story_1327_MiddleFinger_fatherAppearance",16,2,{2,2,4},{3,3,15}},
 {"story_1327_MiddleFinger_father_Phase4Appearance",17,0,{2,5,5},{3,31,31}},
 {"story_1328_MiddleFinger_discipleAppearance",18,0,{3,5,2},{7,31,3}},
 {"story_1331_RingFinger_FatherAppearance",19,0,{1,2,2},{1,3,3}},
 {"story_1336_RingFinger_Disciple_CastoffAppearance",20,0,{2,2,3},{3,3,7}},
 {"story_1347_Index_fatherAppearance",21,0,{3,3,3},{7,7,7}},
 {"story_1348_Index_father_Phase2Appearance",22,0,{3,3,3},{7,7,7}},
 {"story_1353_Pinky_DiscipleAppearance",23,0,{0,0,2},{0,0,3}},
 {"story_1354_RingFinger_DiscipleAppearance",24,0,{2,2,3},{3,3,7}},
 {"story_1355_Index_DiscipleAppearance",25,0,{3,2,4},{7,1,15}},
 {"story_1355_Index_Disciple_NormalAppearance",26,0,{2,3,2},{3,7,3}},
 {"story_1422_RingFinger_FauvismeDocent_WolfAppearance",27,0,{2,2,3},{3,3,7}},
 {"story_1423_RingFinger_FauvismeDocent_Wolf2pAppearance",28,0,{2,2,3},{3,3,7}},
 {"story_1448_Distorted_Chunokkun_Mob_AAppearance",29,0,{2,2,3},{3,3,7}},
 {"story_1449_Distorted_Chunokkun_Mob_BAppearance",30,0,{2,2,3},{3,3,7}},
 {"story_1466_LaRougeHighdomesticAppearance",31,0,{2,2,2},{3,3,3}},
 {"story_1481_3F_BossAppearance",32,0,{1,1,1},{1,1,1}},
 {"story_1483_4F_LeNoir_Shoes_BAppearance",33,0,{2,3,3},{3,7,7}},
 {"story_1484_Buffet_ImmatureAppearance",34,0,{1,2,2},{1,3,3}},
 {"story_1495_3F_ScissorsAppearance",35,0,{2,3,4},{3,7,15}},
 {"story_1496_B2_Needle_KingAppearance",36,0,{2,3,4},{3,7,15}},
 {"story_1506_5F_LeNoir_CaptainAppearance",37,0,{2,3,2},{3,7,3}},
 {"story_1517_Buffet_PerfectAppearance",38,0,{2,1,2},{3,1,3}},
 {"story_1580_SalvadorAppearance",39,0,{3,4,2},{7,15,3}},
 {"story_1581_YunaAppearance",40,0,{3,5,5},{7,31,31}},
 {"story_1582_PhilipAppearance",41,0,{2,3,0},{3,7,0}},
 {"story_1583_OscarAppearance",42,0,{3,2,1},{7,3,1}},
 {"story_1584_PamelyAppearance",43,0,{2,3,4},{3,7,15}},
 {"story_1585_PamelaAppearance",44,0,{2,2,3},{3,3,7}},
 {"story_1587_Philip_AwakenAppearance",45,0,{2,3,0},{3,7,0}},
 {"story_30501_Meursault_KimSatGatAwakenAppearance",46,0,{2,3,1},{3,7,1}},
 {"story_400001_JiashichunAppearance",47,0,{2,4,1},{3,15,1}},
 {"story_400002_LindaiyuAppearance",48,0,{1,3,4},{1,7,15}},
 {"story_400003_QueenOfHatred",49,0,{2,1,3},{3,1,7}},
 {"story_400005_Jiashichun_CultivationAppearance",50,0,{2,4,3},{3,15,7}},
 {"story_400007_LCE_AlyssaAppearance",51,0,{2,3,3},{3,7,7}},
 {"story_400037_MiddleFinger_discipleAllyAppearance",52,0,{3,5,2},{7,31,3}},
 {"story_400038_LCD_AengduAppearance",53,0,{2,3,3},{3,7,7}},
 {"story_400040_LCD_KimSatGatAppearance",54,0,{2,3,3},{3,7,7}},
 {"story_40501_Meursault_KimSatGatBeforeAppearance",55,0,{2,3,1},{3,7,1}},
 {"story_8029_CromerAppearance",56,0,{1,1,2},{1,1,3}},
 {"story_8030_Cromer_2pAppearance",57,0,{1,1,4},{1,1,15}},
 {"story_8043_CamelliaAppearance",58,0,{3,1,1},{7,1,1}},
 {"story_8044_Camellia_AwakenAppearance",59,0,{2,3,1},{3,7,1}},
 {"story_8045_ElectricCentipedeAppearance",60,0,{1,3,2},{1,7,3}},
 {"story_8046_UmbrellaFoxAppearance",61,0,{1,1,2},{1,1,3}},
 {"story_8058_FairyLanternAppearance",62,0,{1,1,1},{1,1,1}},
 {"story_8099_MiddleFinger_RicardoAppearance",63,0,{3,3,2},{7,7,3}},
 {"story_8099_MiddleFinger_Ricardo_2Appearance",64,0,{3,3,2},{0,7,3}},
 {"story_8103_QueequegAppearance",65,0,{1,3,2},{1,7,3}},
 {"story_8104_StarbuckAppearance",66,0,{1,2,1},{1,3,1}},
 {"story_8105_AhabAppearance",67,0,{2,3,2},{3,7,3}},
 {"story_8106_Ahab_AwakenAppearance",68,0,{2,2,1},{3,3,1}},
 {"story_8153_KimSatGat_ErodeAppearance",69,0,{2,3,2},{3,7,3}},
 {"story_8164_MaouHeathclif_DeadRabbitsAppearance",70,0,{2,3,4},{3,7,15}},
 {"story_8171_NellyAppearance",71,0,{1,2,4},{1,3,15}},
 {"story_8172_MaouHeathclif_MainAppearance",72,0,{1,2,3},{1,3,7}},
 {"story_8173_MaouHeathclif_Main2Appearance",73,0,{1,3,1},{1,7,1}},
 {"story_8173_MaouHeathclif_RideAppearance",74,0,{1,3,1},{1,7,1}},
 {"story_8350_CassetteAppearance",75,0,{1,1,2},{1,1,3}},
 {"story_8371_Cinq_CamilleAppearance",76,0,{1,2,1},{1,3,1}},
 {"story_8372_Barber_NicoleAppearance",77,0,{1,2,4},{1,3,15}},
 {"story_8375_Camille_RoseAppearance",78,0,{1,2,1},{1,3,1}},
 {"story_8378_Priest_BossAppearance",79,0,{2,2,2},{3,3,3}},
 {"story_8380_SanchoAppearance",80,0,{2,2,1},{3,3,1}},
 {"story_8381_Dulcinea_BossAppearance",81,0,{1,1,2},{1,1,3}},
 {"story_8501_KCorp_Grade3Appearance",82,0,{1,2,2},{1,3,3}},
 {"story_8502_KCorp_Grade3_FuryAppearance",83,0,{1,2,4},{1,3,15}},
 {"story_8550_LostPassengerAppearance",84,0,{1,2,1},{1,3,1}},
 {"story_8577_FireMothAppearance",85,0,{1,1,2},{1,1,3}},
 {"story_8582_Ahab_Awaken_MirrorAppearance",86,0,{2,2,1},{3,3,1}},
 {"story_8630_DerSchutzeAppearance",87,0,{1,1,2},{1,1,3}},
 {"story_90032_NCorpAppearance",88,0,{1,1,2},{1,1,3}},
 {"story_90035_NCorpAppearance",89,0,{1,1,3},{1,1,7}},
 {"story_90051_TroubleshooterAppearance",90,0,{1,1,3},{1,1,7}},
 {"story_90053_TroubleshooterAppearance",91,0,{2,1,3},{3,1,7}},
 {"story_90058_LobotomyAppearance",92,0,{1,1,2},{1,1,3}},
 {"story_90059_LobotomyAppearance",93,0,{1,2,3},{1,3,7}},
 {"story_90122_Maid_3Appearance",94,0,{1,2,3},{1,3,7}},
 {"story_90126_Butler_W_1Appearance",95,0,{2,2,4},{3,3,15}},
 {"story_90126_Butler_W_1_v1Appearance",96,0,{2,2,4},{3,3,15}},
 {"story_90136_JosephineWHAppearance",97,0,{2,2,4},{3,3,15}},
 {"story_90138_LintonWHAppearance",98,0,{1,2,2},{1,3,3}},
 {"story_90142_TCorp_StaffAppearance",99,0,{2,2,3},{3,3,7}},
 {"story_90143_TCorp_EliteAppearance",100,0,{1,2,2},{1,3,3}},
 {"story_90156_BloodfiendHunter_Mob_AAppearance",101,0,{1,2,2},{1,3,3}},
 {"story_90157_BloodfiendHunter_Mob_BAppearance",102,0,{1,2,2},{1,3,3}},
 {"story_91001_GCorp_Enhanced_BossAppearance",103,0,{1,1,1},{1,1,1}},
 {"story_91002_GCorp_Infested_BossAppearance",104,0,{1,1,1},{1,1,1}},
 {"story_91003_ConconAppearance",105,0,{1,3,2},{1,7,3}},
 {"story_91004_EyedAppearance",106,0,{2,3,2},{3,7,3}},
 {"story_91005_NCorpAppearance",107,0,{1,1,2},{1,1,3}},
 {"story_91006_NCorpAppearance",108,0,{1,1,2},{1,1,3}},
 {"story_91008_TroubleshooterAppearance",109,0,{1,3,2},{1,7,3}},
 {"story_91009_LobotomyEGOBossAppearance",110,0,{2,3,2},{3,7,3}},
 {"story_91012_DoubleHook_SmeeAppearance",111,0,{1,2,2},{1,3,3}},
 {"story_91014_JosephineAppearance",112,0,{2,2,4},{3,3,15}},
 {"story_91016_DeadRabbits_BossAppearance",113,0,{2,3,3},{3,7,7}},
 {"story_91018_CyborgFixer_Blood_SwordAppearance",114,0,{1,3,2},{1,7,3}},
 {"story_91020_MiddleFinger_MiddleBroAppearance",115,0,{1,2,2},{1,3,3}},
 {"story_91026_Sinclair_Base_TrainingAppearance",116,0,{1,3,3},{1,7,7}},
 {"story_91043_RingFinger_Fauvism_Bear_AAppearance",117,0,{2,3,4},{3,7,15}},
 {"story_91044_RingFinger_Fauvism_Bear_BAppearance",118,0,{2,3,4},{3,7,15}},

};
static MosBodyObservation input_at(const MosFollowSlot *s,int elapsed){
 int i=s->model;
 for(int j=s->first;j<s->first+s->count;j++){
  const MosFollowSpan *span=follow_spans+j;
  if(elapsed<span->elapsed||elapsed>=span->elapsed+span->end-span->start)continue;
  int ext=s->extra==1;
  const MosBodyWindow *v=(ext?origin_windows:body_windows)+span->window;
  const MosBodyKey *key=(ext?origin_keys:body_keys)+span->key;
  int rate=ext?origin_half_rates[span->window]:2;
  int local=v->offset+(int)((int64_t)(span->start+elapsed-span->elapsed-v->start)*rate/2);
  MosBodyObservation source=observed((ext?origin_models:body_models)+i,player_models+i,v,key,local);
  assert(source.timelineMicros==span->start+elapsed-span->elapsed);
  return source;
 }
 assert(0);return (MosBodyObservation){0};
}
static int trials,holds,opensStory,checkedStory,activeChecks,nodeChecks,reroutes,paired,blockedSlots,checkedSlots,edges;
static void sample(MosBodyFollow plan,MosStage from,MosStage to,MosBodyObservation source,int count,uint32_t mask,int full){
#ifndef BEFORE
 MosStoryPose expected=mos_story_follow_at(&plan,from,to,source,count,mask,mask);
 MosBodyPose body=expected.body;
 if(!body.model){
  printf("no pose %s %d %d -> %s %d %d\n",source.clip.look,source.clip.detail,source.clip.part,to.identity,plan.plan.chosen.skill.set.detail,plan.target);
  fflush(stdout);assert(0);
 }
 assert(body.detail==plan.plan.chosen.skill.set.detail);
 if(body.part!=plan.target){
  assert(plan.plan.chosen.skill.route==MOS_PAIRED&&expected.director);
  int valid=0;
  for(int z=0;story_replays[z].model>=0;z++)
   if(!strcmp(story_models[story_replays[z].model].model,body.model)&&
      story_replays[z].detail==body.detail&&story_replays[z].part==plan.target&&
      story_replays[z].donor==body.part&&body.animation==story_replays[z].animation)valid++;
  assert(valid==1);
 }
 MosBodyObservation out=render(body,expected.displayedRank);
 MosTrackActivity a={owner,source.clip.playback,expected.director,body.animator,body.timeline,body.track,body.animation,body.timelineMicros,1,1,1};
 MosNodePose pose={expected.activeFrame,1,0};
 if(pose.activeFrame){
  for(size_t i=0;i<LEN(story_node_frames);i++){
   if(story_node_frames[i].frame!=pose.activeFrame||story_keys[i].layers!=body.layerCount||
      memcmp(story_layers+story_keys[i].first,body.layers,body.layerCount*sizeof *body.layers))continue;
   pose.visible=story_node_masks[story_node_frames[i].begin];break;
  }
  assert(pose.visible);nodeChecks++;
 }
 if(a.director)activeChecks++;
#define CONF(s,r,b) mos_story_follow_confirm(&plan,from,to,(s),count,mask,(b),(r),a.director?&a:NULL,pose.activeFrame?&pose:NULL)
 if(!CONF(source,out,mask)){
  printf("failed %s %d %d -> %s %d %d\n",source.clip.look,source.clip.detail,source.clip.part,to.identity,body.detail,body.part);
  fflush(stdout);assert(0);
 }
 if(!full)return;
 MosBodyPose legacy=mos_body_follow_at(&plan,from,to,source,count,mask,mask);
 if(a.director||pose.activeFrame||!body.sprite)assert(!legacy.model);
 else assert(legacy.model&&legacy.sprite==body.sprite&&mos_body_follow_confirm(&plan,from,to,source,count,mask,mask,out));
 MosBodyObservation x=source;x.clip.live.action++;assert(!CONF(x,out,mask));
 x=source;x.clip.playback++;assert(!CONF(x,out,mask));
 x=source;x.sprite=0;assert(!CONF(x,out,mask));
 x=out;x.sprite++;assert(!CONF(source,x,mask));
 x=out;x.digest="changed";assert(!CONF(source,x,mask));
 x=out;x.timelineMicros++;x.clipMicros++;assert(!CONF(source,x,mask));
 x=out;x.boundAnimator=0;assert(!CONF(source,x,mask));
 x=out;x.clip.timeline="Other_Idle_Timeline";assert(!CONF(source,x,mask));
 if(plan.plan.requiredBindings)assert(!CONF(source,out,0));
 if(a.director){a.activeAndEnabled=0;assert(!CONF(source,out,mask));a.activeAndEnabled=1;}
 if(pose.activeFrame){pose.activeCount=2;assert(!CONF(source,out,mask));pose.activeCount=1;}
 to.live.appearanceGeneration++;assert(!CONF(source,out,mask));
 to.live.appearanceGeneration--;to.form++;assert(!CONF(source,out,mask));
#undef CONF
#endif
}
static MosStage target(const StoryCase *r,int *counts,uint32_t *bits){
 MosStage to={owner,1,-1,r->form};strcpy(to.identity,r->identity);
 for(int d=7;d<=9;d++){
  counts[d]=r->count[d-7];
  bits[d]=(1u<<counts[d])-1;
 }
 return to;
}
static void matrix(void){
 int last=-1;
 for(int z=0;z<(int)LEN(follow_slots);z++){
  const MosFollowSlot *slot=follow_slots+z;
  int i=slot->model,d=slot->detail;
  const MosPlayerModel *p=player_models+i;
  int fourth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!fourth&&(d<7||d>9))continue;
  if(last==128*i+d)continue;
  last=128*i+d;
  MosStage from={owner,0,-1,fourth?3:p->form};strcpy(from.identity,p->identity);
  MosBodyObservation src=input_at(slot,0);
  src.clip.displayedRank=from.form;
  int coins=group(p,d)->count;
  for(int j=0;j<(int)LEN(cases);j++){
   const StoryCase *r=cases+j;
   int counts[128]={0};uint32_t bits[128]={0};
   MosStage to=target(r,counts,bits);
   const MosBodyModel *m=r->index>=0?story_models+r->index:NULL;
   if(!strcmp(p->identity,"10916")&&!strcmp(r->identity,"story_1314_Thumb_FatherAppearance")&&(d==8||d==9)){
    counts[d+3]=coins;bits[d+3]=(1u<<coins)-1;
   }
   trials++;
   MosBodyFollow q=mos_body_follow_open(from,to,src,slot->part,coins,counts,bits,NULL,m?m->digest:"",m?m->shared:"",bits);
   if(!q.playback){
#ifndef BEFORE
    if(m){
     MosStageAttack wanted=mos_stage_attack(to,p->model,counts,bits,NULL,d,fourth?d-10:d-6,coins);
     printf("retain %s %d/%d %s route=%d size=%d detail=%d\n",p->model,d,slot->part,to.identity,wanted.skill.route,wanted.skill.set.size,wanted.skill.set.detail);
    }
#endif
    holds++;continue;
   }
   assert(m);
   int dest=q.plan.chosen.skill.set.detail;
   assert(dest>=7&&dest<=12&&q.target>=0&&q.target<counts[dest]);
   uint32_t playable=dest<=9?r->valid[dest-7]:0;
   if(dest>9){
    assert(dest==d+3&&q.plan.chosen.skill.route==MOS_PAIRED);
    for(size_t u=0;u<LEN(story_ranges);u++)
     if(story_ranges[u].model==r->index&&story_ranges[u].detail==dest)
      playable|=1u<<story_ranges[u].part;
   }
   if(dest<=9&&q.plan.chosen.skill.route==MOS_PAIRED)
    for(int z=0;story_replays[z].model>=0;z++)
     if(story_replays[z].model==r->index&&story_replays[z].detail==dest&&
        (r->valid[dest-7]&(1u<<story_replays[z].donor)))playable|=1u<<story_replays[z].part;
   assert(playable&(1u<<q.target));
   assert(!(q.plan.chosen.skill.set.mask&~playable));
   if(q.plan.chosen.skill.route==MOS_PAIRED)paired++;
   if(dest!=(fourth?d-4:d)||q.plan.chosen.skill.set.mask!=bits[dest])reroutes++;
   sample(q,from,to,src,counts[dest],bits[dest],0);
   opensStory++;
  }
 }
 printf("source_groups=%d appearances=%zu attempts=%d open=%d hold=%d paired=%d adjusted=%d\n",trials/119,LEN(cases),trials,opensStory,holds,paired,reroutes);
}
#ifndef BEFORE
static int noOther,sameGroup,otherGroup;
static void per_slot(void){
 const MosFollowSlot *s=NULL;
 for(int i=0;i<(int)LEN(follow_slots);i++){
  const MosFollowSlot *v=follow_slots+i;
  if(!v->extra&&v->detail==7&&v->part==0&&!strcmp(player_models[v->model].identity,"10101")){s=v;break;}
 }
 assert(s);
 MosStage from={owner,0,-1,0,"10101"};
 MosBodyObservation src=input_at(s,0);
 for(int i=0;i<(int)LEN(cases);i++){
  const StoryCase *r=cases+i;
  const MosBodyModel *m=r->index>=0?story_models+r->index:NULL;
  int counts[128]={0};uint32_t bits[128]={0};
  MosStage to=target(r,counts,bits);
  for(int d=7;d<=9;d++)for(int part=0;part<counts[d];part++){
   uint32_t only[128]={0};only[d]=1u<<part;
#define OPEN(h,sh,b) mos_body_follow_open(from,to,src,0,1,counts,only,NULL,h,sh,b)
   MosBodyFollow q=OPEN(m?m->digest:"",m?m->shared:"",only);
   if(!(only[d]&r->valid[d-7])){
    assert(!q.playback);blockedSlots++;
    MosBodyFollow alt=mos_body_follow_open(from,to,src,0,1,counts,bits,NULL,m?m->digest:"",m?m->shared:"",bits);
    MosBodyPlan request=mos_body_select(to,src.clip.look,counts,bits,NULL,d,d-6,1,m?m->digest:"",m?m->shared:"",bits);
    if(!m){assert(!alt.playback&&!request.chosen.skill.set.size);noOther++;continue;}
    assert(alt.playback&&request.chosen.skill.set.size);
    int next=request.chosen.skill.set.detail;
    assert(next>=7&&next<=9&&!(request.chosen.skill.set.mask&~r->valid[next-7]));
    if(next==d){assert(r->valid[d-7]);sameGroup++;}
    else{assert(!r->valid[d-7]);otherGroup++;}
    next=alt.plan.chosen.skill.set.detail;
    sample(alt,from,to,src,counts[next],bits[next],1);
    continue;
   }
   if(!q.playback){printf("held %s %d/%d\n",r->identity,d,part);continue;}
   assert(q.target==part&&q.plan.chosen.skill.set.detail==d);
   assert(!OPEN("wrong",m->shared,only).playback);
   assert(!OPEN(m->digest,"wrong",only).playback);
   if(q.plan.requiredBindings)assert(!OPEN(m->digest,m->shared,NULL).playback);
   MosBodyPlan plan=mos_body_select(to,src.clip.look,counts,only,NULL,7,1,1,m->digest,m->shared,only);
   assert(plan.chosen.skill.set.size&&plan.chosen.skill.set.mask==only[d]);
   assert(!mos_body_follow_open(from,to,src,0,1,counts,only,only,m->digest,m->shared,only).playback);
   assert(!mos_story_follow_at(&q,from,to,src,counts[d]+1,only[d],only[d]).body.model);
   assert(!mos_story_follow_at(&q,from,to,src,counts[d],0,only[d]).body.model);
   sample(q,from,to,src,counts[d],only[d],1);
   checkedSlots++;
   for(int u=0;u<(int)LEN(story_ranges);u++){
    if(story_ranges[u].model!=r->index||story_ranges[u].detail!=d||story_ranges[u].part!=part)continue;
    checkedStory++;
    int length=story_ranges[u].total;
    for(int j=story_ranges[u].first;j<story_ranges[u].first+story_ranges[u].count;j++){
     const MosBodyKey *key=story_keys+story_samples[j].key;
     int first=story_samples[j].elapsed;
     int stop=first+key->end-key->start;
     for(int right=0;right<2;right++){
      int offset=(int)(((int64_t)(right?stop:first)*s->total+length-1)/length)-right;
      int pos=(int)((int64_t)offset*length/s->total);
      if(pos<first||pos>=stop)continue;
      MosBodyObservation current=input_at(s,offset);
      MosStoryPose want=mos_story_follow_at(&q,from,to,current,counts[d],only[d],only[d]);
      assert(want.body.model&&want.body.clipMicros==key->start+pos-first&&want.body.animation==story_windows[story_samples[j].window].animation);
      sample(q,from,to,current,counts[d],only[d],0);edges++;
     }
    }
   }
#undef OPEN
  }
 }
 printf("fallback_same=%d fallback_other=%d keep_original=%d\n",sameGroup,otherGroup,noOther);
 assert(noOther==0&&sameGroup+otherGroup==9);
 printf("slots=%d clocks=%d rejected_without_fallback=%d edges=%d with_director=%d node_samples=%d\n",checkedSlots,checkedStory,blockedSlots,edges,activeChecks,nodeChecks);
}
#endif
#ifndef MOS_STORY_FIXTURE_ONLY
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 matrix();
#ifdef BEFORE
 return !(trials==618*119&&opensStory==73514&&holds==28);
#else
 per_slot();
 return !(trials==618*119&&opensStory==73516&&holds==26&&checkedSlots==743&&checkedStory==743&&blockedSlots==9&&edges&&activeChecks&&nodeChecks);
#endif
}

#endif
