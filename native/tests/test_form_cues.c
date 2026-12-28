/* Public API exercised against every authored row, using a linked content library. */
#include "../core/wearer_stage.h"
#include <assert.h>
#include <stdio.h>
typedef struct {
 const char *model,*identity,*digest,*timeline,*key;
 int detail,part,startMicros,slot,caption;
 uint32_t guid[4];
} MosFormCue;
#include "stock_form_cues.inc"
typedef struct {int detail,count;uint32_t attacks;const char *names[32];} MosPlayerGroup;
typedef struct {const char *model,*identity;int form,forms,offset,count;} MosPlayerModel;
#include "player_segments.inc"
static MosFormEvent event_for(const MosFormCue *r,MosWearer w){
 MosFormEvent e={{w,29,r->model,r->timeline,r->detail,r->part,-1},r->digest,r->key,r->startMicros};
 memcpy(e.guid,r->guid,sizeof e.guid);return e;
}
int main(void){
 MosWearer w={99,41,3,7,12};
 MosFormPlayback player={0};
 MosControllerLine last={0};
 int voiced=0,bubbles=0,multi=0,queen=0,segments=0,miss=0;
 for(size_t i=0;i<sizeof form_cues/sizeof *form_cues;i++){
  const MosFormCue *r=form_cues+i;
  SrSgGroup group={1,2};
  int form=0,multiple=0;
  for(size_t j=0;j<sizeof player_models/sizeof *player_models;j++){
   const MosPlayerModel *m=player_models+j;
   if(!strcmp(m->identity,r->identity)&&!strcmp(m->model,r->model)){form=m->form;multiple=m->forms>1;break;}
  }
  int sword=!strcmp(r->identity,"11115");
  if(sword)form=strstr(r->timeline,"_Phase4_")?3:0;
  strcpy(group.stage[0].identity,r->identity);group.stage[0].form=form;
  strcpy(group.stage[1].identity,"story_unrelated");
  MosStage stage=mos_presented_stage(w,&group,NULL,r->identity,form,-1);
  assert(stage.presented==0);stage.pending=1;
  MosFormEvent e=event_for(r,w);
  if(multiple||sword){
   MosStage wrong=stage;wrong.form=sword?(form?0:3):1-form;
   assert(!mos_form_open(wrong,e.clip,r->digest).first);
  }
  assert(!mos_form_open(stage,e.clip,"wrong").first);
  if(!r->slot){
   player=mos_form_open(stage,e.clip,r->digest);
   assert(player.first);segments++;
  }else{
   multi++;
   assert(!mos_form_delivered(&player,stage,e,last,3));
  }
  MosControllerLine l=mos_form_marker(&player,stage,e);
  if(!l.key){printf("MISS %s %s\n",r->model,r->key);miss++;continue;}
  assert(!strcmp(l.key,r->key)&&l.available&MOS_AUDIO);
  MosFormEvent bad=e;
#define REJECT(change) do {bad=e;change;assert(!mos_form_marker(&player,stage,bad).row); \
 assert(!mos_form_delivered(&player,stage,bad,l,3));} while(0)
  REJECT(bad.guid[3]^=1);REJECT(bad.startMicros++);REJECT(bad.key="wrong");
  REJECT(bad.clip.timeline="Idle");REJECT(bad.clip.look="other");REJECT(bad.clip.part++);
  REJECT(bad.clip.displayedRank=form?0:1);REJECT(bad.clip.live.action++);REJECT(bad.clip.detail++);
  REJECT(bad.clip.playback++);REJECT(bad.digest=NULL);REJECT(bad.clip.live.wearer++);
  REJECT(bad.clip.live.appearanceGeneration++);REJECT(bad.clip.live.phase++);
  REJECT(bad.clip.live.battle++);REJECT(bad.clip.look=NULL);
  MosStage stale=stage;stale.presented++;
  assert(!mos_form_delivered(&player,stale,e,l,3));
  stale=stage;stale.form++;assert(!mos_form_delivered(&player,stale,e,l,3));
  stale=stage;strcpy(stale.identity,"story_other");assert(!mos_form_delivered(&player,stale,e,l,3));
  if(!strcmp(r->model,"400003_QueenOfHatred")&&r->detail==9&&r->part==2){
   if(r->startMicros==683333){assert(!strcmp(l.key,"6SV-018-04")&&l.available==1);queen|=1;}
   if(r->startMicros==2183333){assert(!strcmp(l.key,"6SV-020-001")&&l.available==3);queen|=2;}
  }
  assert(!mos_form_delivered(&player,stage,e,l,0));
  assert(mos_form_delivered(&player,stage,e,l,MOS_AUDIO)==MOS_AUDIO);voiced++;
  assert(!mos_form_delivered(&player,stage,e,l,MOS_AUDIO));
  MosControllerLine after=mos_form_marker(&player,stage,e);
  assert(after.available==(l.available&MOS_BUBBLE));
  if(after.available){
   assert(mos_form_delivered(&player,stage,e,l,3)==MOS_BUBBLE);bubbles++;
  }
  assert(!mos_form_delivered(&player,stage,e,l,3));
  assert(!mos_form_marker(&player,stage,e).key);
  MosFormEvent next=e;next.clip.playback++;
  MosFormPlayback replay=mos_form_open(stage,next.clip,r->digest);
  assert(!mos_form_delivered(&replay,stage,next,l,3));
  assert(mos_form_marker(&replay,stage,next).available==l.available);
  last=l;
 }
 printf("segments=%d voiced=%d bubble=%d subsequent_markers=%d misses=%d queen_pair=%d\n",segments,voiced,bubbles,multi,miss,queen);
 return miss||queen!=3||!bubbles||!multi;
}
