"""Preserve a donor's body orientation when merging sprite animation rigs."""
import math
import struct
import zlib

from PIL import Image
from UnityPy.export.SpriteHelper import SpriteSettings, get_image


def local_id(ref):
    if ref['m_FileID']:
        raise ValueError('无法验证外部引用的外观朝向')
    return ref['m_PathID']


def body_rig(prefab):
    """Return the Animator-relative body path, X parity and all ancestor paths."""
    animator = local_id(prefab.app['_anim'])
    renderer = prefab.tree(local_id(prefab.app['sprenderer_charactermotion']))
    game_object = local_id(renderer['m_GameObject'])
    chain = []
    sign = -1 if renderer['m_FlipX'] else 1
    transforms = []
    while True:
        go = prefab.tree(game_object)
        comps = [local_id(c['component']) for c in go['m_Component']]
        if animator in comps:
            break
        transform = prefab.tree(next(c for c in comps if prefab.objects[c].type.name == 'Transform'))
        chain.append(go['m_Name'])
        transforms.append(transform)
        father = local_id(transform['m_Father'])
        if not father:
            raise ValueError('主体渲染器不在其 Animator 的层级内')
        game_object = local_id(prefab.tree(father)['m_GameObject'])
    chain.reverse()
    paths = tuple(zlib.crc32('/'.join(chain[:i+1]).encode()) for i in range(len(chain)))
    for transform in transforms:
        scale, rotation = transform['m_LocalScale'], transform['m_LocalRotation']
        if not math.isfinite(scale['x']) or not scale['x'] or any(rotation[k] for k in 'xyz'):
            raise ValueError('无法安全合并包含旋转或退化缩放的主体渲染器')
        if scale['x'] < 0:
            sign = -sign
    if not paths:
        raise ValueError('主体渲染器与 Animator 无独立层级')
    return paths[-1], sign, paths


def body_rig_scale(prefab):
    """Return (sx, sy): product of local scales from the prefab root down to the body renderer."""
    renderer = prefab.tree(local_id(prefab.app['sprenderer_charactermotion']))
    game_object = local_id(renderer['m_GameObject'])
    sx = sy = 1.0
    for _ in range(64):
        go = prefab.tree(game_object)
        comps = [local_id(c['component']) for c in go['m_Component']]
        transform = prefab.tree(next(c for c in comps if prefab.objects[c].type.name == 'Transform'))
        scale = transform['m_LocalScale']
        if (not math.isfinite(scale['x']) or not math.isfinite(scale['y'])
                or not scale['x'] or not scale['y']):
            raise ValueError('无法安全合并包含退化缩放的主体渲染器')
        sx *= scale['x']
        sy *= scale['y']
        father = local_id(transform['m_Father'])
        if not father:
            return sx, sy
        game_object = local_id(prefab.tree(father)['m_GameObject'])
    raise ValueError('主体渲染器层级过深')


def body_scale_ratio(donor, target):
    """Local-unit multiplier (x, y) preserving a donor frame's world size on the target rig.

    Sprite vertices and offsets live in the body renderer's local space, so a donor
    rendered under a target Animator must be scaled by donor chain scale / target
    chain scale to keep the same on-screen size (for example an imported MOD
    prefab authored at scale 1.1 borrowed onto a stock 0.5 player body).
    """
    values = (*donor, *target)
    if not all(math.isfinite(value) and value for value in values):
        raise ValueError('来源或目标外观身体缩放无效')
    rx = abs(donor[0] / target[0])
    ry = abs(donor[1] / target[1])
    if not (0.01 < rx < 100 and 0.01 < ry < 100):
        raise ValueError('来源与目标外观身体缩放比例超出范围')
    return rx, ry


