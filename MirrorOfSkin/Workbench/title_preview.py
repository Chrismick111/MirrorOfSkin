"""Optional, precomputed pool preview for the existing custom language selector."""
import tempfile
import json
import os
from pathlib import Path
import dialogue_sync as sync
import pool_query as q
import re
import time
import unicodedata

BUTTON = 'custom_localize_button'
HINT = 'custom_localize_desc'
SLOT = 'LoginUIText.json'
MARK = 'MOS 试抽'
NAMES = '李箱 浮士德 堂吉诃德 良秀 默尔索 鸿路 希斯克利夫 以实玛利 罗佳 辛克莱 奥提斯 格里高尔'.split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compact(text, budget):
    require(isinstance(text,str), '未取得外观名')
    text = ' '.join(''.join(c for c in text if not unicodedata.category(c).startswith('C')).split())
    text = text.translate(str.maketrans('<>{}', '＜＞｛｝'))
    require(text, '外观名为空')
    used = 0
    for i,c in enumerate(text):
        used += 2 if unicodedata.east_asian_width(c) in 'WFA' else 1
        if used > budget:
            return text[:max(1,i-1)] + '…'
    return text


def render(sync, raw, draws):
    doc = sync.doc(raw)
    updates = {}
    for key in (BUTTON,HINT):
        row = sync.row(doc,key)
        old = row['content']
        require(isinstance(old,str) and old.strip() and MARK not in old and len(old)<256, '已有试抽或语言模板不匹配')
        if key==BUTTON:
            items = [compact(r['name'],10) for r in draws]
            extra = '\n<size=60%>'+MARK+'  '+' / '.join(items)+'</size>'
        else:
            items = [NAMES[r['sinner']-101]+' · '+compact(r['name'],20)+'（'+str(r['eligible'])+' 项）' for r in draws]
            extra = '\n<size=75%>'+MARK+' · 启动前快照   '+' / '.join(items)+'</size>'
        updates[id(row),'content'] = old+extra
    new = sync.splice_strings(raw,doc,updates)
    for key in (BUTTON,HINT):
        row = sync.row(doc,key)
        row['content'] = updates[id(row),'content']
    require(sync.doc(new)==doc, '未能核对选择语言窗口')
    return new


def target(sync, game, pack):
    root = sync.checked_root(game/'LimbusCompany_Data/Lang')
    require((game/'LimbusCompany.exe').is_file(), '游戏路径错误')
    require(isinstance(pack,str) and re.fullmatch(r'[\w-]{1,80}',pack), '语言包名称不符合要求')
    path = root/pack/SLOT
    require(path.resolve(strict=True)==path, '不支持重定向语言目录')
    return path


