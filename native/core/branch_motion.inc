/* These are separate from the normal coin mask. Only sample the worn body.
   A renderer binding is required even when there is no active sprite yet. */
typedef struct {
 int start,end,elapsed,clipStart,offset;
 int64_t binding,track,animation,sprite;
} MosBranchKey;
typedef struct {
 int model,detail,part,role,skill,variant,first,count,active;
 int64_t timeline;
} MosBranchRow;
#include "player_branches.inc"
#define MOS_BRANCH_COUNT ((int)(sizeof branch_rows/sizeof *branch_rows))
static int branch_index(MosStage stage,MosBodyObservation o){
 MosClipEvent c=o.clip;
 if(!c.playback||!c.live.action||!c.timeline||!o.digest||!o.track||!o.boundAnimator||
    o.layerCount||(o.sharedDigest&&*o.sharedDigest)||!bind_stage(stage,&c))return -1;
 const MosPlayerModel *actor=stage_player(&stage);
 const MosPlayerGroup *group=player_group(actor,c.detail);
 if(!actor||!group||c.part<0||c.part>=group->count||strcmp(actor->model,c.look)||
    strcmp(c.timeline,group->names[c.part]))return -1;
 int id=(int)(actor-player_models);
 const MosBodyModel *body=body_models+id;
 if(strcmp(o.digest,body->digest)||o.animator!=body->animator||o.boundAnimator!=body->animator||
    o.renderer!=body->renderer)return -1;
 for(int i=0;i<MOS_BRANCH_COUNT;i++){
  const MosBranchRow *r=branch_rows+i;
  if(id!=r->model||r->detail!=c.detail||r->part!=c.part||o.timeline!=r->timeline)continue;
  const MosBranchKey *first=branch_keys+r->first;
  if(first->track==o.track&&o.binding==(first->binding?first->binding:first->track))return i;
 }
 return -1;
}
static int branch_compatible(const MosBranchRow *a,const MosBranchRow *b){
 return a->role==b->role&&a->skill==b->skill&&a->variant==b->variant&&
        a->detail==b->detail&&a->part==b->part;
}
static int branch_end(const MosBranchRow *row){
 return branch_keys[row->first+row->count-1].end;
}
static const MosBranchKey *branch_key(const MosBranchRow *r,int time){
 for(int i=r->first;i<r->first+r->count;i++){
  const MosBranchKey *k=branch_keys+i;
  if(k->start<=time&&time<k->end)return k;
 }
 return NULL;
}
static int branch_image(MosBodyObservation o,const MosBranchKey *k){
 return k&&k->sprite==o.sprite&&k->animation==o.animation&&o.clipStartMicros==k->clipStart&&
        o.clipMicros==o.timelineMicros-k->clipStart+k->offset;
}
MosBranchPlay mos_branch_open(const MosBodyFrame *f){
 MosBranchPlay empty={0};
 if(!f||!current(f->from.live,f->visible.live)||f->source.clip.playback!=f->rendered.clip.playback)return empty;
 int a=branch_index(f->from,f->source),b=branch_index(f->visible,f->rendered);
 if(a<0||b<0||!branch_compatible(branch_rows+a,branch_rows+b))return empty;
 int now=f->source.timelineMicros;
 if(now<0||now>=branch_end(branch_rows+a))return empty;
 MosBranchPlay p={f->from.live,f->source.clip.playback,a,b,f->from.presented,f->visible.presented,
                  f->from.form,f->visible.form,-1,-1};
 p.lines=mos_form_open(f->visible,f->rendered.clip,f->rendered.digest);
 return p;
}
int mos_branch_time(const MosBranchPlay *p,const MosBodyFrame *f){
 if(!p||!p->playback||!f||!current(p->owner,f->from.live)||!current(p->owner,f->visible.live)||
    p->playback!=f->source.clip.playback||p->playback!=f->rendered.clip.playback||
    p->fromStage!=f->from.presented||p->toStage!=f->visible.presented||
    p->fromForm!=f->from.form||p->toForm!=f->visible.form||
    p->fromRow<0||p->toRow<0||p->fromRow>=MOS_BRANCH_COUNT||p->toRow>=MOS_BRANCH_COUNT||
    branch_index(f->from,f->source)!=p->fromRow||branch_index(f->visible,f->rendered)!=p->toRow)return -1;
 const MosBranchRow *a=branch_rows+p->fromRow,*b=branch_rows+p->toRow;
 int t=f->source.timelineMicros;
 if(!branch_compatible(a,b)||t<0||t<p->lastSource||t>=branch_end(a))return -1;
 const MosBranchKey *key=branch_key(a,t);
 if(key&&!branch_image(f->source,key))return -1;
 return body_scale(t,branch_end(a),branch_end(b));
}
MosBodyPose mos_branch_at(const MosBranchPlay *p,const MosBodyFrame *f){
 MosBodyPose keep={0};
 int t=mos_branch_time(p,f);
 if(t<0||!branch_key(branch_rows+p->fromRow,f->source.timelineMicros))return keep;
 const MosBranchRow *r=branch_rows+p->toRow;
 const MosBranchKey *k=branch_key(r,t);
 if(!k)return keep;
 const MosBodyModel *m=body_models+r->model;
 const MosPlayerGroup *g=player_group(player_models+r->model,r->detail);
 return (MosBodyPose){m->model,m->digest,m->shared,g->names[r->part],r->detail,r->part,t,k->clipStart,
   t-k->clipStart+k->offset,m->animator,m->renderer,r->timeline,k->binding?k->binding:k->track,
   k->track,k->animation,k->sprite};
}
int mos_branch_confirm(const MosBranchPlay *p,const MosBodyFrame *f){
 MosBodyPose w=mos_branch_at(p,f);
 return w.sprite&&f->rendered.timelineMicros==w.timelineMicros&&f->rendered.sprite==w.sprite&&
        f->rendered.animation==w.animation&&f->rendered.clipStartMicros==w.clipStartMicros&&
        f->rendered.clipMicros==w.clipMicros;
}
static int branch_clock(const MosBranchPlay *p,const MosBodyFrame *f){
 int t=mos_branch_time(p,f);
 if(t<0||t!=f->rendered.timelineMicros)return -1;
 const MosBranchRow *a=branch_rows+p->fromRow,*r=branch_rows+p->toRow;
 /* An authored lead-in can end at different times on the two actors.
    Only an independently observed target frame can justify its dialogue.
    Never authorize a new draw here, or cross an internal blank cut. */
 int src=f->source.timelineMicros;
 int lead=src<branch_keys[a->first].start;
 if(lead&&(f->source.sprite||f->source.animation))return -1;
 if(!lead&&!branch_key(a,src))return -1;
 if(t>=branch_keys[r->first].start){
  if(lead){
   const MosBranchKey *shown=branch_key(r,t);
   if(!branch_image(f->rendered,shown)||f->rendered.track!=shown->track||
      f->rendered.binding!=(shown->binding?shown->binding:shown->track))return -1;
  }else if(!mos_branch_confirm(p,f))return -1;
 }else if(f->rendered.sprite||f->rendered.animation)return -1;
 return t;
}
/* A delayed sample may cross adjacent keys, never a blank interval. */
static int branch_run_start(const MosBranchRow *r,int t){
 const MosBranchKey *k=branch_key(r,t);
 if(!k)return -1;
 while(k>branch_keys+r->first&&k[-1].end==k->start)--k;
 return k->start;
}
uint64_t mos_branch_update(MosBranchPlay *p,const MosBodyFrame *f){
 int t=branch_clock(p,f);
 if(t<0||f->source.timelineMicros<=p->lastSource||t<p->lastTarget)return 0;
 int old=p->lastTarget;
 p->lastSource=f->source.timelineMicros;p->lastTarget=t;p->due=0;
 const MosFormCue *first=p->lines.first;
 if(!first||t==old)return 0;
 const MosBranchRow *a=branch_rows+p->fromRow,*b=branch_rows+p->toRow;
 int start=branch_keys[b->first].start;
 int floor=0;
 if(t>=start){
  int initial=branch_keys[a->first].start;
  int source=p->lastSource<initial?0:branch_run_start(a,p->lastSource);
  floor=branch_run_start(b,t);
  if(source<0||floor<0)return 0;
  /* The first visible key continues the verified lead-in. Later
     discontinuities still bound which earlier markers can be offered. */
  int projected=source==initial?0:body_scale(source,branch_end(a),branch_end(b));
  if(projected>floor)floor=projected;
 }
 for(const MosFormCue *r=first;r<form_cues+sizeof form_cues/sizeof *form_cues;r++){
  if(r!=first&&!r->slot)break;
  if(r->slot<0||r->slot>=64||r->startMicros<=old||r->startMicros>t)continue;
  if(old<0&&r->startMicros!=t)continue;
  if(r->startMicros<floor)continue;
  p->due|=UINT64_C(1)<<r->slot;
 }
 return p->due;
}
static int branch_event(const MosBranchPlay *p,const MosBodyFrame *f,int slot,MosFormEvent *event){
 if(!p||!f||slot<0||slot>=64||!(p->due&(UINT64_C(1)<<slot))||!p->lines.first||
    p->lastSource!=f->source.timelineMicros||p->lastTarget<0||branch_clock(p,f)!=p->lastTarget)return 0;
 const MosFormCue *first=p->lines.first;
 for(const MosFormCue *r=first;r<form_cues+sizeof form_cues/sizeof *form_cues;r++){
  if(r!=first&&!r->slot)break;
  if(r->slot!=slot)continue;
  *event=(MosFormEvent){f->rendered.clip,f->rendered.digest,r->key,r->startMicros};
  memcpy(event->guid,r->guid,sizeof event->guid);
  return 1;
 }
 return 0;
}
MosControllerLine mos_branch_line(const MosBranchPlay *p,const MosBodyFrame *f,int slot){
 MosFormEvent event;
 if(!branch_event(p,f,slot,&event))return (MosControllerLine){0};
 return mos_form_marker(&p->lines,f->visible,event);
}
unsigned mos_branch_delivered(MosBranchPlay *p,const MosBodyFrame *f,int slot,
                              MosControllerLine line,unsigned confirmed){
 MosFormEvent event;
 if(!branch_event(p,f,slot,&event))return 0;
 return mos_form_delivered(&p->lines,f->visible,event,line,confirmed);
}
#undef MOS_BRANCH_COUNT
