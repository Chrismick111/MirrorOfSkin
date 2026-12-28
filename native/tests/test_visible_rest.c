/* Exercise the original visual overlay implementation. No Unity or game runtime. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <stdlib.h>
#define SR_UNIT_MAX 2
typedef uint32_t DWORD;
typedef struct { void *app,*go; const char *look; int row; } Skin;
typedef struct { int dead; void *endedApp; unsigned endedGeneration,playbackGeneration; Skin *skin; void *baseApp,*hiddenAppearance; int staticHidden; } Unit;
static struct { unsigned excluded; } g_rows[1];
static uint32_t g_rowCount=1;
static Unit g_units[SR_UNIT_MAX];
static DWORD timeNow;
static int cleanup_pending,enabled=1,playing,failWrite,references,writes,failures;
static char transformTag,readTag,writeTag;
static void *m_getTransform=&transformTag;
static void *call_obj(void*,void*,void*,void*);
static int call_exc(void*,void*,void**);
static int enabled_now(void){return enabled;}
static Skin *held_appearance(Unit *u){return u->skin;}
static DWORD GetTickCount(void){return timeNow;}
static void *ui_unbox(void *p){return p;}
static void *ui_class(void *p){return p;}
static uintptr_t ui_root(void *p){references++;return (uintptr_t)p;}
static void ui_unroot(uintptr_t p){if(p&&--references<0)abort();}
static void *find_method(void *p,const char *name,int n){
 (void)p;(void)n;
 if(!strcmp(name,"get_localPosition"))return &readTag;
 if(!strcmp(name,"set_localPosition"))return &writeTag;
 return NULL;
}
static void *rfield(void *p,const char *name){(void)name;return p;}
static int director_playing(void *p){(void)p;return playing;}
static int presentation_busy(void *p){(void)p;return 0;}
static void bootlog(const char *s){(void)s;}
#include "visible_attack.inc"
static void *call_obj(void *m,void *o,void *args,void *exc){
 (void)args;(void)exc;
 if(m!=m_getTransform&&m!=&readTag)abort();
 return o;
}
static int call_exc(void *m,void *o,void **args){
 if(m!=&writeTag)abort();
 if(failWrite)return 0;
 *(VisiblePosition*)o=*(VisiblePosition*)args[0];writes++;return 1;
}
static int checks;
#define CHECK(test) do{checks++;if(!(test)){printf("FAIL line=%d %s\n",__LINE__,#test);failures++;}}while(0)
static int equal(VisiblePosition a,VisiblePosition b){return a.x==b.x&&a.y==b.y&&a.z==b.z;}
int main(void){
 Unit *u=g_units;
 VisiblePosition pos={2,3,4},rest=pos;
 Skin skin={&skin,&pos,"still",0},other={&other,&pos,"other",0};
 u->skin=&skin;
 /* Every frame supplies a new depth. It must not feed yesterday's offset
    back into today's rest position. Exercise the unsigned tick wrap. */
 timeNow=8;
 visible_attack_begin(u,&skin,7,0);
 DWORD origin=visibleAttacks[0].start;
 for(int i=32;i<420;i+=16){
  pos.z=rest.z=(float)i;
  visible_attack_tick(u,origin+i);
  CHECK(equal(pos,visible_attack_pose(rest,i)));
 }
 visible_attack_tick(u,origin+420);
 printf("depth-only end=%.6f,%.6f,%.6f expected=%.6f,%.6f,%.6f\n",pos.x,pos.y,pos.z,rest.x,rest.y,rest.z);
 CHECK(equal(pos,rest)&&!references);
 /* During a strike each of the three axes can be changed independently.
    Check normal close, death, disabled, wearer swap, and cleanup. */
 for(int mode=0;mode<5;mode++)for(int mask=0;mask<8;mask++){
  pos=rest=(VisiblePosition){2,3,4};
  timeNow+=1000;
  visible_attack_begin(u,&skin,8,1);
  origin=visibleAttacks[0].start;
  visible_attack_tick(u,origin+100);
  CHECK(pos.x<2&&pos.y>3);
  if(mask&1)pos.x=rest.x=-7;
  if(mask&2)pos.y=rest.y=9;
  if(mask&4)pos.z=rest.z=-11;
  int before=writes;
  u->dead=mode==1; enabled=mode!=2; u->skin=mode==3?&other:&skin; cleanup_pending=mode==4;
  visible_attack_tick(u,origin+(mode?101:421));
  CHECK(equal(pos,rest)&&!references);
  CHECK(writes-before==((mask&3)==3?0:1));
  visible_attack_end(u);CHECK(!references);
  u->dead=0;enabled=1;u->skin=&skin;cleanup_pending=0;
 }
 pos=rest=(VisiblePosition){2,3,4};
 failWrite=1;visible_attack_begin(u,&skin,8,1);
 CHECK(equal(pos,rest));
 pos.x=rest.x=10;failWrite=0;
 visible_attack_tick(u,visibleAttacks[0].start+111);
 CHECK(equal(pos,visible_attack_pose(rest,111)));
 visible_attack_end(u);CHECK(equal(pos,rest)&&!references);
 /* An old pending idle check must not restart an already visible strike. */
 visible_watch_begin(u,&skin,7,0);
 timeNow+=120;
 visible_attack_begin(u,&skin,9,1);
 origin=visibleAttacks[0].start;
 timeNow+=75;
 if(visibleWatches[0].app)visible_watch_tick(u,timeNow);
 CHECK(!visibleWatches[0].app&&visibleAttacks[0].start==origin);
 visible_attack_end(u);visible_watch_clear(u);CHECK(!references);
 playing=1;visible_watch_begin(u,&skin,9,2);
 visible_watch_tick(u,timeNow+210);
 CHECK(!visibleWatches[0].app&&!visibleAttacks[0].root&&!references);
 playing=0;visible_watch_begin(u,&skin,9,3);
 timeNow+=190;visible_watch_tick(u,timeNow);
 CHECK(!visibleWatches[0].app&&visibleAttacks[0].root&&references==1);
 visible_attack_end(u);CHECK(!references);
 /* Visibility and action exclusions can change after a watch or an
    overlay starts. Never write a new offset on a suspended body. */
 u->baseApp=&other;
 for(int phase=0;phase<2;phase++)for(int why=0;why<3;why++){
  rest=pos;timeNow+=1000;
  if(phase)visible_watch_begin(u,&skin,7,0);
  else visible_attack_begin(u,&skin,7,0);
  if(why==0)g_rows[0].excluded=2u;
  if(why==1)u->hiddenAppearance=skin.app;
  if(why==2){u->staticHidden=1;u->hiddenAppearance=u->baseApp;}
  timeNow+=190;
  if(phase)visible_watch_tick(u,timeNow);
  else visible_attack_tick(u,timeNow);
  CHECK(!visibleAttacks[0].root&&!visibleWatches[0].app&&!references&&equal(pos,rest));
  visible_attack_end(u);visible_watch_clear(u);
  u->hiddenAppearance=NULL;u->staticHidden=0;g_rows[0].excluded=0;
 }
 printf("checks=%d failures=%d references=%d retail=NOT_RUN\n",checks,failures,references);
 return failures?1:0;
}
