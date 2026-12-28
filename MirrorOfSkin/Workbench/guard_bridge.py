"""Route only uniquely declared defensive timelines through the existing copy path."""
import hashlib
import coin_actions as a
from guard_rules import binding
from stock_coin_import import _motion_detail

# Only verified physical slots. Each record ties the form to one named defense.
DUEL_PEERS={('10815',1,'g12'):(37,0),('10815',1,'g13'):(37,1)}
# Only a verified single-coin skill may fan out to these physical segments.
SINGLE_COIN_GROUPS={('10915',n,'g10'):3 for n in (1,2)}
SINGLE_COIN_GROUPS['11011',1,'g10']=2
DUPLICATE_ROWS={('11011',1,'g10'):(13,14)}
FORM_GUARDS={
 ('11115',1,'g10'):('1111504','11115_Outis_Middle_FatherAppearance',
    '30eb3442d5f6162767be5ed53dcf5529cb2601f539286a4a139b88365f234559',
    (2887272490491282241,7417455718923104028),(2827913662888117057,-4145803098183766244)),
 ('11011',1,'g10'):('1101104','11011_Sinclair_DevyatAppearance',
    '03eb7b72c14e8560c99528a68ab9699bcd66379b44555b9981e3439f14e26a67',
    (-6792279682262755277,-556355356740169910),(-5372924017234667469,7127075668859998026)),
 ('10915',1,'g10'):('1091506','10915_Rodion_RingFinger_FauvismeDocentAppearance',
    '06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c',
    (-4763535477365770423,-7053110759986735340,3457954643704240978),
    (6692491710603687753,4883457355637413652,2619885451115715410)),
 ('10915',2,'g10'):('1091506','10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance',
    '06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c',
    (1607423659931618761,-114742884121964117,4987426100061548958),
    (2204491603374132681,-8591838847104380501,-968595233380159074)),
 ('10909',1,'g16'):('1090904','10909_Rodion_TCorpAppearance',
    '7acc803ea418a19c5b64b9256e3f0e28e704e3c19a396d4ddafde4a6ead4a53c',
    (6174542650771934520,),(-5071965878000513736,)),
 ('10815',1,'g12'):('1081507','10815_Ishmael_LCD_AengduAppearance',
    'ca4d04536e648c9d9887026c9f8942ba78ec9a115484904f498ab46a11ff9074',
    (-541368475631786978,),(-5946236971494841314,)),
 ('10815',1,'g13'):('1081504','10815_Ishmael_LCD_AengduAppearance',
    'ca4d04536e648c9d9887026c9f8942ba78ec9a115484904f498ab46a11ff9074',
    (5682731574350750539,),(296774191590318923,)),
 ('10309',1,'g16'):('1030904','10309_Donquixote_TCorpAppearance',
    '881c2e385fa2eba52ec1c3f8c2aba525cd1615eac9e06bd91ad9f16929deeb28',
    (4135661334385833406,),(-3900175306865461826,)),
 ('10716',1,'g12'):('1071605','10716_Heathcliff_Thumb_DiscipleAppearance',
    '031ada794d79e57e312cb07ab48cdcaf7a964bfef6f29986a153eb4ccb7bd8e7',
    (-313037341903883186,),(-5676623683029044146,)),
 ('10212',1,'g12'):('1021206','10212_Faust_Heishou_JaroAppearance',
    '9f69657a5102ceb985786edc019515c137cb8307ef8b289c3a875f2ec1741e76',
    (-3596070160274755389,),(-4874576827715358525,)),
 ('11016',2,'g12'):('1101613','11016_Sinclair_Buffet_PerfectAppearance',
    '383047142af0c49888bd0cbd96ce2a9da7fc34c3f365d4e0a81102be1edfd640',
    (-2404332117778781984,2252168411596945885),(2097396438370986208,-9157964344876434979)),
 ('10215',2,'g10'):('1021509','10215_Faust_Ring_Disciple_CastOffAppearance',
    'a8277bbec629a331c493a0026ac1d3e5680d0b76b62826ca90abf3cb3892005f',
    (3636905986935042323,4686785646780638871),(4183445492309635347,4539934589455394455)),
 ('10915',2,'g11'):('1091504','10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance',
    '06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c',
    (-8725959446380677279,3654217062586602901),(1567239458820454241,-2331111546260793963)),
 ('10915',1,'g11'):('1091504','10915_Rodion_RingFinger_FauvismeDocentAppearance',
    '06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c',
    (-3486653940820170393,-2524094930668824432),(-6299226621646886553,7862482742073415824)),
}