def scale_sprite(tree, rx, ry):
    """Scale a Sprite typetree's local mesh and pivot geometry; texture data is untouched."""
    if not (math.isfinite(rx) and math.isfinite(ry) and rx > 0 and ry > 0):
        raise ValueError('精灵缩放无效')
    if rx == 1 and ry == 1:
        return tree
    rd = tree['m_RD']
    if tree.get('m_Bones') or rd.get('m_Bindpose'):
        raise ValueError('不能安全缩放带骨骼权重的精灵：' + str(tree.get('m_Name')))
    vertex = rd['m_VertexData']
    count = vertex['m_VertexCount']
    raw = bytearray(vertex['m_DataSize'])
    channels = vertex['m_Channels']
    if not count or len(channels) < 1 or channels[0].get('dimension') != 3 or channels[0].get('format') != 0:
        raise ValueError('无法识别主体精灵顶点布局：' + str(tree.get('m_Name')))
    position = channels[0]
    sizes = {0: 4, 1: 2, 2: 1, 3: 1, 4: 2, 5: 2, 6: 1, 7: 1, 8: 2, 9: 2, 10: 4, 11: 4}
    streams = sorted({channel['stream'] for channel in channels if channel.get('dimension')})
    stride = {}
    for stream in streams:
        end = 0
        for channel in channels:
            if not channel.get('dimension') or channel.get('stream') != stream:
                continue
            size = sizes.get(channel.get('format'))
            if size is None:
                raise ValueError('无法识别主体精灵顶点格式：' + str(tree.get('m_Name')))
            end = max(end, channel['offset'] + channel['dimension'] * size)
        stride[stream] = end
    start = {}
    cursor = 0
    for stream in streams:
        start[stream] = cursor
        cursor = (cursor + count * stride[stream] + 15) // 16 * 16
    base = start[position['stream']] + position['offset']
    step = stride[position['stream']]
    if base + (count - 1) * step + 12 > len(raw):
        raise ValueError('主体精灵顶点数据长度不符：' + str(tree.get('m_Name')))
    for index in range(count):
        offset = base + index * step
        x, y, z = struct.unpack_from('<3f', raw, offset)
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError('主体精灵顶点无效：' + str(tree.get('m_Name')))
        struct.pack_into('<3f', raw, offset, x * rx, y * ry, z)
    vertex['m_DataSize'] = bytes(raw)
    ppu = tree.get('m_PixelsToUnits')
    if not isinstance(ppu, (int, float)) or not math.isfinite(ppu) or ppu <= 0:
        raise ValueError('主体精灵像素比例无效：' + str(tree.get('m_Name')))
    tree['m_PixelsToUnits'] = ppu / math.sqrt(rx * ry)
    uv = rd.get('uvTransform')
    if isinstance(uv, dict) and 'x' in uv and 'z' in uv:
        uv['x'] = uv['x'] / rx
        uv['z'] = uv['z'] / ry
    for mesh in rd.get('m_SubMeshes') or []:
        aabb = mesh.get('localAABB')
        if not isinstance(aabb, dict):
            continue
        center, extent = aabb.get('m_Center'), aabb.get('m_Extent')
        if isinstance(center, dict) and 'x' in center and 'y' in center:
            center['x'] = center['x'] * rx
            center['y'] = center['y'] * ry
        if isinstance(extent, dict) and 'x' in extent and 'y' in extent:
            extent['x'] = abs(extent['x'] * rx)
            extent['y'] = abs(extent['y'] * ry)
    for shape in tree.get('m_PhysicsShape') or []:
        if not isinstance(shape, list):
            continue
        for point in shape:
            if isinstance(point, dict) and 'x' in point and 'y' in point:
                point['x'] = point['x'] * rx
                point['y'] = point['y'] * ry
    return tree


_SAFE_BODY_ROTATION_ATTRS = frozenset((2, 4))  # m_LocalRotation, localEulerAnglesRaw
_SAFE_BODY_RENDERER_ATTRS = frozenset(zlib.crc32(name) for name in (
    b'm_Enabled',
    b'm_Color.r', b'm_Color.g', b'm_Color.b', b'm_Color.a',
    b'm_Size.x', b'm_Size.y',
    b'm_SortingOrder', b'm_SortingLayerID',
))


