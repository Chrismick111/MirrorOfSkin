/* Body-only overlays. File rows use little-endian 32-bit values on Windows x64. */
#pragma pack(push,1)
typedef struct {char model[96];uint32_t detail,part;float start,end;uint32_t w,h;float x,y,ppu;} HotRow;
#pragma pack(pop)
_Static_assert(sizeof(HotRow)==132,"coin-live format");
typedef struct {HotRow row;UrImage image;DWORD offset;} HotFrame;
typedef struct {unsigned count,loaded;HotFrame frames[512];char token[33];} HotPlan;
static HotPlan hotPlans[2],*hotActive=hotPlans,*hotNext=hotPlans+1;
static char *hotBytes;
static int hotPending;
static FILETIME hotStamp;
static int hot_read(HotPlan *plan,char *data,DWORD size){
 if(size<60||memcmp(data,"MOSCOIN1",8))return 0;
 for(int i=0;i<16;i++)snprintf(plan->token+2*i,3,"%02x",(unsigned char)data[8+i]);
 BCRYPT_ALG_HANDLE alg=NULL;unsigned char hash[32];
 if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,NULL,0)<0)return 0;
 int ok=BCryptHash(alg,NULL,0,(PUCHAR)data,size-32,hash,sizeof hash)>=0;
 BCryptCloseAlgorithmProvider(alg,0);
 if(!ok||memcmp(hash,data+size-32,32))return 0;
 uint32_t n;memcpy(&n,data+24,4);
 if(n>512)return 0;
 DWORD at=28,left=size-60;
 for(unsigned i=0;i<n;i++){
  HotFrame *f=plan->frames+i;HotRow *r=&f->row;
  if(left<sizeof *r)return 0;
  memcpy(r,data+at,sizeof *r);at+=sizeof *r;left-=sizeof *r;
  if(!r->model[0]||r->model[95]||r->detail<7||r->detail>34||r->part>=128||
     !(r->start>=0&&r->end>r->start&&r->end<=120)||!r->w||!r->h||r->w>4096||r->h>4096||
     !(fabsf(r->x)<=64&&fabsf(r->y)<=64&&r->ppu>=1&&r->ppu<=10000))return 0;
  DWORD bytes=r->w*r->h*4;
  if(bytes>left||bytes>16*1024*1024)return 0;
  for(unsigned j=0;j<i;j++){
   HotRow *q=&plan->frames[j].row;
   if(q->detail==r->detail&&q->part==r->part&&!strcmp(r->model,q->model)&&r->start<q->end)return 0;
  }
  f->offset=at;at+=bytes;left-=bytes;
 }
 if(left)return 0;
 plan->count=n;return 1;
}
static void hot_ack(const HotPlan *plan,const char *status){
 char line[100];int n=snprintf(line,sizeof line,"%s %lu %s",plan->token,(unsigned long)GetCurrentProcessId(),status);
 wchar_t path[32768];sr_data_path(g_self,path,32768,L"coin-live.status");
 HANDLE f=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,CREATE_ALWAYS,FILE_FLAG_OPEN_REPARSE_POINT,NULL);
 if(f!=INVALID_HANDLE_VALUE){DWORD written;WriteFile(f,line,n,&written,NULL);CloseHandle(f);}
 char log[140];snprintf(log,sizeof log,"coin-live %s frames=%u",line,plan->count);bootlog(log);
}
static int hot_release(HotPlan *plan){
 for(unsigned i=0;i<plan->count;i++)if(!ur_release(&ur_actual_ops,NULL,&plan->frames[i].image))return 0;
 memset(plan,0,sizeof *plan);return 1;
}
static void hot_drop(void){
 free(hotBytes);hotBytes=NULL;hotPending=0;hot_release(hotNext);
}
static HotFrame *hot_find(const char *model,int detail,int part,double t){
 for(unsigned i=0;i<hotActive->count;i++){
  HotFrame *f=&hotActive->frames[i];HotRow *r=&f->row;
  if(r->detail==detail&&r->part==part&&t>=r->start&&t<r->end&&!strcmp(model,r->model))return f;
 }
 return NULL;
}
