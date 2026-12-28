"""Stock skill display names. No changes to combat data, model bindings or icons."""
import os
import re
from pathlib import Path
from dialogue_sync import PACK,check,sha,read,doc,out,plain,splice_strings
import faust_dialogue as fd
from file_lock import FileLock

# Generated membership from the verified MOS display catalog. No game text is embedded.
CATALOG = {"10101":{"Skills.json":[1010101,1010102,1010103,1010104]},"10102":{"Skills.json":[1010201,1010202,1010203,1010204]},"10103":{"Skills.json":[1010301,1010302,1010303,1010304]},"10104":{"Skills.json":[1010401,1010402,1010403,1010404]},"10105":{"Skills_personality-01.json":[1010501,1010502,1010503,1010504]},"10106":{"Skills_personality-01.json":[1010601,1010602,1010603,1010604]},"10107":{"Skills_personality-01.json":[1010701,1010702,1010703,1010704]},"10108":{"Skills_personality-01.json":[1010801,1010802,1010803,1010804]},"10109":{"Skills_personality-01.json":[1010901,1010902,1010903,1010904]},"10110":{"Skills_personality-01.json":[1011001,1011002,1011003,1011004]},"10111":{"Skills_personality-01.json":[1011101,1011102,1011103,1011104]},"10112":{"Skills_personality-01.json":[1011201,1011202,1011203,1011204]},"10113":{"Skills_personality-01.json":[1011301,1011302,1011303,1011304]},"10114":{"Skills_personality-01.json":[1011401,1011402,1011403,1011404,1011405]},"10115":{"Skills_personality-01.json":[1011501,1011502,1011503,1011504,1011505]},"10116":{"Skills_personality-01.json":[1011601,1011602,1011603,1011604,1011605]},"10117":{"Skills_personality-01.json":[1011701,1011702,1011703,1011704,1011705]},"10201":{"Skills.json":[1020101,1020102,1020103,1020104]},"10202":{"Skills.json":[1020201,1020202,1020203,1020204]},"10203":{"Skills.json":[1020301,1020302,1020303,1020304]},"10204":{"Skills.json":[1020401,1020402,1020403,1020404]},"10205":{"Skills_personality-02.json":[1020501,1020502,1020503,1020504]},"10206":{"Skills.json":[1020601,1020602,1020603,1020604]},"10207":{"Skills_personality-02.json":[1020701,1020702,1020703,1020704]},"10208":{"Skills_personality-02.json":[1020801,1020802,1020803,1020804]},"10209":{"Skills_personality-02.json":[1020901,1020902,1020903,1020904]},"10210":{"Skills_personality-02.json":[1021001,1021002,1021003,1021004]},"10211":{"Skills_personality-02.json":[1021101,1021102,1021103,1021104,1021105]},"10212":{"Skills_personality-02.json":[1021201,1021202,1021203,1021204,1021205,1021206]},"10213":{"Skills_personality-02.json":[1021301,1021302,1021303,1021304,1021305,1021306]},"10214":{"Skills_personality-02.json":[1021401,1021402,1021403,1021404]},"10215":{"Skills_personality-02.json":[1021501,1021502,1021503,1021504,1021505,1021506,1021507,1021508,1021509]},"10216":{"Skills_personality-02.json":[1021601,1021602,1021603,1021604,1021605,1021606,1021607]},"10301":{"Skills.json":[1030101,1030102,1030103,1030104]},"10302":{"Skills.json":[1030201,1030202,1030203,1030204]},"10303":{"Skills.json":[1030301,1030302,1030303,1030304]},"10304":{"Skills.json":[1030401,1030402,1030403,1030404]},"10305":{"Skills.json":[1030501,1030502,1030503,1030504]},"10306":{"Skills_personality-03.json":[1030601,1030602,1030603,1030604,1030605]},"10307":{"Skills_personality-03.json":[1030701,1030702,1030703,1030704]},"10308":{"Skills_personality-03.json":[1030801,1030802,1030803,1030804]},"10309":{"Skills_personality-03.json":[1030901,1030902,1030903,1030904]},"10310":{"Skills_personality-03.json":[1031001,1031002,1031003,1031004,1031005,1031006,1031007,1031008]},"10311":{"Skills_personality-03.json":[1031101,1031102,1031103,1031104]},"10312":{"Skills_personality-03.json":[1031201,1031202,1031203,1031204,1031205,1031206,1031207]},"10313":{"Skills_personality-03.json":[1031301,1031302,1031303,1031304]},"10314":{"Skills_personality-03.json":[1031401,1031402,1031403,1031404,1031405,1031406,1031407,1031408]},"10315":{"Skills_personality-03.json":[1031501,1031502,1031503,1031504,1031505,1031506]},"10316":{"Skills_personality-03.json":[1031601,1031602,1031603,1031604,1031605]},"10401":{"Skills.json":[1040101,1040102,1040103,1040104]},"10402":{"Skills.json":[1040201,1040202,1040203,1040204]},"10403":{"Skills.json":[1040301,1040302,1040303,1040304]},"10404":{"Skills.json":[1040401,1040402,1040403,1040404]},"10405":{"Skills_personality-04.json":[1040501,1040502,1040503,1040504]},"10406":{"Skills_personality-04.json":[1040601,1040602,1040603,1040604]},"10407":{"Skills_personality-04.json":[1040701,1040702,1040703,1040704]},"10408":{"Skills_personality-04.json":[1040801,1040802,1040803,1040804]},"10409":{"Skills_personality-04.json":[1040901,1040902,1040903,1040904]},"10410":{"Skills_personality-04.json":[1041001,1041002,1041003,1041004,1041005]},"10411":{"Skills_personality-04.json":[1041101,1041102,1041103,1041104]},"10412":{"Skills_personality-04.json":[1041201,1041202,1041203,1041204,1041205,1041206]},"10413":{"Skills_personality-04.json":[1041301,1041302,1041303,1041304]},"10414":{"Skills_personality-04.json":[1041401,1041402,1041403,1041404,1041405,1041406]},"10415":{"Skills_personality-04.json":[1041501,1041502,1041503,1041504,1041505,1041506,1041507,1041508]},"10416":{"Skills_personality-04.json":[1041601,1041602,1041603,1041604,1041605]},"10501":{"Skills.json":[1050101,1050102,1050103,1050104]},"10502":{"Skills.json":[1050201,1050202,1050203,1050204]},"10503":{"Skills.json":[1050301,1050302,1050303,1050304]},"10504":{"Skills.json":[1050401,1050402,1050403,1050404]},"10505":{"Skills.json":[1050501,1050502,1050503,1050504]},"10506":{"Skills.json":[1050601,1050602,1050603,1050604]},"10507":{"Skills_personality-05.json":[1050701,1050702,1050703,1050704]},"10508":{"Skills_personality-05.json":[1050801,1050802,1050803,1050804,1050805]},"10509":{"Skills_personality-05.json":[1050901,1050902,1050903,1050904]},"10510":{"Skills_personality-05.json":[1051001,1051002,1051003,1051004]},"10511":{"Skills_personality-05.json":[1051101,1051102,1051103,1051104]},"10512":{"Skills_personality-05.json":[1051201,1051202,1051203,1051204,1051205]},"10513":{"Skills_personality-05.json":[1051301,1051302,1051303,1051304,1051305]},"10514":{"Skills_personality-05.json":[1051401,1051402,1051403,1051404]},"10515":{"Skills_personality-05.json":[1051501,1051502,1051503,1051504]},"10601":{"Skills.json":[1060101,1060102,1060103,1060104]},"10602":{"Skills.json":[1060201,1060202,1060203,1060204]},"10603":{"Skills.json":[1060301,1060302,1060303,1060304]},"10604":{"Skills.json":[1060401,1060402,1060403,1060404]},"10605":{"Skills.json":[1060501,1060502,1060503,1060504]},"10606":{"Skills_personality-06.json":[1060601,1060602,1060603,1060604]},"10607":{"Skills_personality-06.json":[1060701,1060702,1060703,1060704]},"10608":{"Skills_personality-06.json":[1060801,1060802,1060803,1060804]},"10609":{"Skills_personality-06.json":[1060901,1060902,1060903,1060904]},"10610":{"Skills_personality-06.json":[1061001,1061002,1061003,1061004]},"10611":{"Skills_personality-06.json":[1061101,1061102,1061103,1061104,1061105,1061106,1061107,1061108]},"10612":{"Skills_personality-06.json":[1061201,1061202,1061203,1061204]},"10613":{"Skills_personality-06.json":[1061301,1061302,1061303,1061304,1061305,1061306,1061307]},"10614":{"Skills_personality-06.json":[1061401,1061402,1061403,1061404,1061405,1061406,1061407,1061408]},"10615":{"Skills_personality-06.json":[1061501,1061502,1061503,1061504]},"10616":{"Skills_personality-06.json":[1061601,1061602,1061603,1061604]},"10617":{"Skills_personality-06.json":[1061701,1061702,1061703,1061704,1061705]},"10701":{"Skills.json":[1070101,1070102,1070103,1070104]},"10702":{"Skills.json":[1070201,1070202,1070203,1070204]},"10703":{"Skills.json":[1070301,1070302,1070303,1070304]},"10704":{"Skills.json":[1070401,1070402,1070403,1070404]},"10705":{"Skills.json":[1070501,1070502,1070503,1070504]},"10706":{"Skills.json":[1070601,1070602,1070603,1070604]},"10707":{"Skills_personality-07.json":[1070701,1070702,1070703,1070704]},"10708":{"Skills_personality-07.json":[1070801,1070802,1070803,1070804]},"10709":{"Skills_personality-07.json":[1070901,1070902,1070903,1070904]},"10710":{"Skills_personality-07.json":[1071001,1071002,1071003,1071004,1071005,1071006]},"10711":{"Skills_personality-07.json":[1071101,1071102,1071103,1071104,1071105,1071106]},"10712":{"Skills_personality-07.json":[1071201,1071202,1071203,1071204,1071205]},"10713":{"Skills_personality-07.json":[1071301,1071302,1071303,1071304]},"10714":{"Skills_personality-07.json":[1071401,1071402,1071403,1071404,1071405]},"10715":{"Skills_personality-07.json":[1071501,1071502,1071503,1071504,1071505]},"10716":{"Skills_personality-07.json":[1071601,1071602,1071603,1071604,1071605,1071606]},"10717":{"Skills_personality-07.json":[1071701,1071702,1071703,1071704,1071705]},"10801":{"Skills.json":[1080101,1080102,1080103,1080104]},"10802":{"Skills.json":[1080201,1080202,1080203,1080204]},"10803":{"Skills.json":[1080301,1080302,1080303,1080304]},"10804":{"Skills.json":[1080401,1080402,1080403,1080404]},"10805":{"Skills.json":[1080501,1080502,1080503,1080504]},"10806":{"Skills.json":[1080601,1080602,1080603,1080604]},"10807":{"Skills_personality-08.json":[1080701,1080702,1080703,1080704]},"10808":{"Skills_personality-08.json":[1080801,1080802,1080803,1080804]},"10809":{"Skills_personality-08.json":[1080901,1080902,1080903,1080904]},"10810":{"Skills_personality-08.json":[1081001,1081002,1081003,1081004]},"10811":{"Skills_personality-08.json":[1081101,1081102,1081103,1081104]},"10812":{"Skills_personality-08.json":[1081201,1081202,1081203,1081204,1081205]},"10813":{"Skills_personality-08.json":[1081301,1081302,1081303,1081304,1081305]},"10814":{"Skills_personality-08.json":[1081401,1081402,1081403,1081404]},"10815":{"Skills_personality-08.json":[1081501,1081502,1081503,1081504,1081505,1081506,1081507]},"10816":{"Skills_personality-08.json":[1081601,1081602,1081603,1081604,1081605]},"10901":{"Skills.json":[1090101,1090102,1090103,1090104]},"10902":{"Skills.json":[1090201,1090202,1090203,1090204,1090205]},"10903":{"Skills.json":[1090301,1090302,1090303,1090304]},"10904":{"Skills.json":[1090401,1090402,1090403,1090404]},"10905":{"Skills.json":[1090501,1090502,1090503,1090504]},"10906":{"Skills.json":[1090601,1090602,1090603,1090604]},"10907":{"Skills_personality-09.json":[1090701,1090702,1090703,1090704]},"10908":{"Skills_personality-09.json":[1090801,1090802,1090803,1090804]},"10909":{"Skills_personality-09.json":[1090901,1090902,1090903,1090904]},"10910":{"Skills_personality-09.json":[1091001,1091002,1091003,1091004,1091005]},"10911":{"Skills_personality-09.json":[1091101,1091102,1091103,1091104,1091105]},"10912":{"Skills_personality-09.json":[1091201,1091202,1091203,1091204]},"10913":{"Skills_personality-09.json":[1091301,1091302,1091303,1091304,1091305,1091306,1091307,1091308]},"10914":{"Skills_personality-09.json":[1091401,1091402,1091403,1091404]},"10915":{"Skills_personality-09.json":[1091501,1091502,1091503,1091504,1091505,1091506]},"10916":{"Skills_personality-09.json":[1091601,1091602,1091603,1091604,1091605,1091606,1091607,1091608]},"10917":{"Skills_personality-09.json":[1091701,1091702,1091703,1091704,1091705,1091706]},"11001":{"Skills.json":[1100101,1100102,1100103,1100104]},"11002":{"Skills.json":[1100201,1100202,1100203,1100204]},"11003":{"Skills.json":[1100301,1100302,1100303,1100304]},"11004":{"Skills.json":[1100401,1100402,1100403,1100404]},"11005":{"Skills.json":[1100501,1100502,1100503,1100504]},"11006":{"Skills.json":[1100601,1100602,1100603,1100604]},"11007":{"Skills_personality-10.json":[1100701,1100702,1100703,1100704]},"11008":{"Skills_personality-10.json":[1100801,1100802,1100803,1100804]},"11009":{"Skills_personality-10.json":[1100901,1100902,1100903,1100904,1100905]},"11010":{"Skills_personality-10.json":[1101001,1101002,1101003,1101004]},"11011":{"Skills_personality-10.json":[1101101,1101102,1101103,1101104,1101105]},"11012":{"Skills_personality-10.json":[1101201,1101202,1101203,1101204]},"11013":{"Skills_personality-10.json":[1101301,1101302,1101303,1101304]},"11014":{"Skills_personality-10.json":[1101401,1101402,1101403,1101404]},"11015":{"Skills_personality-10.json":[1101501,1101502,1101503,1101504,1101505]},"11016":{"Skills_personality-10.json":[1101601,1101602,1101603,1101604,1101605,1101606,1101607,1101608,1101609,1101610,1101611,1101612,1101613]},"11017":{"Skills_personality-10.json":[1101701,1101702,1101703,1101704,1101705]},"11101":{"Skills.json":[1110101,1110102,1110103,1110104]},"11102":{"Skills.json":[1110201,1110202,1110203,1110204]},"11103":{"Skills.json":[1110301,1110302,1110303,1110304]},"11104":{"Skills.json":[1110401,1110402,1110403,1110404]},"11105":{"Skills_personality-11.json":[1110501,1110502,1110503,1110504]},"11106":{"Skills_personality-11.json":[1110601,1110602,1110603,1110604]},"11107":{"Skills_personality-11.json":[1110701,1110702,1110703,1110704]},"11108":{"Skills_personality-11.json":[1110801,1110802,1110803,1110804]},"11109":{"Skills_personality-11.json":[1110901,1110902,1110903,1110904]},"11110":{"Skills_personality-11.json":[1111001,1111002,1111003,1111004]},"11111":{"Skills_personality-11.json":[1111101,1111102,1111103,1111104]},"11112":{"Skills_personality-11.json":[1111201,1111202,1111203,1111204]},"11113":{"Skills_personality-11.json":[1111301,1111302,1111303,1111304]},"11114":{"Skills_personality-11.json":[1111401,1111402,1111403,1111404]},"11115":{"Skills_personality-11.json":[1111501,1111502,1111503,1111504,1111505,1111506,1111507,1111508,1111509]},"11116":{"Skills_personality-11.json":[1111601,1111602,1111603,1111604,1111605,1111606,1111607,1111608]},"11201":{"Skills.json":[1120101,1120102,1120103,1120104]},"11202":{"Skills.json":[1120201,1120202,1120203,1120204]},"11203":{"Skills.json":[1120301,1120302,1120303,1120304]},"11204":{"Skills.json":[1120401,1120402,1120403,1120404]},"11205":{"Skills.json":[1120501,1120502,1120503,1120504]},"11206":{"Skills_personality-12.json":[1120601,1120602,1120603,1120604]},"11207":{"Skills_personality-12.json":[1120701,1120702,1120703,1120704]},"11208":{"Skills_personality-12.json":[1120801,1120802,1120803,1120804]},"11209":{"Skills_personality-12.json":[1120901,1120902,1120903,1120904]},"11210":{"Skills_personality-12.json":[1121001,1121002,1121003,1121004]},"11211":{"Skills_personality-12.json":[1121101,1121102,1121103,1121104]},"11212":{"Skills_personality-12.json":[1121201,1121202,1121203,1121204]},"11213":{"Skills_personality-12.json":[1121301,1121302,1121303,1121304,1121305,1121306]},"11214":{"Skills_personality-12.json":[1121401,1121402,1121403,1121404]},"11215":{"Skills_personality-12.json":[1121501,1121502,1121503,1121504,1121505]},"11216":{"Skills_personality-12.json":[1121601,1121602,1121603,1121604,1121605,1121606]},"11217":{"Skills_personality-12.json":[1121701,1121702,1121703,1121704,1121705,1121706]}}
FILES = {f for owner in CATALOG.values() for f in owner}
LABEL = '原版技能名.json'

