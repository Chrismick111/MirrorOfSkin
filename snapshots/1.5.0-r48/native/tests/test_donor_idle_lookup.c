#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include "sinners_native.c"
typedef struct { int actual; unsigned char spine; } FakeMotion;
static FakeMotion motion;
static int available=1,fieldAvailable=1,methodAvailable=1;
static void *fake_class(void *o){return o?(void *)1:NULL;}
static void *fake_parent(void *o){return NULL;}
static void *fake_method(void *k,const char *name,int n){
 return methodAvailable&&!strcmp(name,"get_MotionDetail")?(void *)2:NULL;
}
static void *fake_field(void *k,const char *name){
 return fieldAvailable&&!strcmp(name,"isSpineAnim")?(void *)3:NULL;
}
static size_t fake_offset(void *f){return offsetof(FakeMotion,spine);}
static void *fake_unbox(void *o){return o;}
static void *fake_invoke(void *m,void *o,void **args,void **exc){
 if(m==(void *)1){assert(*(int *)args[0]==18);assert(*(uint8_t *)args[1]==0);return available?&motion:NULL;}
 if(m==(void *)2)return &motion.actual;
 return NULL;
}
int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;
 table[API_METHOD]=fake_method;table[API_FIELD]=fake_field;
 table[API_FIELD_OFFSET]=fake_offset;table[API_INVOKE]=fake_invoke;table[API_UNBOX]=fake_unbox;
 m_getMotion=(void *)1;
 motion.actual=18;motion.spine=1;assert(donor_idle_detail(&motion)==18&&g_motionDepth==0);
 motion.actual=0;assert(donor_idle_detail(&motion)==0);
 motion.actual=18;motion.spine=0;assert(donor_idle_detail(&motion)==0);
 motion.spine=1;fieldAvailable=0;assert(donor_idle_detail(&motion)==0);
 fieldAvailable=1;methodAvailable=0;assert(donor_idle_detail(&motion)==0);
 methodAvailable=1;available=0;assert(donor_idle_detail(&motion)==0&&g_motionDepth==0);
 puts("PASS dynamic idle lookup and fallbacks");
}
