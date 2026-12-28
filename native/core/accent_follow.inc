/* Passive overlay only. Do not drive the target director, game events or
   unit logic. A caller must separately confirm the actual rendered body. */
#include "accent_types.inc"
static const AccentSlot *accent_position(const MosAccentCursor *p,const MosAccentInput *in,int *now,int *elapsed){
 if(!in||!p||p->closed||!in->model||!in->digest||!in->source.clip.look||!sr_sg_id_valid(in->visible.identity)||
    in->visible.form||in->visible.presented<0||in->visible.presented>=SR_SG_STAGES||
    !current(in->visible.live,in->from.live)||in->source.clip.displayedRank!=in->from.form)return NULL;
 const MosBodyObservation *src=&in->source;
 int length;
 if(!body_elapsed(in->from,*src,elapsed,&length)||*elapsed<0||*elapsed>=length)return NULL;
 if(p->slot&&(!current(p->owner,in->visible.live)||p->playback!=src->clip.playback||
    p->sourceStage!=in->from.presented||p->stage!=in->visible.presented||p->sourceForm!=in->from.form||
    p->detail!=src->clip.detail||p->part!=src->clip.part||p->sourceTimeline!=src->timeline||
    p->sourceAnimator!=src->animator||*elapsed<p->elapsed))return NULL;
 for(size_t k=0;k<sizeof accent_slots/sizeof *accent_slots;k++){
  const AccentSlot *s=accent_slots+k;
  if(s->asset!=in->timeline||s->detail!=in->detail||s->part!=in->part||s->root!=in->root||
     s->appearance!=in->appearance||s->director!=in->director||strcmp(s->model,in->model)||
     strcmp(s->identity,in->visible.identity)||strcmp(s->digest,in->digest))continue;
  if(p->slot&&p->slot!=s)return NULL;
  *now=body_scale(*elapsed,length,s->length);
  return s;
 }
 return NULL;
}
static const char *accent_arm(const AccentSlot *s,int t){
 const char *arm=NULL;
 for(size_t k=0;k<sizeof front_rows/sizeof *front_rows;k++){
  const MosFrontRow *f=front_rows+k;
  if(f->detail==s->detail&&f->part==s->part&&f->micros<=t&&!strcmp(f->model,s->model)&&
     !strcmp(f->identity,s->identity)&&!strcmp(f->timeline,s->timeline))arm=f->skin;
 }
 return arm;
}
MosAccentView mos_accent_step(MosAccentCursor *p,const MosAccentInput *in){
 MosAccentView out={0};
 int t,elapsed;
 const AccentSlot *s=accent_position(p,in,&t,&elapsed);
 if(!s)return out;
 if(s->pair[0]){
  out.frontSkin=accent_arm(s,t);
  if(!out.frontSkin)return out;
 }
 if(!p->slot){
  const MosBodyObservation *src=&in->source;
  *p=(MosAccentCursor){s,in->visible.live,src->clip.playback,in->from.presented,in->visible.presented,
       in->from.form,src->clip.detail,src->clip.part,src->timeline,src->animator,-1};
 }
 int delta=elapsed-p->elapsed;
 int adjacent=p->last>=0&&delta>0&&delta<=33334&&in->source.timelineMicros-p->sourceTime==delta;
 if(delta||p->last<0){
  p->crossedVoice=0;
  if(adjacent)for(int j=0;j<s->voices;j++){
   const AccentVoice *line=accent_lines+s->voice+j;
   if(p->last<line->start&&line->end<=t)p->crossedVoice|=1u<<j;
  }
 }
 p->sourceTime=in->source.timelineMicros;
 out.micros=t;out.effects=accent_effects+s->first;out.count=s->count;
 for(int j=0;j<s->count;j++){
  const MosAccentEffect *e=out.effects+j;
  uint32_t bit=UINT32_C(1)<<j;
  if(e->start<=t&&t<e->end)out.active|=bit;
  if(p->last<e->start&&e->end<=t){
   out.skipped|=bit;
   if(adjacent&&e->once)out.pulses|=bit;
  }
 }
 out.entered=out.active&~p->active;
 out.ended=p->active&~out.active;
 p->last=t;p->active=out.active;p->elapsed=elapsed;
 return out;
}
/* This confirms the front/back costume only. A visible effect or a
   successful lookup alone says nothing about the wearer's animation. */
int mos_accent_confirm(const MosAccentCursor *p,const MosAccentInput *in,const MosAccentDraw *a){
 int t,elapsed;
 const AccentSlot *s=accent_position(p,in,&t,&elapsed);
 if(!s||p->slot!=s||!s->pair[0]||!a||!current(a->wearer,p->owner)||a->playback!=p->playback||
    a->stage!=p->stage||a->time!=t||p->last!=t||p->elapsed!=elapsed||
    a->root!=s->root||a->timeline!=s->asset||a->visible!=1||a->exclusive!=1||
    memcmp(a->pair,s->pair,sizeof s->pair)||a->frontApplied!=1||a->backApplied!=1||
    !a->backSkin||strcmp(a->backSkin,"default")||!a->frontSkin)return 0;
 const char *arm=accent_arm(s,t);
 return arm&&!strcmp(arm,a->frontSkin);
}
MosSceneLine mos_accent_line(const MosAccentCursor *p,const MosAccentInput *in,const MosAccentDraw *a,int j){
 MosSceneLine out={0};
 if(!mos_accent_confirm(p,in,a))return out;
 const AccentSlot *s=p->slot;
 if(j<0||j>=s->voices)return out;
 const AccentVoice *v=accent_lines+s->voice+j;
 if((p->last<v->start||p->last>=v->end)&&!(p->crossedVoice&(1u<<j)))return out;
 MosControllerEvent e={p->owner,p->playback,s->model,"motionList",s->timeline,v->key,j,{0},s->detail,s->part};
 memcpy(e.guid,v->guid,sizeof e.guid);
 MosControllerLine line=mos_controller_line(p->owner,e);
 line.available&=~p->delivered[j];
 if(!line.available)return out;
 out.line=line;memcpy(out.guid,v->guid,sizeof out.guid);
 return out;
}
unsigned mos_accent_delivered(MosAccentCursor *p,const MosAccentInput *in,const MosAccentDraw *a,int j,
                              MosSceneLine line,unsigned confirmed){
 if(!confirmed||(confirmed&~(MOS_AUDIO|MOS_BUBBLE)))return 0;
 MosSceneLine now=mos_accent_line(p,in,a,j);
 if(!now.line.row||line.line.row!=now.line.row||line.line.key!=now.line.key||
    !current(line.line.subject,now.line.subject)||line.line.playback!=now.line.playback||
    memcmp(line.guid,now.guid,sizeof now.guid))return 0;
 unsigned ack=confirmed&line.line.available&now.line.available;
 p->delivered[j]|=ack;
 return ack;
}
uint32_t mos_accent_close(MosAccentCursor *p,MosWearer owner,uint64_t playback,int stage){
 if(!p||!p->slot||p->closed||!current(p->owner,owner)||p->playback!=playback||p->stage!=stage)return 0;
 uint32_t active=p->active;
 p->closed=1;p->active=0;
 return active;
}
