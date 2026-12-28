#include "wearer_stage.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {const char *model,*identity,*digest,*timeline,*key;
 int detail,part,startMicros,slot,caption;uint32_t guid[4];} Cue;
static const Cue rows[]={
#include "stock_link_cues.inc"
};
static const Cue guests[]={
#include "link_guest_cases.inc"
};
#define N(x) (sizeof(x)/sizeof *(x))
static MosWearer w={91,2,3,2,8};
static MosFormEvent make(const Cue *r){
 MosFormEvent e={{w,201,r->model,r->timeline,r->detail,r->part,0},r->digest,r->key,r->startMicros};
 memcpy(e.guid,r->guid,sizeof e.guid);
 return e;
}
int main(void){
 int got=0,audio=0,bubbles=0,linked=0,unknown=0,guest=0,other=0;
 for(size_t i=0;i<N(rows);i++){
  const Cue *r=rows+i;
  MosStage s={w,0,1,0};strcpy(s.identity,r->identity);
  MosFormEvent e=make(r);
  MosFormPlayback p=mos_form_open(s,e.clip,e.digest);
  MosControllerLine l=mos_form_marker(&p,s,e);
  if(!l.row)continue;
  got++;
  assert(!strcmp(l.key,r->key));
  MosFormPlayback copy=p;
  unknown+=!!mos_form_delivered(&copy,s,e,l,5);
  MosStage wrong=s;wrong.presented++;
  assert(!mos_form_delivered(&p,wrong,e,l,3));
  wrong=s;wrong.form++;assert(!mos_form_delivered(&p,wrong,e,l,3));
  MosFormEvent bad=e;bad.clip.live.wearer++;
  assert(!mos_form_delivered(&p,s,bad,l,3));
  bad=e;bad.clip.playback++;assert(!mos_form_delivered(&p,s,bad,l,3));
  bad=e;bad.guid[2]^=1;assert(!mos_form_delivered(&p,s,bad,l,3));
  if(!r->caption){
   assert(l.available==MOS_AUDIO);
   assert(!mos_form_delivered(&p,s,e,l,MOS_BUBBLE));

  }
  if(strstr(r->timeline,"_Link"))linked++;
  assert(mos_form_delivered(&p,s,e,l,MOS_AUDIO)==MOS_AUDIO);audio++;
  if(l.available&MOS_BUBBLE){
   assert(mos_form_delivered(&p,s,e,l,MOS_BUBBLE)==MOS_BUBBLE);bubbles++;
  }
  assert(!mos_form_delivered(&p,s,e,l,3));
  MosWearer second=w;second.wearer++;
  e.clip.live=second;s.live=second;
  MosFormPlayback q=mos_form_open(s,e.clip,e.digest);
  MosControllerLine ql=mos_form_marker(&q,s,e);
  assert(!mos_form_delivered(&q,s,e,l,3));
  assert(mos_form_delivered(&q,s,e,ql,3)==l.available);other++;
 }
 for(size_t i=0;i<N(guests);i++){
  const Cue *r=guests+i;
  MosStage s={w,0,-1,0};strcpy(s.identity,r->identity);
  MosFormEvent e=make(r);
  MosFormPlayback p=mos_form_open(s,e.clip,e.digest);
  assert(!mos_form_marker(&p,s,e).row);guest++;
 }
 printf("markers=%d audio=%d bubble=%d linked=%d guest_rejected=%d separate_wearer=%d invalid_accepted=%d\n",
    got,audio,bubbles,linked,guest,other,unknown);
#ifdef BEFORE
 return got!=108||audio!=108||bubbles!=18||unknown||linked!=36;
#else
 return got!=(int)N(rows)||audio!=118||bubbles!=21||linked!=46||guest!=53||other!=got||unknown;
#endif
}
