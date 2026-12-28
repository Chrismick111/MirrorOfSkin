/* Multi-root poses use only visual curves. The original actor owns timing,
   damage, dialogue and all director callbacks, even on confirmation. */
#include "switch_types.inc"
#include "part_follow.inc"
static MosSwitchImage switch_time(const MosSwitchInput *in,int gap){
 MosSwitchImage empty={0};
 if(!in||!in->digest||!in->model||in->variant<0||in->variant>3||
    !current(in->from.live,in->visible.live)||in->visible.form||
    in->visible.presented<0||in->visible.presented>=SR_SG_STAGES||
    !sr_sg_id_valid(in->visible.identity)||!in->source.clip.look||
    in->source.clip.displayedRank!=in->from.form)return empty;
 int elapsed,total;
 if(!body_elapsed(in->from,in->source,&elapsed,&total)||elapsed<0||elapsed>=total)return empty;
 int d=in->requested?in->requested:6+source_tier(in->from,in->source.clip.detail);
 const SwitchAsset *first=NULL;
 int parts=0,length=0;
 for(size_t i=0;i<sizeof switch_assets/sizeof *switch_assets;i++){
  const SwitchAsset *s=switch_assets+i;
  if(s->detail!=d||strcmp(s->identity,in->visible.identity))continue;
  if(!first)first=s;
  if(first+parts!=s||s->parts!=first->parts||s->part!=parts||
     s->root!=in->root||s->animator!=in->animator||s->renderer!=in->renderer||
     strcmp(s->digest,in->digest)||strcmp(s->model,in->model)||
     s->duration<=0||s->duration>INT32_MAX-length)return empty;
  length+=s->duration;parts++;
 }
 if(!first)return part_at(in,d,elapsed,total,gap);
 if(parts!=first->parts)return empty;
 /* Concatenate the visible local cuts. A single coin still displays both
    halves of a two-cut motion. Never extend a cut into the held tail. */
 int t=(int)((int64_t)elapsed*length/total);
 for(int j=0;j<parts;j++){
  const SwitchAsset *s=first+j;
  if(t>=s->duration){t-=s->duration;continue;}
  for(int k=s->first;k<s->first+s->count;k++){
   const SwitchPose *p=switch_poses+k;
   if(t<p->start||t>=p->end)continue;
   MosBodyPose image={s->model,s->digest,"",s->name,d,s->part,t,0,t,
    s->animator,s->renderer,s->timeline,0,s->track,s->animation,0,
    switch_layers+p->first,p->count,0};
   return (MosSwitchImage){image,p->ids,p->roots,p->masks[in->variant]};
  }
  break;
 }
 return empty;
}
int mos_switch_confirm_step(const MosSwitchInput *in,const MosSwitchDraw *a,int gap){
 MosSwitchImage view=mos_switch_at_step(in,gap);
 MosBodyPose b=view.body;
 if(!b.model||!a||!current(a->owner,in->visible.live)||a->playback!=in->source.clip.playback||
    a->presented!=in->visible.presented||a->form!=in->visible.form||a->detail!=b.detail||
    a->part!=b.part||a->micros!=b.clipMicros||a->root!=in->root||a->animator!=b.animator||
    a->renderer!=b.renderer||a->animation!=b.animation||(!a->roots!=!view.roots)||a->rootCount!=view.rootCount||
    !a->layers||a->layerCount!=b.layerCount||a->visible!=view.visible||
    a->primaryHidden!=1||a->exclusive!=1)return 0;
 for(int k=0;k<a->rootCount;k++)if(a->roots[k]!=view.roots[k])return 0;
 for(int k=0;k<a->layerCount;k++)
  if(a->layers[k].renderer!=b.layers[k].renderer||a->layers[k].sprite!=b.layers[k].sprite)return 0;
 return 1;
}
MosSwitchImage mos_switch_at_step(const MosSwitchInput *in,int step){
 if(step<=0||step>1000000)return (MosSwitchImage){0};
 return switch_time(in,step);
}
MosSwitchImage mos_switch_at(const MosSwitchInput *in){
 return mos_switch_at_step(in,33334);
}
int mos_switch_confirm(const MosSwitchInput *in,const MosSwitchDraw *a){
 return mos_switch_confirm_step(in,a,33334);
}
