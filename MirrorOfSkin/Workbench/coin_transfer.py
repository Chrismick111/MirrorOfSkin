"""Import only timed body sprites. Donor scripts, effects and game events stay in their bundle."""
from pathlib import Path
import hashlib, math, re, struct, json
from functools import lru_cache
from copy import copy, deepcopy
from types import SimpleNamespace

class MissingBody(ValueError):
    """A fixed, user-facing reason a clip has no usable body frames."""

def check(ok,msg):
    if not ok:raise ValueError(msg)

MOD=re.compile(r'(story_(?:WBImp_[0-9a-f]{24}|BRolandBaseAppearance))_([0-9a-f]{64})')
@lru_cache(1)
def _builtins_base():
    raw=(Path(__file__).parent/'data/coin_sources.json').read_bytes()
    check(hashlib.sha256(raw).hexdigest()=='8b15db65096395c3244f7f692ab40e3af31e85643669830d55571ce2f92b8d4d','跨包目录已变化')
    return json.loads(raw)

def builtins_map():
    base=_builtins_base()
    import coin_actions as a
    models=a._merged_resource_override_doc().get('models',{})
    if not models:return base
    out={}
    for key,info in base.items():
        row=list(info)
        eff=models.get(a._canonical_resource_name(key))
        if eff and len(row)>=2 and isinstance(row[0],str) and len(row[0])==32:
            row[0],row[1]=eff['pair']
        out[key]=row
    return out

# Keep the selected track in the existing donor identity field. IDs and
# hashes are paired so a cache change cannot silently select a different actor.
TRACKS={
    'story_11116_Gregor':('11116','16/0',-718888198341347444,'ba8c06f2974705acc62b789cb9ae848df1c50f63ec1364f9a87c9b911c457616','联动第 1 币 · 格里高尔'),
    'story_11116_Don':('11116','16/1',7547078282578373007,'ba8c06f2974705acc62b789cb9ae848df1c50f63ec1364f9a87c9b911c457616','联动第 2 币 · 堂吉诃德'),
    'story_11116_Sinclair':('11116','16/1',521504728635550095,'ba8c06f2974705acc62b789cb9ae848df1c50f63ec1364f9a87c9b911c457616','联动第 2 币 · 辛克莱'),
    'story_10515_T1':('10515','9/2',7677281530823399600,'89b6a2e8501143af9dc1037c2e1f66413004c1f69eadea9827996ef7a7e58bfe','动作 9 · 第 3 段 · Off'),
    'story_10515_T2':('10515','9/2',-6791955136580396880,'89b6a2e8501143af9dc1037c2e1f66413004c1f69eadea9827996ef7a7e58bfe','动作 9 · 第 3 段 · On'),
    'story_1486_Warder_2pAppearance_T1':('story_1486_Warder_2pAppearance','9/0',-6730770912058351978,'b55c54a68a239f65b5d55e6e3cb83573623bcf3fc711bc88cc6170768b8196b6','动作 9 · 第 1 段 · 长段 · 组合'),
    'story_1486_Warder_2pAppearance_T2':('story_1486_Warder_2pAppearance','9/0',8434999059232775830,'b55c54a68a239f65b5d55e6e3cb83573623bcf3fc711bc88cc6170768b8196b6','动作 9 · 第 1 段 · 短段 · 动作 2'),
    'story_1523_Jeanne2pAppearance_T1':('story_1523_Jeanne2pAppearance','11/0',2080891604391045560,'b55c54a68a239f65b5d55e6e3cb83573623bcf3fc711bc88cc6170768b8196b6','动作 11 · 第 1 段 · 长段 · 动作 2'),
    'story_1523_Jeanne2pAppearance_T2':('story_1523_Jeanne2pAppearance','11/0',6942509211618060728,'b55c54a68a239f65b5d55e6e3cb83573623bcf3fc711bc88cc6170768b8196b6','动作 11 · 第 1 段 · 短段 · 动作 1'),
    'story_8017_Septempeccata_BloodAppearance_T1':('story_8017_Septempeccata_BloodAppearance','8/0',5982948377639477350,'527e3133f374888e90cffabef6cbcc68fd1e84a4a47e63eb766e46c5eb667b78','动作 8 · 第 1 段 · 后景'),
    'story_8017_Septempeccata_BloodAppearance_T2':('story_8017_Septempeccata_BloodAppearance','8/0',6183257688508031078,'527e3133f374888e90cffabef6cbcc68fd1e84a4a47e63eb766e46c5eb667b78','动作 8 · 第 1 段 · 前景'),
    'story_8024_Nothing_ThereAppearance_T1':('story_8024_Nothing_ThereAppearance','9/0',-5889381196931655073,'527e3133f374888e90cffabef6cbcc68fd1e84a4a47e63eb766e46c5eb667b78','动作 9 · 第 1 段 · 破坏'),
    'story_8024_Nothing_ThereAppearance_T2':('story_8024_Nothing_ThereAppearance','9/0',-984961137279034785,'527e3133f374888e90cffabef6cbcc68fd1e84a4a47e63eb766e46c5eb667b78','动作 9 · 第 1 段 · 普通'),
    'story_8026_Nothing_There_BossAppearance_T1':('story_8026_Nothing_There_BossAppearance','9/0',-5889381196931655073,'527e3133f374888e90cffabef6cbcc68fd1e84a4a47e63eb766e46c5eb667b78','动作 9 · 第 1 段 · 破坏'),
    'story_8026_Nothing_There_BossAppearance_T2':('story_8026_Nothing_There_BossAppearance','9/0',-984961137279034785,'527e3133f374888e90cffabef6cbcc68fd1e84a4a47e63eb766e46c5eb667b78','动作 9 · 第 1 段 · 普通'),
    'story_90144_TCorp_EliteAppearance_T1':('story_90144_TCorp_EliteAppearance','10/3',-8429985136411718594,'b1168b2145ed6958204f10242d7afa7d697ce7d2e51b882f8c62cb55ceae16b6','动作 10 · 第 4 段 · 分组 1'),
    'story_90144_TCorp_EliteAppearance_T2':('story_90144_TCorp_EliteAppearance','10/3',3311746358109228094,'b1168b2145ed6958204f10242d7afa7d697ce7d2e51b882f8c62cb55ceae16b6','动作 10 · 第 4 段 · 分组 0'),
    'story_8378_Priest_BossAppearance_T1':('story_8378_Priest_BossAppearance','12/0',-492768066808070426,'64e572ab211049e7bd407669c62fa3ad29d346bbf89b46c85801096bfcc8e1bd','动作 12 · 第 1 段 · 倒下 · 单帧'),
    'story_8378_Priest_BossAppearance_T2':('story_8378_Priest_BossAppearance','12/0',-1506660180182909210,'64e572ab211049e7bd407669c62fa3ad29d346bbf89b46c85801096bfcc8e1bd','动作 12 · 第 1 段 · 攻击 · 动作 6'),
}

