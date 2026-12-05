"""Optional offline skill editor. Registered only by the full workbench build."""
import json
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, unquote
from uuid import UUID
from zipfile import BadZipFile, ZipFile

import resource_catalog
import sprite_gallery

ROOT = Path(__file__).resolve().parent.parent / '技能演示'
UI = ROOT / '界面'
for section in ('场景解析', '编辑与导出', '播放服务'):
    sys.path.append(str(ROOT / section))

import performance_http as http
from unity_preview import Jobs

SCRIPTS = frozenset('performance-' + name + '.js' for name in ('audio', 'atlas', 'particles', 'unity', 'editor', 'frames'))
POST_LIMIT = {
    'performance/unity-start': 8 << 20, 'performance/unity-cancel': 1024,
    'performance/atlas-preview': http.MAX_REQUEST, 'performance/export': http.MAX_REQUEST,
    'performance/draft': http.MAX_REQUEST, 'performance/render': 34 << 20,
}
from performance_frames import MAX_REQUEST
POST_LIMIT['performance/frames-import'] = MAX_REQUEST
POST_LIMIT['performance/open'] = http.MAX_ASSET_BYTES + (2 << 20)


def open_share(content):
    from performance_package import _read_zip, MAX_MANIFEST
    try:
        with ZipFile(BytesIO(content)) as z:
            if sum(item.file_size for item in z.infolist()) > http.MAX_ASSET_BYTES + MAX_MANIFEST:
                raise ValueError('分享包解压后超过编辑台读取上限')
    except BadZipFile:
        raise ValueError('请选择演出外观 ZIP') from None
    with TemporaryDirectory(prefix='mos-open-share-') as scratch:
        root = Path(scratch)
        record = _read_zip(BytesIO(content),root)
        if record is None:
            raise ValueError('ZIP 中没有镜像幻化演出清单')
        return http._project_assets(record['plan'],root)


class Editor:
    def __init__(self, store):
        self.store = store
        self.jobs = Jobs(store)

    def static_file(self, path):
        if path == 'skill-editor':
            return (UI / 'skill-editor.html').read_bytes(), 'text/html; charset=utf-8'
        if path in SCRIPTS:
            return (UI / path).read_bytes(), 'text/javascript; charset=utf-8'

    def get(self, request, route):
        store = self.store
        name, _, query = route.partition('?')
        args = parse_qs(query, max_num_fields=4)
        def field(key):
            return args.get(key, [''])[0]
        if name == 'performance/unity':
            return request.send({'available': self.jobs.available()})
        if name == 'performance/unity-status':
            return request.send(self.jobs.status(field('job')))
        if name == 'performance/unity-frame':
            return request.send(self.jobs.frame(field('job'), int(field('index'))), ctype='image/png')
        if name == 'performance/catalog':
            pools_file = store.root / 'Assets/runtime/all_sinners_pools.json'
            pools = json.loads(pools_file.read_bytes()) if pools_file.is_file() else {}
            catalog, art, _ = store.catalog_snapshot(pools, lambda identity: False)
            keys = ('identity_id','name','default_name','appearance_name','import_source','package_directory','source',
                    'chapter','chapter_label','chapter_rank','chapter_memberships','user_chapter')
            def brief(row):
                return {key:row[key] for key in keys if key in row}
            return request.send({'catalog':[brief(row) for row in catalog.values() if row.get('performance_runtime') is not False],
                                 'performanceDrafts':[brief(row) for row in catalog.values() if row.get('performance_runtime') is False], 'chapterArt':art})
        if name.startswith('performance/sprite/'):
            file = sprite_gallery.thumb_path(http.cache_root(store),unquote(name[len('performance/sprite/'):]))
            if file is not None:
                return request.send(file.read_bytes(),ctype='image/png')
        if name == 'performance/audio':
            from performance_audio import render
            game = resource_catalog.resolve_roots().get('game_dir')
            if not game: raise ValueError('请选择已安装的游戏目录')
            wav = render(game, str(UUID(field('guid'))), http.cache_root(store)/'audio', field('track') or 'sound')
            return request.send(wav.read_bytes(),ctype='audio/wav')
        if name in ('performance/atlases', 'performance/atlas'):
            from performance_scene import locate_imported
            from performance_atlas import list_atlases, read_atlas
            base = http.base_appearance(store,field('appearance'))
            dependency = locate_imported(base,store.root,store.addon_root)
            local = dependency['path'] if dependency else None
            if name == 'performance/atlases':
                return request.send({'atlases':list_atlases(base,dependency_bundle=local)})
            return request.send(read_atlas(base,field('source'),dependency_bundle=local),ctype='image/png')
        if name in ('performance/scene','performance/project','performance/frames','performance/draft'):
            appearance, skill = http.selection(route)
            if name == 'performance/project':
                return request.send(http.read_project(store.addon_root,appearance,store.root))
            if name == 'performance/draft':
                return request.send(http.read_draft(store.root,appearance))
            scene = http.scene_for(store,appearance,skill)
            if name == 'performance/scene': return request.send(scene)
            from performance_frames import export_frames
            return request.send(export_frames(scene,skill,sprite_gallery.thumb_dir(http.cache_root(store))),ctype='application/zip')
        return request.send({'error':'未找到'},404)

    def post(self, request, route, token):
        if request.headers.get('X-Workbench') != token: return request.send({'error':'请求无效'},403)
        try:
            size = int(request.headers.get('Content-Length',0))
            if not 0 < size <= POST_LIMIT[route]: raise ValueError('请求过大或为空')
            if route == 'performance/open':
                return request.send(open_share(request.rfile.read(size)))
            body = json.loads(request.rfile.read(size))
            if not isinstance(body,dict): raise ValueError('请求格式无效')
            if route == 'performance/unity-start': return request.send(self.jobs.start(body))
            if route == 'performance/unity-cancel': return request.send(self.jobs.cancel(body.get('job')))
            if route == 'performance/draft': return request.send(http.save_draft(self.store.root,body))
            if route == 'performance/export':
                return request.send(http.export_request(body,self.store.addon_root,self.store.root),ctype='application/zip')
            if route == 'performance/frames-import':
                from performance_frames import import_request
                skill = body.get('skill')
                scene = http.scene_for(self.store,body.get('appearance'),skill)
                return request.send(import_request(scene,skill,body,sprite_gallery.thumb_dir(http.cache_root(self.store))))
            if route == 'performance/atlas-preview':
                from performance_atlas import preview_request
                return request.send(preview_request(self.store,body))
            if route == 'performance/render':
                from performance_render import render_request
                return request.send(render_request(body),ctype='image/gif' if body.get('format')=='gif' else 'application/zip')
        except (TypeError, ValueError, KeyError) as error:
            return request.send({'error':str(error)},400)
        except Exception as error:
            return request.send({'error':str(error)},500)
