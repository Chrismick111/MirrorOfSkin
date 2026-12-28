"""Read-only observations for the launcher. Local records never authorize native loading."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import time
import uuid

from file_lock import FileLock
from game_update_clock import file_stamp, steam_progress, weekly_window, FMOD

RULE = 2
GAME = ('GameAssembly.dll','UnityPlayer.dll','LimbusCompany_Data/il2cpp_data/Metadata/global-metadata.dat')
NATIVE = ('core','appearance','pool','director','damage_motion','clash','defense','forms',
          'imported_appearance','voice','skill_name','skill_icon','effects')
RECORD = '游戏兼容记录'

def load(path, default):
    try:
        value = json.loads(path.read_bytes())
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default

def write(path, value):
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)

def sign(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def stamp(path):
    try:
        return list(file_stamp(path))
    except OSError:
        return None

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def check_editor(addon):
    manifest = json.loads((addon/'compatibility.json').read_bytes())
    files = {k:h for k,h in manifest['package_files'].items() if k.startswith('技能演示/') or k=='Workbench/editor_integration.py'}
    if 'Workbench/editor_integration.py' not in files or len(files)<2:
        raise ValueError('缺少编辑台校验清单')
    for rel, expected in files.items():
        path = (addon/rel).resolve()
        if not path.is_relative_to(addon.resolve()) or sha(path)!=expected.lower():
            raise ValueError('编辑台文件校验失败：'+rel)

def inventory(addon, data, game, catalogs):
    from catalog_index import current_static_bundle
    manifest = json.loads((addon/'compatibility.json').read_bytes())
    warp = addon.parent/'WarpHook'
    files = {key:game/key for key in GAME}
    files.update({'fmod':game/FMOD, 'warp_version':warp/'addon_info.json',
                  'warp_exports':warp/'il2cpp-api-names.txt','warp_host':warp/'warp_host.dll',
                  'mos_manifest':addon/'compatibility.json'})
    files.update({'mos:'+p:addon/p for p in manifest['package_files'] if p != 'addon_info.json'})
    for cat in catalogs(game):
        files['catalog:'+str(cat)] = cat
        side = cat.with_suffix('.hash')
        if side.exists():
            files['catalog:'+str(side)] = side
    directory = game/'LimbusCompany_Data/StreamingAssets/aa'
    trees = sorted(p.name for p in directory.iterdir() if p.is_dir()) if directory.is_dir() else []
    try:
        static = current_static_bundle(game)
    except FileNotFoundError:
        static = None
    if static is not None:
        files['static:'+str(static)] = static
    banks = game/'LimbusCompany_Data/StreamingAssets/Assets/Sound/FMODBuilds/Desktop'
    voice = [(p.name,stamp(p)) for p in sorted(banks.glob('Voice_*.bank'))]
    from import_packages import index_path
    idx = index_path(data)
    files['import_index'] = idx
    return manifest, files, trees, voice

def inspect(addon,data,game,pids,*,manual=False,now=None,catalogs=None):
    from catalog_index import catalog_paths
    now = time.time() if now is None else now
    folder = data/RECORD
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/'检查状态.json'
    try:
        with FileLock(folder/'check.lock',timeout=0):
            return _inspect(addon,data,game,sorted(pids),manual,now,catalogs or catalog_paths,folder,path)
    except TimeoutError:
        return {'state':'checking','message':'另一项检查正在进行','checked_at':now}

def _inspect(addon,data,game,pids,manual,now,catalogs,folder,path):
    window = weekly_window(now)
    prev = load(path,{})
    cache = load(folder/'当前构建.json',{})
    cached = cache.get('files',{})
    if cache.get('rule') != RULE or not isinstance(cached,dict) or cache.get('files_digest')!=sign(cached): cached = {}
    key = ''
    def waiting(reason):
        same = prev.get('retry_key')==key and prev.get('state')=='waiting_update' and prev.get('window')==window
        attempts = (prev.get('attempts',0) if same else 0) + 1
        out = dict(state='waiting_update',message=reason,checked_at=now,window=window,
                   retry_key=key,attempts=attempts,next_try=now+60,pids=pids)
        write(path,out)
        return out
    try:
        if not game: return waiting('等待游戏目录')
        game = Path(game).resolve()
        build,ready = steam_progress(game)
        manifest,files,trees,voice = inventory(addon,data,game,catalogs)
        stamps = {k:stamp(v) for k,v in files.items()}
        key = sign([str(game),build,ready,stamps,trees,pids,voice])
        if (not manual and prev.get('state')=='waiting_update' and prev.get('retry_key')==key and
                prev.get('window')==window and (prev.get('attempts',0)>=4 or now<prev.get('next_try',0))):
            return prev
        catalogs_found = [stamps[k] for k in files if k.startswith('catalog:')]
        if not ready or not build or any(not stamps[k] for k in GAME) or not catalogs_found or not all(catalogs_found) or not any(k.startswith('static:') for k in files):
            return waiting('等待 Steam 完成更新及游戏目录到齐')
        hashes = {}
        updated = {}
        for k, f in files.items():
            old = cached.get(k)
            if not stamps[k]: continue
            identity = [str(f),stamps[k]]
            if isinstance(old,dict) and old.get('identity')==identity and isinstance(old.get('hash'),str) and len(old['hash'])==64:
                value = old['hash']
            else:
                value = sha(f)
            hashes[k] = value
            updated[k] = dict(identity=identity,hash=value)
        latest,latest_files,latest_trees,latest_voice = inventory(addon,data,game,catalogs)
        if (stamps!={k:stamp(v) for k,v in latest_files.items()} or steam_progress(game)!=(build,True)
                or latest!=manifest or latest_trees!=trees or latest_voice!=voice):
            return waiting('检查期间文件发生变化')
        observed = {k:hashes[k] for k in GAME}
        official = [manifest['game_files'],*manifest.get('additional_game_builds',{}).values()]
        known = any(observed=={k:str(v).lower() for k,v in row.items()} for row in official if isinstance(row,dict))
        optional = lambda p: p.startswith('技能演示/') or p=='Workbench/editor_integration.py'
        bad = [p for p,h in manifest['package_files'].items() if p!='addon_info.json' and hashes.get('mos:'+p)!=h.lower()]
        bad_shared = [p for p in bad if not optional(p)]
        had_editor = any(optional(p) for p in manifest['package_files'])
        resource = sign([trees,{k:v for k,v in hashes.items() if k.startswith(('catalog:','static:'))}])
        warp = load(addon.parent/'WarpHook/addon_info.json',{})
        base_state = 'incompatible' if bad_shared else 'runtime_pending'
        why = ('共享程序完整性异常' if bad_shared else
               ('发行构建指纹匹配' if known else '磁盘构建尚未收录') +
               '，等待启动器校验 WarpHook 接口并确认核心连接')
        caps = {}
        def feature(k,state,reason,deps,separate=False):
            caps[k]=dict(state=state,reason=reason,dependencies=deps,checked_at=now,
                         enabled=None if state in ('runtime_pending','supported') else False,
                         needs_verification=state in ('unverified','runtime_pending','degraded'),independent=separate)
        additional={'pool':['pool_data'],'director':['pool','rules_v1'],'forms':['player_state','form_table'],
                    'voice':['fmod','voice_revision'],'damage_motion':['appearance','damage_binding'],
                    'clash':['appearance','clash_binding'],'defense':['appearance','defense_binding'],
                    'imported_appearance':['appearance','import_index'],'skill_name':['display_mapping'],
                    'skill_icon':['display_mapping','icon_catalog'],'effects':['effect_resources']}
        for k in NATIVE:
            feature(k,base_state,why,(['core']+additional.get(k,[]) if k!='core' else ['game','WarpHook','MOS']))
        if not known and not bad_shared:
            feature('effects','degraded','自定义战斗特效方案需要匹配的完整游戏指纹；常规战斗特效随核心验证',
                    ['core','effect_resources','effect_plan_build'],True)
        from feature_settings import load as load_settings
        settings = load_settings(data,addon,persist=False).get('cosmetic_ui',{})
        for k in ('skill_name','skill_icon'):
            if settings.get('enabled') is False or settings.get(k) is False:
                feature(k,'disabled','工作台技能显示设置已关闭',['core','display_settings'],True)
        if base_state=='runtime_pending' and not stamps['fmod']:
            feature('voice','degraded','缺少 FMOD 文件；保留用户原语音设置',['core','fmod'])
        for k in ('whole_skill','per_coin_random'):
            feature(k,base_state,why,['core','director','workbench_playback'])
        feature('skill_editor',('degraded' if any(optional(p) for p in bad) else 'supported') if had_editor else 'not_installed',
                ('可选模块文件校验异常' if any(optional(p) for p in bad) else '本地编辑模块') if had_editor else '此版本不含编辑台',
                ['editor_files','local_resources'],True)
        record = dict(rule=RULE,build=build,game=str(game),game_files=observed,files=updated,files_digest=sign(updated),known=known,
                      mos=manifest['version'],protocol=manifest['protocol'],resource=resource,
                      warp_version=warp.get('version'),warp_mapping_build=None,checked_at=now)
        hist = load(folder/'历史构建.json',{})
        hist[sign([build,observed,hashes.get('mos_manifest'),hashes.get('warp_exports'),resource])] = {
            'build':build,'fingerprint':observed,'resource':resource,'checked_at':now}
        out = dict(rule=RULE,state=base_state,message=why,build=build,checked_at=now,window=window,pids=pids,
                   warp=warp.get('version'),warp_mapping_build=None,features=caps,resource=resource,
                   disk_only=True,bad_files=bad,core_online=None)
        config_key = sign([voice,settings])
        out['config_key']=config_key
        if not manual and prev.get('rule')==RULE and prev.get('window')==window and cache.get('files')==updated and prev.get('pids')==pids and prev.get('state')==base_state and prev.get('resource')==resource and prev.get('build')==build and prev.get('config_key')==config_key and prev.get('features') and all((folder/n).is_file() for n in ('功能兼容状态.json','资源版本记录.json','历史构建.json')):
            return prev
        write(folder/'历史构建.json',hist)
        write(folder/'资源版本记录.json',dict(revision=resource,directories=trees,catalogs={k:v for k,v in hashes.items() if k.startswith(('catalog:','static:'))},imports=hashes.get('import_index'),stock_banks=sign(voice),fmod=hashes.get('fmod')))
        write(folder/'功能兼容状态.json',caps)
        write(folder/'当前构建.json',record)
        write(path,out)
        return out
    except (OSError,ValueError,TypeError,KeyError) as exc:
        return waiting(str(exc))


def disk_summary(addon, game):
    """Check a complete disk build without updating launcher evidence or granting runtime access."""
    import re
    result = dict(state='unavailable', checked_at=time.time(), disk_only=True, matched=None, files=[])
    def finish(state, message):
        return dict(result, state=state, message=message)
    if not game:
        return finish('missing', '未找到游戏目录，请检查安装位置')
    try:
        root = Path(game).resolve(strict=True)
        build, ready = steam_progress(root)
        if not build or not ready:
            return finish('waiting', '等待 Steam 确认游戏版本和更新状态')
        result['build'] = build
        source = Path(addon) / 'compatibility.json'
        raw = source.read_bytes()
        manifest = json.loads(raw.decode('utf-8-sig'))
        extra = manifest.get('additional_game_builds', {})
        if not isinstance(extra, dict):
            raise ValueError
        profiles = []
        for record in (manifest['game_files'], *extra.values()):
            if (not isinstance(record, dict) or set(record) != set(GAME) or
                any(not isinstance(h, str) or not re.fullmatch('[0-9a-fA-F]{64}', h) for h in record.values())):
                raise ValueError
            profiles.append(tuple(record[k].lower() for k in GAME))
        paths = [root / k for k in GAME]
        before = [stamp(p) for p in paths]
        missing = [p.name for p, s in zip(paths, before) if not s or p.resolve() != p]
        if missing:
            return finish('incomplete', '无法核对 ' + '、'.join(missing))
        hashes = tuple(sha(p) for p in paths)
        if (before != [stamp(p) for p in paths] or any(p.resolve() != p for p in paths)
                or steam_progress(root) != (build, True) or source.read_bytes() != raw):
            return finish('changed', '核对期间文件已变化，请重新检查')
        flags = [any(h == row[n] for row in profiles) for n,h in enumerate(hashes)]
        result['files'] = [dict(name=p.name, recorded=ok) for p,ok in zip(paths, flags)]
        result['matched'] = hashes in profiles
        if result['matched']:
            return finish('matched', '三项文件匹配同一收录版本')
        if all(flags):
            return finish('mixed', '文件来自不同版本，请核对游戏更新')
        return finish('unknown', '兼容清单未收录其中 ' + str(flags.count(False)) + ' 项文件指纹，重复核对不会更新清单')
    except (ValueError, AttributeError, TypeError, KeyError):
        return finish('invalid', '版本资料无效，请核对安装清单')
    except (OSError, RuntimeError):
        return finish('unavailable', '无法读取游戏或插件文件，请稍后重试')