# Additional stock timelines are donors only. Do not invent target skills
# or change the index fingerprint used by existing saved plans.
EXTRA={'story_1136_NLONL_DerSchutze_GuboAppearance': ['60b16f3f8dce62b9350149c1b0fd1da7dbb06882adb2a0fad7597b38d2f7ca63',
                                                {'16/0': 'NLONL_DerSchutze_Gubo_S10_Timeline_1',
                                                 '9/1': 'NLONL_DerSchutze_Gubo_S3_Timeline_2'}],
 'story_1145_Thumb_LeiHengAppearance': ['60b16f3f8dce62b9350149c1b0fd1da7dbb06882adb2a0fad7597b38d2f7ca63',
                                        {'12/0': 'Thumb_LeiHeng_S6_Timeline_01', '12/1': 'Thumb_LeiHeng_S6_Timeline_02'}],
 'story_1158_SaYihuaAppearance': ['656e0f509b7019894a838b8d872e751dc2b1deaee415ef56be2c673f76c544c9',
                                  {'10/1': 'SaYihua_S4_Timeline_2'}],
 'story_1286_SFamily_Mob_Named_UpgradeAppearance': ['e7203b67c92b133d03a40592fa96befb0408ccd895f165dddca3fdbdf16bd27d',
                                                    {'13/1': 'SFamily_Mob_Named_Upgrade_S8_Reroll_Timeline',
                                                     '13/2': 'SFamily_Mob_Named_Upgrade_S8_Reroll_Timeline',
                                                     '13/3': 'SFamily_Mob_Named_Upgrade_S8_Reroll_Timeline',
                                                     '13/4': 'SFamily_Mob_Named_Upgrade_S8_Reroll_Timeline'}],
 'story_1318_Pinky_DiscipleAppearance': ['7230401d46125f2560c618913dc9329c502505d943eb03c85711a607bd727747',
                                         {'8/0': 'Pinky_Disciple_Duel_Win_Timeline'}],
 'story_1347_Index_fatherAppearance': ['9ed9d54c3e0b833558d612124aa89d108f772524574d8cdd66ca5a25c280ecb6',
                                       {'32/0': 'Index_father_Duel_Win_Timeline_1',
                                        '32/1': 'Index_father_Duel_Win_Timeline_2',
                                        '33/0': 'Index_father_Duel_Win_Timeline_3',
                                        '33/1': 'Index_father_Duel_Win_Timeline_4'}],
 'story_1348_Index_father_Phase2Appearance': ['9ed9d54c3e0b833558d612124aa89d108f772524574d8cdd66ca5a25c280ecb6',
                                              {'32/0': 'Index_father_Phase2_Duel_Win_Timeline_1',
                                               '32/1': 'Index_father_Phase2_Duel_Win_Timeline_2',
                                               '33/0': 'Index_father_Phase2_Duel_Win_Timeline_3',
                                               '33/1': 'Index_father_Phase2_Duel_Win_Timeline_4'}],
 'story_1353_Pinky_DiscipleAppearance': ['89ed3249eafdaf2ae600ce246b25c99e3bc89ab6083f6b33f64bf99376950c19',
                                         {'8/0': 'Pinky_Disciple_Duel_Win_Timeline'}],
 'story_1365_Chicken_SuperEliteAppearance': ['9b242a84cb493a2c3e9d879b9a70df4a2f27801eae5d8a8c1a968ed6eadc6a88',
                                             {'12/0': 'Chicken_SuperElite_S6_Timeline_1'}],
 'story_1365_Chicken_SuperElite_MirrorAppearance': ['628a140b336b053ed663157d0e1abee1794bf75208fcbb9680a60543f39ce2bf',
                                                    {'12/0': 'Chicken_SuperElite_Mirror_S6_Timeline_1'}],
 'story_1422_RingFinger_FauvismeDocent_WolfAppearance': ['9745676ed279fad93508998535e2361de5f90160d05f4b4d00b6a595a64b0b4a',
                                                         {'10/0': 'RingFinger_FauvismeDocent_Wolf_S4_Timeline_1',
                                                          '10/1': 'RingFinger_FauvismeDocent_Wolf_S4_Timeline_2',
                                                          '10/2': 'RingFinger_FauvismeDocent_Wolf_S4_Timeline_3',
                                                          '7/0': 'RingFinger_FauvismeDocent_Wolf_S1_Timeline_1',
                                                          '7/1': 'RingFinger_FauvismeDocent_Wolf_S1_Timeline_2',
                                                          '8/0': 'RingFinger_FauvismeDocent_Wolf_S2_Timeline_1',
                                                          '8/1': 'RingFinger_FauvismeDocent_Wolf_S2_Timeline_2',
                                                          '9/0': 'RingFinger_FauvismeDocent_Wolf_S3_Timeline_1',
                                                          '9/1': 'RingFinger_FauvismeDocent_Wolf_S3_Timeline_2',
                                                          '9/2': 'RingFinger_FauvismeDocent_Wolf_S3_Timeline_3'}],
 'story_1474_B1SabsalPuppetAppearance': ['c5bebd50bb19e167a4a1ac8008ad3b61c1440306a7f23dba352691ba71b9caca',
                                         {'12/0': 'B1SabsalPuppet_S6_Timeline'}],
 'story_1496_B2_Needle_KingAppearance': ['c5bebd50bb19e167a4a1ac8008ad3b61c1440306a7f23dba352691ba71b9caca',
                                         {'11/0': 'B2_Needle_King_S5_Timeline_1', '12/0': 'B2_Needle_King_S6_Timeline_1'}],
 'story_1521_LeRouge_Buffet_AAppearance': ['b55c54a68a239f65b5d55e6e3cb83573623bcf3fc711bc88cc6170768b8196b6',
                                           {'12/0': 'LeRouge_Buffet_A_S6_Timeline_1'}],
 'story_8106_Ahab_AwakenAppearance': ['4cd49527c1483c91de0419e6b191db749030cbd60833f1d4a202600c87f1e639',
                                      {'13/1': 'Ahab_Awaken_S8_Timeline_2',
                                       '13/2': 'Ahab_Awaken_S8_Timeline_3',
                                       '13/3': 'Ahab_Awaken_S8_Timeline_4',
                                       '13/4': 'Ahab_Awaken_S8_Timeline_5'}],
 'story_8150_Ordeal_Dawn_Green_EliteAppearance': ['ea06f2314736dbac05abcb586ef7a6d79561ac71db9676608a6e062d0e25ad2c',
                                                  {'8/2': 'Ordeal_Dawn_Green_Elite_S2_Timeline_3'}],
 'story_8350_CassetteAppearance': ['9b7201e92a69d0945b58d7e2cd54bbc77e3fee9494b68c776ffb954175282e87',
                                   {'11/1': 'Cassette_S5_Timeline_2'}],
 'story_8372_Barber_NicoleAppearance': ['77f2f4fbb7240176040ae59adea1260e9e1131cea95e96eddfc2b26b4d181017',
                                        {'13/1': 'Barber_Nicole_S7_Timeline_2',
                                         '13/2': 'Barber_Nicole_S7_Timeline_3',
                                         '13/3': 'Barber_Nicole_S7_Timeline_4'}],
 'story_8381_Dulcinea_BossAppearance': ['3fa08d3b6ee175254348b587f955abd0c1468a956697e08d7ad590a887abee57',
                                        {'14/2': 'Dulcinea_Boss_S8_Timeline_3'}],
 'story_8389_Theatre_BariAppearance': ['3fa08d3b6ee175254348b587f955abd0c1468a956697e08d7ad590a887abee57',
                                       {'13/0': 'Theatre_Bari_S7_Timeline_1_1'}],
 'story_8582_Ahab_Awaken_MirrorAppearance': ['4d10a2663af5ebff1bb27b9f39a0968efefa3db1d1d87760fb42855c5f605eeb',
                                             {'13/1': 'Ahab_Awaken_S8_Timeline_2',
                                              '13/2': 'Ahab_Awaken_S8_Timeline_3',
                                              '13/3': 'Ahab_Awaken_S8_Timeline_4',
                                              '13/4': 'Ahab_Awaken_S8_Timeline_5'}],
 'story_90002_GCorp_Enhanced_ShortcutAppearance': ['4987d04ca95350e50c4ae7b978917ac7cf52d6d99ce15aced9a7f8686345a1a9',
                                                   {'8/2': 'S2_Timeline 5'}],
 'story_90136_JosephineWHAppearance': ['dd48f126fec1181cc9330a1fbcd2e96dff283891f1591df214690e9c25436cfb',
                                       {'10/1': 'Josephine_S4_Timeline_2'}],
 'story_90217_Thumb_mob_1Appearance': ['60b16f3f8dce62b9350149c1b0fd1da7dbb06882adb2a0fad7597b38d2f7ca63',
                                       {'16/0': 'Thumb_mob_1_S4_Timeline'}],
 'story_90218_Thumb_mob_2Appearance': ['60b16f3f8dce62b9350149c1b0fd1da7dbb06882adb2a0fad7597b38d2f7ca63',
                                       {'16/0': 'Thumb_mob_2_S4_Timeline'}],
 'story_91001_GCorp_Enhanced_BossAppearance': ['4987d04ca95350e50c4ae7b978917ac7cf52d6d99ce15aced9a7f8686345a1a9',
                                               {'10/0': 'S4_Timeline 1',
                                                '10/1': 'S4_Timeline 2',
                                                '10/2': 'S4_Timeline 3',
                                                '10/3': 'S4_Timeline 4',
                                                '10/4': 'S4_Timeline 5',
                                                '8/0': 'S3_Timeline',
                                                '9/0': 'S2_Timeline'}],
 'story_91004_EyedAppearance': ['4987d04ca95350e50c4ae7b978917ac7cf52d6d99ce15aced9a7f8686345a1a9',
                                {'11/0': 'Eyed_S4_Timeline'}],
 'story_91011_FishCreature_EliteAppearance': ['9371bf7a24ebb8bb06ffc622af3ed520755f3f54de50769e04a148b134dcf8b7',
                                              {'9/1': 'FishCreature_Elite_S3_Timeline_2',
                                               '9/2': 'FishCreature_Elite_S3_Timeline_3',
                                               '9/3': 'FishCreature_Elite_S3_Timeline_4'}],
 'story_91014_JosephineAppearance': ['64d9dc501ead30d3c2ffa072cd41e7a21e480c8c2eaaafb280779b208a1d68f4',
                                     {'10/1': 'Josephine_S4_Timeline_2'}]}
