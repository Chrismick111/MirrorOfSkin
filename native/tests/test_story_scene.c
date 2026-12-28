/* Offline actor evidence. Neither camera nor linked/partner timelines may run. */
#define main stock_player_tests
#include "test_body_follow.c"
#undef main
typedef struct {int model,detail,part,extra,first,count,total;} MosFollowSlot;
typedef struct {int start,end,window,key,elapsed;} MosFollowSpan;
typedef struct {int primary,alternative;} MosFollowTwin;
#include "player_body_clock.inc"
#include "story_frames.inc"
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
#include "scene_follow_types.inc"
#include "scene_sprites.inc"
static int rejected;
#define NO(ch) do{MosSceneObservation bad=o;ch;assert(!mos_story_scene_at(&bad).sprite);assert(!mos_story_scene_confirm(&bad,draw));rejected++;}while(0)
#define STALE(ch) do{MosSceneImage bad=draw;ch;assert(!mos_story_scene_confirm(&o,bad));rejected++;}while(0)
static void check_frame(MosSceneObservation o,int64_t expected,const MosBodyModel *target){
 MosSceneImage proposal=mos_story_scene_at(&o);
 assert(proposal.sprite==expected&&expected);
 MosSceneImage draw={owner,o.source.clip.playback,0,1,8,o.source.clip.part,o.source.timelineMicros,
                     target->animator,target->renderer,expected};
 assert(mos_story_scene_confirm(&o,draw));
 NO(bad.active.outputs=2);NO(bad.active.activeAndEnabled=0);NO(bad.active.playing=0);
 NO(bad.active.owner.wearer++);NO(bad.active.owner.phase++);NO(bad.active.playback++);
 NO(bad.active.director++);NO(bad.active.animator++);NO(bad.active.timeline++);
 NO(bad.active.timelineMicros++);NO(bad.active.track++);NO(bad.active.animation++);
 NO(bad.source.sprite++);NO(bad.source.timeline++);NO(bad.source.track++);
 NO(bad.source.clipMicros++);NO(bad.source.clipStartMicros++);NO(bad.source.boundAnimator=0);
 NO(bad.source.renderer++);NO(bad.source.layerCount=1);NO(bad.source.binding=0);
 NO(bad.source.clip.live.action++);NO(bad.source.clip.timeline="Grab");NO(bad.source.clip.part=-1);
 NO(bad.source.clip.look="Other");NO(bad.source.digest="bad");NO(bad.source.sharedDigest=NULL);
 NO(bad.targetShared="bad");NO(bad.targetDigest=NULL);NO(bad.visible.live.appearanceGeneration++);
 NO(bad.visible.form=1);NO(bad.from.form++);NO(bad.visible.presented=-1);
 NO(bad.source.clip.detail=12);NO(bad.source.clip.part=32);
 NO(bad.source.animation++;bad.active.animation++);
 NO(bad.source.track++;bad.source.binding++;bad.active.track++);
 STALE(bad.sprite++);STALE(bad.playback++);STALE(bad.part++);STALE(bad.detail++);
 STALE(bad.owner.wearer++);STALE(bad.owner.action++);STALE(bad.owner.appearanceGeneration++);
 STALE(bad.animator++);STALE(bad.renderer++);STALE(bad.timeMicros++);
 STALE(bad.sourceStage++);STALE(bad.targetStage++);
}
static int audio,bubbles;
static void speech(MosSceneObservation o,const MosSceneSlice *w,const MosBodyModel *target,int form){
 const char *keys[2][3]={{"battle_8099_s2_1-02","battle_8099_s2_1-01","battle_8099_s3_1-06"},
                         {"7SV-BV-024-1","7SV-BV-024-2","7SV-BV-024-3"}};
 int times[]={283333,333333,483333};
 int t=times[w->part];
 if(t<w->lo||t>=w->hi)return;
 o.source.timelineMicros=o.active.timelineMicros=t;
 o.source.clipMicros=w->offset+t-w->begin;
 const MosSceneCue *cue=scene_cues+form*3+w->part;
 MosFormEvent e={o.source.clip,o.source.digest,cue->trigger,t};
 memcpy(e.guid,cue->original,sizeof e.guid);
 MosSceneImage draw={owner,e.clip.playback,0,1,8,w->part,t,target->animator,target->renderer,w->targetSprite};
 MosSceneSpeech cursor=mos_scene_speech_open(&o);
 assert(cursor.cue&&mos_story_scene_confirm(&o,draw));
 MosSceneLine line=mos_scene_speech_line(&cursor,&o,draw,e);
 unsigned caption=(form==1&&w->part>0)?MOS_BUBBLE:0;
 assert(line.line.row&&!strcmp(line.line.key,keys[form][w->part])&&line.line.available==(MOS_AUDIO|caption));
 assert(!cursor.delivered&&!memcmp(line.guid,cue->guid,sizeof line.guid));
 MosSceneSpeech staleCursor=cursor;
 staleCursor.cue=scene_cues+3*(1-form)+w->part;
 assert(!mos_scene_speech_line(&staleCursor,&o,draw,e).line.row);
 staleCursor=cursor;staleCursor.original.first=scene_cues;
 assert(!mos_scene_speech_line(&staleCursor,&o,draw,e).line.row);
 MosSceneObservation swap=o;
 swap.visible.presented++;MosSceneImage swapped=draw;swapped.targetStage++;
 assert(!mos_scene_speech_line(&cursor,&swap,swapped,e).line.row);
 MosFormEvent other=e;other.guid[2]++;
 assert(!mos_scene_speech_line(&cursor,&o,draw,other).line.row);
 other=e;other.startMicros++;
 assert(!mos_scene_speech_line(&cursor,&o,draw,other).line.row);
 other=e;other.clip.live.wearer++;
 assert(!mos_scene_speech_line(&cursor,&o,draw,other).line.row);
 other=e;other.clip.playback++;
 assert(!mos_scene_speech_line(&cursor,&o,draw,other).line.row);
 MosSceneImage stale=draw;stale.sprite++;
 assert(!mos_scene_speech_delivered(&cursor,&o,stale,e,line,MOS_AUDIO));
 MosSceneLine wrong=line;wrong.guid[0]++;
 assert(!mos_scene_speech_delivered(&cursor,&o,draw,e,wrong,MOS_AUDIO));
 assert(!mos_scene_speech_delivered(&cursor,&o,draw,e,line,0));
 assert(!mos_scene_speech_delivered(&cursor,&o,draw,e,line,8));
 assert(!cursor.delivered);
 unsigned first=(w->part==2&&caption)?MOS_BUBBLE:MOS_AUDIO;
 assert(mos_scene_speech_delivered(&cursor,&o,draw,e,line,first)==first);
 assert(!mos_scene_speech_delivered(&cursor,&o,draw,e,line,first));
 unsigned rest=(MOS_AUDIO|caption)&~first;
 assert(mos_scene_speech_line(&cursor,&o,draw,e).line.available==rest);
 assert(mos_scene_speech_delivered(&cursor,&o,draw,e,line,MOS_AUDIO|MOS_BUBBLE)==rest);
 assert(!mos_scene_speech_line(&cursor,&o,draw,e).line.row);
 assert(!mos_scene_speech_delivered(&cursor,&o,draw,e,line,MOS_AUDIO|MOS_BUBBLE));
 assert(cursor.delivered==(MOS_AUDIO|caption));
 printf("voice %s -> %s caption=%d\n",e.key,line.line.key,!!caption);
 audio++;bubbles+=!!caption;
}
int main(void){
 int total=0,edges=0,base=0,gaps=0,clamped=0;
 assert(!mos_story_scene_at(NULL).sprite);
 for(size_t h=0;h<LEN(scene_pairs);h++){
  const MosScenePair *pair=scene_pairs+h;
  const MosBodyModel *target=NULL;
  for(size_t j=0;j<LEN(story_models);j++)if(!strcmp(story_models[j].model,pair->target))target=story_models+j;
  const MosBodyModel *src=NULL;
  for(size_t j=0;j<LEN(body_models);j++)if(!strcmp(body_models[j].model,pair->source))src=body_models+j;
  assert(target&&src&&pair->detail==8);
  MosSceneObservation o={0};
  o.from.live=o.visible.live=owner;o.visible.presented=1;
  strcpy(o.from.identity,"10715");sprintf(o.visible.identity,"story_%s",pair->target);
  o.targetDigest=target->digest;o.targetShared=target->shared;
  int counts[128]={0};uint32_t bits[128]={0};
  counts[7]=counts[8]=3;counts[9]=2;bits[7]=bits[8]=7;bits[9]=3;
  assert(mos_stage_attack(o.visible,pair->source,counts,bits,NULL,8,2,3).skill.route==MOS_AUTHORED_ONLY);
  int seen=0;
  for(int i=0;i<pair->count;i++){
   const MosSceneSlice *w=scene_slices+pair->first+i;
   MosClipEvent c={owner,82+w->part,src->model,w->name,8,w->part,0};
   seen|=1<<w->part;
   for(int j=0;j<2;j++){
    int time=j?w->hi-1:w->lo,local=w->offset+time-w->begin;
    o.source=(MosBodyObservation){c,src->digest,src->animator,src->renderer,w->timeline,w->track,w->track,
             w->animation,w->sourceSprite,time,local,w->begin,src->animator,NULL,0,src->shared};
    o.active=(MosTrackActivity){owner,c.playback,pair->director,src->animator,w->timeline,w->track,
                 w->animation,time,1,1,1};
    check_frame(o,w->targetSprite,target);edges++;
    if(!j)speech(o,w,target,(int)h);
    if(local>w->stop){
     o.source.clipMicros=w->stop;
     check_frame(o,w->targetSprite,target);clamped++;
    }
    if(!j&&!w->lo&&w->part==2){
     /* AP68 matrix probe at the first source frame with a known body. */
     int tested=0;
     for(size_t k=0;k<LEN(follow_slots);k++){
      const MosFollowSlot *slot=follow_slots+k;
      if(slot->model!=src-body_models||slot->detail!=8||slot->part!=2)continue;
      MosBodyObservation in=input_at(slot,0);
      in.clip.displayedRank=0;
      assert(!mos_body_follow_open(o.from,o.visible,in,2,3,counts,bits,NULL,
             target->digest,target->shared,bits).playback);
      MosSceneObservation obs=o;
      obs.source=in;obs.active.playback=in.clip.playback;
      assert(mos_story_scene_at(&obs).sprite==-3827867379999604189LL);
      tested++;base++;
     }
     assert(tested==1);
    }
   }
   o.source.timelineMicros=o.active.timelineMicros=w->hi;
   o.source.clipMicros=w->offset+w->hi-w->begin;
   if(i+1==pair->count||w[1].part!=w->part||w[1].lo>w->hi){
    assert(!mos_story_scene_at(&o).sprite);gaps++;
   }
   total++;
  }
  printf("scene %s slices=%d partMask=%d\n",pair->target,pair->count,seen);
  assert(seen==7);
 }
 printf("directed_pairs=%d parts=6 slices=%d edges=%d clamped=%d gaps=%d rejected=%d\n",base,total,edges,clamped,gaps,rejected);
 printf("audio=%d bubbles=%d\n",audio,bubbles);
 return !(audio==6&&bubbles==2&&base==2&&edges==68&&clamped==2&&gaps==12&&rejected>3000);
}
