#include "actor_types.inc"
MosCostumePicture mos_costume_at(const MosCostumeInput *in){
 MosCostumePicture p={0};
 if(!in)return p;
 const MosSwitchInput *a=&in->actor;
 if(!in->controller){
  p.image=mos_switch_at(a);
  return p;
 }
 if(!a->digest||!a->model||a->variant||!current(a->from.live,a->visible.live)||
    a->visible.form||a->visible.presented<0||a->visible.presented>=SR_SG_STAGES||
    !sr_sg_id_valid(a->visible.identity)||!a->source.clip.look||
    a->source.clip.displayedRank!=a->from.form||
    (a->requested&&(a->requested<7||a->requested>15)))return p;
 int elapsed,total;
 if(!body_elapsed(a->from,a->source,&elapsed,&total)||elapsed<0||elapsed>=total)return p;
 int tier=a->requested?a->requested-6:source_tier(a->from,a->source.clip.detail);
 const ActorClip *match=NULL,*only=NULL;
 int count=0;
 for(size_t j=0;j<sizeof actor_clips/sizeof *actor_clips;j++){
  const ActorClip *c=actor_clips+j;
  if(strcmp(c->identity,a->visible.identity))continue;
  if(c->controller!=in->controller||c->root!=a->root||c->animator!=a->animator||
     c->renderer!=a->renderer||strcmp(c->model,a->model)||strcmp(c->digest,a->digest))return p;
  if(c->tier==tier)match=c;
  only=c;count++;
 }
 /* Only automatic mode may reuse a sole authored skill for empty states. */
 if(!match&&!a->requested&&count==1)match=only;
 if(!match)return p;
 int t=(int)((int64_t)elapsed*match->duration/total);
 for(int k=match->first;k<match->first+match->count;k++){
  const ActorFrame *f=actor_frames+k;
  if(t<f->start||t>=f->end)continue;
  const MosBodyLayer *layers=actor_layers+f->first;
  int64_t mainSprite=f->count==1?layers[0].sprite:0;
  p.controller=in->controller;p.state=match->state;
  p.requestedTier=tier;p.clipTier=match->origin;
  p.image.visible=f->mask;
  p.image.body=(MosBodyPose){match->model,match->digest,"",match->clip,6+match->tier,0,t,0,t,
     match->animator,match->renderer,0,0,0,match->animation,mainSprite,layers,f->count,0};
  return p;
 }
 return p;
}
int mos_costume_confirm(const MosCostumeInput *in,const MosCostumeDraw *out){
 if(!in||!out||in->controller!=out->controller)return 0;
 if(!in->controller)return !out->state&&!out->localClipEvaluated&&mos_switch_confirm(&in->actor,&out->actor);
 MosCostumePicture p=mos_costume_at(in);
 MosBodyPose b=p.image.body;
 const MosSwitchInput *src=&in->actor;
 const MosSwitchDraw *a=&out->actor;
 if(!b.model||p.state!=out->state||out->localClipEvaluated!=1||
    !current(a->owner,src->visible.live)||a->playback!=src->source.clip.playback||
    a->presented!=src->visible.presented||a->form!=src->visible.form||
    a->detail!=b.detail||a->part!=b.part||a->micros!=b.clipMicros||
    a->root!=src->root||a->animator!=b.animator||a->renderer!=b.renderer||
    a->animation!=b.animation||a->rootCount||a->roots||a->layerCount!=b.layerCount||
    !a->layers||a->primaryHidden!=(!b.sprite)||a->exclusive!=1||a->visible!=p.image.visible)return 0;
 for(int j=0;j<b.layerCount;j++){
  if(a->layers[j].renderer!=b.layers[j].renderer||a->layers[j].sprite!=b.layers[j].sprite)return 0;
 }
 return 1;
}