KUMICHO='story_6002_Kurokumo_kumichoAppearance'
ROSES='story_8633_FourHundredRosesAppearance'
SD_ROOTS={
    KUMICHO:('414d36f21a0140bc10d11fe331a35bc4502c79591454bfad045f35e747a225f8','SEASON8/Update'),
    ROSES:('c0cb37db9434533cd75068dbab587ab6103d1f18569f1ed73c46b048a2de6b84','Abnormality'),
}

def external(k):
    import coin_actions as a
    return isinstance(k,str) and (k in TRACKS or is_mod(k) or (k.startswith('story_') and k not in a.index()['phases'] and k in builtins_map()))

def model_name(k):
    if k in TRACKS:
        import coin_actions as a
        owner=TRACKS[k][0]
        return owner[6:] if owner.startswith('story_') else a.index()['phases'][owner][0][0]
    return (MOD.fullmatch(k)[1] if is_mod(k) else k)[6:]

def is_mod(k):return isinstance(k,str) and MOD.fullmatch(k)
def title(slot):return 'MOS_transfer_'+slot.replace('/','_')
def valid(slot):
    if not isinstance(slot,str) or not re.fullmatch(r'(?:[7-9]|1[0-6]|2[4-9]|3[0-4])/(?:0|[1-9]\d{0,2})',slot):return False
    return int(slot.split('/')[1])<128

def locate(store,ident,missing=None):
    from mos_data import imported_config_shape
    root=Path(store.root).resolve()
    addon=Path(store.addon_root).resolve()
    loc=root/'Assets/ImportedSkins'/(ident[6:]+'.loc')
    cfg=loc.with_suffix('.cfg')
    check(all(p.resolve()==p and p.is_file() and p.stat().st_size<8192 for p in (loc,cfg)),'外观登记缺失')
    lines=cfg.read_text('ascii').splitlines()
    parts=loc.read_text('utf8').split('/')
    check(imported_config_shape(lines) and len(parts)==3 and parts[0]=='imported-appearance'
          and parts[1] not in ('','.','..') and not re.search(r'[:\\]',parts[1])
          and re.fullmatch('[0-9a-f]{64}[.]bundle',parts[2]) and parts[2]==lines[3],'外观登记不符')
    def usable(p):
        return p.resolve()==p and p.is_file() and 0<p.stat().st_size<=128*1024**2
    p=addon.joinpath(*parts)
    if not usable(p):
        p=next((p for p in sorted((root/'ModelBackups').glob('*/'+parts[2])) if usable(p)),None)
    if not p and missing is not None:missing.append([ident,parts[1]])
    check(p,'找不到此 MOD 的模型，请重新导入原外观')
    return p,lines[2],parts[1]

def catalog(store,missing=None):
    import coin_actions as a
    rows=[[k,('援助 / 剧情 · ' if v[3]=='Personality' or k.startswith('story_4000') else '敌方 / 剧情 · ')+v[2]]
          for k,v in builtins_map().items() if k not in a.index()['phases']]
    for alias,(key,slot,tid,digest,label) in TRACKS.items():
        name='敌方 · '+builtins_map()[key][2] if key.startswith('story_') else '人格 · '+a.index()['people'][key]['name']
        rows.append([alias,name+' · '+label])
    if not hasattr(store,'root') or not hasattr(store,'addon_root'):return rows
    for loc in sorted((Path(store.root)/'Assets/ImportedSkins').glob('*.loc')):
        ident='story_'+loc.stem
        if not is_mod(ident+'_'+'0'*64):continue
        try:
            p,addr,label=locate(store,ident,missing)
            rows.append([ident+'_'+p.stem,'MOD · '+label+' · '+loc.stem[-6:]])
        except (ValueError,OSError):continue
    return rows

def donor(store,model,retire):
    import coin_partner as duo
    import coin_install as ins
    from coin_battle import Source
    # Only read the validated original here. Target writes still use Source directly.
    if model==duo.HOST and hasattr(store,'addon_root'):
        info=ins.owned(store.addon_root.parents[1]/'mods'/duo.LAYER,layer=duo.LAYER)
        proof=ins.handoff(info,layer=duo.LAYER) or ins.retired(duo.LAYER)
        if proof:
            src=duo.Partner(proof)
            if src.active:
                src._index_motion()
                return src
    return Source(model,retire=retire)

def imported(store,key):
    if not is_mod(key):
        import coin_install as ins
        retire=None
        if store is not None and hasattr(store,'addon_root'):
            retire=ins.handoff(ins.owned(store.addon_root.parents[1]/'mods'/ins.NAME))
        branch=TRACKS.get(key)
        model=branch[0] if branch else key
        if branch and not model.startswith('story_'):model=model_name(key)
        src=stock(donor(store,model,retire),model)
        if branch:
            import coin_actions as a
            check(src.digest==a.effective_track_digest(key,branch[3]),'分轨来源版本已变化，请重新核对外观')
            src.branch=branch
        return src
    from skin_motions import _appearance_reader
    from skin_assets import _roots
    from resource_tools import unity
    ident,digest=MOD.fullmatch(key).groups()
    path,address,_=locate(store,ident)
    check(path.stem==digest,'MOD 已更新，请重新选择来源')
    raw=path.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==digest,'MOD 模型摘要不符')
    reader=unity()
    import resource_catalog
    resource_catalog._ensure_unity_config(reader)
    env=reader.load(raw)
    (addr,pid,_),=_roots(env)
    obj=env.assets[0].objects[pid]
    check(addr==address and obj.peek_name()==ident[6:],'MOD 外观与登记不符')
    app,read,kind=_appearance_reader(obj)
    check(app['m_GameObject']==dict(m_FileID=0,m_PathID=pid),'MOD 动作归属不符')
    return SimpleNamespace(app=app,read=read,kind=kind,objects=obj.assets_file.objects,
                           path=path,digest=digest,env=env,ident=ident,store=store)

def slots(src,only=None):
    from coin_battle import local
    options={};refs={}
    for row in src.app['motionList']:
        for n,ref in enumerate(row.get('timelineAssets') or []):
            slot=f"{row['_motiondetail']}/{n}"
            if only is not None and slot!=only:continue
            if not valid(slot) or ref['m_FileID'] or not ref['m_PathID']:continue
            pid=local(ref)
            if refs.get(slot)==pid:continue
            refs[slot]=pid
            tree=src.read(pid)
            if not tree or not tree.get('m_Tracks'):continue
            check(slot not in options,'当前动作编号重复，无法唯一确定来源')
            options[slot]=tree
    if hasattr(src,'branch'):
        slot=src.branch[1]
        check(slot in options,'所选分轨的时间轴已失效')
        return {slot:options[slot]}
    return options

