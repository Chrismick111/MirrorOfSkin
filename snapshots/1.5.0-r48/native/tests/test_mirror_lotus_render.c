#define main legacy_main
#include "test_camera_lifecycle.c"
#undef main

enum { Count=701, Item, Skeleton, SkinName, SkinValue, Data, Find, Set, Setup };
static Obj list0,list1,spine0,spine1,animation0,animation1,skeleton0,skeleton1,data;
static Obj mirror,normal;
static int one=1,writes,setups;
static void *lookup_field(void *klass,const char *name){
 if(!strcmp(name,"_spineSkins")||!strcmp(name,"_spine_Animation"))return (void *)3;
 return fake_field(klass,name);
}
static void *lookup_method(void *k,const char *name,int count){
 if(!strcmp(name,"get_Count"))return (void *)Count;
 if(!strcmp(name,"get_Item"))return (void *)Item;
 if(!strcmp(name,"get_Skeleton"))return (void *)Skeleton;
 if(!strcmp(name,"get_Skin"))return (void *)SkinValue;
 if(!strcmp(name,"get_Name"))return (void *)SkinName;
 if(!strcmp(name,"get_Data"))return (void *)Data;
 if(!strcmp(name,"SetSlotsToSetupPose"))return (void *)Setup;
 return NULL;
}
static void *lookup_methods(void *k,void **it){
 uintptr_t next=(uintptr_t)*it;*it=(void *)(next+1);
 return next==0?(void *)Find:next==1?(void *)Set:NULL;
}
static const char *method_name(void *m){return m==(void *)Find?"FindSkin":"SetSkin";}
static uint32_t method_count(void *m){return 1;}
static void *method_param(void *m,uint32_t i){return (void *)"System.String";}
static void *method_return(void *m){
 switch((uintptr_t)m){
 case Skeleton:return (void *)"Spine.Skeleton";
 case SkinValue:case Find:return (void *)"Spine.Skin";
 case SkinName:return (void *)"System.String";
 case Data:return (void *)"Spine.SkeletonData";
 default:return (void *)"System.Void";
 }
}
static char *type_name(void *p){return p;}
static void release_type(void *p){}
static void *shell_unbox(void *p){return p;}
typedef struct {uintptr_t header[2];int32_t count;uint16_t value[24];} Text;
static Text text(const char *value){
 Text out={{0},(int32_t)strlen(value),{0}};
 for(int i=0;i<out.count;i++)out.value[i]=(uint16_t)value[i];
 return out;
}
static void *invoke(void *m,void *self,void **args,void **exc){
 static Text label;
 *exc=NULL;
 switch((uintptr_t)m){
 case Count:return &one;
 case Item:return self==&list0?&spine0:self==&list1?&spine1:NULL;
 case Skeleton:return self==&animation0?&skeleton0:self==&animation1?&skeleton1:NULL;
 case SkinValue:return (void *)((Obj *)self)->field[0];
 case SkinName:label=text(self==&mirror?"mirror_dungeon":"nomal");return &label;
 case Data:return &data;
 case Find:assert(self==&data&&args[0]==(void *)77);return &mirror;
 case Set:assert(args[0]==(void *)77);((Obj *)self)->field[0]=(uintptr_t)&mirror;writes++;return NULL;
 case Setup:assert(((Obj *)self)->field[0]==(uintptr_t)&mirror);setups++;return NULL;
 default:return NULL;
 }
}
int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=fake_class;table[API_PARENT]=fake_parent;
 table[API_FIELD]=lookup_field;table[API_FIELD_OFFSET]=fake_offset;table[API_METHOD]=lookup_method;
 table[API_METHODS]=lookup_methods;table[API_METHOD_NAME]=method_name;
 table[API_PARAM_COUNT]=method_count;table[API_PARAM]=method_param;table[API_RETURN_TYPE]=method_return;
 table[API_TYPE_NAME]=type_name;table[API_FREE]=release_type;table[API_UNBOX]=shell_unbox;
 table[API_INVOKE]=invoke;table[API_STRING_NEW]=fake_string;table[API_ROOT]=fake_root;table[API_UNROOT]=fake_unroot;
 Unit *u=&g_units[0];u->view=&view;
 strcpy(u->baseName,"11015_Sinclair_PinkyFinger_DiscipleAppearance");
 Skin *skin=&u->skins[0];skin->app=&app;
 strcpy(skin->look,"1353_Pinky_DiscipleAppearance");
 view.field[13]=(uintptr_t)&app;app.field[2]=(uintptr_t)&list0;spine0.field[2]=(uintptr_t)&animation0;
 foreign.field[2]=(uintptr_t)&list1;spine1.field[2]=(uintptr_t)&animation1;
 skeleton0.field[0]=skeleton1.field[0]=(uintptr_t)&normal;
 assert(mirror_lotus_sync(u,skin)&&writes==1&&setups==1&&roots==0);
 assert(skeleton0.field[0]==(uintptr_t)&mirror&&skeleton1.field[0]==(uintptr_t)&normal);
 assert(mirror_lotus_sync(u,skin)&&writes==1&&setups==1);
 strcpy(skin->look,"1318_Pinky_DiscipleAppearance");
 assert(!mirror_lotus_sync(u,skin)&&writes==1);
 strcpy(skin->look,"1353_Pinky_DiscipleAppearance");
 skin->app=&foreign;
 assert(!mirror_lotus_sync(u,skin)&&writes==1);
 view.field[13]=(uintptr_t)&foreign;
 g_timelineEndDepth=1;assert(!mirror_lotus_sync(u,skin)&&writes==1&&lotusSpinePending[0].app==&foreign);g_timelineEndDepth=0;
 foreign.field[15]=1;chapter_internal(u,skin,sr_chapter_visual("story_1353_Pinky_DiscipleAppearance"));
 assert(writes==1&&lotusSpinePending[0].app==&foreign);foreign.field[15]=0;
 chapter_internal(u,skin,sr_chapter_visual("story_1353_Pinky_DiscipleAppearance"));
 assert(writes==2&&setups==2&&!lotusSpinePending[0].app);
 puts("PASS authored mirror Lotus Spine selector restores only its visible clone at a safe boundary");
 return 0;
}
