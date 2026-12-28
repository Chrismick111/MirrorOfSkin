/* Authentic asset identifiers. Synthetic playback and delivery only. */
#define MOS_STORY_FIXTURE_ONLY
#include "test_story_follow.c"
#include "accent_types.inc"
static int played,rejected,voices,arms,skipped,late,pulses;
static int sampled[LEN(accent_effects)];
static int clock_both[2];
static void clock_voice(const MosFollowSlot *s,MosStage from,int gap){
 const AccentSlot *slot=NULL;
 for(size_t i=0;i<LEN(accent_slots);i++){
  const AccentSlot *s=accent_slots+i;
  if(s->detail==8&&!s->part&&s->voices==2&&!strcmp(s->identity,"story_1524_Jeanne3pAppearance")){
   assert(!slot);slot=s;
  }
 }
 assert(slot);
 MosStage to={owner,1,-1,0};strcpy(to.identity,slot->identity);
 MosAccentInput in={from,to,{0},slot->model,slot->digest,slot->root,slot->appearance,slot->director,slot->asset,8,0};
 MosAccentCursor p={0};
 int delivered=0;
 for(int j=s->first;j<s->first+s->count;j++){
  const MosFollowSpan *span=follow_spans+j;
  for(int t=span->start;t<span->end;t+=gap){
   in.source=input_at(s,span->elapsed+(t-span->start));in.source.clip.displayedRank=from.form;
   MosAccentView v=mos_accent_step(&p,&in);
   assert(v.effects);
   MosAccentDraw a={owner,in.source.clip.playback,1,v.micros,1,1,slot->root,slot->asset,{0},v.frontSkin,"default",1,1};
   memcpy(a.pair,slot->pair,sizeof a.pair);
   for(int k=0;k<2;k++){
    MosSceneLine l=mos_accent_line(&p,&in,&a,k);
    if(!l.line.row)continue;
    assert(mos_accent_delivered(&p,&in,&a,k,l,MOS_AUDIO|MOS_BUBBLE)==(MOS_AUDIO|MOS_BUBBLE));
    assert(!(delivered&(1<<k)));delivered|=1<<k;
   }
  }
 }
 assert(delivered&1);
 if(delivered==3)clock_both[gap==16667]++;
}
static void test_slot(const MosFollowSlot *s,MosStage from,int id,int steps){
 const AccentSlot *slot=accent_slots+id;
 MosStage to={owner,1,-1,0};strcpy(to.identity,slot->identity);
 MosAccentInput in={from,to,{0},slot->model,slot->digest,slot->root,slot->appearance,slot->director,slot->asset,
                   slot->detail,slot->part};
 MosAccentCursor p={0};
 uint32_t active=0,all=0;
 int prev=-1,prevTime=-1,prevElapsed=-1;
 for(int n=0;n<steps;n++){
  int elapsed=(int)((int64_t)n*(s->total-1)/(steps-1));
  in.source=input_at(s,elapsed);in.source.clip.displayedRank=from.form;
  MosAccentView v=mos_accent_step(&p,&in);
  int t=(int)((int64_t)elapsed*slot->length/s->total);
  assert(v.effects&&v.count==slot->count&&t==v.micros);played++;
  int gap=elapsed-prevElapsed;
  int adjacent=prev>=0&&gap<=33334&&gap==in.source.timelineMicros-prevTime;
  int last=prev;
  prevElapsed=elapsed;prevTime=in.source.timelineMicros;
  uint32_t expected=0,miss=0,once=0;
  for(int k=0;k<slot->count;k++){
   const MosAccentEffect *e=accent_effects+slot->first+k;
   assert(e->target&&e->actor&&e->clip==v.effects[k].clip);
   if(e->start<=t&&t<e->end){expected|=1u<<k;sampled[slot->first+k]++;}
   if(prev<e->start&&t>=e->end)miss|=1u<<k;
   if(e->once)once|=1u<<k;
  }
  assert(v.active==expected&&v.entered==(expected&~active)&&v.ended==(active&~expected)&&v.skipped==miss);
  assert(v.pulses==(adjacent?(miss&once):0));
  if(v.pulses)pulses++;
  if(miss)skipped++;
  assert(!(all&(v.entered|miss)));all|=v.entered|miss;
  active=expected;prev=t;
  MosAccentView repeat=mos_accent_step(&p,&in);
  assert(!repeat.pulses&&!repeat.entered&&!repeat.ended&&!repeat.skipped&&repeat.active==active);
  MosAccentDraw a={owner,in.source.clip.playback,1,t,1,1,slot->root,slot->asset,{0},v.frontSkin,"default",1,1};
  memcpy(a.pair,slot->pair,sizeof a.pair);
  if(!n){
#define BAD(expr) do{MosAccentInput z=in;expr;assert(!mos_accent_step(&p,&z).effects);rejected++;}while(0)
   BAD(z.root++);BAD(z.director++);BAD(z.appearance++);BAD(z.timeline++);BAD(z.detail++);BAD(z.part++);
   BAD(z.visible.live.wearer++);BAD(z.visible.live.phase++);BAD(z.visible.live.appearanceGeneration++);
   BAD(z.visible.presented++);BAD(z.visible.form++);BAD(z.visible.identity[6]++);BAD(z.digest="drift");
   BAD(z.source.clip.playback++);BAD(z.source.boundAnimator++);BAD(z.source.sprite++);BAD(z.model="other");
#undef BAD
  }
  if(!slot->pair[0]){
   assert(!v.frontSkin&&!mos_accent_confirm(&p,&in,&a)&&!mos_accent_line(&p,&in,&a,0).line.available);
   continue;
  }
  const char *arm=(slot->detail==7&&(slot->part||t>=1483333))?"portal_arm":"nomal_arm";
  assert(v.frontSkin&&!strcmp(arm,v.frontSkin)&&mos_accent_confirm(&p,&in,&a));arms++;
  if(!n){
#define BAD(expr) do{MosAccentDraw z=a;expr;assert(!mos_accent_confirm(&p,&in,&z));rejected++;}while(0)
   for(int j=0;j<11;j++)BAD(z.pair[j]++);
   BAD(z.frontSkin="default");BAD(z.backSkin="wrong");BAD(z.frontApplied=0);BAD(z.backApplied=0);
   BAD(z.wearer.wearer++);BAD(z.wearer.phase++);BAD(z.playback++);BAD(z.time++);BAD(z.stage++);
   BAD(z.exclusive=0);BAD(z.visible=0);BAD(z.root++);BAD(z.timeline++);
#undef BAD
  }
  assert(!mos_accent_line(&p,&in,&a,2).line.row);
  for(int k=0;k<slot->voices;k++){
   const AccentVoice *q=accent_lines+slot->voice+k;
   MosSceneLine line=mos_accent_line(&p,&in,&a,k);
   int crossing=adjacent&&last<q->start&&t>=q->end;
   if(crossing)late++;
   if((!crossing&&(t<q->start||t>=q->end))||p.delivered[k]){assert(!line.line.row);continue;}
   assert(line.line.available==(MOS_AUDIO|MOS_BUBBLE)&&!strcmp(q->key,line.line.key));
   MosSceneLine bad=line;bad.guid[0]++;
   assert(!mos_accent_delivered(&p,&in,&a,k,bad,MOS_AUDIO));
   bad=line;bad.line.subject.wearer++;assert(!mos_accent_delivered(&p,&in,&a,k,bad,MOS_BUBBLE));
   assert(!mos_accent_delivered(&p,&in,&a,k,line,0));
   assert(mos_accent_delivered(&p,&in,&a,k,line,MOS_BUBBLE)==MOS_BUBBLE);
   assert(!mos_accent_delivered(&p,&in,&a,k,line,MOS_BUBBLE));
   assert(mos_accent_line(&p,&in,&a,k).line.available==MOS_AUDIO);
   assert(mos_accent_delivered(&p,&in,&a,k,line,MOS_AUDIO)==MOS_AUDIO);
   assert(!mos_accent_line(&p,&in,&a,k).line.row);voices++;
  }
 }
 assert(all==((1u<<slot->count)-1));
 in.source=input_at(s,0);in.source.clip.displayedRank=from.form;
 assert(!mos_accent_step(&p,&in).effects);
 MosWearer wrong=owner;wrong.phase++;
 assert(!mos_accent_close(&p,wrong,p.playback,1)&&!p.closed);
 assert(!mos_accent_close(&p,owner,p.playback+1,1)&&!p.closed);
 assert(mos_accent_close(&p,owner,p.playback,1)==active&&p.closed&&!p.active);
 assert(!mos_accent_close(&p,owner,p.playback,1));
 in.source=input_at(s,s->total-1);in.source.clip.displayedRank=from.form;
 assert(!mos_accent_step(&p,&in).effects);
}
int main(void){
 int last=-1,groups=0;
 for(int k=0;k<(int)LEN(follow_slots);k++){
  const MosFollowSlot *s=follow_slots+k;
  const MosPlayerModel *m=player_models+s->model;
  int d=s->detail,special=!strcmp(m->identity,"11115")&&d>=11&&d<=13;
  if(!special&&(d<7||d>9))continue;
  if(last==s->model*128+d)continue;
  last=s->model*128+d;groups++;
  MosStage from={owner,0,-1,special?3:m->form};strcpy(from.identity,m->identity);
  clock_voice(s,from,33334);clock_voice(s,from,16667);
  for(int i=0;i<(int)LEN(accent_slots);i++)test_slot(s,from,i,groups==1?513:5);
 }
 for(int i=0;i<(int)LEN(accent_effects);i++)assert(sampled[i]);
 assert(groups==618&&voices==groups*2+1+late&&skipped&&late&&pulses&&LEN(accent_effects)==53&&LEN(accent_slots)==19);
 printf("first-part two cues step33334=%d step16667=%d\n",clock_both[0],clock_both[1]);
 printf("brief voice=%d pulse_ticks=%d\n",late,pulses);
 printf("accents groups=%d parts=%d effects=%d samples=%d arm=%d lines=%d skipped_ticks=%d rejected=%d retail=NOT_RUN\n",
  groups,(int)LEN(accent_slots),(int)LEN(accent_effects),played,arms,voices,skipped,rejected);
 return 0;
}