def stages(store,key,saved=None):
    try:
        opts={s:[t['m_Name'],0] for s,t in slots(imported(store,key)).items()}
        check(opts,'此外观没有本地技能时间轴')
    except (ValueError,OSError,KeyError,IndexError):
        if saved is None:raise
        opts={v.split('|')[2]:['来源已失效，请重选',0] for row in saved['rules'].values() for v in row if v and v.startswith(key+'|')}
    groups={}
    for s in opts:groups.setdefault(int(s.split('/')[0]),[]).append(s)
    return [dict(stage=1,model=key,form=0,bundle=['mod',key],options=opts,titles={},playback={s:title(s) for s in opts},
                 sources=dict(ids={},shared={},cached=[],original=[]),
                 sequence=dict(compare={},skills=[[d,'动作 '+str(d),seq] for d,seq in groups.items()]))]

def recorded(src,tl):
    import mod_materials as mm
    # Unity Timeline can store a recorded AnimationClip directly on the track.
    from coin_battle import local
    from skin_motions import _object_id as oid
    path,animator=mm._body_path(src.app,src.read,src.kind)
    director=src.read(oid(src.app.get('_playableDirector'))) or {}
    links={}
    for row in director.get('m_SceneBindings',[]):
        links.setdefault(oid(row['key']),set()).add(oid(row['value']))
    todo=[(local(r),None) for r in tl['m_Tracks']]
    candidates=[]
    while todo:
        tid,bind=todo.pop()
        track=src.read(tid)
        if track.get('m_Muted'):continue
        bind=links.get(tid,bind)
        todo.extend((local(r),bind) for r in track.get('m_Children',[]))
        if bind is not None and bind!={animator}:continue
        pid=oid(track.get('m_InfiniteClip'))
        if not pid or track.get('m_Clips') or src.kind(pid)!='AnimationClip':continue
        anim=src.read(pid)
        stop=anim['m_MuscleClip']['m_StopTime']
        if not 0<stop<120:continue
        clip=dict(m_Start=0.,m_Duration=stop,m_TimeScale=1.,m_ClipIn=0.)
        spans=mm._sprite_intervals(clip,{},anim,path,stop)
        if spans:candidates.append(spans)
    check(len(candidates)<=1,'存在多个录制身体轨道')
    return candidates[0] if candidates else []

def linked_actor(src,slot,name):
    # Link clips use identical sprite paths for different actors. Resolve the
    # named root group before sampling even when only one body is visible.
    from coin_rig import oid,read,tracks,sprites
    from split_slots import WINDOWS,window
    who=name.split('_',1)[0]
    tl=slots(src,slot).get(slot)
    import coin_actions as a
    oscar=who=='11116' and src.digest==a.effective_window_digest('11116',WINDOWS['11116'][0])
    if not tl and oscar and slot in ('12/0','12/1','12/2'):
        _,tid,_,_=window(src.source,who,1,slot)
        tl=src.read(tid)
    if not tl:return None
    roots={oid(p):read(src,p) for p in tl['m_Tracks']}
    if not any(t.get('m_Name','').startswith('UnitID_') for t in roots.values()):return None
    actor=read(src,src.app['m_GameObject'])['m_Name']
    check(actor.startswith(who+'_') and tl['m_Name']==name,'联动来源和角色不符')
    label='Actor' if oscar and name=='11116_S8_Solo_02' else 'UnitID_'+who
    parents=[k for k,t in roots.items() if t.get('m_Name')==label]
    check(len(parents)==1,'联动片段没有唯一的本人演出，请选择该队友的外观')
    parent=parents[0]
    children={oid(p) for p in roots[parent].get('m_Children',[])}
    rows=[row for row in tracks(src,tl) if row[0] in children and oid(row[1]['m_Parent'])==parent
          and row[1].get('m_Name') in ('AnimationTrack','Animation Track') and row[1].get('m_Clips')]
    check(len(rows)==1,'联动片段没有独立的本人身体动画，请选择该队友的外观')
    prefix='Outis_Oscar_' if oscar else actor.split('_',1)[1].removesuffix('Appearance')+'_'
    for c in rows[0][1]['m_Clips']:
        clip=read(src,read(src,c['m_Asset'])['m_Clip'])
        check(clip.get('m_Name','').startswith(prefix),'联动动画未绑定到所选角色')
    return sprites(src,slot,tl,rows)

def frames(src,slot,name=None):
    extra=EXTRA.get(getattr(src,'model',None))
    if extra and slot in extra[1]:
        import coin_actions as a
        check(src.digest==a.effective_model_sha(getattr(src,'model',None),extra[0])
              and name==extra[1][slot],'补充动作的资源或时间轴已变化')
    if hasattr(src,'branch'):
        from coin_rig import tracks,sprites
        tl=slots(src,slot).get(slot)
        check(tl and (not name or tl['m_Name']==name),'分轨与动作片段不匹配')
        rows=[row for row in tracks(src,tl) if row[0]==src.branch[2]]
        check(len(rows)==1,'找不到所选身体轨道')
        if src.branch[0]=='11116':
            from split_slots import linked_views
            from coin_rig import oid
            tid=src.branch[2]
            check(tid in dict(linked_views(src.source,slot)),'联动角色不在本段')
            root,src.actor_face,layers=src.source.linked_rigs[tid]
            # Use the performer's validated paths with sprites from the link bundle.
            src.rig_paths={root:oid(src.app['sprenderer_charactermotion'])}
            src.rig_paths.update(dict.fromkeys(layers))
        return sprites(src,slot,tl,rows)
    if name and hasattr(src,'source') and re.match(r'^\d{5}_',name):
        linked=linked_actor(src,slot,name)
        if linked:return linked
    try:return _standard(src,slot,name)
    except ValueError:
        from coin_rig import resolve
        tl=slots(src,slot).get(slot)
        check(tl and (not name or tl['m_Name']==name),'来源时间轴不匹配')
        return resolve(src,slot,tl)

def _standard(src,slot,name=None):
    import mod_materials as mm
    from coin_battle import local
    tl=slots(src,slot).get(slot)
    check(tl and (not name or tl['m_Name']==name),'找不到匹配的来源时间轴')
    todo=list(tl['m_Tracks']);seen=set();end=0
    while todo:
        i=local(todo.pop())
        check(i not in seen and len(seen)<2048,'来源轨道引用异常')
        seen.add(i)
        tr=src.read(i)
        todo.extend(tr.get('m_Children') or [])
        for c in tr.get('m_Clips',[]):end=max(end,c['m_Start']+c['m_Duration'])
    check(0<=end<120,'来源动作时间无效')
    rows,skip,ambiguous,unbound=mm._body_spans(src.app,tl,src.read,src.kind,end)
    check(not ambiguous,'来源身体轨道重叠，无法唯一确定角色')
    if not any(r[2] for r in rows):rows=recorded(src,tl)
    check(not (skip and not rows),'来源的身体曲线格式尚未支持')
    result=[]
    for lo,hi,pid,_ in rows:
        if not pid:continue
        check(src.kind(pid)=='Sprite','身体帧不是本地精灵')
        if result and result[-1][1]==pid:continue
        result.append((lo,pid))
    check(result and len(result)<=256,'未读到可迁移的身体帧')
    start=result[0][0]
    stop=max(r[1] for r in rows if r[2])
    return [(max(0,(t-start)/(stop-start)),pid) for t,pid in result],stop-start

def pixels(src,pid,*,layer=False):
    result=_pixels(src,pid,layer=layer)
    if layer or not hasattr(src,'branch'):return result
    im,x,y,ppu=result
    # Keep long high-resolution tracks inside the patch budget without dropping frames.
    side=max(im.size)
    if side<=640:return result
    scale=640/side
    im=im.copy()
    im.thumbnail((640,640))
    check(im.getchannel('A').getbbox(),'分轨缩放后没有可见身体帧')
    return im,x*scale,y*scale,ppu*scale

