/* Content-only, supplied binding evidence, no game process. */
#define main earlier_follow_test
#include "test_body_follow.c"
#undef main
typedef struct {int start,end,elapsed,clipStart,offset;int64_t binding,track,animation,sprite;} MosBranchKey;
typedef struct {int model,detail,part,role,skill,variant,first,count,active;int64_t timeline;} MosBranchRow;
#include "player_branches.inc"
static int end(const MosBranchRow *r){return branch_keys[r->first+r->count-1].end;}
static MosStage stage(const MosBranchRow *r,int presented){
 const MosPlayerModel *m=player_models+r->model;
 MosStage s={owner,presented,-1,m->form};
 strcpy(s.identity,m->identity);return s;
}
static MosBodyObservation frame(const MosBranchRow *r,int time){
 const MosPlayerModel *p=player_models+r->model;
 const MosBodyModel *m=body_models+r->model;
 const MosBranchKey *a=branch_keys+r->first;
 MosClipEvent e={owner,191,p->model,group(p,r->detail)->names[r->part],r->detail,r->part,p->form};
 MosBodyObservation o={e,m->digest,m->animator,m->renderer,r->timeline,a->binding?a->binding:a->track,
  a->track,0,0,time,0,0,m->animator};
 for(int k=r->first;k<r->first+r->count;k++){
  const MosBranchKey *v=branch_keys+k;
  if(time<v->start||time>=v->end)continue;
  o.animation=v->animation;o.sprite=v->sprite;o.clipStartMicros=v->clipStart;o.clipMicros=time-v->clipStart+v->offset;
 }
 return o;
}