def resolve(root,name):
    check(type(name) is str and name in FILES,'未登记的技能名称文件')
    path=root/PACK/name
    check(path.absolute()==path.resolve(),'技能文件路径异常')
    return path

def levels(data,key):
    rows=[r for r in data['dataList'] if type(r.get('id')) is int and r['id']==key]
    check(len(rows)==1,'技能缺失或重复 · '+str(key))
    entries=rows[0]['levelList']
    check(type(entries) is list and entries and all(
        type(r.get('level')) is int and type(r.get('name')) is str and r['name'].strip() for r in entries),
        '技能等级或名称无效 · '+str(key))
    check(len(set(r['level'] for r in entries))==len(entries),'技能等级重复 · '+str(key))
    return entries

def name_ok(text):
    return (type(text) is str and 0<len(text)<=64 and text==text.strip() and
            not re.search(r'[\x00-\x1f\x7f-\x9f<>\ud800-\udfff\u2028\u2029]',text))

def personal(store):
    path=store.root/'SkillNames/personal.json'
    check(path.absolute()==path.resolve(),'技能改名目录异常')
    raw=read(path) if os.path.lexists(path) else None
    info=doc(raw) if raw is not None else {'schema':1,'names':{}}
    check(type(info) is dict and set(info)=={'schema','names'} and type(info['schema']) is int and
          info['schema']==1 and type(info['names']) is dict,'技能改名格式错误')
    for owner,items in info['names'].items():
        check(owner in CATALOG and type(items) is dict,'未登记的人格技能')
        allowed={str(key) for group in CATALOG[owner].values() for key in group}
        for key,edit in items.items():
            check(key in allowed and type(edit) is dict and set(edit)=={'name','source'} and
                  name_ok(edit['name']) and type(edit['source']) is str and
                  re.fullmatch('[0-9a-f]{64}',edit['source']),'技能改名记录异常')
    return path,raw,info['names']