def route(cat,owner,n,sid,level):
    row=binding(cat,owner,sid,level)
    motion=row['motion']
    a.check(motion not in (None,'Default','Guard','Evade'),'使用通用动作，不能单独替换，已保留受击和自动闪避')
    detail=_motion_detail(motion)
    repeat=SINGLE_COIN_GROUPS.get((owner,n,'g'+str(detail)),1)
    a.check(repeat==1 or len(row['coins'])==1,'多段守备必须确认只有一枚币')
    phases=a.index()['phases'][owner]
    a.check(type(n)is int and 1<=n<=len(phases),'形态编号无效')
    if len(phases)!=1 or phases[0][1]!=0 or (owner,n,'g'+str(detail)) in FORM_GUARDS:
        spec=FORM_GUARDS.get((owner,n,'g'+str(detail)))
        shared=False
        if spec and len(phases)>1 and all(m==spec[1] for m,_ in phases):
            # One shared action, never advertise per-phase overrides.
            stages=a.source_stages(owner)
            key='g'+str(detail)
            shared=(n==1 and len(stages)==len(phases) and
                    all(form==j for j,(_,form) in enumerate(phases)) and
                    all([str(pair[0]) for pair in stage['sources']['ids'].get(str(detail),[])]==[sid]
                        for stage in stages) and
                    all(key not in a.group_skills(owner,j) for j in range(2,len(phases)+1)))
        a.check(spec and spec[:2]==(sid,phases[n-1][0]) and len(row['coins'])*repeat==len(spec[3])
                and phases[n-1][1]==n-1 and (shared or sum(m==spec[1] for m,_ in phases)==1),
                '当前形态没有独立核对的守备动作')
    a.check(not any(v['detail']==detail for v in a.index()['people'][owner]['skills'].values()),'与攻击技能共用动作，不能单独替换')
    peers=cat['people'][owner]
    a.check(not any(other!=sid and any(record['motion']==motion for record in levels) for other,levels in peers.items()),'与其他守备技能共用动作')
    a.check(not any(issue[0]==owner for issue in cat['issues']),'守备技能数据不完整')
    a.check(all((v['motion'],v['kind'],v['coins'])==(motion,row['kind'],row['coins']) for v in peers[sid]),'不同觉醒等级的动作或币数不一致')
    a.check(ORDERS.get(sid)==len(row['coins']) and all(i is None or type(i)is int and i==pos for pos,i in enumerate(row['coins'],1)),'守备币序含特殊索引')
    key='g'+str(detail)
    group=a.group_skills(owner,n).get(key)
    seq=[f'{detail}/{i}' for i in range(len(row['coins'])*repeat)]
    a.check(group and group['kind']=='segments' and group['slots']==seq,'守备币序无法与独立片段逐一对应')
    ids=a.source_stages(owner)[n-1]['sources']['ids'].get(str(detail),[])
    # A title may be shared only when both forms independently pin this skill.
    if not ids and (repeat>1 or ((owner,n,key) in FORM_GUARDS and
            all((owner,j,key) in FORM_GUARDS and FORM_GUARDS[owner,j,key][0]==sid
                for j in range(1,len(phases)+1)))):
        ids=[r for stage in a.source_stages(owner) for r in stage['sources']['ids'].get(str(detail),[])]
    if not ids and (owner,n,key) in FORM_GUARDS and FORM_GUARDS[owner,n,key][0]==sid:
        # A transformed model can lack a localized motion label. Only use
        # the pinned form when no other form claims this physical group.
        stages=a.source_stages(owner)
        a.check(len(stages)==len(phases) and all(key not in a.group_skills(owner,j)
                    and not stage['sources']['ids'].get(str(detail))
                    for j,stage in enumerate(stages,1) if j!=n),'其他形态也声明此动作')
        ids=[(sid,{'COUNTER':'反击','GUARD':'防御','EVADE':'闪避'}[row['kind']]+' · '+sid)]
    a.check(len(ids)==1 and str(ids[0][0])==sid,'缺少唯一的技能来源')
    a.check(not set(seq).intersection(a.aliased_slots(phases[n-1][0])) and not a.track_links(owner,n).get(key),'动作与其他轨道共用')
    return key,ids[0][1]+('（同模型共用）' if len(phases)>1 and len({m for m,_ in phases})==1 else '')

