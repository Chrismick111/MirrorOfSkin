"""Read and replace the local sprite atlas pages of a selected appearance."""
from io import BytesIO
from pathlib import Path
import re

from performance_model import UnsupportedPerformance


_LIMIT = 4096


def _asset_id(reference):
    if isinstance(reference, dict) and reference.get('m_FileID') == 0:
        return reference.get('m_PathID')
    return None


def _key(file, path_id):
    return f'{file.name}:{path_id}'


def _render_data(obj, tree):
    if obj.type.name == 'Sprite':
        return (tree.get('m_RD') or {},)
    if obj.type.name == 'SpriteAtlas':
        return (item[1] for item in tree.get('m_RenderDataMap', ()))
    return ()


def atlas_objects(file, root_id, *, sprites=None):
    """Locate local color atlas pages reached by the selected prefab."""
    from skin_assets import _dicts

    objects = file.objects
    candidates, split, visited = set(), set(), set()
    pending = [root_id]
    while pending:
        path_id = pending.pop()
        if path_id in visited or path_id not in objects:
            continue
        visited.add(path_id)
        obj = objects[path_id]
        if obj.type.name == 'Texture2D':
            continue
        tree = obj.read_typetree()
        if sprites is not None and obj.type.name == 'Sprite':
            sprites[path_id] = obj
        for data in _render_data(obj, tree):
            texture = _asset_id(data.get('texture'))
            if texture in objects and objects[texture].type.name == 'Texture2D':
                candidates.add(texture)
                if (data.get('alphaTexture') or {}).get('m_PathID'):
                    split.add(texture)
        for item in _dicts(tree):
            child = _asset_id(item)
            if child and child not in visited:
                pending.append(child)
    return {path_id: objects[path_id] for path_id in sorted(candidates - split)}


def _load(appearance, roots, dependency_bundle):
    import resource_catalog
    from resource_tools import unity
    from skin_assets import _roots
    from stock_coin_import import _locate

    reader = unity()
    resource_catalog._ensure_unity_config(reader)
    if dependency_bundle is None:
        roots = roots or resource_catalog.resolve_roots()
        target = resource_catalog.alias_map(roots['timeline_dir']).get(appearance, appearance)
        path, address = _locate({target}, reader)[target]
    else:
        path, address = Path(dependency_bundle), None
    env = reader.load(str(path))
    matches = [row for row in _roots(env) if address is None or row[0] == address]
    if len(env.assets) != 1 or len(matches) != 1:
        raise UnsupportedPerformance('当前外观没有唯一可读取的本地图集模型')
    return env, matches[0][1]


def _editable(tree):
    return (0 < tree.get('m_Width', 0) <= _LIMIT and 0 < tree.get('m_Height', 0) <= _LIMIT
            and tree.get('m_TextureDimension', 2) == 2 and tree.get('m_ImageCount', 1) == 1
            and not tree.get('m_MipsStripped'))


def list_atlases(appearance, *, roots=None, dependency_bundle=None):
    env, root_id = _load(appearance, roots, dependency_bundle)
    file = env.assets[0]
    output = []
    for path_id, obj in atlas_objects(file, root_id).items():
        texture = obj.read_typetree()
        if _editable(texture):
            output.append(dict(key=_key(file, path_id), name=texture.get('m_Name') or str(path_id),
                               width=texture['m_Width'], height=texture['m_Height']))
    return sorted(output, key=lambda item: (item['name'], item['key']))


def _find(file, atlases, key):
    cab, separator, path_id = key.rpartition(':') if isinstance(key, str) else ('', '', '')
    if (not separator or cab != file.name or not re.fullmatch(r'-?[0-9]{1,20}', path_id)
            or int(path_id) not in atlases):
        raise UnsupportedPerformance('当前外观未找到唯一可用的原始图集页')
    return atlases[int(path_id)]


def read_atlas(appearance, key, *, roots=None, dependency_bundle=None):
    env, root_id = _load(appearance, roots, dependency_bundle)
    file = env.assets[0]
    obj = _find(file, atlas_objects(file, root_id), key)
    if not _editable(obj.read_typetree()):
        raise UnsupportedPerformance('该图集的尺寸或纹理布局尚未支持')
    try:
        original = obj.read().image.convert('RGBA')
    except (OSError, ValueError, NotImplementedError) as exc:
        raise UnsupportedPerformance('该图集纹理内容尚无法解码') from exc
    output = BytesIO()
    original.save(output, format='PNG')
    return output.getvalue()