def original(entries):
    titles={plain(r['name']) for r in entries}
    check(len(titles)==1,'该技能的不同等级使用不同名称，未自动合并')
    return next(iter(titles)),sha(out(sorted((r['level'],r['name']) for r in entries)))

def files_for(store,identity,lang):
    check(type(identity) is str and identity in CATALOG,'该人格暂未核实可改名的技能')
    item=store.catalog_snapshot()[0].get(identity)
    check(item and not item.get('import_source'),'仅支持已核对的原版人格')
    path,raw,names=personal(store)
    docs={LABEL:{}}
    saved=names.get(identity,{})
    current={}
    sources={}
    for file,keys in CATALOG[identity].items():
        data=doc(read(resolve(lang,file)))
        for key in keys:
            rows=levels(data,key)
            label,digest=original(rows)
            sid=str(key)
            sources[sid]=digest
            desc='技能 '+sid+' · 等级 '+ '、'.join(str(r['level']) for r in rows)
            if sid in saved:
                current[LABEL,sid]=saved[sid]['name']
                if digest!=saved[sid]['source']:desc+=' · 原文已变，请重设'
            docs[LABEL][sid]=dict(id=sid,desc=desc,dlg=label)
    return path,raw,docs,None,current,{},sources

def edited_values(editor,docs,label):
    patch=doc(read(editor/'lang/changes.json'))
    if patch!={}:
        check(type(patch) is dict and set(patch)=={label} and type(patch[label]) is dict
              and set(patch[label])=={'dataList'} and type(patch[label]['dataList']) is list
              and all(type(r) is dict and type(r.get('id')) is str for r in patch[label]['dataList']),
              '技能名称记录格式无效')
    values=fd.layer_values(patch,docs)
    check(patch==fd.edits(values) or (type(patch) is dict and set(patch)=={label} and
          type(patch[label]) is dict and set(patch[label])=={'dataList'} and
          sorted(patch[label]['dataList'],key=lambda r:r['id'])==fd.edits(values).get(label,{}).get('dataList',[])),
          '请只编辑技能名称，保留编号和等级')
    check(all(name_ok(v) for v in values.values()),'技能名请使用 1 至 64 个单行文字，不含标签或首尾空格')
    return values

