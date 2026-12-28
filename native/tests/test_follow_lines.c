/* Sequential frame boundaries with a concrete donor and deterministic target.
   Input is a captured asset clock, not a game process. */
#define main run_focused_cases
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"

typedef struct {
 const char *model,*identity,*digest,*timeline,*key;
 int detail,part,startMicros,slot,caption;
 uint32_t guid[4];
} MosFormCue;
#include "stock_form_cues.inc"
/* Independent, forward-only walk of every authored marker, including
   silent segments and discontinuities. Do not use the runtime cue cursor. */
static uint64_t scheduled(MosBodyObservation d,int target,const char *identity,int previous){
 uint64_t bits=0;
 const MosFollowSlot *s=NULL;
 for(int i=0;i<(int)LEN(follow_slots);i++){
  const MosFollowSlot *x=follow_slots+i;
  if(x->model==target&&x->detail==d.clip.detail&&x->part==d.clip.part){s=x;break;}
 }
 assert(s&&!s->extra);
 for(int j=0;j<(int)LEN(form_cues);j++){
  const MosFormCue *r=form_cues+j;
  int t=r->startMicros;
  if(t<=previous||t>d.timelineMicros||r->part!=d.clip.part||r->detail!=d.clip.detail||
     strcmp(r->identity,identity)||strcmp(r->model,d.clip.look)||strcmp(r->digest,d.digest)||
     strcmp(r->timeline,d.clip.timeline))continue;
  for(int k=s->first;k<s->first+s->count;k++){
   const MosFollowSpan *v=follow_spans+k;
   if(v->start>t)break;
   if(v->end<=t)continue;
   if(v->end>d.timelineMicros){bits|=UINT64_C(1)<<r->slot;break;}
   if(previous<0)break;
   t=v->end;
  }
 }
 return bits;
}
static int offers,speech,captions,withoutCaption,seenTargets[LEN(player_models)],models,covered,negatives,layeredVoice,conditional,distinct[LEN(form_cues)];
static void tick(MosBodyDialogue *dialogue,MosBodyFrame frame,int target){
 MosBodyObservation d=frame.rendered;
 int previous=dialogue->targetTime;
 MosBodyFrame bad=frame;bad.rendered.sprite^=1;
 assert(!mos_body_dialogue_update(dialogue,&bad)&&dialogue->targetTime==previous);
 uint64_t due=mos_body_dialogue_update(dialogue,&frame);
 assert(due==scheduled(d,target,frame.visible.identity,previous));
 assert(dialogue->targetTime==d.timelineMicros);
 assert(!mos_body_dialogue_update(dialogue,&frame));
 assert(!mos_body_dialogue_line(dialogue,&frame,-1).row&&!mos_body_dialogue_line(dialogue,&frame,64).row);
 if(!due)return;
 for(int slot=0;slot<64;slot++){
  if(!(due&(UINT64_C(1)<<slot)))continue;
  MosControllerLine l=mos_body_dialogue_line(dialogue,&frame,slot);
  assert(l.row&&l.key&&l.available&MOS_AUDIO);
  offers++;
  if(!seenTargets[target]++)models++;
  const MosFormCue *found=NULL;
  for(int j=0;j<(int)LEN(form_cues);j++){
   const MosFormCue *r=form_cues+j;
   if(strcmp(r->identity,frame.visible.identity)||r->part!=d.clip.part||r->detail!=d.clip.detail||r->slot!=slot||strcmp(r->model,d.clip.look)||
      strcmp(r->digest,d.digest)||strcmp(r->timeline,d.clip.timeline))continue;
   assert(!found&&!strcmp(r->key,l.key));found=r;
   if(!distinct[j]++)covered++;
  }
  assert(found&&found->startMicros>previous&&found->startMicros<=d.timelineMicros);
  const MosFollowSlot *part=NULL;
  for(int j=0;j<(int)LEN(follow_slots);j++){
   const MosFollowSlot *s=follow_slots+j;
   if(s->model==target&&s->detail==found->detail&&s->part==found->part){part=s;break;}
  }
  assert(part&&!part->extra);
  int until=found->startMicros;
  for(int j=part->first;j<part->first+part->count;j++){
   const MosFollowSpan *span=follow_spans+j;
   if(span->start<=until&&span->end>until)until=span->end;
  }
  assert(until>d.timelineMicros);
  if(d.layerCount)layeredVoice++;
  if(dialogue->follow.plan.requiredBindings)conditional++;
#define CHECK_INVALID(change) do{bad=frame;change;assert(!mos_body_dialogue_line(dialogue,&bad,slot).row); \
 assert(!mos_body_dialogue_delivered(dialogue,&bad,slot,l,3));negatives++;}while(0)
  CHECK_INVALID(bad.rendered.sprite^=1);CHECK_INVALID(bad.source.clip.playback++);
  CHECK_INVALID(bad.source.clip.live.wearer++);CHECK_INVALID(bad.visible.live.appearanceGeneration++);
  CHECK_INVALID(bad.visible.live.phase++);CHECK_INVALID(bad.visible.form++);
  CHECK_INVALID(bad.rendered.boundAnimator=0);CHECK_INVALID(bad.rendered.timelineMicros++);
  CHECK_INVALID(bad.source.timelineMicros++);CHECK_INVALID(bad.rendered.clip.look="other");
  CHECK_INVALID(bad.attacks=0);CHECK_INVALID(bad.rendered.digest="mismatch");
  if(d.layerCount)CHECK_INVALID(bad.rendered.layers=NULL);
  if(dialogue->follow.plan.requiredBindings)CHECK_INVALID(bad.bound=0);
  MosControllerLine stale=l;stale.playback++;
  assert(!mos_body_dialogue_delivered(dialogue,&frame,slot,stale,3));
  assert(!mos_body_dialogue_delivered(dialogue,&frame,slot,l,0));
  unsigned first=(offers%2)?MOS_AUDIO:MOS_BUBBLE;
  for(int k=0;k<2;k++){
   unsigned ch=k?3-first:first;
   unsigned ack=mos_body_dialogue_delivered(dialogue,&frame,slot,l,ch);
   assert(ack==(l.available&ch));
   assert(!mos_body_dialogue_delivered(dialogue,&frame,slot,l,ch));
   if(ack==MOS_AUDIO)speech++;
   if(ack==MOS_BUBBLE){assert(found->caption);captions++;}
  }
  withoutCaption+=!(l.available&MOS_BUBBLE);
  assert(!mos_body_dialogue_line(dialogue,&frame,slot).row);
 }
}
int main(void){
 /* A player wearing an encounter appearance needs no opposing-side flag.
    A different party member must not lose voice or text. */
 const char *look="story_1135_NLONL_ContemptSpiral_JiahuanAppearance";
 MosWearer friend=owner;friend.wearer++;
 MosWearerLine quote=mos_worn_line(owner,owner,look,"OnWinDuel_View",NULL);
 assert(quote.key&&!strcmp(quote.key,"8SV-035"));
 assert(mos_delivered(owner,look,quote,MOS_AUDIO)==MOS_AUDIO);
 assert(mos_delivered(owner,look,quote,MOS_BUBBLE)==MOS_BUBBLE);
 assert(!mos_delivered(friend,look,quote,3));
 assert(!mos_delivered(owner,"10101",quote,3));
 puts("encounter_quote=8SV-035 wearer_only=1 independent_channels=1");

 int parts=0,skipped=0,frames=0,changes=0,holds=0,passes=0,late=0;
 int branchChecks=0,branchStarts=0;
 for(int a=0;a<(int)LEN(follow_slots);a++){
  const MosFollowSlot *s=follow_slots+a;
  int d=s->detail,i=s->model;
  const MosPlayerModel *p=player_models+i;
  int fourth=!strcmp(p->identity,"11115")&&d>=11&&d<=13;
  if(!fourth&&(d<7||d>9))continue;
  int next=(i+37)%LEN(player_models);
  const MosPlayerModel *q=player_models+next;
  const MosBodyModel *m=(s->extra==1?origin_models:body_models)+i,*t=body_models+next;
  MosStage from={owner,0,-1,fourth?3:p->form},to={owner,1,-1,q->form};
  strcpy(from.identity,p->identity);strcpy(to.identity,q->identity);
  int counts[128]={0};uint32_t mask[128]={0};
  for(int j=q->offset;j<q->offset+q->count;j++){
   const MosPlayerGroup *g=player_groups+j;
   counts[g->detail]=g->count;mask[g->detail]=g->count==32?UINT32_MAX:(1u<<g->count)-1;
  }
  MosBodyDialogue cursor={0};MosBodyFollow plan={0};int last=-1,lastSource=-1,advanced=0;int64_t lastSprite=0;
  MosBodyObservation prior={0};
  for(int r=0;r<s->count;r++){
   const MosFollowSpan *h=follow_spans+s->first+r;
   const MosBodyWindow *w=(s->extra==1?origin_windows:body_windows)+h->window;
   const MosBodyKey *key=(s->extra==1?origin_keys:body_keys)+h->key;
   for(int sample=0;sample<3;sample++){
    int time=sample==0?h->start:sample==1?h->start+(h->end-h->start)/2:h->end-1;
    int rate=s->extra==1?origin_half_rates[h->window]:2;
    MosBodyObservation source=observed(m,p,w,key,w->offset+(int)((int64_t)(time-w->start)*rate/2));
    assert(source.timelineMicros==time);
    source.clip.displayedRank=from.form;
    if(!sample&&!r){
     parts++;
     plan=mos_body_follow_open(from,to,source,s->part,group(p,d)->count,counts,mask,NULL,t->digest,t->shared,mask);
     cursor=mos_body_dialogue_open(plan);
     if(!plan.playback){
      if(skipped<6)printf("hold origin=%s d=%d part=%d target=%s\n",p->model,d,s->part,q->model);
      skipped++;break;
     }
    }
    int dest=plan.plan.chosen.skill.set.detail,count=counts[dest];uint32_t live=mask[dest];
    if(lastSource>=0&&time>lastSource+1&&!sample){
     MosBodyObservation missing=source;
     missing.timelineMicros=time-1;missing.clipMicros--;
     assert(!AT(missing).sprite);holds++;
    }
    MosBodyPose desired=AT(source);
    assert(desired.sprite&&desired.timelineMicros>=last&&desired.part==plan.target);
    if(lastSprite&&lastSprite!=desired.sprite){
     assert(!CONFIRM(prior));changes++;advanced=1;
    }
    MosBodyObservation draw=render(desired,to.form);
    assert(CONFIRM(draw));
    if(s->extra==2){
     int alt=-1;
     for(int u=0;follow_branches[u].primary>=0;u++)
      if(follow_branches[u].primary==h->window)alt=follow_branches[u].alternative;
     assert(alt>=0);
     const MosBodyWindow *v=body_windows+alt;
     const MosBodyKey *k=body_keys+v->begin+(h->key-w->begin);
     MosBodyObservation other=observed(m,p,v,k,source.clipMicros);
     other.clip.displayedRank=from.form;
     assert(other.timelineMicros==time&&other.sprite!=source.sprite&&other.track!=source.track);
     if(!sample&&!r){
      MosBodyFollow second=mos_body_follow_open(from,to,other,s->part,group(p,d)->count,counts,mask,NULL,t->digest,t->shared,mask);
      assert(second.playback&&second.target==plan.target);branchStarts++;
     }
     MosBodyPose altPose=AT(other);
     assert(altPose.sprite==desired.sprite&&altPose.timelineMicros==desired.timelineMicros);
     assert(mos_body_follow_confirm(&plan,from,to,other,count,live,live,draw));
     MosBodyObservation mixed=other;mixed.sprite=source.sprite;assert(!AT(mixed).sprite);
     mixed=other;mixed.track=source.track;assert(!AT(mixed).sprite);
     mixed=source;mixed.binding=other.binding;assert(!AT(mixed).sprite);
     mixed=source;mixed.animation=other.animation;assert(!AT(mixed).sprite);
     mixed=source;mixed.track=0;assert(!AT(mixed).sprite);
     branchChecks++;
    }
    MosBodyFrame frame={from,to,source,draw,count,live,live};
    tick(&cursor,frame,next);
    prior=draw;
    last=desired.timelineMicros;lastSprite=desired.sprite;lastSource=time;frames++;
    MosStage end=to;end.live.action++;
    assert(!mos_body_follow_confirm(&plan,from,end,source,count,live,live,draw));late++;
   }
   if(!plan.playback)break;
  }
  passes+=advanced;
 }
 printf("parts=%d retained=%d confirmed=%d motion_changes=%d advanced_parts=%d original_gaps=%d stale_rejected=%d\n",parts,skipped,frames,changes,passes,holds,late);
 printf("models=%d events=%d distinct=%d audio_ack=%d bubble_ack=%d audio_only=%d bad_frames=%d dynamic=%d layers=%d\n",models,offers,covered,speech,captions,withoutCaption,negatives,conditional,layeredVoice);
 printf("parallel_starts=%d alternate_frames=%d mixed_rejected=%d\n",branchStarts,branchChecks,5*branchChecks);
 return !(parts==1549&&passes==parts&&branchStarts==1&&branchChecks==15&&changes&&holds&&frames==late&&!skipped&&offers==speech&&captions&&withoutCaption&&covered&&conditional&&layeredVoice);
}