def _pixels(src,pid,*,layer=False):
    if isinstance(pid,tuple):return src.rig_frames[pid]()
    import mod_materials as mm
    from coin_battle import local
    from frame_pack_model import _frame_template
    if pid in getattr(src,'resolved',{}):
        owner,local_id=src.resolved[pid]
        return pixels(src.deps[owner],local_id,layer=layer)
    obj=src.objects[pid]
    tree=src.read(pid)
    rd=tree['m_RD']
    if tree['m_SpriteAtlas']['m_PathID']:
        atlas=src.read(local(tree['m_SpriteAtlas']))
        rd,=[d for k,d in atlas['m_RenderDataMap'] if k==tree['m_RenderDataKey']]
    # Unity can pack an empty accessory as a zero-area rect. Only a
    # compositor may omit it and must still produce visible body pixels.
    if layer and all(rect[dim]==0 for rect in (tree['m_Rect'],rd['textureRect']) for dim in ('width','height')):
        return None
    for k in ('texture','alphaTexture'):
        if k=='alphaTexture' and not (rd.get(k) or {}).get('m_PathID'):continue
        tex=local(rd[k])
        check(src.kind(tex)=='Texture2D','缺少身体贴图')
        t=src.read(tex)
        check(0<t['m_Width']<=8192 and 0<t['m_Height']<=8192,'贴图尺寸异常')
        mm._texture_source(obj.assets_file,t)
    size,(x,y),ppu=_frame_template(obj)
    check(1<=ppu<=10000 and max(size)<=4096 and math.isfinite(x+y),'帧坐标无效')
    im=obj.read().image.convert('RGBA')
    # Composite layers are rasterized into a smaller canvas. For direct
    # RGBA frames reserve header space under the 16 MiB serialized object cap.
    limit=16*1024**2 if layer else 16*1024**2-65536
    check(4*im.width*im.height<=limit,'身体图像超出尺寸限制')
    check(im.getbbox(),'身体图像完全透明')
    return im,x,y,ppu

def preview(store,key,slot,expected=None,*,model=None):
    import coin_demo as cd
    src=imported(store,model or key)
    if model:
        rows,duration=frames(src,slot,expected)
    elif expected:
        try:
            rows,duration=_standard(src,slot,expected)
            if not getattr(src,'deps',None):return None
        except ValueError:
            from coin_rig import resolve
            tl=slots(src,slot).get(slot)
            check(tl and tl['m_Name']==expected,'来源时间轴不匹配')
            rows,duration=resolve(src,slot,tl)
    else:rows,duration=frames(src,slot)
    folder=cd.thumb_dir(cd.cache_root(store))
    folder.mkdir(parents=True,exist_ok=True)
    seq=[]
    for i,(t,pid) in enumerate(rows):
        im,x,y,ppu=pixels(src,pid)
        name=hashlib.sha256((key+':'+src.digest+':'+str(pid)).encode()).hexdigest()+'.png'
        width,height=im.size
        im.thumbnail((480,480))
        path=folder/name
        check(path.resolve()==path,'预览路径异常')
        if not path.exists():
            with path.open('xb') as f:im.save(f,format='PNG')
        seq.append(dict(time=t*duration,duration=((rows[i+1][0] if i+1<len(rows) else 1)-t)*duration,
                        thumb=name,path='body',size=[width,height],pivot=[-x/width,-y/height],pixelsPerUnit=ppu,order=0))
    return dict(timeline=expected or title(slot),catalogMatch=True,inactiveReference=False,
                takes=[dict(id=key,group=0,duration=duration,frames=seq,hits=[],still=len(seq)==1)])

PREFIX='MOS_COIN_'
def ref(pid):return dict(m_FileID=0,m_PathID=pid)
def bits(f):return struct.unpack('<I',struct.pack('<f',f))[0]

def template_for(objects):
    for obj in objects:
        if obj.type.name!='AnimationClip':continue
        t=obj.read_typetree()
        bc=t['m_ClipBindingConstant']
        if len(bc['genericBindings'])!=1 or not bc['pptrCurveMapping']:continue
        lane=bc['genericBindings'][0]
        data=t['m_MuscleClip']['m_Clip']['data']
        stream=data['m_StreamedClip']
        if (lane['typeID']==212 and lane['attribute']==0 and lane['isPPtrCurve'] and not lane['script']['m_PathID']
                and stream.get('discreteCurveCount')==1 and not stream['curveCount']
                and not data['m_DenseClip']['m_CurveCount'] and not data['m_ConstantClip']['data']
                and not t['m_PPtrCurves'] and len(t['m_MuscleClip']['m_ValueArrayDelta'])==1):
            return obj,t

def simple_clip(s,body,refs,times,length,name,layers=()):
    """Unity 6 discrete SpriteRenderer lane. No events or donor transform bindings."""
    from mod_materials import _sprite_keys
    if not hasattr(s,'sprite_template'):
        template=template_for(s.objects.values())
        if template is None:
            # A few models only contain multi-lane clips. Read a compatible empty
            # lane layout from the base package; all keys and references are rebuilt.
            import coin_demo as cd
            root,paths,exact=cd.candidates('10101_YiSang_BaseAppearance')
            check(exact and len(paths)==1 and paths[0][1]<=96*1024**2,'基础动画模板缺失')
            raw=(root/paths[0][0]).read_bytes()
            check(hashlib.sha256(raw).hexdigest()==paths[0][3],'基础动画模板已变化')
            env=cd.ps.unity().load(raw)
            base=template_for(env.objects)
            obj=next(o for o in s.objects.values() if o.type.name=='AnimationClip')
            check(base and base[0].serialized_type.old_type_hash==obj.serialized_type.old_type_hash,'基础动画类型不兼容')
            template=obj,base[1]
        s.sprite_template=template
    obj,t=s.sprite_template
    tree=deepcopy(t)
    tree.update(m_Name=name,m_Events=[])
    bc=tree['m_ClipBindingConstant']
    bc['genericBindings'][0]['path']=body
    bc['pptrCurveMapping']=refs
    m=tree['m_MuscleClip']
    m.update(m_StartTime=0.,m_StopTime=length,m_LoopTime=False,m_ValueArrayDelta=[dict(m_Start=0.,m_Stop=float(len(times)-1))])
    data=m['m_Clip']['data']
    stream=data['m_StreamedClip']
    words=[]
    for i,t in enumerate(times):
        words.extend([bits(t*length) if i else 4286578687,1,0,0,0,0,bits(i)])
    words.extend([2139095040,0])
    tree['m_MuscleClipSize']+=4*(len(words)-len(stream['data']))
    stream['data']=words
    if layers:
        # Animate the main renderer and clear the original stack only within this clip.
        # Unity 6 stores one 8-byte value range per added discrete sprite lane.
        check(body not in layers and len(layers)<=128 and tree['m_MuscleClipSize']==2528+8+4*len(words),
              '分层动画模板不匹配')
        lane,=bc['genericBindings']
        bc['genericBindings'].extend(dict(lane,path=p) for p in sorted(layers))
        null=len(refs)
        bc['pptrCurveMapping']=refs+[ref(0)]
        stream['discreteCurveCount']+=len(layers)
        words[1]+=len(layers)
        words[7:7]=[v for i in range(1,len(layers)+1) for v in (i,0,0,0,bits(null))]
        m['m_ValueArrayDelta'].extend(dict(m_Start=float(null),m_Stop=float(null)) for _ in layers)
        tree['m_MuscleClipSize']+=len(layers)*(8+5*4)
        check(all(_sprite_keys(tree,p)==[(0.,0)] for p in layers),'子图层未正确清空')
    dense=data['m_DenseClip']
    dense['m_FrameCount']=1+round(length*dense['m_SampleRate'])
    check([pid for _,pid in _sprite_keys(tree,body)]==[r['m_PathID'] for r in refs],'帧顺序回读失败')
    return obj,tree