def _has_unsafe_body_curve(bindings, body, ancestors):
    """Return True if a non-PPtr curve can alter body or ancestor X-flip parity."""
    for b in bindings:
        if b['isPPtrCurve']:
            continue
        path, type_id, attr = b['path'], b['typeID'], b['attribute']
        if path == body and type_id == 212 and attr not in _SAFE_BODY_RENDERER_ATTRS:
            return True
        if path in ancestors and type_id == 4 and attr != 1:
            if not (path == body and attr in _SAFE_BODY_ROTATION_ATTRS):
                return True
    return False


def body_mapping_indices(clip, body, ancestors):
    """Resolve streamed discrete channels to their individual Sprite mappings."""
    bindings = clip['m_ClipBindingConstant']['genericBindings']
    discrete = [b for b in bindings if b['isPPtrCurve'] or b.get('isIntCurve')]
    lanes = [i for i, b in enumerate(discrete) if b['typeID'] == 212 and b['path'] == body and b['isPPtrCurve']]
    if not lanes:
        return ()
    if (len(lanes) != 1 or clip['m_PPtrCurves']
            or _has_unsafe_body_curve(bindings, body, ancestors)):
        raise ValueError('无法安全合并带独立朝向曲线的主体轨道：' + clip['m_Name'])
    mapping = clip['m_ClipBindingConstant']['pptrCurveMapping']
    streamed = clip['m_MuscleClip']['m_Clip']['data']['m_StreamedClip']
    old_layout = 'discreteCurveCount' not in streamed
    if old_layout:
        # Older clip payload: curve indices address genericBindings directly.
        if streamed.get('curveCount') != len(bindings):
            raise ValueError('无法识别主体精灵曲线布局：' + clip['m_Name'])
        discrete_slots = [i for i, b in enumerate(bindings)
                          if b['isPPtrCurve'] or b.get('isIntCurve')]
        if len(discrete_slots) != len(discrete):
            raise ValueError('无法识别主体精灵曲线布局：' + clip['m_Name'])
        lane_of = {index: lane for lane, index in enumerate(discrete_slots)}
    else:
        if streamed.get('discreteCurveCount') != len(discrete):
            raise ValueError('无法识别主体精灵曲线布局：' + clip['m_Name'])
        start = streamed['curveCount']
    words = streamed['data']
    groups = [set() for _ in discrete]
    offset = 0
    while offset < len(words):
        if offset + 2 > len(words):
            raise ValueError('精灵曲线帧不完整')
        count = words[offset + 1]
        offset += 2
        if offset + 5 * count > len(words):
            raise ValueError('精灵曲线关键帧不完整')
        for key in range(offset, offset + 5 * count, 5):
            if old_layout:
                lane = lane_of.get(words[key])
            else:
                lane = words[key] - start
                if not 0 <= lane < len(discrete):
                    lane = None
            if lane is not None and discrete[lane]['isPPtrCurve']:
                value, = struct.unpack('<f', struct.pack('<I', words[key + 4]))
                if not math.isfinite(value) or value != int(value) or not 0 <= value < len(mapping):
                    raise ValueError('精灵曲线映射越界')
                groups[lane].add(int(value))
        offset += 5 * count
    selected = groups[lanes[0]]
    if not selected or any(selected & rows for i, rows in enumerate(groups) if i != lanes[0]):
        raise ValueError('主体与其他渲染轨道共用精灵映射：' + clip['m_Name'])
    return sorted(selected)