def commit(store,identity,before,editor):
    path,raw,docs,_,current,_,sources=before
    values=edited_values(editor,docs,LABEL)
    changed={key for key in current.keys()|values.keys() if current.get(key)!=values.get(key)}
    if not changed:return dict(count=0,message='技能名称没有变化')
    with FileLock(store.root/'workbench-save.lock'):
        check(files_for(store,identity,store.addon_root.parents[1]/'lang')==before,'编辑期间技能名称发生变化，请重新打开')
        _,latest,names=personal(store)
        check(latest==raw,'技能改名记录已变化')
        group=names.setdefault(identity,{})
        for field in sorted(changed):
            sid=field[1]
            if field in values:group[sid]=dict(name=values[field],source=sources[sid])
            else:group.pop(sid,None)
        if not group:del names[identity]
        path.parent.mkdir(parents=True,exist_ok=True)
        check(path.resolve()==path and fd.existing(path)==raw,'技能改名记录已变化')
        _manual_save(path,raw,names,identity,sources,changed)
    return dict(count=len(changed),message=f'已保存 {len(changed)} 个技能名。到「准备状态 → 技能名」确认同步。')

def matches_shortened(lang,file,key,label,targets):
    """Recognize only the exact Faust skill_colorful output, never a prefix alone."""
    match=re.fullmatch(r'Skills_personality-(0[1-9]|1[0-2])\.json',file)
    if not match or not name_ok(label) or not targets:return False
    width=0
    for at,ch in enumerate(label):
        width+=1 if ch.isascii() else 2
        if width>22:break
    else:return False
    prefix=label[:at]
    base=lang.parent
    info=base/'resources/siner_skill_info'
    try:
        rate=doc(read(base/'config/settings.json'))['skill_text_gradient_rate']['value']
        if type(rate) not in (int,float) or not 0.1<=rate<=1:return False
        rows=doc(read(info/('personality-'+match[1]+'.json')))
        colors=doc(read(info/'sin_color.json'))
        record,=[r for r in rows if type(r['id']) is int and r['id']==key]
        color=colors[record['type']]
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}',color):return False
    except (KeyError,OSError,ValueError,TypeError,IndexError):
        return False
    # Current reference uses n-1. Legacy packs use n and a neutral unknown color.
    legacy='#94a3b8' if record['type']=='未知' and color.lower()=='#ffffff' else color
    for denominator,end in ((len(prefix),legacy),(len(prefix)-1,color)):
        rgb=bytes.fromhex(end[1:])
        parts=[]
        for i,ch in enumerate(prefix):
            ratio=1-(1-i/denominator)**rate
            tint=bytes(int(255+(v-255)*ratio) for v in rgb).hex()
            parts.append(f'<color=#{tint}>{ch}</color>')
        if all(r['name']==''.join(parts)+'...' for r in targets):return True
    return False

