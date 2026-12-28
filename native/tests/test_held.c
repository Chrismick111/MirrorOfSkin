/* Readback and timing simulations only. No game playback. */
#define main run_follow_suite
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
static MosBodyObservation source_at(const MosFollowSlot *src,const MosFollowSpan *span,int t,int form){
 int i=src->model,x=src->extra==1;
 const MosBodyWindow *w=(x?origin_windows:body_windows)+span->window;
 const MosBodyKey *key=(x?origin_keys:body_keys)+span->key;
 int rate=x?origin_half_rates[span->window]:2;
 MosBodyObservation s=observed((x?origin_models:body_models)+i,player_models+i,w,key,
   w->offset+(int)((int64_t)(t-w->start)*rate/2));
 assert(s.timelineMicros==t);s.clip.displayedRank=form;
 return s;
}
typedef struct {
 int gap,phase,steps[6];
 int reference,corrected,miss,regressed,zero,single,replay,frames,invalid,voice,bubble,adjusted;
} Trial;
static Trial trials[]={
 {41667,35672,{41667,16667,23944,32442,11023,39600}},
 {33334,11000,{8333,21128,33334,12000,33333,17292}},
 {16667,15044,{16667,9029,7794,16667,16005,11120}},
 {50000,0,{16667,16666,50000,20834,33334,9030}}
};
static const MosFollowSlot *lookup[LEN(player_models)][128][32];

