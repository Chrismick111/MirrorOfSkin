#include "spine_types.inc"
MosSpinePicture mos_spine_follow_at(const MosSpineInput *in){
 MosSpinePicture none={0};
 if(!in||!in->asset.bundleSha256||!in->model||in->coins<1||in->coins>32||
    in->order<0||in->order>=in->coins||!in->source.clip.look||
    in->source.clip.displayedRank!=in->from.form||
    !current(in->from.live,in->visible.live)||in->visible.form||
    in->visible.presented<0||in->visible.presented>=SR_SG_STAGES||
    !sr_sg_id_valid(in->visible.identity))return none;
 int elapsed,total;
 if(!body_elapsed(in->from,in->source,&elapsed,&total)||elapsed<0||elapsed>=total)return none;
 int detail=in->requested?in->requested:6+source_tier(in->from,in->source.clip.detail);
 const SpineSlice *first=NULL;
 int count=0,length=0;
 for(size_t k=0;k<sizeof spine_slices/sizeof *spine_slices;k++){
  const SpineSlice *s=spine_slices+k;
  if(s->detail!=detail||strcmp(s->identity,in->visible.identity))continue;
  if(s->root!=in->root||s->appearance!=in->appearance||s->skin!=in->skin||
     s->component!=in->component||s->skeleton!=in->asset.skeletonId||
     s->phase!=in->asset.phaseId||strcmp(s->phaseName,in->asset.phaseName?in->asset.phaseName:"")||
     strcmp(s->model,in->model)||strcmp(s->digest,in->asset.bundleSha256))return none;
  /* For a single coin concatenate every part. Otherwise preserve the
     original order including the finishing motion. */
  if(in->coins>1&&s->part!=sr_counterpart_fallback_part(in->order,in->coins,s->parts,in->order==in->coins-1))continue;
  if(!first)first=s;
  if(first+count!=s||s->end<=s->start||s->end-s->start>INT32_MAX-length)return none;
  length+=s->end-s->start;count++;
 }
 if(!first)return none;
 int local=(int)((int64_t)length*elapsed/total);
 for(int i=0;i<count;i++){
  const SpineSlice *s=first+i;
  if(local<s->end-s->start){
   return (MosSpinePicture){s->animation,s->timeline,s->asset,s->track,s->clip,s->reference,
       detail,s->part,s->layer,s->start+local,s->labelMismatch};
  }
  local-=s->end-s->start;
 }
 return none;
}
int mos_spine_follow_confirm(const MosSpineInput *in,const MosSpineDraw *a){
 MosSpinePicture p=mos_spine_follow_at(in);
 if(!p.animation||!a||!current(a->owner,in->visible.live)||
    a->playback!=in->source.clip.playback||a->presented!=in->visible.presented||
    a->form!=in->visible.form||a->root!=in->root||a->appearance!=in->appearance||
    a->skin!=in->skin||a->component!=in->component||a->skeleton!=in->asset.skeletonId||
    a->phase!=in->asset.phaseId||a->visible!=1||a->exclusive!=1||a->outputs!=1)return 0;
 const MosSpinePicture *q=&a->picture;
 return q->timelineId==p.timelineId&&q->track==p.track&&q->clip==p.clip&&q->reference==p.reference&&
        q->detail==p.detail&&q->part==p.part&&q->layer==p.layer&&q->localMicros==p.localMicros&&
        q->referenceOverridesLabel==p.referenceOverridesLabel&&
        q->animation&&q->timeline&&!strcmp(q->animation,p.animation)&&!strcmp(q->timeline,p.timeline);
}