def body_sprite_indices(clip, body):
    """Mapping indices referenced by the body sprite lane, tolerating extra non-sprite curves."""
    bindings = clip['m_ClipBindingConstant']['genericBindings']
    discrete = [b for b in bindings if b['isPPtrCurve'] or b.get('isIntCurve')]
    lanes = [i for i, b in enumerate(discrete)
             if b['typeID'] == 212 and b['path'] == body and b['isPPtrCurve']]
    if len(lanes) != 1 or clip['m_PPtrCurves']:
        raise ValueError('主体精灵轨道不唯一：' + clip['m_Name'])
    mapping = clip['m_ClipBindingConstant']['pptrCurveMapping']
    streamed = clip['m_MuscleClip']['m_Clip']['data']['m_StreamedClip']
    old_layout = 'discreteCurveCount' not in streamed
    if old_layout:
        if streamed.get('curveCount') != len(bindings):
            raise ValueError('无法识别主体精灵曲线布局：' + clip['m_Name'])
        discrete_slots = [i for i, b in enumerate(bindings)
                          if b['isPPtrCurve'] or b.get('isIntCurve')]
        if len(discrete_slots) != len(discrete):
            raise ValueError('无法识别主体精灵曲线布局：' + clip['m_Name'])
        lane_of = {index: lane for lane, index in enumerate(discrete_slots)}
    else:
        if streamed.get('discreteCurveCount') != len(discrete):
            raise ValueError('无法识别主体精灵曲线布局：' + clip['m_Name'])
        start = streamed['curveCount']
    words = streamed['data']
    groups = [set() for _ in discrete]
    offset = 0
    while offset < len(words):
        if offset + 2 > len(words):
            raise ValueError('精灵曲线帧不完整')
        count = words[offset + 1]
        offset += 2
        if offset + 5 * count > len(words):
            raise ValueError('精灵曲线关键帧不完整')
        for key in range(offset, offset + 5 * count, 5):
            if old_layout:
                lane = lane_of.get(words[key])
            else:
                lane = words[key] - start
                if not 0 <= lane < len(discrete):
                    lane = None
            if lane is not None and discrete[lane]['isPPtrCurve']:
                value, = struct.unpack('<f', struct.pack('<I', words[key + 4]))
                if not math.isfinite(value) or value != int(value) or not 0 <= value < len(mapping):
                    raise ValueError('精灵曲线映射越界')
                groups[lane].add(int(value))
        offset += 5 * count
    selected = groups[lanes[0]]
    if not selected or any(selected & rows for i, rows in enumerate(groups) if i != lanes[0]):
        raise ValueError('主体与其他渲染轨道共用精灵映射：' + clip['m_Name'])
    return sorted(selected)