def decorate(cat,owner,n,skills):
    for row in skills:
        try:row['group'],row['title']=route(cat,owner,n,row['skill'],row['level'])
        except ValueError as exc:row['reason']=str(exc)
    return skills

def promote(store,body):
    import guard_api,coin_demo,coin_catalog,resource_catalog,coin_battle
    a.check(set(body)=={'op','identity','stage','skill','level','revision','copyRevision','name','uid'},'守备副本参数不完整')
    owner,n,sid,level=map(body.get,('identity','stage','skill','level'))
    opened=guard_api.handle(store,dict(op='openDefense',identity=owner,stage=n))
    a.check(opened['revision']==body['revision'],'守备草稿已变化，请重新打开')
    cat,_=guard_api.catalog()
    key,title=route(cat,owner,n,sid,level)
    chosen=[r for r in opened['draft']['defense'] if r['skillId']==int(sid) and r['gaksungLevel']==level]
    a.check(len(chosen)==1,'请先保存本招的守备草稿')
    repeat=SINGLE_COIN_GROUPS.get((owner,n,key),1)
    slots=a.group_rule(owner,n,key,chosen[0]['choices']*repeat)
    if repeat>1:
        a.check(slots[0] and len(set(slots))==1 and '|' not in slots[0],
                '请选择同形态的独立攻击片段，不能引用本币自身')
    a.check(any(slots),'所选动作和原动作相同')
    name=a.copy_name(body['name'])
    uid=body['uid']
    a.check(type(uid)is str,'副本编号无效')
    with store.lock:
        rev,doc=a.read_copies(store.root/a.COPIES)
        a.check(rev==body['copyRevision'],'动作副本已变化，请重新打开')
        a.check(not uid or (uid in doc['copies'] and doc['copies'][uid]['identity']==owner
                            and name!=doc['copies'][uid]['name']),'请为新副本指定其他名称')
    a.check(coin_demo._lock.acquire(False),'动作正在读取，请稍后重试')
    try:
        path=coin_catalog._stock_path(resource_catalog.resolve_roots())
        a.check(path and hashlib.sha256(path.read_bytes()).hexdigest()==cat['digest'],'本机技能表与守备目录不符，请更新后重试')
        stamp=path.stat()
        result=coin_battle.check_draft(store,dict(op='checkCoinDraft',identity=owner,stage=n,skill=key,slots=slots))
        a.check(result['coins']==[i+1 for i,v in enumerate(slots) if v],'动作核对不完整')
        def verify():
            p=store.root/f'guard_draft_{owner}_{n}.json'
            a.check(not p.is_symlink() and p.is_file() and p.resolve()==p.absolute()
                    and a.sha(p.read_bytes())==opened['revision'],'核对期间守备草稿已变化')
            now=path.stat()
            a.check((stamp.st_mtime_ns,stamp.st_size,stamp.st_ino)==(now.st_mtime_ns,now.st_size,now.st_ino),'核对期间技能表已变化')
        saved=a.handle_copy(store,dict(op='saveCopy',identity=owner,stage=n,skill=key,slots=slots,
                          revision=rev,name=name,uid=uid),before_commit=verify)
        return dict(uid=saved['uid'],group=key,title=title,coins=[1] if repeat>1 else result['coins'])
    finally:coin_demo._lock.release()