def _replace_pixels(tree, image):
    from PIL import Image

    pixels = bytearray()
    levels = tree.get('m_MipCount', 1)
    if type(levels) is not int or not 1 <= levels <= max(image.size).bit_length():
        raise UnsupportedPerformance('该图集存在尚未支持的缩略纹理布局')
    for index in range(levels):
        if index:
            image = image.resize((max(1, image.width // 2), max(1, image.height // 2)),
                                 Image.Resampling.BOX)
        pixels.extend(image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
    tree.update(m_TextureFormat=4, m_CompleteImageSize=len(pixels), **{'image data': bytes(pixels)})
    for key, value in (('m_IsPreProcessed', False), ('m_PlatformBlob', []),
                       ('m_StreamData', {'path': '', 'size': 0, 'offset': 0})):
        if key in tree:
            tree[key] = value


def apply_atlases(file, edits, asset_root, *, root_id):
    """Replace private atlas pixels while leaving Sprite rects and UVs intact."""
    from PIL import Image
    from private_server_art import _save

    atlases = atlas_objects(file, root_id)
    root = Path(asset_root).resolve()
    staged = []
    for edit in edits:
        if edit.get('scope') != 'appearance':
            raise UnsupportedPerformance('图集替换作用于该私有外观中引用此页的所有帧')
        obj = _find(file, atlases, edit.get('source'))
        tree = obj.read_typetree()
        if not _editable(tree):
            raise UnsupportedPerformance('该图集的尺寸或纹理布局尚未支持')
        asset = (root / edit['asset']).resolve()
        if root not in asset.parents:
            raise ValueError('图集素材路径无效')
        with Image.open(asset, formats=('PNG',)) as image:
            if image.size != (tree['m_Width'], tree['m_Height']):
                raise UnsupportedPerformance('导入图集必须保留原图尺寸和布局')
            _replace_pixels(tree, image.convert('RGBA'))
        staged.append((obj, tree))
    for obj, tree in staged:
        _save(obj, tree)


def _preview_input(body):
    from base64 import b64decode
    keys = body.get('frames')
    data = body.get('data')
    if (not isinstance(keys, list) or not 1 <= len(keys) <= 256
            or any(not isinstance(key, str) or len(key) > 512 for key in keys)
            or not isinstance(body.get('source'), str) or len(body['source']) > 512):
        raise ValueError('图集预览最多接受 256 个当前外观的帧引用')
    if not isinstance(data, str) or not 0 < len(data) <= 32 * 1024 * 1024 * 4 // 3 + 4:
        raise ValueError('图集 PNG 数据大小无效')
    return b64decode(data, validate=True), list(dict.fromkeys(keys))


def _sprite_page(sprite, file):
    """Follow the same atlas selection as UnityPy's Sprite decoder."""
    atlas = None
    if sprite.m_SpriteAtlas:
        atlas = sprite.m_SpriteAtlas.deref_parse_as_object()
    elif sprite.m_AtlasTags:
        matches = [obj for obj in file.objects.values()
                   if obj.type.name == 'SpriteAtlas' and obj.peek_name() == sprite.m_AtlasTags[0]]
        if len(matches) != 1:
            raise ValueError('无法唯一确定 SpriteAtlas')
        atlas = matches[0].read()
    if atlas:
        matches = [value for key, value in atlas.m_RenderDataMap if key == sprite.m_RenderDataKey]
        if len(matches) != 1:
            raise ValueError('图集缺少唯一的帧布局')
        layout = matches[0]
    else:
        layout = sprite.m_RD
    if layout.alphaTexture:
        raise ValueError('单独透明通道尚未支持')
    return layout.texture.deref()


def preview_frames(appearance, source, frame_keys, raw, *, dependency_bundle=None, roots=None):
    from base64 import b64encode
    from PIL import Image
    from private_server_art import _save

    env, root_id = _load(appearance, roots, dependency_bundle)
    file = env.assets[0]
    sprites = {}
    page = _find(file, atlas_objects(file, root_id, sprites=sprites), source)
    tree = page.read_typetree()
    if not _editable(tree):
        raise UnsupportedPerformance('图集无法预览')
    with Image.open(BytesIO(raw), formats=('PNG',)) as replacement:
        if replacement.size != (tree['m_Width'], tree['m_Height']) or getattr(replacement, 'n_frames', 1) != 1:
            raise ValueError('预览需要和原始图集同尺寸的静态 PNG')
        _replace_pixels(tree, replacement.convert('RGBA'))
    # The environment belongs to this request. Reuse the real Sprite decoder for
    # texture rects, packed rotations and tight meshes, without writing a bundle.
    _save(page, tree)
    file._cache.pop(page.path_id, None)
    frames, unsupported, total = {}, [], 0
    candidates = {_key(file, pid):obj for pid, obj in sprites.items()}
    for key in frame_keys:
        obj = candidates.get(key)
        if obj is None:
            unsupported.append(key)
            continue
        try:
            sprite = obj.read()
            if _sprite_page(sprite, file) is not page:
                continue
            rect = sprite.m_Rect
            if not (0 < rect.width <= _LIMIT and 0 < rect.height <= _LIMIT):
                raise ValueError('帧尺寸超限')
            from performance_scene import sprite_canvas
            image = sprite_canvas(sprite)
            image.thumbnail((768, 768))
            out = BytesIO()
            image.save(out, 'PNG')
        except (KeyError, ValueError, OSError, TypeError, AttributeError, AssertionError,
                IndexError, NotImplementedError, StopIteration):
            unsupported.append(key)
            continue
        total += out.tell()
        if total > 24 * 1024 * 1024:
            raise ValueError('此批图集预览超过 24 MiB')
        frames[key] = 'data:image/png;base64,' + b64encode(out.getvalue()).decode('ascii')
    return dict(frames=frames, unsupported=unsupported)


def preview_request(store, body):
    from performance_http import base_appearance
    from performance_scene import locate_imported
    raw, keys = _preview_input(body)
    appearance = base_appearance(store, body.get('appearance'))
    dependency = locate_imported(appearance, store.root, store.addon_root)
    return preview_frames(appearance, body['source'], keys, raw,
                          dependency_bundle=dependency['path'] if dependency else None)