def conflicts(lang,requested):
    settings=doc(fd.existing(lang/'changes_layers.json') or b'{}')
    check(type(settings) is dict,'浮士德汉化层设置异常')
    for path in lang.glob('*.json'):
        match=re.fullmatch(r'changes(_[^/\\]+)?\.json',path.name,re.IGNORECASE)
        if not match or path.name.lower()=='changes_layers.json':continue
        # Faust removes exactly one separator. "_my" and "my" are different layers.
        marker=(match[1] or '')[1:]
        state=settings.get(marker)
        if type(state) is dict and state.get('disabled') is True:continue
        patch=doc(read(path))
        for raw,name in fd.matching_paths(patch,requested):
            change=patch[raw]
            if type(change) is dict and set(change)=={'dataList'}:change=change['dataList']
            check(type(change) is list and all(type(r) is dict and type(r.get('id')) in (int,str) and
                  str(r['id']).isascii() and str(r['id']).isdecimal() and int(r['id']) not in requested[name]
                  for r in change),'其他汉化层可能修改相同技能，请先在浮士德中处理')

def prepare(store,root,folder,originals=None):
    lang=store.addon_root.parents[1]/'lang'
    path,raw,names=personal(store)
    def idle(message):return dict(mode='idle',message=message),root,folder,None
    if not names:return idle('暂无改名。可从「人格池 → 添加外观」中选择原版人格，点击「技能名」。')
    check(doc(read(root/'config.json'))['lang']==PACK,'当前游戏语言不匹配')
    requested={}
    for owner,group in names.items():
        for file,keys in CATALOG[owner].items():
            for key in keys:
                if str(key) in group:requested.setdefault(PACK+'/'+file,{})[key]=group[str(key)]
    conflicts(lang,requested)
    files={}
    changed=0
    for rel,edits in sorted(requested.items()):
        file=rel.split('/',1)[1]
        source=doc(read(resolve(lang,file)))
        before=originals[file] if originals and file in originals else read(resolve(root,file))
        game=doc(before)
        updates={}
        for key,edit in edits.items():
            base=levels(source,key)
            label,digest=original(base)
            check(edit['source']==digest,'技能原文已更新，请重新设置 · '+str(key))
            targets=levels(game,key)
            check({x['level'] for x in base}=={x['level'] for x in targets},'技能等级已变化 · '+str(key))
            if all(x['name']==edit['name'] for x in targets):continue
            check(all(plain(x['name'])==label for x in targets) or
                  (all(x['name']==label for x in base) and matches_shortened(lang,file,key,label,targets)),'游戏中已有不同技能名，请先核对 · '+str(key))
            for x in targets:
                if x['name']!=edit['name']:
                    updates[id(x),'name']=edit['name']
            changed+=1
        if updates:files[file]=(before,splice_strings(before,game,updates))
    if not files:return idle('当前语言包已使用这些技能名，无需写入。')
    check(read(path)==raw,'改名记录已变化，请刷新')
    token=sha(out(['skills',str(root),sha(raw),[(k,sha(a),sha(b)) for k,(a,b) in files.items()]]))
    return dict(mode='apply',token=token,message=f'待同步 {changed} 个技能名，涉及 {len(files)} 个文件。将先备份原文件。'),root,folder,(files,sha(raw))


