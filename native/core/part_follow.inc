/* Local, single animated sprite among fixed layers. No controller calls.
   Clip-local time excludes gaps between cuts. Preserve a minimum dwell
   for each distinct pose, even if its last authored key lasts only 1/60 s. */
typedef struct {
 const char *model,*identity,*digest,*name;
 int detail,start,offset,lo,hi;
 int64_t root,animator,renderer,timeline,track,animation;
 MosBodyLayer layers[3];
} PartKey;
#include "part_keys.inc"

/* Find one continuous frame in the original clock. Compressed time alone
   cannot establish this across an arbitrary number of attack gaps. */
static int part_boundary(const MosFollowSlot *slot,int edge,int dir,int dwell){
 int available=0,prev=-1;
 for(int j=0;j<slot->count;j++){
  const MosFollowSpan *v=follow_spans+slot->first+(dir>0?j:slot->count-1-j);
  int lo=v->elapsed,hi=lo+(v->end-v->start);
  if(dir>0?hi<=edge:lo>=edge)continue;
  if((dir>0?v->start:v->end)!=prev)available=0;
  prev=dir>0?v->end:v->start;
  if(dir>0&&lo<edge)lo=edge;
  if(dir<0&&hi>edge)hi=edge;
  available+=hi-lo;
  if(available>=dwell)return dir>0?hi-(available-dwell):lo+(available-dwell);
 }
 return -1;
}
static MosSwitchImage part_at(const MosSwitchInput *in,int d,int elapsed,int total,int gap){
 MosSwitchImage empty={0};
 if(in->variant)return empty;
 const PartKey *first=NULL;
 int count=0,length=0,poses=0;
 /* Explicit choices must exist. In automatic mode the last available
    attack supplies only its visuals to a higher skill tier. */
 if(!in->requested&&d==9)d=8;
 for(size_t i=0;i<sizeof part_keys/sizeof *part_keys;i++){
  const PartKey *k=part_keys+i;
  if(k->detail!=d||strcmp(k->identity,in->visible.identity))continue;
  if(!first)first=k;
  if(first+count!=k||k->lo!=length||k->hi<=k->lo||k->root!=in->root||
     k->animator!=in->animator||k->renderer!=in->renderer||
     strcmp(k->model,in->model)||strcmp(k->digest,in->digest))return empty;
  if(!count||memcmp(k->layers,k[-1].layers,sizeof k->layers))poses++;
  length=k->hi;count++;
 }
 if(!first||poses<2)return empty;
 const MosPlayerModel *p=player_model(in->source.clip.look,in->source.clip.displayedRank);
 if(!p)return empty;
 const MosFollowSlot *slot=follow_slot((int)(p-player_models),in->source.clip.detail,in->source.clip.part);
 if(!slot||total!=slot->total)return empty;
 int latest[sizeof part_keys/sizeof *part_keys],at=0;
 int bound=total;
 for(int j=poses-1;j>=0;j--){
  bound=part_boundary(slot,bound,-1,gap);
  if(bound<0)return empty;
  latest[j]=bound;
 }
 for(int j=0,pose=0;j<count;pose++){
  int i=j++;
  while(j<count&&!memcmp(first[i].layers,first[j].layers,sizeof first[i].layers))j++;
  int width=first[j-1].hi-first[i].lo;
  int earliest=part_boundary(slot,at,1,gap);
  int last=pose+1<poses?latest[pose+1]:total;
  if(earliest<0||earliest>last)return empty;
  int end=body_scale(first[j-1].hi,length,total);
  if(end<earliest)end=earliest;
  if(end>last)end=last;
  if(elapsed>=end){at=end;continue;}
  int t=first[i].lo+body_scale(elapsed-at,end-at,width);
  for(;i<j;i++){
   const PartKey *k=first+i;
   if(t>=k->hi)continue;
   MosBodyPose b={k->model,k->digest,"",k->name,d,0,k->start+t-k->offset,k->start,t,
    k->animator,k->renderer,k->timeline,k->track,k->track,k->animation,0,k->layers,3,0};
   return (MosSwitchImage){b,NULL,0,7};
  }
 }
 return empty;
}
