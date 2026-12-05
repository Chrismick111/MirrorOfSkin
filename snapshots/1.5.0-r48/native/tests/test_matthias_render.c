#define main legacy_test_main
#include "test_camera_lifecycle.c"
#undef main

enum {Count=501,Item,SetRank,ChangeGroup,SetSpine,GetSkeleton,GetSkin,GetName};
static Obj components,spines,spineSkin,spineAnimation,skeleton,spineData;
static int one=1,stockBodyRank,stockSpineRank,spineWrites;

static void *fields_for_render(void *klass,const char *name){
 if(!strcmp(name,"_parameterList"))return (void *)2;
 if(!strcmp(name,"_spineSkins")||!strcmp(name,"_spine_Animation"))return (void *)3;
 if(!strcmp(name,"_buffRank"))return (void *)4;
 return fake_field(klass,name);
}
static void *render_class(void *obj){return obj==&controller?(void *)5:(void *)1;}
static const char *render_class_name(void *klass){return klass==(void *)5?"CharacterAppearanceUB_a1c9p2_1":"Fake";}
static void *render_method(void *klass,const char *name,int count){
 if(!strcmp(name,"get_Count"))return (void *)Count;
 if(!strcmp(name,"get_Item"))return (void *)Item;
 if(!strcmp(name,"ChangeGroup"))return (void *)ChangeGroup;
 if(!strcmp(name,"get_Skeleton"))return (void *)GetSkeleton;
 if(!strcmp(name,"get_Skin"))return (void *)GetSkin;
 if(!strcmp(name,"get_Name"))return (void *)GetName;
 return NULL;
}
static void *render_methods(void *klass,void **it){
 if(klass!=(void *)5)return NULL;
 if(!*it){*it=(void *)1;return (void *)SetRank;}
 if(*it==(void *)1){*it=(void *)2;return (void *)SetSpine;}
 return NULL;
}
static const char *render_name(void *method){return method==(void *)SetRank?"SetRankEffect":"SetSpine";}
static unsigned render_param_count(void *method){return method==(void *)SetRank?2:1;}
static void *render_param(void *method,unsigned i){return (void *)(i?"System.Boolean":"System.Int32");}
static void *render_return(void *method){
 if(method==(void *)GetSkeleton)return (void *)"Spine.Skeleton";
 if(method==(void *)GetSkin)return (void *)"Spine.Skin";
 if(method==(void *)GetName)return (void *)"System.String";
 return (void *)"System.Void";
}
static void *render_invoke(void *method,void *obj,void **args,void **exc){
 static struct {uintptr_t header[2];int32_t count;uint16_t value[2];} label={{0},1,{0}};
 *exc=NULL;
 switch((uintptr_t)method){
 case Count:return &one;
 case Item:return obj==&components?&controller:obj==&spines?&spineSkin:NULL;
 case SetRank:assert(obj==&controller&&*(int *)args[0]==*(int *)&controller.field[3]);return NULL;
 case ChangeGroup:stockBodyRank=*(int *)&controller.field[3];return NULL;
 case SetSpine:assert(obj==&controller);stockSpineRank=*(int *)args[0];spineWrites++;return NULL;
 case GetSkeleton:return obj==&spineAnimation?&skeleton:NULL;
 case GetSkin:return obj==&skeleton?&spineData:NULL;
 case GetName:label.value[0]='1'+stockSpineRank;return &label;
 default:return NULL;
 }
}
static char *render_type_name(void *p){return p;}
static void render_free(void *p){}
static void *render_unbox(void *p){return p;}

int main(void){
 static void *table[37];api=table;
 table[API_OBJECT_CLASS]=render_class;table[API_PARENT]=fake_parent;table[API_CLASS_NAME]=render_class_name;
 table[API_FIELD]=fields_for_render;table[API_FIELD_OFFSET]=fake_offset;
 table[API_METHOD]=render_method;table[API_METHODS]=render_methods;table[API_METHOD_NAME]=render_name;
 table[API_PARAM_COUNT]=render_param_count;table[API_PARAM]=render_param;table[API_RETURN_TYPE]=render_return;
 table[API_TYPE_NAME]=render_type_name;table[API_FREE]=render_free;table[API_UNBOX]=render_unbox;table[API_INVOKE]=render_invoke;
 Unit *u=&g_units[0];u->used=1;u->view=&view;
 strcpy(u->baseName,"11115_Outis_Middle_FatherAppearance");
 g_stageGroups.count=1;g_stageGroups.group[0].enabled=1;strcpy(g_stageGroups.id[0],"ch9_11115");
 view.field[13]=(uintptr_t)&app;app.field[1]=(uintptr_t)&components;app.field[2]=(uintptr_t)&spines;
 spineSkin.field[2]=(uintptr_t)&spineAnimation;
 Skin *skin=&u->skins[0];skin->used=1;skin->app=&app;skin->internalStage=0;skin->chapterApplied=1;
 strcpy(skin->look,"1327_MiddleFinger_fatherAppearance");
 const SrChapterVisual *p=sr_chapter_visual("story_1327_MiddleFinger_fatherAppearance");
 assert(sr_chapter_phase_observe(&u->matthiasPhase,1));
 chapter_internal(u,skin,p);
 assert(stockBodyRank==1&&skin->internalStage==1);
 assert(stockSpineRank==1&&spineWrites==1);
 chapter_internal(u,skin,p);
 assert(spineWrites==1);
 stockSpineRank=0;skin->matthiasSpineApplied=0;
 skin->matthiasLiveHit=(MatthiasLiveHit){.animator=&controller,.state=1,.rank=1,.generation=u->playbackGeneration,.requested=1};
 chapter_internal(u,skin,p);
 assert(stockSpineRank==0&&spineWrites==1&&skin->internalStage==1);
 skin->matthiasLiveHit=(MatthiasLiveHit){0};
 g_timelineEndDepth=1;
 chapter_internal(u,skin,p);
 assert(stockSpineRank==0&&spineWrites==1);
 g_timelineEndDepth=0;
 chapter_internal(u,skin,p);
 assert(stockSpineRank==1&&spineWrites==2);
 assert(sr_chapter_phase_observe(&u->matthiasPhase,2));
 chapter_internal(u,skin,p);
 assert(stockBodyRank==2&&stockSpineRank==2&&spineWrites==3);
 puts("PASS production stage commits apply identical rank to the native Sprite state and Spine skin once");
 puts("PASS a deferred Spine setup does not run during a hit or the timeline end callback");
 return 0;
}