# CAB -> cache family, revision and content hash of the stock dependency.
_MOTION_FILES={
    'cab-12731592d2289c226da163bab636b9e5':('823dbb23841fd326c3f926a04053ffdc','a6507af37ccd9ffb41ef2a86aa864e0c','63ab7996248e8a5da87c7fcbc80ba5c81788595a4682e29088d5419839206be6'),
    'cab-019e7ec6bfb4c4a5a17334ff21af2b80':('39b97eba1ba736a60e33a94c122535e2','55af99b31a1d81081d2abe4071e97248','c7097a45acc81d0545aca5e84b99443209c0146a41160cf88e09d55f928d6a30'),
    'cab-a95f3d1edaf89943822a0305eff83dc7':('5b3cc0d140be8177e32e831bce76dc74','6d18d18aa4dadaf65d4c6bfbdacbfacd','27ab740945dba3a9deb9af4edd5d760d864e5e83aed3b5546cd2d2a20424b479'),
}

def _motion_file(source,cab):
    import coin_demo as cd
    family,revision,digest=_MOTION_FILES[cab]
    path=source.path.parents[2]/family/revision/'__data'
    check(path.resolve()==path and path.is_file() and not path.with_name('__original').exists()
          and 0<path.stat().st_size<=192*1024*1024,'缺少原版动作依赖，或依赖已被其他模组修改')
    raw=path.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==digest,'动作依赖版本不匹配')
    env=cd.ps.unity().load(raw)
    check(len(env.assets)==1 and env.assets[0].name.casefold()==cab,'动作依赖的资源包标识不符')
    objects=env.assets[0].objects
    @lru_cache(None)
    def read(pid):return objects[pid].read_typetree()
    return SimpleNamespace(objects=objects,read=read,kind=lambda pid:objects[pid].type.name if pid in objects else None,
                           env=env,path=path,digest=digest)

def stock(source,model):
    from addressable_materials import _cab
    key=model
    model=model.removeprefix('story_')
    apps=source.apps.get(model,[])
    if key in SD_ROOTS:
        # A summon embeds a second copy. Select the standalone SD prefab.
        digest,directory=SD_ROOTS[key]
        import coin_actions as a
        check(source.digest==a.effective_model_sha(key,digest),'同名外观版本已变化')
        path='Assets/Resources_moved/Prefab/SD/'+directory+'/'+model+'.prefab'
        roots=[row['asset'] for obj in source.objects.values() if obj.type.name=='AssetBundle'
               for name,row in obj.read_typetree()['m_Container'] if name==path]
        apps=[app for app in apps if app['m_GameObject'] in roots]
    check(len(apps)==1,'找不到唯一来源外观')
    files={i:_cab(e.path) for i,e in enumerate(source.env.assets[0].externals,1)}
    known=set(files.values()).intersection(_MOTION_FILES)
    deps={}
    # Synthetic IDs are outside Unity's signed 64-bit range. They are only
    # used by the reader and never serialized into the target bundle.
    resolved={}
    def pointer(p,owner,typ):
        fid=p.get('m_FileID',0)
        if owner and fid:return p
        index=owner or fid
        cab=files.get(index)
        if not p.get('m_PathID') or cab not in _MOTION_FILES:return p
        if index not in deps:deps[index]=_motion_file(source,cab)
        dep=deps[index]
        pid=p['m_PathID']
        if dep.kind(pid)!=typ:return p
        key=(index<<64)|(pid & ((1<<64)-1))
        resolved[key]=(index,pid)
        return ref(key)
    @lru_cache(None)
    def read(k):
        owner,pid=resolved.get(k,(0,k))
        if owner:tree=deps[owner].read(pid)
        elif k in source.objects:tree=source.trees[k] if k in source.trees else source.objects[k].read_typetree()
        else:return None
        if not known:return tree
        if kind(k)=='AnimationClip':
            bc=tree['m_ClipBindingConstant']
            refs=[pointer(p,owner,'Sprite') for p in bc['pptrCurveMapping']]
            return dict(tree,m_ClipBindingConstant=dict(bc,pptrCurveMapping=refs))
        if not owner and isinstance(tree.get('m_Clip'),dict) and tree['m_Clip'].get('m_FileID'):
            return dict(tree,m_Clip=pointer(tree['m_Clip'],0,'AnimationClip'))
        return tree
    def kind(k):
        if k in resolved:
            owner,pid=resolved[k]
            return deps[owner].kind(pid)
        return source.objects[k].type.name if k in source.objects else None
    return SimpleNamespace(app=apps[0],model=key,objects=source.objects,read=read,kind=kind,
                           digest=source.digest,path=source.path,source=source,deps=deps,resolved=resolved)

def validate(src):
    if hasattr(src,'source'):
        import coin_demo as cd
        src.source.check()
        for dep in src.deps.values():
            check(dep.path.resolve()==dep.path and dep.path.is_file() and not dep.path.with_name('__original').exists()
                  and cd.fingerprint(dep.path)==dep.digest,'生成期间动作依赖发生变化')
    else:
        check(locate(src.store,src.ident)[0]==src.path and hashlib.sha256(src.path.read_bytes()).hexdigest()==src.digest,
              'MOD 来源在生成期间发生变化')

def number(word):
    return struct.unpack('<f',struct.pack('<I',word))[0]

def window_clip(s,original,body,keys,name,part):
    from split_slots import WINDOWS
    import coin_actions as a
    clip=replace_lane(original,body,keys,name,part)
    if s.digest==a.effective_window_digest('10415',WINDOWS['10415'][0]) and len(original['m_ClipBindingConstant']['genericBindings'])>1:
        for path in (21726012,407941757):
            clip=replace_lane(clip,path,keys,name,part)
    return clip

def replace_lane(original,body,keys,name,part):
    """Keep original time, events and non-body curves. Append only the replacement sprites."""
    from mod_materials import _sprite_keys
    tree=deepcopy(original)
    tree['m_Name']=name
    muscle=tree['m_MuscleClip']
    data=muscle['m_Clip']['data']
    stream=data['m_StreamedClip']
    bc=tree['m_ClipBindingConstant']
    mapping=bc['pptrCurveMapping']
    discrete=[g for g in bc['genericBindings'] if g['isPPtrCurve'] or g.get('isIntCurve')]
    lanes=[i for i,g in enumerate(discrete) if g['typeID']==212 and g['path']==body and g['isPPtrCurve']]
    check(len(lanes)==1 and not tree['m_PPtrCurves'] and stream.get('discreteCurveCount')==len(discrete)
          and not data['m_DenseClip']['m_CurveCount']
          and not any(r['m_FileID'] for r in mapping),'不能独立写入身体图像曲线')
    lane=stream['curveCount']+lanes[0]
    words=stream['data']
    check(words[0]==4286578687 and words[-2:]==[2139095040,0] and len(words)<=2000000 and
          len(muscle['m_ValueArrayDelta'])==stream['curveCount']+len(discrete)+len(data['m_ConstantClip']['data']),'原动画数据不完整')
    frames={}
    i=0
    while i<len(words)-2:
        t=number(words[i])
        end=i+2+5*words[i+1]
        check(math.isfinite(t) and t not in frames and end<=len(words)-2,'动画帧区间异常')
        frames[t]=[words[j:j+5]for j in range(i+2,end,5) if words[j]!=lane]
        i=end
    check(i==len(words)-2 and 0<len(keys)<=256 and len(mapping)+len(keys)<=4096,'身体帧数量异常')
    stop=part['m_ClipIn']+part['m_Duration']*part['m_TimeScale']
    check(0<stop<120,'原攻击区间无效')
    if stop>muscle['m_StopTime']+1e-5:
        check(not muscle['m_LoopTime'],'不能延长循环攻击片段')
        muscle['m_StopTime']=number(bits(stop))
        dense=data['m_DenseClip']
        dense['m_FrameCount']=1+round(stop*dense['m_SampleRate'])
    first=len(mapping)
    for j,(time,pid) in enumerate(keys):
        t=number(bits(time)) if j else number(4286578687)
        check(pid and (not j or 0<t<=muscle['m_StopTime']+1e-5),'身体帧超出动作时长')
        frames.setdefault(t,[]).append([lane,0,0,0,bits(len(mapping))])
        mapping.append(ref(pid))
    new=[]
    for t,entries in sorted(frames.items()):
        if not entries:continue
        new.extend((bits(t),len(entries)))
        for entry in sorted(entries,key=lambda v:v[0]):new.extend(entry)
    new.extend([2139095040,0])
    tree['m_MuscleClipSize']+=4*(len(new)-len(words))
    stream['data']=new
    muscle['m_ValueArrayDelta'][lane]=dict(m_Start=float(first),m_Stop=float(len(mapping)-1))
    check(_sprite_keys(tree,body)==[(number(bits(t)),p) for t,p in keys],'替换身体曲线回读不符')
    return tree

