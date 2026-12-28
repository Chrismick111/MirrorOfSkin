#include "scene_follow_types.inc"
#include "scene_sprites.inc"
MosSceneImage mos_story_scene_at(const MosSceneObservation *o){
 MosSceneImage none={0};
 if(!o||!o->targetDigest||!current(o->from.live,o->visible.live)||
    o->from.form!=0||o->visible.form!=0||o->visible.presented<0||o->visible.presented>=SR_SG_STAGES)return none;
 const MosBodyObservation *v=&o->source;
 const MosTrackActivity *a=&o->active;
 MosClipEvent c=v->clip;
 if(!c.playback||!c.live.action||!c.look||!c.timeline||c.displayedRank!=o->from.form||
    !v->digest||!v->sharedDigest||!v->sprite||v->layerCount||v->timelineMicros<0||
    v->clipMicros<0||!bind_stage(o->from,&c)||!current(c.live,a->owner)||
    a->playback!=c.playback||a->animator!=v->animator||v->boundAnimator!=v->animator||
    a->playing!=1||a->outputs!=1||a->activeAndEnabled!=1||a->track!=v->track||
    a->timeline!=v->timeline||a->animation!=v->animation||a->timelineMicros!=v->timelineMicros)return none;
 int idx=story_index(o->visible);
 if(idx<0)return none;
 const MosBodyModel *dest=story_models+idx;
 const MosPlayerModel *player=player_model(c.look,o->from.form);
 if(!player||strcmp(player->model,c.look)||strcmp(player->identity,o->from.identity))return none;
 const MosBodyModel *src=body_models+(player-player_models);
 const MosPlayerGroup *g=player_group(player,c.detail);
 if(!g||c.part>=g->count||strcmp(g->names[c.part],c.timeline)||
    v->animator!=src->animator||v->renderer!=src->renderer||strcmp(src->model,c.look)||
    strcmp(src->digest,v->digest)||strcmp(src->shared,v->sharedDigest)||
    strcmp(dest->digest,o->targetDigest)||strcmp(dest->shared,o->targetShared?o->targetShared:""))return none;
 MosSceneImage result={0};
 for(size_t i=0;i<sizeof scene_pairs/sizeof *scene_pairs;i++){
  const MosScenePair *p=scene_pairs+i;
  if(p->detail!=c.detail||p->director!=a->director||strcmp(p->source,c.look)||
     strcmp(p->target,dest->model)||strcmp(p->digest,src->digest)||strcmp(p->shared,src->shared)||
     strcmp(p->targetDigest,dest->digest)||strcmp(p->targetShared,dest->shared))continue;
  for(int j=p->first;j<p->first+p->count;j++){
   const MosSceneSlice *r=scene_slices+j;
   if(r->part!=c.part||strcmp(r->name,c.timeline)||r->timeline!=v->timeline||
      r->track!=v->track||r->animation!=v->animation||v->clipStartMicros!=r->begin||
      v->timelineMicros<r->lo||v->timelineMicros>=r->hi||r->sourceSprite!=v->sprite)continue;
   /* An unassigned serialized track can only be used when the current
      output resolves that same track back to the wearer. */
   if(v->binding!=r->track)return none;
   int64_t local=(int64_t)r->offset+v->timelineMicros-r->begin;
   if(v->clipMicros!=local&&!(local>=r->stop&&v->clipMicros==r->stop))return none;
   if(result.sprite)return none;
   result=(MosSceneImage){c.live,c.playback,o->from.presented,o->visible.presented,
           c.detail,c.part,v->timelineMicros,dest->animator,dest->renderer,r->targetSprite};
  }
 }
 return result;
}
int mos_story_scene_confirm(const MosSceneObservation *o,MosSceneImage seen){
 MosSceneImage want=mos_story_scene_at(o);
 return want.sprite&&want.sprite==seen.sprite&&current(want.owner,seen.owner)&&
        want.playback==seen.playback&&want.sourceStage==seen.sourceStage&&
        want.targetStage==seen.targetStage&&want.detail==seen.detail&&want.part==seen.part&&
        want.timeMicros==seen.timeMicros&&want.animator==seen.animator&&want.renderer==seen.renderer;
}
