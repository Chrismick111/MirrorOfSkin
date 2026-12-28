#include "coin_live.h"
typedef struct {
 void *renderer,*get,*set,*before,*last;
 uintptr_t rendererRoot,beforeRoot;
 unsigned generation;
} HotPaint;
static HotPaint hotPaint[SR_UNIT_MAX];
static int hot_end(HotPaint *p){
 if(!p->renderer)return 1;
 if(p->last&&rfield(p->renderer,"m_CachedPtr")&&call_obj(p->get,p->renderer,NULL,NULL)==p->last){
  void *args[]={p->before};
  if(!call_exc(p->set,p->renderer,args))return 0;
 }
 ui_unroot(p->beforeRoot);ui_unroot(p->rendererRoot);memset(p,0,sizeof *p);return 1;
}
static int hot_idle(void){
 for(int i=0;i<SR_UNIT_MAX;i++){
  Unit *u=g_units+i;
  if(u->used&&!u->dead&&u->view&&rfield(u->view,"m_CachedPtr")&&
     (u->viewerActive||(u->observedAction&&u->observedAction==rfield(u->view,"_currentActionLog"))))return 0;
 }
 for(int i=0;i<SR_UNIT_MAX;i++)if(!hot_end(hotPaint+i))return 0;
 return 1;
}
static void hot_poll(void){
 static DWORD checked;
 DWORD now=GetTickCount();
 if((DWORD)(now-checked)>=400){
  checked=now;
  wchar_t path[32768];sr_data_path(g_self,path,32768,L"coin-live.bin");
  WIN32_FILE_ATTRIBUTE_DATA attr;
  if(GetFileAttributesExW(path,GetFileExInfoStandard,&attr)&&CompareFileTime(&hotStamp,&attr.ftLastWriteTime)){
   DWORD n=0;char *raw=cosmetic_ui_read(path,96*1024*1024,&n);
   if(!raw)return;
   hot_drop();
   if(hotNext->count){free(raw);return;}
   hotStamp=attr.ftLastWriteTime;
   if(!hot_read(hotNext,raw,n)){hot_ack(hotNext,"failed");free(raw);return;}
   hotPending=1;hotBytes=raw;
  }
 }
 if(!hotPending)return;
 if(hotNext->loaded<hotNext->count){
  static UrMethods methods;
  HotFrame *f=hotNext->frames+hotNext->loaded;HotRow *r=&f->row;
  if((!methods.create&&!ur_actual_prepare(&methods))||
     !ur_create(&ur_actual_ops,NULL,&methods,(uint8_t *)hotBytes+f->offset,r->w*r->h*4,
                r->w,r->h,r->x,r->y,r->ppu,&f->image)){
   hot_ack(hotNext,"failed");hot_drop();return;
  }
  hotNext->loaded++;
  if(hotNext->loaded<hotNext->count)return;
 }
 if(!hot_idle())return;
 HotPlan *old=hotActive;hotActive=hotNext;hotNext=old;
 hot_ack(hotActive,hotActive->count?"active":"cleared");hot_drop();
}
static void hot_paint(Unit *u){
 HotPaint *p=&hotPaint[u-g_units];PlaybackContext *c=&u->playback;
 if(!hotActive->count)return;
 if(!p->renderer){
  unsigned i=0;
  for(;i<hotActive->count;i++){
   HotRow *r=&hotActive->frames[i].row;
   if(r->detail==c->detail&&r->part==c->part&&!strcmp(r->model,c->donor))break;
  }
  if(i==hotActive->count)return;
 }
 if(!u->used||u->dead||!u->view||!rfield(u->view,"m_CachedPtr")||!c->action||c->coin<0||
    c->unit!=u->view||c->generation!=u->playbackGeneration||!c->asset||!c->director||
    (c->status!=PlaybackPlaying&&c->status!=PlaybackPaused&&c->status!=PlaybackReady)||
    c->visible!=rfield(u->view,"_curAppearance")||!playback_action_current(u,c)||
    unit_for_app(c->receiver)!=u||current_attack_coin(u)!=c->coin||
    c->director!=rfield(c->receiver,"_playableDirector")||playback_asset(c->director)!=c->asset){
  hot_end(p);return;
 }
 double time=playback_scalar(c->director,"get_time");
 HotFrame *frame=hot_find(c->donor,c->detail,c->part,time);
 if(!frame){hot_end(p);return;}
 void *renderer=rfield(c->receiver,"sprenderer_charactermotion");
 if((renderer!=p->renderer||p->generation!=c->generation)&&!hot_end(p))return;
 if(!renderer||!rfield(renderer,"m_CachedPtr"))return;
 if(!p->renderer){
  const char *types[]={"UnityEngine.Sprite"};
  p->get=find_method(ui_class(renderer),"get_sprite",0);
  p->set=method_by_types_one(ui_class(renderer),"set_sprite",types,1);
  if(!p->get||!p->set||!(p->rendererRoot=ui_root(renderer)))return;
  p->renderer=renderer;p->generation=c->generation;
 }
 int ok=0;void *sprite=call_obj(p->get,renderer,NULL,&ok);
 if(!ok){hot_end(p);return;}
 if(!p->last||sprite!=p->last){
  uintptr_t root=sprite?ui_root(sprite):0;if(sprite&&!root){hot_end(p);return;}
  ui_unroot(p->beforeRoot);p->beforeRoot=root;p->before=sprite;
 }
 void *args[]={frame->image.sprite};
 if(sprite!=args[0]&&!call_exc(p->set,renderer,args)){hot_end(p);return;}
 if(!p->last){
  if(call_obj(p->get,renderer,NULL,NULL)!=args[0]){hot_end(p);return;}
  char line[240];snprintf(line,sizeof line,"coin-live paint %s look=%.95s group=%d:%d skill=%d coin=%d generation=%u",hotActive->token,c->donor,c->detail,c->part,c->skill,c->coin,c->generation);bootlog(line);
 }
 p->last=args[0];
}
static void hot_cleanup(void){
 for(int i=0;i<SR_UNIT_MAX;i++)if(!hot_end(hotPaint+i))return;
 hot_drop();hot_release(hotActive);hotStamp=(FILETIME){0};
}