def window_keys(part,cursor,span,seq,refs):
    scale=part['m_TimeScale']
    check(scale>0 and part['m_ClipIn']>=0,'攻击窗口时序异常')
    keys=[]
    for (t,_),sprite in zip(seq,refs):
        delta=t*span-cursor
        if delta<=1e-7:keys=[(0.,sprite['m_PathID'])]
        elif delta<part['m_Duration']-1e-7:
            keys.append((part['m_ClipIn']+delta*scale,sprite['m_PathID']))
    check(keys and keys[0][0]==0.,'攻击区间缺少首帧')
    return keys

WINDOW_PREFIX=PREFIX+'LANE_'

def pose_sequence(src,choice,sign):
    from sprite_facing import body_rig
    who=choice['identity'];slot=choice['slot']
    seq,_=frames(src,slot,None if external(who) else choice['timeline'])
    if hasattr(src,'actor_face'):face=src.actor_face
    elif isinstance(seq[0][1],tuple) and seq[0][1][0]=='spine':
        face=1
    else:
        from coin_rig import root_anim
        app=dict(src.app,_anim=ref(root_anim(src)))
        _,face,_=body_rig(SimpleNamespace(app=app,tree=src.read,objects=src.objects))
    mirror=sign!=face
    return seq,mirror

def import_poses(s,src,choice,sign,dependencies,*,target_scale=None):
    """Import timed body sprites without copying any source events."""
    from private_server_art import _pose_texture,_quad_sprite
    from PIL import Image
    from sprite_facing import body_rig_scale,body_scale_ratio
    who=choice['identity']
    check(target_scale is not None,'目标外观身体缩放缺失')
    donor_scale=body_rig_scale(SimpleNamespace(app=src.app,tree=src.read,objects=src.objects))
    rx,ry=body_scale_ratio(donor_scale,target_scale)
    seq,mirror=pose_sequence(src,choice,sign)
    if not hasattr(s,'imports'):
        s.imports={}
        s.frame_cache={}
        s.import_bytes=0
    records=[]
    def add(obj,tree):
        from UnityPy.streams import EndianBinaryReader
        tmp=copy(obj)
        raw=tmp.save_typetree(tree)
        check(len(raw)<16*1024**2 and obj.type_id>=0,'单条身体资源超出加载限制')
        digest=hashlib.sha256(obj.type_id.to_bytes(4,'little')+raw).digest()
        pid=int.from_bytes(digest[:8],'little')&0x7fffffffffffffff
        check(pid and pid not in s.objects and s.imports.get(pid,digest)==digest,'资源编号冲突')
        if pid not in s.imports:
            tmp.reader=EndianBinaryReader(raw,endian=obj.reader.endian)
            tmp.byte_start=0;tmp.byte_size=len(raw)
            check(tmp.read_typetree()['m_Name']==tree['m_Name'],'写入后无法读取身体对象')
            s.import_bytes+=len(raw)
            check(s.import_bytes<=128*1024**2 and len(s.imports)<510,'动作帧总量超限，请减少同时替换的片段')
            s.imports[pid]=digest
            records.append((f'{s.family}/{pid}.{obj.type_id}',raw))
        dependencies.add(pid)
        return pid
    texture=next(o for o in s.objects.values() if o.type.name=='Texture2D')
    sprite=next(o for o in s.objects.values() if o.type.name=='Sprite')
    uniform=abs(rx-ry)<=1e-4*max(rx,ry)
    ratio=() if (round(rx,6),round(ry,6))==(1.0,1.0) else (round(rx,6),round(ry,6))
    refs=[]
    for t,pid in seq:
        key=(src.digest,who,pid,mirror)+ratio
        if key not in s.frame_cache:
            im,x,y,ppu=pixels(src,pid)
            if mirror:
                im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                x=-x-im.width
            tag=PREFIX+hashlib.sha256(str(key).encode()).hexdigest()[:24]
            tex=add(texture,_pose_texture(texture,tag,im))
            if uniform:
                scaled=ppu/rx
                bounds=(x/scaled,y/scaled,(x+im.width)/scaled,(y+im.height)/scaled)
            else:
                scaled=ppu
                bounds=(x/ppu*rx,y/ppu*ry,(x+im.width)/ppu*rx,(y+im.height)/ppu*ry)
            frame=_quad_sprite(sprite,tex,im.size,scaled,bounds)
            frame.update(m_Name=tag)
            s.frame_cache[key]=(tex,add(sprite,frame))
        tex,sp=s.frame_cache[key]
        dependencies.update((tex,sp))
        refs.append(ref(sp))
    return seq,refs,records,add

def write(s,model,dest,src,choice,*,plan=None):
    from coin_battle import local
    tid,track,*_=dest
    who=choice['identity'];slot=choice['slot']
    linked=getattr(s,'linked_rigs',{}).get(tid)
    if linked:
        body,sign,_=linked
        target_scale=getattr(s,'linked_scales',{}).get(tid,(1.0,1.0))
    else:
        body,sign,_=s._rig(model)
        target_scale=s._rig_scale(model)
    layers=linked[2] if linked else ()
    if tid in s.layouts:
        owner,layers=s.layouts[tid]
        renderer=s.objects[local(s.apps[model][0]['sprenderer_charactermotion'])].read_typetree()
        check(owner==model and layers and renderer['m_Enabled'] and renderer['m_Color']['a']>0
              and not renderer['m_Sprite']['m_PathID'],'分层目标缺少可独立显示的主身体')
    root=s.follow_root if hasattr(s,'follow_root') else local(s.apps[model][0]['m_GameObject'])
    seq,refs,records,add=import_poses(s,src,choice,sign,s.extra.setdefault(root,set()),target_scale=target_scale)
    from coin_battle import _WINDOW_BODY,_project_window,_window_bounds
    new=deepcopy(track)
    if tid==_WINDOW_BODY:
        check(not plan and len(track['m_Clips'])==1,'攻击窗口原演出变化')
        begin,end=_window_bounds(s)
        new['m_Clips']=[dict(track['m_Clips'][0],m_Start=begin,m_Duration=end-begin,m_TimeScale=1.,m_ClipIn=0.)]
    protected=s.preserved.get(tid,())
    parts=[c for i,c in enumerate(sorted(new['m_Clips'],key=lambda c:c['m_Start'])) if i not in protected]
    if not parts and new['m_InfiniteClip']['m_PathID']:
        check(not plan and not new['m_Clips'],'录制轨道不能叠加片段')
        original=s.objects[local(new['m_InfiniteClip'])]
        tree=original.read_typetree()
        part=dict(m_Start=0.,m_Duration=tree['m_MuscleClip']['m_StopTime'],m_TimeScale=1.,m_ClipIn=0.)
        keys=window_keys(part,0.,part['m_Duration'],seq,refs)
        name=WINDOW_PREFIX+f"{who}|{choice['stage']}|{slot}"
        new['m_InfiniteClip']=ref(add(original,replace_lane(tree,body,keys,name,part)))
        return s._write_track(tid,track,new)+records
    span=sum(c['m_Duration'] for c in parts)
    check(0<span<120 and all(c['m_Duration']>0 for c in parts),'目标身体区间无效')
    token=f"{who}|{choice['stage']}|{slot}"
    keep=tid in getattr(s,'keep_lanes',())
    if not keep:clip=add(*simple_clip(s,body,refs,[t for t,_ in seq],span,PREFIX+token,layers))
    cursor=0.
    for part in parts:
        old=local(part['m_Asset'])
        play=deepcopy(s.trees[old])
        old_clip=play.get('m_Clip')
        if old_clip and old_clip['m_FileID']:
            import paired_tracks
            _,_,objects=paired_tracks.external(s,model,old_clip['m_FileID'])
            original=objects.get(old_clip['m_PathID'])
        else:original=s.objects.get(local(old_clip))
        check(original and original.type.name=='AnimationClip','目标绑定不支持身体动画')
        if keep:
            check(not old_clip['m_FileID'],'不能改写外部动画的附属曲线')
            keys=window_keys(part,cursor,span,seq,refs)
            clip=add(original,window_clip(s,original.read_typetree(),body,keys,WINDOW_PREFIX+token,part))
        else:
            if 'm_Loop' in play:play['m_Loop']=2
            part.update(m_TimeScale=1.,m_ClipIn=cursor)
        play.update(m_Name=PREFIX+token,m_Clip=ref(clip))
        part['m_Asset']=ref(add(s.objects[old],play))
        cursor+=part['m_Duration']
    if tid==_WINDOW_BODY:
        new=_project_window(track,new,(begin,end))
    if plan:
        import split_slots
        plan['window']={tid:new}
        cloned=split_slots.emit(s,plan,None,plans=[])
        return [(f'{s.family}/{k}.{typ}',data) for k,(typ,data) in cloned.items()]+records
    return s._write_track(tid,track,new)+records