def exclusive(path, data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def replay(store, picks):
    require(type(picks) is list and 1 <= len(picks) <= 2, '请先试抽一至两项外观')
    draws = []
    for pick in picks:
        require(type(pick) is dict and set(pick)=={'request','identity'}, '试抽记录无效')
        request = pick['request']
        require(type(request) is dict and request.get('op') in ('pool','trial')
                and request.get('roll') is not None, '请先抽取外观')
        hit = q.query(store.root,request)
        require(not hit.get('changed') and hit.get('id') and hit['eligible']>0
                and hit['id']==pick['identity'], '外观池或抽取结果变化，请重新试抽')
        require(not q._retired(store.root,[hit['id']]), '试抽外观已被移除')
        if hit['id'].startswith('story_WBImp_'):
            from faust_dialogue import owned_model
            owned_model(store.root,store.addon_root,hit['id'][6:])
        draws.append(dict(sinner=request['sinner'],**hit))
    require(len({r['revision'] for r in draws})==1,'请选择同一次保存的外观池')
    return draws


def location(store):
    settings = store.addon_root.parents[1]/'config/settings.json'
    game = Path(sync.doc(sync.read(settings))['game_path']['value'])
    require(game.is_absolute() and game.resolve()==game, '请先在浮士德设置游戏安装目录')
    active = store.root/'TitlePreview/active'
    require(active.resolve()==active and game not in active.parents, '标题页备份位置异常')
    return game,active


def inspect_state(game,active):
    if os.path.lexists(active):
        raw = sync.read(active/'receipt.json')
        rec = sync.doc(raw)
        path = target(sync,game,rec['pack'])
        original = sync.read(active/'original.bin')
        require(rec['schema']==1 and rec['path']==str(path) and sync.sha(original)==rec['before']
                and sync.sha(render(sync,original,rec['selection']))==rec['after'],'标题页备份与游戏不匹配')
        now = sync.sha(sync.read(path))
        require(now in (rec['before'],rec['after']), '标题页有其他修改，已保留文件和备份，请先核对')
        label=' / '.join(compact(item['name'],20) for item in rec['selection'])
        return dict(mode='restore',token=sync.sha(raw),pack=rec['pack'],
                    message='标题页已还原，可归档备份' if now==rec['before'] else '已发布 · '+label), (path,rec,original,now)
    cfg = game/'LimbusCompany_Data/Lang/config.json'
    config = sync.read(cfg)
    pack = sync.doc(config)['lang']
    path = target(sync,game,pack)
    old = sync.read(path)
    for key in (BUTTON,HINT):
        value = sync.row(sync.doc(old),key)['content']
        require(isinstance(value,str) and value.strip() and MARK not in value, '已有其他试抽或语言包不兼容')
    # Restoring intentionally recreates the previous file bytes and mtime.
    # Include archived cycles so the old confirmation cannot publish again.
    cycles = sorted(d.name for d in active.parent.glob('restored-*'))
    return dict(mode='apply',token=sync.sha(sync.out([str(path),sync.sha(config),sync.sha(old),cycles])),
                pack=pack,message='下次启动时在「选择自定义语言」下方显示试抽文字。'), (path,old)


def publish(store,game,active,status,work,picks):
    draws = replay(store,picks)
    path,old = work
    new = render(sync,old,draws)
    rec = dict(schema=1,publication_id=os.urandom(16).hex(),path=str(path),pack=status['pack'],before=sync.sha(old),after=sync.sha(new),
               mtime=path.stat().st_mtime_ns,selection=draws,in_game_draw=False,native=q._PINS['MosMvpNative.dll'])
    active.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=active.parent) as tmp:
        stage=Path(tmp)/'ready'
        stage.mkdir()
        exclusive(stage/'original.bin',old)
        exclusive(stage/'receipt.json',sync.out(rec))
        require(inspect_state(game,stage)[1][1]==rec,'未能核对新备份')
        require(location(store)==(game,active) and inspect_state(game,active)[0]==status and
                sync.sha(sync.read(store.root/'native_pools.bin'))==draws[0]['revision'],'内容变化，请刷新后重试')
        require(not sync.processes()['pids'],'游戏正在运行，请退出后再试')
        os.rename(stage,active)
    try:
        sync.put(path,new,rec['before'])
        require(location(store)==(game,active) and
                sync.doc(sync.read(game/'LimbusCompany_Data/Lang/config.json'))['lang']==rec['pack'],
                '语言包已切换，请核对后重试')
        return inspect_state(game,active)[0]
    except BaseException:
        if sync.read(path)==new and not sync.processes()['pids']:
            sync.put(path,old,rec['after'],mtime_ns=rec['mtime'])
        raise


def handle(store,body):
    op=body.get('operation') if type(body) is dict else None
    fields={'status':{'operation'},'apply':{'operation','token','picks'},'restore':{'operation','token'}}
    require(isinstance(op,str) and op in fields and set(body)==fields[op],'无效的标题页请求')
    try:
        with sync.FileLock(store.root/'mos-dialogue.lock',timeout=1),store.lock:
            game,active=location(store)
            status,work=inspect_state(game,active)
            if op=='status':
                return status
            require(op==status['mode'] and body['token']==status['token'],'标题页或备份已变化，请刷新后再试')
            require(not sync.processes()['pids'],'请先退出游戏')
            if op=='apply':
                return publish(store,game,active,status,work,body['picks'])
            path,rec,old,now=work
            if now==rec['after']:
                sync.put(path,old,rec['after'],mtime_ns=rec['mtime'])
            require(sync.read(path)==old,'还原未完成，已保留备份')
            active.rename(active.with_name('restored-'+str(time.time_ns())))
            return dict(mode='idle',message='已撤回标题页试抽，原语言文件已还原。')
    except (OSError,TypeError,KeyError,IndexError,AttributeError,OverflowError) as exc:
        raise ValueError('无法核对游戏语言包或备份。请检查路径和文件。') from exc