def mirror_sprite(prefab, obj):
    """Return a detached mirrored Sprite and a new texture's type/tree."""
    sprite = obj.read_typetree()
    if sprite['m_Bones'] or sprite['m_RD']['m_Bindpose']:
        raise ValueError('不能安全镜像带骨骼权重的精灵：' + sprite['m_Name'])
    rd = sprite['m_RD']
    atlas = local_id(sprite['m_SpriteAtlas'])
    atlas_rd = rd
    if atlas:
        rows = prefab.tree(atlas)['m_RenderDataMap']
        atlas_rd = next((v for k, v in rows if k == sprite['m_RenderDataKey']), None)
        if not atlas_rd:
            raise ValueError('找不到精灵所在图集：' + sprite['m_Name'])
    if atlas_rd.get('secondaryTextures'):
        raise ValueError('不能安全镜像含多通道纹理的精灵：' + sprite['m_Name'])
    texture = prefab.objects[local_id(atlas_rd['texture'])]
    texture_tree = texture.read_typetree()
    parsed = obj.read()
    texture_ref = texture.read()
    # SpriteHelper caches the source RGBA atlas. Crop its actual render rect,
    # undo atlas packing and mirror artwork once around the reflected pivot.
    from UnityPy.classes import PPtr
    ptr = lambda p: PPtr(m_FileID=p['m_FileID'],m_PathID=p['m_PathID'],assetsfile=obj.assets_file)
    alpha = atlas_rd['alphaTexture']
    source = get_image(parsed, ptr(atlas_rd['texture']), ptr(alpha) if local_id(alpha) else None)
    rect = atlas_rd['textureRect']
    raw_x, raw_y, raw_w, raw_h = (rect[k] for k in ('x', 'y', 'width', 'height'))
    values = tuple(float(v) for v in (raw_x, raw_y, raw_w, raw_h))
    if not all(math.isfinite(v) for v in values):
        raise ValueError('不能安全镜像非整数或越界图集区域：' + sprite['m_Name'])
    integral = all(v.is_integer() for v in values)
    if integral:
        # Preserve the exact legacy arithmetic for integer rects.
        x, y, width, height = raw_x, raw_y, raw_w, raw_h
        if not (0 < width <= 4096 and 0 < height <= 4096
                and 0 <= x <= source.width-width and 0 <= y <= source.height-height):
            raise ValueError('不能安全镜像非整数或越界图集区域：' + sprite['m_Name'])
        left, top = int(x), int(y)
        right, bottom = int(x + width), int(y + height)
        cw, ch = width, height
        ox = oy = 0.0
    else:
        # Unity can serialize tight-packed atlas rects with sub-pixel/fractional
        # bounds. Crop their enclosing integer pixel box (clamped to the atlas)
        # and remap every vertex through that same box, packing-rotation undo
        # and horizontal mirror. The source atlas is never modified, so
        # neighbouring packed regions stay byte-for-byte untouched.
        snap = lambda v: round(v) if abs(v - round(v)) <= 1e-6 else v
        x, y, width, height = (snap(v) for v in values)
        if not (0 < width <= 4096 and 0 < height <= 4096):
            raise ValueError('不能安全镜像非整数或越界图集区域：' + sprite['m_Name'])
        left = max(0, math.floor(x)); top = max(0, math.floor(y))
        right = min(source.width, math.ceil(x + width))
        bottom = min(source.height, math.ceil(y + height))
        if right <= left or bottom <= top or right - left > 4096 or bottom - top > 4096:
            raise ValueError('不能安全镜像非整数或越界图集区域：' + sprite['m_Name'])
        cw, ch = right - left, bottom - top
        ox, oy = x - left, y - top
    settings = SpriteSettings(atlas_rd['settingsRaw'])
    rotation = settings.packingRotation if settings.packed else 0
    modes = {1: Image.Transpose.FLIP_LEFT_RIGHT, 2: Image.Transpose.FLIP_TOP_BOTTOM,
             3: Image.Transpose.ROTATE_180}
    if rotation and rotation not in modes:
        raise ValueError('不能安全镜像未知旋转布局的精灵：' + sprite['m_Name'])
    image = source.crop((left, top, right, bottom)).convert('RGBA')
    if rotation:
        image = image.transpose(modes[rotation])
    image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    name = sprite['m_Name'] + '__MOS_mirror_x'
    # get_image() returns texture-space order (bottom row first).
    texture_ref.set_image(image.transpose(Image.Transpose.FLIP_TOP_BOTTOM), target_format=4)
    for field in ('m_Width','m_Height','m_TextureFormat','m_MipCount','m_CompleteImageSize'):
        texture_tree[field] = getattr(texture_ref, field)
    texture_tree.update(m_Name=name, m_StreamData={'offset':0,'size':0,'path':''},
                        m_MipsStripped=0, m_IsPreProcessed=False,
                        m_StreamingMipmaps=False)
    texture_tree['image data'] = texture_ref.image_data
    vertex = rd['m_VertexData']
    n = vertex['m_VertexCount']
    channels = [(i,c['stream'],c['offset'],c['format'],c['dimension'])
                for i,c in enumerate(vertex['m_Channels']) if c['dimension']]
    data = bytearray(vertex['m_DataSize'])
    uv_start = (n*12+15)//16*16
    simple = channels == [(0,0,0,0,3),(4,1,0,0,2)]
    extended = channels == [(0,0,0,0,3),(4,1,0,0,2),(12,1,8,0,4),(13,1,24,10,4)]
    stride = 8 if simple else 40 if extended else None
    if stride is None or not n or len(data) != uv_start+n*stride:
        raise ValueError('不能安全镜像未知顶点布局的精灵：' + sprite['m_Name'])
    if simple and any(data[uv_start:]):
        raise ValueError('不能安全镜像未知顶点布局的精灵：' + sprite['m_Name'])
    if extended:
        for i in range(n):
            base = uv_start + i*stride
            if struct.unpack_from('<4f', data, base+8) != (1.0, 0.0, 0.0, 0.0) \
                    or any(data[base+24:base+40]):
                raise ValueError('不能安全镜像未知顶点布局的精灵：' + sprite['m_Name'])
    uv = atlas_rd['uvTransform']
    if integral:
        px, py = uv['y'] - x, uv['w'] - y
        for i in range(n):
            vx, vy, _ = struct.unpack_from('<3f', data, i*12)
            u, v = (vx*uv['x']+px)/width, (vy*uv['z']+py)/height
            if not (-0.01 <= u <= 1.01 and -0.01 <= v <= 1.01):
                raise ValueError('镜像精灵的纹理坐标越界：' + sprite['m_Name'])
            struct.pack_into('<f', data, i*12, -vx)
            struct.pack_into('<2f', data, uv_start+i*stride, 1-u, v)
        new_uv_y, new_uv_w = width - px, py
        out_w, out_h = width, height
    else:
        hflip = rotation in (1, 3)
        vflip = rotation in (2, 3)
        for i in range(n):
            vx, vy, _ = struct.unpack_from('<3f', data, i*12)
            u = (vx*uv['x'] + uv['y'] - x) / width
            v = (vy*uv['z'] + uv['w'] - y) / height
            if not (-0.01 <= u <= 1.01 and -0.01 <= v <= 1.01):
                raise ValueError('镜像精灵的纹理坐标越界：' + sprite['m_Name'])
            xu = (cw - ox - width + u*width) if hflip else (ox + u*width)
            yu = (ch - oy - height + v*height) if vflip else (oy + v*height)
            struct.pack_into('<f', data, i*12, -vx)
            struct.pack_into('<2f', data, uv_start+i*stride, (cw - xu) / cw, yu / ch)
        new_uv_y = (2*x + width - left - uv['y']) if hflip else (cw + left - uv['y'])
        new_uv_w = (uv['w'] - y + ch - oy - height) if vflip else (uv['w'] - top)
        out_w, out_h = float(cw), float(ch)
    vertex['m_DataSize'] = bytes(data)
    indices = rd['m_IndexBuffer']
    for mesh in rd['m_SubMeshes']:
        start, count = mesh['firstByte'], mesh['indexCount']
        if mesh['topology'] or count%3 or start%2 or start+count*2>len(indices):
            raise ValueError('不能安全镜像未知三角形布局：' + sprite['m_Name'])
        for i in range(start,start+count*2,6):
            indices[i+2:i+6] = indices[i+4:i+6] + indices[i+2:i+4]
        mesh['localAABB']['m_Center']['x'] *= -1
    zero = {'m_FileID':0, 'm_PathID':0}
    rd.update(texture=zero.copy(), alphaTexture=zero.copy(), settingsRaw=rd['settingsRaw'] & ~61,
              textureRect=dict(x=0.,y=0.,width=out_w,height=out_h), textureRectOffset={'x':0., 'y':0.},
              atlasRectOffset={'x':-1.,'y':-1.}, downscaleMultiplier=1.,
              uvTransform=dict(x=uv['x'],y=new_uv_y,z=uv['z'],w=new_uv_w))
    sprite.update(m_Name=name, m_AtlasTags=[], m_SpriteAtlas=zero)
    sprite['m_Pivot']['x'] = 1 - sprite['m_Pivot']['x']
    sprite['m_Offset']['x'] *= -1
    border = sprite['m_Border']
    border['x'], border['z'] = border['z'], border['x']
    for shape in sprite['m_PhysicsShape']:
        shape.reverse()
        for point in shape:
            point['x'] *= -1
    return sprite, texture, texture_tree