def verify(s,actual,expected,types,why):
    """Read only the exact, owned layer. The stock source remains immutable."""
    from coin_battle import local,sha
    added=actual.keys()-s.objects.keys()
    check(added and actual.keys()==s.objects.keys()|added and added<=expected.keys()<=actual.keys(),why)
    import split_slots
    verified,reached,isolated=split_slots.verify_borrowed(s,actual,expected,added,why)
    reached.update(added.intersection(verified))
    windows=set()
    for k,obj in actual.items():
        if k in expected:check(obj.type_id==types[k] and sha(obj.get_raw_data())==expected[k],why)
        if k in verified:continue
        if k in added:
            check(obj.type.name in ('Texture2D','Sprite','AnimationClip','MonoBehaviour'),why)
            raw=obj.get_raw_data()
            digest=hashlib.sha256(obj.type_id.to_bytes(4,'little')+raw).digest()
            check(k==int.from_bytes(digest[:8],'little')&0x7fffffffffffffff,why)
            t=obj.read_typetree()
            check(t['m_Name'].startswith(PREFIX),why)
            if obj.type.name=='MonoBehaviour':
                s.applied[k]=t
                reached.add(local(t['m_Clip']))
            elif obj.type.name=='AnimationClip':
                if t['m_Name'].startswith(WINDOW_PREFIX):
                    windows.add(k)
                    continue
                check(not t['m_Events'],why)
                mapping=t['m_ClipBindingConstant']['pptrCurveMapping']
                if mapping and mapping[-1]==ref(0):
                    from mod_materials import _sprite_keys
                    lanes=t['m_ClipBindingConstant']['genericBindings']
                    check(2<len(lanes)<=129 and len(mapping)>1 and
                          all(_sprite_keys(t,g['path'])==[(0.,0)] for g in lanes[1:]) and
                          all(pid for _,pid in _sprite_keys(t,lanes[0]['path'])),why)
                    mapping=mapping[:-1]
                reached.update(local(r) for r in mapping)
            elif obj.type.name=='Sprite':reached.add(local(t['m_RD']['texture']))
            else:check(not t['m_StreamData']['size'] and t['image data'],why)
        else:
            old=s.objects[k]
            check(old.type_id==obj.type_id and (obj.get_raw_data()!=old.get_raw_data())==(k in expected),why)
            if k not in expected:continue
            check(s._allows_record(k),why)
            t=obj.read_typetree()
            if obj.type.name=='AssetBundle':
                check(added<={r['m_PathID'] for r in t['m_PreloadTable'] if not r['m_FileID']},why)
            elif obj.type.name=='AnimationClip':
                reached.update(s.verify_poses(k,t,actual,added,why))
            else:
                s.applied[k]=t
                reached.update(local(c['m_Asset']) for c in t.get('m_Clips',[]) if local(c['m_Asset']) in added)
    if windows:
        from mod_materials import _sprite_keys
        from split_slots import WINDOWS
        import coin_actions as a
        verified=set()
        for tid,track in list(s.applied.items())+isolated:
            if tid in added or 'm_Clips' not in track:continue
            stock=s.trees[tid]
            clips=[]
            if not track['m_Clips'] and track['m_InfiniteClip']['m_PathID'] in windows:
                check(dict(track,m_InfiniteClip=stock['m_InfiniteClip'])==stock,why)
                cid=local(track['m_InfiniteClip'])
                original=s.objects[local(stock['m_InfiniteClip'])]
                length=original.read_typetree()['m_MuscleClip']['m_StopTime']
                clips.append((cid,original,dict(m_Duration=length,m_ClipIn=0.,m_TimeScale=1.)))
                s.applied[cid]=actual[cid].read_typetree()
                reached.add(cid)
            for old,part in zip(stock['m_Clips'],track['m_Clips']):
                pid=local(part['m_Asset'])
                if pid not in added:continue
                cid=local(s.applied[pid]['m_Clip'])
                if cid not in windows:continue
                check(dict(part,m_Asset=old['m_Asset'])==old,why)
                clips.append((cid,s.objects[local(s.trees[local(old['m_Asset'])]['m_Clip'])],old))
            for cid,original,old in clips:
                models={a.index()['phases'][owner][stage-1][0] for owner,(digest,stage,slots) in WINDOWS.items()
                        if digest==s.digest and any(tid in bodies for _,bodies in slots.values())}
                check(len(models)==1,why)
                body=s._rig(models.pop())[0]
                tree=actual[cid].read_typetree()
                keys=_sprite_keys(tree,body)
                check(all(p in added and actual[p].type.name=='Sprite' for _,p in keys),why)
                rebuilt=window_clip(s,original.read_typetree(),body,keys,tree['m_Name'],old)
                check(copy(original).save_typetree(rebuilt)==actual[cid].get_raw_data(),why)
                reached.update(p for _,p in keys)
                verified.add(cid)
        check(verified==windows,why)
    check(reached==added,why)


_RESOURCE_STATIC=None
def apply_resource_overrides(doc=None):
    import copy,coin_actions as a
    global TRACKS,EXTRA,SD_ROOTS,_RESOURCE_STATIC
    if _RESOURCE_STATIC is None:
        _RESOURCE_STATIC={'TRACKS':copy.deepcopy(TRACKS),'EXTRA':copy.deepcopy(EXTRA),
                          'SD_ROOTS':copy.deepcopy(SD_ROOTS)}
    if doc is None:doc=a._read_resource_override_doc()
    models=doc.get('models',{});tracks=doc.get('tracks',{})
    TRACKS={alias:(row[0],row[1],row[2],tracks.get(alias,row[3]),row[4])
            for alias,row in _RESOURCE_STATIC['TRACKS'].items()}
    extras={}
    for model,info in _RESOURCE_STATIC['EXTRA'].items():
        eff=models.get(a._canonical_resource_name(model))
        row=list(info);row[0]=eff['sha'] if eff else info[0];extras[model]=row
    EXTRA=extras
    SD_ROOTS={model:((models.get(a._canonical_resource_name(model)) or {}).get('sha',digest),label)
              for model,(digest,label) in _RESOURCE_STATIC['SD_ROOTS'].items()}