# Workbench-only name transfer. The existing Steam synchronization remains explicit.
def _borrow_history(path,target,digests):
    undo=path.parent/'Borrowed'/(target+'.json')
    prior=fd.existing(undo)
    history=doc(prior) if prior is not None else dict(schema=1,target=target,slots={})
    check(type(history) is dict and history.get('schema')==1 and history.get('target')==target
          and type(history.get('slots')) is dict,'技能名还原记录异常')
    slots=history['slots']
    check(slots.keys()<=digests.keys(),'目标技能列表已变化，请检查备份')
    def valid(edit):
        return (type(edit) is dict and set(edit)=={'name','source'} and name_ok(edit['name'])
                and type(edit['source']) is str and re.fullmatch('[0-9a-f]{64}',edit['source']))
    for saved in slots.values():
        check(type(saved) is dict and set(saved)=={'previous','applied'} and valid(saved['applied'])
              and (saved['previous'] is None or valid(saved['previous'])),'技能名还原记录损坏')
    return undo,prior,history

def _publish_names(path,raw,names,undo,prior,history):
    history['revision']=os.urandom(16).hex()
    content=out(dict(schema=1,names=names))
    layer=out(history)
    check(max(len(content),len(layer))<=16*1024*1024,'技能改名记录过大')
    path.parent.mkdir(parents=True,exist_ok=True)
    fd.write_pair(path,content,undo,prior,layer,expected=raw,label='技能名')