typedef struct {int model,detail,part,start,end,stop;} Hold;
static const Hold holds[]={
#include "held.inc"
};
static int before[4][3],after[4][3],bad,draws,recovered,startedLate,moved,still,committed,layered,stopped;
static MosBodyObservation observe(const MosFollowSlot *src,const Hold *h,int t,int form){
 for(int i=src->first;i<src->first+src->count;i++){
  const MosFollowSpan *v=follow_spans+i;
  if(t>=v->start&&t<v->end)return source_at(src,v,t,form);
 }
 if(t<h->start||t>=h->end)return (MosBodyObservation){0};
 const MosFollowSpan *v=follow_spans+src->first+src->count-1;
 MosBodyObservation obs=source_at(src,v,v->end-1,form);
 obs.timelineMicros=t;obs.clipMicros=h->stop+t-h->start;
 return obs;
}
static int nobs(const MosFollowSlot *s,int t){
 for(int j=s->first;j<s->first+s->count;j++){
  const MosFollowSpan *v=follow_spans+j;
  if(t>=v->start&&t<v->end)return 1;
 }
 return 0;
}
static const struct {const char *id;int index;} aliases[]={
#include "player_form_aliases.inc"
};
static const struct {int model,detail;} omitted[]={
#include "standalone_sparse.inc"
};
static void exercise(const Hold *h,int target,int z,int rank,const char *direct){
 const MosFollowSlot *src=lookup[h->model][h->detail][h->part];
 assert(src);
 const MosPlayerModel *a=player_models+h->model,*b=player_models+target;
 MosStage from={owner,0,-1,a->form},to={owner,1,-1,b->form};
 strcpy(from.identity,a->identity);strcpy(to.identity,direct?direct:b->identity);to.form=rank;
 int counts[128]={0};uint32_t mask[128]={0};
 for(int j=b->offset;j<b->offset+b->count;j++){
  const MosPlayerGroup *g=player_groups+j;
  counts[g->detail]=g->count;mask[g->detail]=g->attacks;
 }
 if(direct)for(int j=0;omitted[j].model>=0;j++)if(omitted[j].model==target){
  counts[omitted[j].detail]=0;mask[omitted[j].detail]=0;
 }
 const MosBodyModel *m=body_models+target;
 const Trial *test=trials+z;
 int coins=group(a,h->detail)->count;
 MosBodyObservation lead=observe(src,h,follow_spans[src->first].start,from.form);
 MosBodyFollow q=mos_body_follow_open(from,to,lead,h->part,coins,counts,mask,NULL,m->digest,m->shared,mask);
 assert(q.playback);
 int d=q.plan.chosen.skill.set.detail;
 MosBodyFrame f={from,to,lead,{0},counts[d],mask[d],mask[d]};
 MosWindup stream={0};
 int old=0,frames=0,delta=0,changed=0,tick=0;
 int64_t initial=0;
 MosBodyStream base=mos_body_stream_open(q,test->gap);
 for(int t=test->phase;t<h->end;t+=test->steps[tick++%6]){
  f.source=observe(src,h,t,from.form);
  int valid=mos_body_stream_at(&base,&f).sprite!=0;
  assert(valid==nobs(src,t));
  old+=valid;
  if(!f.source.sprite)continue;
  if(!frames){
   stream=mos_skill_stream_begin(&f,h->part,coins,counts,mask,NULL,m->digest,m->shared,mask,test->gap);
   assert(stream.strike.maxGapMicros&&stream.row==-1&&!stream.duration);
   if(t>=h->start)startedLate++;
  }
  if(t>=h->start){
   assert(!mos_body_stream_at(&base,&f).sprite);
   if(delta%2)f.source.clipMicros=h->stop;
   delta++;
  }
  MosBodyPose w=mos_windup_at(&stream,&f);
  assert(w.sprite&&w.part==q.target&&w.detail==d);
  if(!initial)initial=w.sprite;
  changed|=initial!=w.sprite;
  f.rendered=render(w,to.form);
  assert(mos_windup_confirm(&stream,&f));
  uint64_t bits=mos_windup_update(&stream,&f);
  assert(!mos_windup_update(&stream,&f)&&mos_windup_confirm(&stream,&f));
  for(int u=0;u<64;u++)if(bits&(UINT64_C(1)<<u)){
    MosControllerLine l=mos_windup_line(&stream,&f,u);
    assert(l.key&&mos_windup_delivered(&stream,&f,u,l,3)==l.available);
    assert(!mos_windup_delivered(&stream,&f,u,l,3));committed++;
  }
  frames++;
  if(t<h->start||delta!=1)continue;
  MosBodyFrame x;
#define NO(expr) do{x=f;expr;assert(!mos_windup_at(&stream,&x).sprite);bad++;}while(0)
  NO(x.source.timelineMicros=h->end);NO(x.source.animation++);NO(x.source.clipMicros=h->stop-1);
  NO(x.source.clipMicros=h->stop+t-h->start+1);NO(x.source.track++);NO(x.source.clip.playback++);
  NO(x.source.timeline++);NO(x.source.sprite++);NO(x.source.renderer++);NO(x.source.boundAnimator++);
  NO(x.source.digest="wrong");NO(x.source.clip.live.phase++);NO(x.visible.live.wearer++);
  NO(x.from.live.appearanceGeneration++);NO(x.source.clipStartMicros++);
  if(f.source.layerCount){NO(x.source.layers=NULL);layered++;}
  x=f;x.rendered.sprite++;assert(!mos_windup_confirm(&stream,&x));
  x=f;x.source.timelineMicros=h->end;
  assert(!mos_skill_stream_begin(&x,h->part,coins,counts,mask,NULL,m->digest,m->shared,mask,test->gap).strike.maxGapMicros);
  stopped++;
 }
 assert(old<=frames);
 before[z][old>1?2:old]++;after[z][frames>1?2:frames]++;
 if(frames>=2){
  if(changed){moved++;if(old<2)recovered++;}
  else{if(still<5)printf("static %d %d %d -> %d mode %d frames %d\n",h->model,h->detail,h->part,target,z,frames);still++;}
 }
 draws+=frames;
}
int main(void){
 setvbuf(stdout,NULL,_IONBF,0);
 for(int i=0;i<(int)LEN(follow_slots);i++){
  const MosFollowSlot *s=follow_slots+i;lookup[s->model][s->detail][s->part]=s;
 }
 for(int k=0;k<(int)LEN(holds);k++)
  for(int j=0;j<(int)LEN(player_models);j++)
   for(int z=0;z<4;z++){
    const MosPlayerModel *b=player_models+j;
    for(int rank=b->form;rank<=(!strcmp(b->identity,"11115")?3:b->form);rank++)
     exercise(holds+k,j,z,rank,NULL);
    for(int a=0;a<(int)LEN(aliases);a++)
     if(aliases[a].index==j)exercise(holds+k,j,z,0,aliases[a].id);
   }
 for(int z=0;z<4;z++)
  printf("gap=%d zero=%d->%d single=%d->%d multiple=%d->%d\n",trials[z].gap,
    before[z][0],after[z][0],before[z][1],after[z][1],before[z][2],after[z][2]);
 printf("rows=%zu observations=%d moved=%d stationary=%d restored=%d late=%d checks=%d layered=%d stop=%d cues=%d\n",
      LEN(holds),draws,moved,still,recovered,startedLate,bad,layered,stopped,committed);
 for(int z=0;z<4;z++)assert(after[z][0]==0&&after[z][1]+after[z][2]==216*12);
 assert(LEN(holds)==12&&recovered&&startedLate&&bad&&layered&&stopped&&committed&&!still);
 return 0;
}