ORDERS={"1010104": 1, "1010204": 1, "1010304": 1, "1010404": 1, "1010504": 1, "1010604": 1, "1010704": 1, "1010804": 1, "1010904": 1, "1011004": 1, "1011104": 1, "1011204": 2, "1011304": 1, "1011404": 1, "1011504": 1, "1011604": 1, "1011704": 1, "1020104": 1, "1020204": 1, "1020304": 1, "1020404": 1, "1020504": 1, "1020604": 1, "1020704": 1, "1020804": 1, "1020904": 1, "1021004": 1, "1021104": 1, "1021204": 2, "1021206": 1, "1021207": 3, "1021304": 1, "1021306": 1, "1021404": 3, "1021504": 1, "1021508": 1, "1021509": 2, "1021604": 2, "1021607": 3, "1030104": 1, "1030204": 1, "1030304": 1, "1030404": 1, "1030504": 1, "1030604": 2, "1030605": 4, "1030704": 1, "1030804": 1, "1030904": 1, "1031004": 2, "1031008": 2, "1031104": 1, "1031204": 1, "1031304": 2, "1031404": 3, "1031408": 3, "1031504": 2, "1031604": 1, "1040104": 1, "1040204": 1, "1040304": 1, "1040404": 1, "1040504": 1, "1040604": 1, "1040704": 1, "1040804": 1, "1040904": 1, "1041004": 2, "1041104": 1, "1041204": 1, "1041304": 1, "1041404": 1, "1041504": 1, "1041604": 2, "1050104": 1, "1050204": 1, "1050304": 1, "1050404": 1, "1050504": 1, "1050604": 1, "1050704": 2, "1050805": 4, "1050904": 1, "1051004": 1, "1051104": 1, "1051204": 2, "1051304": 2, "1051404": 1, "1051504": 2, "1051604": 1, "1060104": 1, "1060204": 1, "1060304": 1, "1060404": 1, "1060504": 1, "1060604": 1, "1060704": 1, "1060804": 1, "1060904": 1, "1061004": 1, "1061104": 1, "1061107": 2, "1061204": 1, "1061304": 1, "1061307": 1, "1061404": 1, "1061407": 2, "1061504": 1, "1061704": 2, "1061705": 1, "1061706": 3, "1070104": 1, "1070204": 1, "1070304": 1, "1070404": 1, "1070504": 2, "1070604": 1, "1070704": 2, "1070804": 1, "1070904": 1, "1071004": 2, "1071006": 2, "1071104": 1, "1071106": 1, "1071204": 1, "1071304": 1, "1071404": 2, "1071504": 2, "1071604": 2, "1071605": 1, "1071704": 1, "1080104": 1, "1080204": 1, "1080304": 1, "1080404": 1, "1080504": 1, "1080604": 1, "1080704": 1, "1080804": 1, "1080904": 1, "1081004": 1, "1081104": 1, "1081204": 1, "1081304": 2, "1081404": 2, "1081405": 4, "1081504": 1, "1081507": 1, "1081604": 2, "1081605": 1, "1090104": 1, "1090204": 1, "1090205": 1, "1090304": 1, "1090404": 1, "1090504": 1, "1090604": 1, "1090704": 1, "1090804": 1, "1090904": 1, "1091004": 1, "1091005": 1, "1091104": 2, "1091204": 1, "1091304": 1, "1091308": 2, "1091404": 1, "1091504": 2, "1091506": 1, "1091604": 2, "1091608": 1, "1091704": 1, "1100104": 1, "1100204": 1, "1100304": 1, "1100404": 1, "1100504": 1, "1100604": 1, "1100704": 1, "1100804": 1, "1100904": 1, "1101004": 1, "1101104": 1, "1101105": 1, "1101204": 2, "1101205": 3, "1101206": 3, "1101304": 1, "1101404": 2, "1101504": 1, "1101505": 1, "1101604": 1, "1101612": 1, "1101613": 2, "1101704": 1, "1101804": 1, "1110104": 1, "1110204": 1, "1110304": 1, "1110404": 1, "1110504": 1, "1110604": 1, "1110704": 1, "1110804": 1, "1110904": 1, "1111004": 1, "1111104": 1, "1111204": 1, "1111304": 1, "1111404": 1, "1111504": 2, "1111604": 1, "1111607": 2, "1120104": 1, "1120204": 1, "1120304": 1, "1120404": 1, "1120504": 1, "1120604": 1, "1120704": 1, "1120804": 1, "1120904": 1, "1121004": 1, "1121104": 1, "1121204": 1, "1121304": 1, "1121404": 1, "1121504": 1, "1121604": 2, "1121606": 2, "1121704": 1}
def table_binding(owner,n,key):
    import guard_api,coin_catalog,resource_catalog
    cat,tiers=guard_api.catalog()
    choices=[]
    for sid,levels in cat['people'].get(owner,{}).items():
        level=levels[-1]['level']
        try:group,title=route(cat,owner,n,sid,level)
        except ValueError:continue
        if group==key:
            choices.append((int(owner),int(sid),tiers[owner,sid],len(levels[-1]['coins']),_motion_detail(levels[-1]['motion']),n))
    if len(choices)!=1:return None
    path=coin_catalog._stock_path(resource_catalog.resolve_roots())
    a.check(path and hashlib.sha256(path.read_bytes()).hexdigest()==cat['digest'],'本机技能表已变化，守备映射失效')
    return choices[0]