def _manual_save(path,raw,names,identity,sources,changed):
    # Manual editing or restoring a text backup releases those specific slots.
    # Re-entering the same title later must never resurrect an earlier loan.
    undo,prior,history=_borrow_history(path,identity,sources)
    slots=history['slots']
    released=slots.keys() & {sid for _,sid in changed}
    if not released:
        fd.write(path,out(dict(schema=1,names=names)))
        return
    for sid in released:del slots[sid]
    _publish_names(path,raw,names,undo,prior,history)

def _borrow_plan(store,target,source):
    import mod_skill_names as mod
    lang=store.addon_root.parents[1]/'lang'
    check(type(target) is str and target in CATALOG and type(source) is str and source!=target,
          '请选择不同的目标人格和来源外观')
    path,raw,docs,_,current,_,digests=files_for(store,target,lang)
    catalog=store.catalog_snapshot()[0]
    names=doc(raw)['names'] if raw else {}
    group=names.get(target,{})
    undo,prior,history=_borrow_history(path,target,digests)
    slots=history['slots']
    targets=[]
    for sid,row in docs[LABEL].items():
        prior_edit=group.get(sid)
        value=current.get((LABEL,sid),row['dlg'])
        saved=slots.get(sid)
        stale=prior_edit is not None and prior_edit['source']!=digests[sid]
        can_reset=bool(saved and saved['applied']==prior_edit and not stale)
        targets.append(dict(key=sid,text=value,personal=bool(prior_edit),stale=stale,
                            restore=(saved['previous'] or {}).get('name',row['dlg']) if can_reset else None))
    options=[]
    evidence=[]
    if source:
        if source in CATALOG:
            _,_,texts,_,edits,_,pins=files_for(store,source,lang)
            for sid,row in texts[LABEL].items():
                stored=names.get(source,{}).get(sid)
                if stored and stored['source']!=pins[sid]:continue
                value=edits.get((LABEL,sid),row['dlg'])
                if name_ok(value):options.append(dict(key=sid,text=value,detail=sid))
            evidence=pins
        else:
            side,blob,texts,extra,edits,_=mod.files_for(store,source,lang)
            model=extra[0]
            from framepack_dialogue import content_hash
            check(content_hash(side.parent/model[2])==model[2][:-7],'来源模型已变化，请先恢复外观')
            evidence=[model,sha(blob)]
            for key,row in texts[mod.LABEL].items():
                value=edits.get((mod.LABEL,key),row['dlg'])
                if name_ok(value):options.append(dict(key=key,text=value,detail=row['desc']))
        check(options,'该外观没有可用的技能名，请先在「技能名」核对')
    info=dict(source=source,target=target,sourceName=catalog[source]['name'] if source else '',
              targetName=catalog[target]['name'],options=options,targets=targets)
    info['token']=sha(out([info,digests,evidence,sha(raw) if raw else None,sha(prior) if prior else None]))
    return info,path,raw,names,undo,prior,history,digests

