/* The source marker supplies the trigger. The matching costume owns the
   recording. Opening and looking up a line never mute either channel. */
MosSceneSpeech mos_scene_speech_open(const MosSceneObservation *o){
 MosSceneSpeech none={0};
 if(!mos_story_scene_at(o).sprite)return none;
 MosFormPlayback original=mos_form_open(o->from,o->source.clip,o->source.digest);
 if(!original.first)return none;
 for(size_t i=0;i<sizeof scene_cues/sizeof *scene_cues;i++){
  const MosSceneCue *c=scene_cues+i;
  if(!strcmp(c->target,stage_model(&o->visible))&&!strcmp(c->source,o->source.clip.look)&&
     c->detail==o->source.clip.detail&&c->part==o->source.clip.part)
   return (MosSceneSpeech){original,o->visible.presented,0,c};
 }
 return none;
}
MosSceneLine mos_scene_speech_line(const MosSceneSpeech *p,const MosSceneObservation *o,
 MosSceneImage seen,MosFormEvent event){
 MosSceneLine none={0};
 if(!p||!p->cue||!mos_story_scene_confirm(o,seen)||p->targetStage!=o->visible.presented||
    event.clip.playback!=seen.playback||event.clip.detail!=seen.detail||event.clip.part!=seen.part||
    event.clip.displayedRank!=o->from.form||!event.clip.look||strcmp(event.clip.look,o->source.clip.look)||
    !event.key||event.startMicros>seen.timeMicros)return none;
 MosSceneSpeech origin=mos_scene_speech_open(o);
 if(origin.cue!=p->cue||origin.original.first!=p->original.first)return none;
 const MosSceneCue *c=origin.cue;
 if(strcmp(c->target,stage_model(&o->visible))||strcmp(c->source,o->source.clip.look)||
    c->detail!=seen.detail||c->part!=seen.part||strcmp(c->trigger,event.key)||
    event.startMicros!=c->time||seen.timeMicros>=c->end||memcmp(c->original,event.guid,sizeof event.guid))return none;
 MosControllerLine original=mos_form_marker(&p->original,o->from,event);
 if(!original.row)return none;
 unsigned owner=sr_voice_catalog_owner(c->target);
 MosWearerLine target=member_line(seen.owner,c->target,owner,c->key);
 unsigned available=(target.audio?MOS_AUDIO:0)|(target.bubble&&c->caption?MOS_BUBBLE:0);
 available&=~p->delivered;
 if(!available||owner!=sr_voice_catalog_owner(o->visible.identity))return none;
 MosSceneLine result={{seen.owner,seen.playback,c->key,available,c}};
 memcpy(result.guid,c->guid,sizeof result.guid);
 return result;
}
unsigned mos_scene_speech_delivered(MosSceneSpeech *p,const MosSceneObservation *o,
 MosSceneImage seen,MosFormEvent event,MosSceneLine line,unsigned confirmed){
 if(!confirmed||(confirmed&~(MOS_AUDIO|MOS_BUBBLE)))return 0;
 MosSceneLine now=mos_scene_speech_line(p,o,seen,event);
 if(!now.line.row||line.line.row!=now.line.row||line.line.key!=now.line.key||
    !current(line.line.subject,now.line.subject)||line.line.playback!=now.line.playback||
    memcmp(line.guid,now.guid,sizeof now.guid))return 0;
 unsigned ack=now.line.available&line.line.available&confirmed;
 p->delivered|=ack;
 return ack;
}
