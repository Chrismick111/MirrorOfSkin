/* Exact owner and group checks precede this observation. All model calls are
   read-only. A failed read keeps the last presented stage via the director. */
static void *chapter_typed_field(void *obj,const char *name,const char *expected){
 void *f=find_field_obj(obj,name);
 void *type=f?((void *(*)(void *))api[API_FIELD_TYPE])(f):NULL;
 char *tn=type?((char *(*)(void *))api[API_TYPE_NAME])(type):NULL;
 int ok=tn&&!strcmp(tn,expected);
 if(tn)((void (*)(void *))api[API_FREE])(tn);
 return ok?((void *(*)(void *,void *))api[API_FIELD_VALUE])(f,obj):NULL;
}
static void *chapter_component(void *go,const char *name){
 if(!go)return NULL;
 static void *getter;
 if(!getter){
  const char *types[]={"System.String"};
  getter=pick_method(ui_class(go),"GetComponent",types,1);
  if(getter&&!team_returns(getter,"UnityEngine.Component"))getter=NULL;
 }
 if(!getter)return NULL;
 void *label=make_string(name),*args[]={label};int ok=0;
 void *c=label?call_obj(getter,go,args,&ok):NULL;
 const char *cls=c&&ok?((const char *(*)(void *))api[API_CLASS_NAME])(ui_class(c)):NULL;
 return cls&&!strcmp(cls,name)?c:NULL;
}
static int chapter_buff_keys(const char *const *names,int count,int *keys){
 void *(*klass)(void *,const char *,const char *)=(void*)api[API_CLASS];
 void *keyword=klass(g_game,"","BUFF_UNIQUE_KEYWORD"),*enumClass=klass(g_corlib,"System","Enum");
 const char *types[]={"System.Type","System.String","System.Boolean"};
 void *parse=enumClass?pick_method(enumClass,"Parse",types,3):NULL;
 if(!keyword||!parse||!team_returns(parse,"System.Object"))return 0;
 void *type=((void *(*)(void *))api[API_TYPE_OBJECT])(((void *(*)(void *))api[API_CLASS_TYPE])(keyword));
 uintptr_t typeRoot=ui_root(type);
 if(!typeRoot)return 0;
 int valid=1;
 for(int i=0;i<count&&valid;i++){
  void *name=make_string(names[i]);uintptr_t nameRoot=ui_root(name);
  uint8_t ignoreCase=0;int ok=0;void *args[]={type,name,&ignoreCase};
  void *box=nameRoot?call_obj(parse,NULL,args,&ok):NULL;
  int *value=ok&&box&&ui_class(box)==keyword?ui_unbox(box):NULL;
  if(value)keys[i]=*value;else valid=0;
  ui_unroot(nameRoot);
 }
 ui_unroot(typeRoot);
 return valid;
}
static void chapter_buff_accessors(void *modelClass,void **has,void **stack){
 const char *params[]={"BUFF_UNIQUE_KEYWORD","System.Boolean"};
 *has=pick_method(modelClass,"HasActivatedBuff",params,2);
 *stack=pick_method(modelClass,"GetActivatedBuffStack",params,2);
 if(*has&&!team_returns(*has,"System.Boolean"))*has=NULL;
 if(*stack&&!team_returns(*stack,"System.Int32"))*stack=NULL;
}
static int chapter_sword_observe(Unit *u,void *model){
 matthias_bind_battle(u,model);
 static void *cachedClass,*has,*stack;
 static int keys[4],keysReady;
 void *klass=ui_class(model);
 if(klass!=cachedClass){
  cachedClass=klass;
  chapter_buff_accessors(klass,&has,&stack);
  bootlog(has?"Matthias bound HasActivatedBuff":"Matthias using activated BuffInfo list");
 }
 if(!keysReady)keysReady=chapter_buff_keys(sr_matthias_buffs,4,keys);
 if(!keysReady)return -1;
 unsigned active=0;
 uint8_t mainOnly=1;
 int stackValue[4]={-1,-1,-1,-1},direct=has!=NULL;
 for(int i=0;i<4&&direct;i++){
  void *args[]={&keys[i],&mainOnly};
  int present=call_bool(has,model,args);
  if(present<0){direct=0;break;}
  if(present){active|=1u<<i;stackValue[i]=stack?call_int(stack,model,args):-1;}
 }
 if(!direct||!active){
  void *get=find_method(klass,"GetActivatedBuffModels",0);
  int ok=0;void *list=get?call_obj(get,model,NULL,&ok):NULL;
  uintptr_t root=ok?ui_root(list):0;if(!root)return -1;
  int n=list_count(list);active=0;
  for(int j=0;j<n&&n<=256;j++){
   void *info=chapter_typed_field(list_item(list,j),"_buffInfo","BuffInfo");
   void *box=chapter_typed_field(info,"_mainKeyword","BUFF_UNIQUE_KEYWORD");
   int *value=box?ui_unbox(box):NULL;if(!value)continue;
   for(int i=0;i<4;i++)if(*value==keys[i]){
    active|=1u<<i;
    void *amount=chapter_typed_field(info,"_stack","System.Int32");
    int *count=amount?ui_unbox(amount):NULL;
    stackValue[i]=count?*count:-1;
    break;
   }
  }
  ui_unroot(root);
 }
 int rawRank=sr_sword_read_rank(active);
 int prior=sr_chapter_phase_rank(&u->matthiasPhase);
 MatthiasUnseal *unseal=&u->matthiasUnseal;
 if(rawRank>prior&&rawRank>unseal->resolved&&unseal->lastUnconfirmed!=rawRank){
  unseal->lastUnconfirmed=rawRank;
  char line[175];snprintf(line,sizeof(line),"Matthias PHASE_BUFF_UNVERIFIED battle=%u view=%p displayed=%d observed=%d",
   u->matthiasBattle,u->view,prior,rawRank);bootlog(line);
 }
 if(prior<0&&rawRank>=0&&sr_chapter_phase_observe(&u->matthiasPhase,0)){
  char line[330];snprintf(line,sizeof(line),
    "Matthias PHASE_LOCK view=%p model=%p battle=%u actor=11115 look=1327 previous=%d stage=%d revision=%u buff=%s enum=%d stack=%d action=%p gen=%u active=0x%x",
    u->view,model,u->matthiasBattle,prior,0,u->matthiasPhase.revision,sr_matthias_buffs[rawRank],keys[rawRank],stackValue[rawRank],
    rfield(u->view,"_currentActionLog"),u->playbackGeneration,active);bootlog(line);
 }
 return rawRank;
}
/* IL2CPP passes Nullable<Boolean> by value as two bytes on Win64. */
static void matthias_unseal_end_hook(void *self,void *action,uint16_t won,int timing,void *method){
 Unit *u=NULL;
 void *model=NULL,*view=NULL,*battle=NULL;
 int before=-1,prior=-1;
 if(enabled_now()&&!cleanup_pending&&action){
  void *getSkill=find_method(ui_class(action),"get_Skill",0);
  void *skill=getSkill&&team_returns(getSkill,"SkillModel")?call_obj(getSkill,action,NULL,NULL):rfield(action,"_skill");
  void *get=skill?find_method(ui_class(skill),"GetID",0):NULL;
  if(get&&team_returns(get,"System.Int32")&&call_int(get,skill,NULL)==1111508)
   model=rfield(action,"_model");
  for(int i=0;model&&i<SR_UNIT_MAX;i++){
   Unit *candidate=&g_units[i];
   if(!candidate->used||candidate->dead||rfield(candidate->view,"_unitModel")!=model)continue;
   Skin *skin=visible_hit_skin(candidate);
   if(!skin)skin=held_appearance(candidate);
   if(skin&&sr_matthias_unwrap(candidate->baseName,skin->look,14,1111508))u=candidate;
   break;
  }
  if(u){
   before=chapter_sword_observe(u,model);
   prior=u->matthiasUnseal.resolved;
   view=u->view;battle=u->matthiasBattleModel;
  }
 }
 ((void (*)(void *,void *,uint16_t,int,void *))orig_matthiasUnsealEnd)(self,action,won,timing,method);
 if(!u||prior>=3||!u->used||u->dead||u->view!=view||u->matthiasBattleModel!=battle||
    rfield(view,"_unitModel")!=model||u->matthiasUnseal.resolved!=prior)return;
 int after=chapter_sword_observe(u,model);
 int resolved=sr_matthias_confirmed_rank(prior,after,prior+1,before);
 if(resolved>prior)u->matthiasUnseal.resolved=resolved;
 char line[252];snprintf(line,sizeof(line),
  "Matthias UNSEAL_SKILL_END battle=%u view=%p action=%p skill=1111508 raw=%d->%d resolved=%d->%d displayed=%d",
  u->matthiasBattle,view,action,before,after,prior,u->matthiasUnseal.resolved,sr_chapter_phase_rank(&u->matthiasPhase));bootlog(line);
}
static void matthias_viewer_end_hook(void *viewer,void *method){
 if(enabled_now()&&!cleanup_pending){
  void *actor=rfield(viewer,"_actor");
  for(int i=0;actor&&i<SR_UNIT_MAX;i++){
   Unit *u=&g_units[i];
   if(!u->used||u->dead||u->view!=actor)continue;
   MatthiasUnseal *t=&u->matthiasUnseal;
   int phase=sr_chapter_phase_rank(&u->matthiasPhase);
   if(t->viewer==viewer&&t->action&&rfield(actor,"_currentActionLog")==t->action&&
      t->tailAdvanced&&!viewer_finished(viewer)&&t->from==phase&&phase>=0&&phase<t->resolved&&
      sr_chapter_phase_observe(&u->matthiasPhase,phase+1)){
    t->phasePending|=1u<<phase;
    char line[220];snprintf(line,sizeof(line),
     "Matthias UNSEAL_PRESENTATION_END battle=%u view=%p action=%p viewer=%p from=%d to=%d gen=%u",
     u->matthiasBattle,actor,t->action,viewer,phase,phase+1,t->tailGeneration);bootlog(line);
   }
   break;
  }
 }
 ((void (*)(void *,void *))orig_matthiasViewerEnd)(viewer,method);
}
static int chapter_observe(Unit *u,enum SrChapterSignal s){
 if(s==CH_AURA){
  if(!u->baseApp||!rfield(u->baseApp,"m_CachedPtr"))return -1;
  void *m=find_method(ui_class(u->baseApp),"get_gameObject",0);int ok=0;
  void *go=m?call_obj(m,u->baseApp,NULL,&ok):NULL;
  void *c=ok?chapter_component(go,"CharacterAppearanceUB_11015"):NULL;
  return go_active_self(chapter_typed_field(c,"obj_pattern","UnityEngine.GameObject"));
 }
 void *model=u->observedModel;
 if(!model)return -1;
 if(s==CH_SWORD)return chapter_sword_observe(u,model);
 static const char *const sourceKeys[][2]={
  [CH_WIRE]={"HeatingWireIshmael"}, [CH_MASK]={"BurningWoundYisang"},
  [CH_DON]={"Blandishment"}, [CH_EYE]={"FutureEyeOffRodion"},
  [CH_FAUST]={"SilverOpportunity","IronMaidenPersonality"}
 };
 static int keys[CH_FAUST+1][2],bound[CH_FAUST+1];
 static void *lastClass,*has,*stack;
 if(s<=CH_NONE||s>CH_FAUST||!sourceKeys[s][0])return -1;
 if(!bound[s])bound[s]=chapter_buff_keys(sourceKeys[s],sourceKeys[s][1]?2:1,keys[s]);
 if(!bound[s])return -1;
 void *klass=ui_class(model);
 if(klass!=lastClass){lastClass=klass;chapter_buff_accessors(klass,&has,&stack);}
 uint8_t mainOnly=1;
 void *args[]={&keys[s][0],&mainOnly};
 if(s==CH_WIRE){
  int count=call_int(stack,model,args);
  if(count<0)return -1;
  if(!u->chapterWireStackValid||u->chapterWireStack!=count){
   u->chapterWireStack=count;u->chapterWireStackValid=1;
   char line[192];snprintf(line,sizeof(line),"chapter wire source view=%p model=%p battle=%p round=%llu stack=%d",
    u->view,model,u->chapterBattleModel,(unsigned long long)u->observedRound,count);bootlog(line);
  }
  return count>0;
 }
 int rank=call_bool(has,model,args);
 /* Silver Opportunity can expire. Its absence by itself cannot prove armor. */
 if(s==CH_FAUST&&rank==0){
  args[0]=&keys[s][1];
  if(call_bool(has,model,args)!=1)return -1;
 }
 return rank;
}
static void chapter_cached_status(Unit *u,SrSgStatus *state){
 enum SrChapterSignal s=sr_chapter_signal(u->baseName,u->stageSource);
 if(s==CH_SWORD){
  state->chapterPhase=sr_chapter_phase_rank(&u->matthiasPhase);
  state->chapterValid=state->chapterPhase>=0;
  return;
 }
 if(s==CH_NONE||u->chapterSignal!=(int)s||u->chapterModel!=u->observedModel)return;
 state->chapterPhase=sr_chapter_phase_rank(&u->chapterPhase);
 state->chapterValid=state->chapterPhase>=0;
 if((s==CH_DON||s==CH_FAUST)&&state->chapterValid){
  state->nativeStage=state->chapterPhase;state->nativeValid=1;
 }
}
static void chapter_status(Unit *u,SrSgStatus *state){
 enum SrChapterSignal s=sr_chapter_signal(u->baseName,u->stageSource);
 if(s==CH_NONE)return;
 if(s==CH_SWORD){
  DWORD now=GetTickCount();
  if(u->chapterSignal!=(int)s||u->chapterModel!=u->observedModel||(DWORD)(now-u->chapterAt)>=350){
   chapter_observe(u,s);
   u->chapterAt=now;u->chapterSignal=(int)s;u->chapterModel=u->observedModel;
  }
  chapter_cached_status(u,state);return;
 }
 DWORD now=GetTickCount();
 if(u->observedModel&&(!u->chapterAt||u->chapterSignal!=(int)s||u->chapterModel!=u->observedModel||
                      (DWORD)(now-u->chapterAt)>=350)){
  chapter_bind_phase(u,s,u->observedModel,chapter_battle_model());
  int observed=chapter_observe(u,s);
  const SrChapterActor *actor=sr_chapter_owner(u->baseName);
  if(sr_chapter_phase_update(&u->chapterPhase,observed,actor->persistent)){
   char line[184];snprintf(line,sizeof(line),"chapter phase source=%.5s view=%p battle=%p group=%s stage=%d revision=%u",
     u->baseName,u->view,u->chapterBattleModel,u->stageSource,observed,u->chapterPhase.revision);bootlog(line);
  }
  u->chapterAt=now;
 }
 chapter_cached_status(u,state);
}
static void *chapter_visual_controller(Skin *skin,const char *expected){
 void *list=rfield(skin->app,"_parameterList");int n=list?list_count(list):0;
 void *match=NULL;
 if(n>0&&n<=128)for(int i=0;i<n;i++){
  void *item=list_item(list,i);
  for(void *klass=item?ui_class(item):NULL;klass;klass=ui_parent(klass)){
   const char *name=((const char *(*)(void *))api[API_CLASS_NAME])(klass);
   if(!name||strcmp(name,expected))continue;
   if(match&&match!=item)return NULL;
   match=item;break;
  }
 }
 return match?match:chapter_component(skin->go,expected);
}
static int *chapter_matthias_native_rank(Skin *skin,const SrChapterVisual *p){
 if(!skin->matthiasRankController)skin->matthiasRankController=chapter_visual_controller(skin,p->klass);
 void *controller=skin->matthiasRankController;
 void *field=find_field_obj(controller,"_buffRank");
 return field?(int *)((char *)controller+((size_t (*)(void *))api[API_FIELD_OFFSET])(field)):NULL;
}
static int *chapter_wire_rank(void *controller){
 void *field=find_field_obj(controller,"_buffRank");
 void *type=field?((void *(*)(void *))api[API_FIELD_TYPE])(field):NULL;
 char *name=type?((char *(*)(void *))api[API_TYPE_NAME])(type):NULL;
 int valid=name&&!strcmp(name,"System.Int32");
 if(name)((void (*)(void *))api[API_FREE])(name);
 return valid?(int *)((char *)controller+((size_t (*)(void *))api[API_FIELD_OFFSET])(field)):NULL;
}
static void chapter_wire_cache_effects(Skin *skin){
 if(skin->wireEffectsScanned||!m_wireEffectActive)return;
 skin->wireEffectsScanned=1;
 void *(*klass)(void *,const char *,const char *)=(void *)api[API_CLASS];
 void *stateClass=klass(g_game,"","CharacterAttackEffectUpdateBuffState");
 void *effectClass=klass(g_game,"","CharacterAttackEffect");
 if(!stateClass||!effectClass)return;
 void *(*typeObject)(void *)=(void *)api[API_TYPE_OBJECT];
 void *(*classType)(void *)=(void *)api[API_CLASS_TYPE];
 void *stateType=typeObject(classType(stateClass)),*effectType=typeObject(classType(effectClass));
 uintptr_t stateRoot=ui_root(stateType),effectRoot=ui_root(effectType);
 if(stateRoot&&effectRoot){
  const char *types[]={"System.Type","System.Boolean"};
  void *get=pick_method(ui_class(skin->go),"GetComponentsInChildren",types,2);
  uint8_t includeInactive=1;void *args[]={stateType,&includeInactive};
  void *array=get&&team_returns(get,"UnityEngine.Component[]")?call_obj(get,skin->go,args,NULL):NULL;
  uintptr_t root=ui_root(array),n=root?((uintptr_t *)array)[3]:0;
  void *path=make_string("Pivot/r_2/Fire1");uintptr_t pathRoot=ui_root(path);
  if(pathRoot&&n<=SR_WIRE_EFFECTS)for(uintptr_t i=0;i<n;i++){
   void *state=((void **)array)[4+i];
   if(!state||ui_class(state)!=stateClass)continue;
   void *go=app_go(state);void *effectArgs[]={effectType};
   void *effect=go?call_obj(m_getComponent,go,effectArgs,NULL):NULL;
   if(!effect||ui_class(effect)!=effectClass)continue;
   void *tr=call_obj(m_getTransform,go,NULL,NULL);
   const char *findTypes[]={"System.String"};
   void *find=tr?pick_method(ui_class(tr),"Find",findTypes,1):NULL;
   void *pathArgs[]={path};
   void *fireTr=find&&team_returns(find,"UnityEngine.Transform")?call_obj(find,tr,pathArgs,NULL):NULL;
   void *fire=app_go(fireTr);
   if(fire)skin->wireEffects[skin->wireEffectCount++]=(WireEffect){.effect=effect,.state=state,.fire=fire};
  }
  ui_unroot(pathRoot);
  ui_unroot(root);
 }
 ui_unroot(effectRoot);ui_unroot(stateRoot);
 char line[124];snprintf(line,sizeof(line),"Kira stock trail effects cached appearance=%p count=%u",skin->app,skin->wireEffectCount);bootlog(line);
}
static int chapter_wire_choose_effect(WireEffect *entry,void *app,int rank){
 if(rank<0||rank>1)return 0;
 void *bound=rfield(entry->effect,"_burfState");
 if(!bound&&!entry->triedBind){
  entry->triedBind=1;
  const char *types[]={"SD.CharacterAppearance"};
  void *init=pick_method(ui_class(entry->effect),"InitAppearance",types,1);
  void *args[]={app};
  if(init&&team_returns(init,"System.Void"))call_exc(init,entry->effect,args);
  bound=rfield(entry->effect,"_burfState");
 }
 if(!bound||bound!=entry->state||rfield(entry->effect,"_characterAppearance")!=app)return 0;
 void *initialized=chapter_typed_field(bound,"isInitialize","System.Boolean");
 uint8_t *ready=initialized?ui_unbox(initialized):NULL;
 if(!ready)return 0;
 if(!*ready){
  void *init=find_method(ui_class(bound),"Initialize",0);
  if(!init||!team_returns(init,"System.Void")||!call_exc(init,bound,NULL))return 0;
 }
 const char *types[]={"System.Int32"};
 void *set=pick_method(ui_class(bound),"SetEffectIndex",types,1);
 void *args[]={&rank};
 if(!set||!team_returns(set,"System.Void")||!call_exc(set,bound,args))return 0;
 void *selected=chapter_typed_field(bound,"_currentEffectIndex","System.Int32");
 int *index=selected?ui_unbox(selected):NULL;
 return index?*index:0;
}
static void chapter_wire_effect_active_hook(void *effect,uint8_t active,void *method){
 void *fire=NULL,*view=NULL,*app=NULL;
 int rank=-1,index=0;
 if(active&&enabled_now()&&!cleanup_pending&&!g_quitting){
  for(int i=0;i<SR_UNIT_MAX;i++){
   Unit *u=&g_units[i];
   if(!u->used||u->dead||strncmp(u->baseName,"10814",5))continue;
   Skin *skin=visible_hit_skin(u);
   if(!skin||rfield(u->view,"_curAppearance")!=skin->app||
      strcmp(skin->look,"1328_MiddleFinger_discipleAppearance")||!skin->wireEffectCount||
      !sr_chapter_actor(u->baseName,skin->look))continue;
   for(unsigned j=0;j<skin->wireEffectCount;j++){
    WireEffect *entry=&skin->wireEffects[j];
    if(entry->effect!=effect)continue;
    if(u->observedModel!=rfield(u->view,"_unitModel"))goto activate;
    rank=chapter_observe(u,CH_WIRE);
    if(rank<0)goto activate;
    fire=entry->fire;view=u->view;app=skin->app;
    index=chapter_wire_choose_effect(entry,app,rank);
    goto activate;
   }
  }
 }
activate:
 ((void (*)(void *,uint8_t,void *))orig_wireEffectActive)(effect,active,method);
 if(fire&&!cleanup_pending&&!g_quitting&&rfield(view,"_curAppearance")==app){
  int fireActive=call_bool(m_getActiveInHierarchy,fire,NULL);
  char line[255];snprintf(line,sizeof(line),
   "Kira stock trail activation view=%p appearance=%p effect=%p rank=%d effect_index=%d fire_active=%d",
   view,app,effect,rank,index,fireActive);bootlog(line);
 }
}
static void chapter_wire_report_renderer(Skin *skin,void *off,int rank){
 void *renderer=rfield(skin->app,"sprenderer_charactermotion");
 if(!renderer)return;
 void *get=find_method(ui_class(renderer),"get_sharedMaterials",0);
 void *materials=get&&team_returns(get,"UnityEngine.Material[]")?call_obj(get,renderer,NULL,NULL):NULL;
 uintptr_t root=ui_root(materials),count=root?*(uintptr_t *)((char *)materials+24):0;
 void *first=NULL;int offSlot=-1;
 if(count>0&&count<=32){
  void **slots=(void **)((char *)materials+32);
  first=slots[0];
  for(uintptr_t i=0;i<count;i++)if(slots[i]==off){offSlot=(int)i;break;}
 }
 char name[96]="unavailable";
 get=first?find_method(ui_class(first),"get_name",0):NULL;
 void *label=get&&team_returns(get,"System.String")?call_obj(get,first,NULL,NULL):NULL;
 if(label)string_ascii(label,name,sizeof(name));
 get=find_method(ui_class(skin->app),"get_MaterialOverwriter_CharacterMotion",0);
 void *overwriter=get?call_obj(get,skin->app,NULL,NULL):NULL;
 void *dict=rfield(overwriter,"_overwriteDataDict");
 const char *keyType[]={"System.String"};
 void *contains=dict?pick_method(ui_class(dict),"ContainsKey",keyType,1):NULL;
 void *key=contains&&team_returns(contains,"System.Boolean")?make_string("Material_BladeOff"):NULL;
 uintptr_t keyRoot=ui_root(key);
 void *args[]={key};
 int tag=keyRoot?call_bool(contains,dict,args):-1;
 get=find_method(ui_class(renderer),"get_isVisible",0);
 int visible=get&&team_returns(get,"System.Boolean")?call_bool(get,renderer,NULL):-1;
 char line[300];snprintf(line,sizeof(line),
  "chapter wire renderer app=%p renderer=%p rank=%d visible=%d slots=%lu first=%p material=%.90s off=%p off_slot=%d off_tag=%d",
  skin->app,renderer,rank,visible,(unsigned long)count,first,name,off,offSlot,tag);bootlog(line);
 ui_unroot(keyRoot);ui_unroot(root);
}
static int chapter_visual_apply(Skin *skin,const SrChapterVisual *p,int form,int restore){
 void *c=chapter_visual_controller(skin,p->klass);
 if(!c)return 0;
 if(!strcmp(p->klass,"CharacterAppearanceUB_1314")||!strcmp(p->klass,"CharacterAppearanceUB_1318")){
  int eye=!strcmp(p->klass,"CharacterAppearanceUB_1314"),n=eye?2:1,old=0;
  void *nodes[2]={0};
  for(int i=0;i<n;i++){
   nodes[i]=chapter_typed_field(c,eye?(i?"effect2":"effect1"):"obj_pattern","UnityEngine.GameObject");
   int active=go_active_self(nodes[i]);if(active<0)return 0;old|=active<<i;
  }
  if(!skin->chapterApplied)skin->chapterDefault=old;
  int wanted=restore?skin->chapterDefault:eye?(form?0:skin->chapterDefault):!!form;
  for(int i=0;i<n;i++)if(((old^wanted)>>i)&1){
   if(!set_active(nodes[i],(wanted>>i)&1)){
    for(int j=0;j<i;j++)if(((old^wanted)>>j)&1)set_active(nodes[j],(old>>j)&1);
    return 0;
   }
  }
  return 1;
 }
 const char *types[]={"System.Int32","System.Boolean"};
 void *set=NULL;
 for(void *klass=ui_class(c);klass&&!set;klass=ui_parent(klass))set=pick_method(klass,"SetRankEffect",types,2);
 if(!set||!team_returns(set,"System.Void"))return 0;
 uint8_t init=0;void *args[]={&form,&init};
 void *change=find_method(ui_class(c),"ChangeGroup",0);
 if(change&&!team_returns(change,"System.Void"))return 0;
 if(!strcmp(p->klass,"CharacterAppearanceUB_1328")){
  /* This override reads its own rank before applying/removing Material_BladeOff. */
  int *rank=chapter_wire_rank(c);
  void *off=chapter_typed_field(c,"material_Current","UnityEngine.Material");
  if(!rank||!off)return 0;
  int previous=*rank;
  if(!skin->chapterApplied)skin->chapterDefault=previous;
  if(restore)form=skin->chapterDefault;
  *rank=form;
  if(call_exc(set,c,args)&&*rank==form&&(!change||call_exc(change,c,NULL))){
   chapter_wire_report_renderer(skin,off,form);return 1;
  }
  *rank=previous;form=previous;
  if(call_exc(set,c,args)&&change)call_exc(change,c,NULL);
  return 0;
 }
 if(!call_exc(set,c,args))return 0;
 return !change||call_exc(change,c,NULL);
}
static int chapter_matthias_profile(Unit *u){
 return sr_sg_find_id(&g_stageGroups,"ch9_11115")>=0||
        (sr_chapter_signal(u->baseName,u->stageSource)==CH_SWORD&&sr_sg_find_id(&g_stageGroups,u->stageSource)>=0);
}
static int chapter_matthias_phase2_boundary_ready(Unit *u,Skin *skin){
 if(g_timelineEndDepth)return 0;
 if(matthias_live_hit_active(u,skin)&&!skin->matthiasLiveHit.completed)return 0;
 PlaybackContext *p=&u->playback;
 if(p->receiver==skin->app&&p->stage==1&&p->generation==u->playbackGeneration&&
    p->action&&u->viewerActive&&is_skill_detail(p->detail)&&playback_action_current(u,p)){
  int coin=current_attack_coin(u);
  if(coin>=0&&coin+1<p->coinCount)return 0;
 }
 return 1;
}
static int chapter_matthias_transition_tracks(Skin *skin,int rank){
 if(!sr_matthias_unseal_cue(rank)||skin->internalStage!=rank||
    g_timelineEndDepth||presentation_busy(skin->app))return 0;
 const SrChapterVisual *p=sr_chapter_visual("story_1327_MiddleFinger_fatherAppearance");
 int *nativeRank=chapter_matthias_native_rank(skin,p);
 if(!nativeRank)return 0;
 int prior=*nativeRank;
 if(prior==rank)return 1;
 *nativeRank=rank;
 if(chapter_visual_apply(skin,p,rank,0))return 1;
 *nativeRank=prior;
 return 0;
}
static void chapter_internal(Unit *u,Skin *skin,const SrChapterVisual *p){
 mirror_lotus_retry(u,skin);
 int pairedSword=!strcmp(p->look,"story_1327_MiddleFinger_fatherAppearance")&&
                 sr_chapter_actor(u->baseName,skin->look)!=NULL&&chapter_matthias_profile(u);
 int owned=pairedSword|| (u->stageGroup>0&&(uint32_t)u->stageGroup<=g_stageGroups.count&&u->stageRevision==g_stageGroups.revision);
 if(owned&&!pairedSword){
  const SrSgGroup *g=&g_stageGroups.group[u->stageGroup-1];
  if(u->stageChoice<0||(unsigned)u->stageChoice>=g->count)return;
  /* Keep the outgoing body's selected weapon until the new prefab takes over. */
  if(g->enabled&&!sr_chapter_visual_owns_target(p->look,g->stage[u->stageChoice].identity))return;
  owned=0;
  for(unsigned i=0;i<g->count;i++)if(g->stage[i].form&&!strcmp(g->stage[i].identity,p->look)){owned=1;break;}
  owned=owned&&!strcmp(g->stage[u->stageChoice].identity,p->look);
 }
 if(!owned&&!skin->chapterApplied)return;
 int form=pairedSword?sr_matthias_shared_form(&u->matthiasPhase,skin->internalStage):
           owned?workbench_form_stage(u,p->look,0,p->count):0;
 int *nativeRank=pairedSword&&form>=0&&form<=2?chapter_matthias_native_rank(skin,p):NULL;
 int swordDrift=nativeRank&&*nativeRank!=form,wireDrift=0;
 if(owned&&!strcmp(p->klass,"CharacterAppearanceUB_1328")&&sr_chapter_actor(u->baseName,skin->look)){
  chapter_wire_cache_effects(skin);
  int *rank=chapter_wire_rank(chapter_visual_controller(skin,p->klass));
  wireDrift=rank&&*rank!=form;
 }
 if(owned&&skin->chapterApplied&&form==skin->internalStage&&!swordDrift&&!wireDrift){
  if(nativeRank&&skin->matthiasSpineApplied!=form+1&&!presentation_busy(skin->app))matthias_sync_render_skin(u,skin,form);
  return;
 }
 if(presentation_busy(skin->app))return;
 int advancing=pairedSword&&form>skin->internalStage;
 MatthiasUnseal *unseal=&u->matthiasUnseal;
 if(advancing&&(g_timelineEndDepth||
    (matthias_live_hit_active(u,skin)&&!skin->matthiasLiveHit.completed)))return;
 if(advancing&&unseal->app==skin->app&&unseal->action==u->observedAction&&
    u->viewerActive&&playback_action_current(u,&u->playback)&&!u->coinLast)return;
 if(pairedSword&&form==2&&g_timelineEndDepth)return;
 if(advancing&&form==2&&!chapter_matthias_phase2_boundary_ready(u,skin))return;
 DWORD now=GetTickCount();if(skin->chapterRetry&&(LONG)(now-skin->chapterRetry)<0)return;
 int previousRank=swordDrift?*nativeRank:form;
 if(swordDrift)*nativeRank=form; /* ChangeGroup and PlayAnimation read the native rank. */
 if(chapter_visual_apply(skin,p,form,!owned)){
  int previous=skin->internalStage;
  skin->internalStage=form;skin->chapterApplied=owned;skin->chapterRetry=0;
  if(!strcmp(p->look,"story_1353_Pinky_DiscipleAppearance"))mirror_lotus_sync(u,skin);
  if(nativeRank){
   if(previous!=form||swordDrift){skin->matthiasSpineApplied=0;skin->matthiasSpineRetry=0;}
   matthias_sync_render_skin(u,skin,form);
  }
  if(advancing){
   playback_begin(skin->app);
   matthias_pose_discard(skin);
   if(skin->matthiasLiveHit.animator)matthias_live_hit_end(u,skin,"HIT_SUPERSEDED_BY_PHASE",0);
  }
  const char *idle=sr_matthias_state(skin->look,form,0);
  if(swordDrift){
   char line[204];snprintf(line,sizeof(line),"Matthias PHASE_NATIVE_SYNC view=%p model=%p battle=%u round=%llu raw=%d->%d",
    u->view,u->matthiasUnitModel,u->matthiasBattle,(unsigned long long)u->observedRound,previousRank,form);bootlog(line);
  }
  if(idle&&!matthias_live_hit_active(u,skin)){
   int shown=0;
   if(matthias_pose_current(u,skin)&&skin->matthiasHitAt&&now-skin->matthiasHitAt<140)
    play_matthias_hit(u,skin,0);
   else {
    shown=play_authored_animator_state(skin,idle);
    if(sample_matthias_pose(skin,0))shown=1;
   }
   if(previous!=form){
    char phase[240];snprintf(phase,sizeof(phase),
     "NORMAL_PHASE_CHANGE view=%p action=%p phase=%d->%d receiver=%p director=%p prefab=%.63s gen=%u",
     u->view,rfield(u->view,"_currentActionLog"),previous,form,skin->app,
     rfield(skin->app,"_playableDirector"),skin->look,u->playbackGeneration);bootlog(phase);
    if(pairedSword)matthias_report_render(u,skin,"phase-commit");
   }
   char detail[196];snprintf(detail,sizeof(detail),"Matthias applied phase=%d body=%s sword-controller=%s idle=%s played=%d",
    form,skin->look,p->klass,idle,shown);bootlog(detail);
  }
  char line[180];snprintf(line,sizeof(line),"chapter form visible identity=%.64s form=%d controlled=%d",p->look,form,owned);bootlog(line);
 }else {
  if(swordDrift)*nativeRank=previousRank;
  skin->chapterRetry=now+2000;
 }
}
static void chapter_matthias_boundary(Unit *u,Skin *skin){
 if(strcmp(skin->look,"1327_MiddleFinger_fatherAppearance")||
    !sr_chapter_actor(u->baseName,skin->look)||!chapter_matthias_profile(u)||rfield(u->view,"_curAppearance")!=skin->app||
    presentation_busy(skin->app))return;
 void *model=rfield(u->view,"_unitModel");
 if(model)chapter_sword_observe(u,model);
 chapter_internal(u,skin,sr_chapter_visual("story_1327_MiddleFinger_fatherAppearance"));
}
static void chapter_matthias_round_hook(void *controller,void *method){
 ((void (*)(void *,void *))orig_matthiasRankRound)(controller,method);
 if(!enabled_now()||cleanup_pending)return;
 for(int i=0;i<SR_UNIT_MAX;i++){
  Unit *u=&g_units[i];
  if(!u->used||u->dead||!sr_matthias_live_hit_rank(sr_chapter_phase_rank(&u->matthiasPhase)))continue;
  Skin *skin=visible_hit_skin(u);
  if(skin&&skin->matthiasRankController==controller)
   chapter_internal(u,skin,sr_chapter_visual("story_1327_MiddleFinger_fatherAppearance"));
 }
}