def borrow(store,body):
    check(type(body) is dict and body.get('operation') in ('preview','save'),'请求无效')
    saving=body['operation']=='save'
    required={'operation','target','source'}
    if saving:required.update(('changes','token'))
    check(set(body)==required,'请选择目标和来源')
    target,source=body['target'],body['source']
    try:
        with FileLock(store.root/'mos-dialogue.lock',timeout=.3),FileLock(store.root/'workbench-save.lock',timeout=.5):
            info,path,raw,names,undo,prior,history,digests=_borrow_plan(store,target,source)
            if not saving:return info
            check(body['token']==info['token'],'技能名或来源已变化，请重新选择')
            changes=body['changes']
            check(type(changes) is dict and changes and changes.keys()<=digests.keys(),'请选择当前人格的技能')
            group=names.setdefault(target,{})
            options={r['key']:r['text'] for r in info['options']}
            targets={r['key']:r for r in info['targets']}
            slots=history['slots']
            for sid,key in changes.items():
                row=targets[sid]
                check(not row['stale'],'技能原文已更新，请先在「技能名」中重设')
                if key is None:
                    check(row['restore'] is not None,'该技能已另行修改，不能撤回')
                    old=slots.pop(sid)['previous']
                    if old is None:group.pop(sid)
                    else:group[sid]=old
                else:
                    check(type(key) is str and key in options and row['text']!=options[key],
                          '来源技能无效或名称相同，请重新选择')
                    edit=dict(name=options[key],source=digests[sid])
                    previous=slots[sid]['previous'] if row['restore'] is not None else group.get(sid)
                    if edit==previous:
                        slots.pop(sid,None)
                    else:slots[sid]=dict(previous=previous,applied=edit)
                    group[sid]=edit
            if not group:del names[target]
            check(_borrow_plan(store,target,source)[0]['token']==info['token'],'外观资料已变化，请重新选择')
            _publish_names(path,raw,names,undo,prior,history)
            return dict(count=len(changes),message=f'已保存 {len(changes)} 项。关闭窗口后，确认同步到 Steam。')
    except (OSError,KeyError,TypeError,AttributeError,IndexError) as exc:
        raise ValueError('无法核对技能名、外观或备份，请刷新后重试') from exc
