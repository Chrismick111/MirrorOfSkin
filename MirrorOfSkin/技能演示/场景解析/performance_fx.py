"""Resolve Timeline effects and isolate authored color changes in private models."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
import math
import struct
import tempfile

from performance_model import UnsupportedPerformance

_RENDERERS = {'SpriteRenderer', 'ParticleSystemRenderer', 'TrailRenderer', 'LineRenderer',
              'MeshRenderer', 'SkinnedMeshRenderer'}
_GRADIENTS = {'ColorModule': ('gradient',), 'ColorBySpeedModule': ('gradient',),
              'TrailModule': ('colorOverLifetime', 'colorOverTrail')}


def _local(objects, ref, kind=None):
    obj = objects.get(ref.get('m_PathID')) if ref and ref.get('m_FileID') == 0 else None
    if obj is None or (kind and obj.type.name != kind):
        raise UnsupportedPerformance('特效树包含外部或缺失的实体节点')
    return obj


def _identity(obj):
    return {'cab': obj.assets_file.name, 'path_id': str(obj.path_id), 'type': obj.type.name}


def _effect_tree(file, effect):
    objects = file.objects
    anchor = effect.read_typetree()
    root = effect if effect.type.name == 'GameObject' else _local(objects, anchor.get('m_GameObject'), 'GameObject')
    pending = [root]
    visited = set()
    nodes = []
    while pending:
        go = pending.pop()
        if go.path_id in visited or len(nodes) >= 256:
            raise UnsupportedPerformance('特效节点重复或超出工作台的读取上限')
        visited.add(go.path_id)
        data = go.read_typetree()
        comps = [_local(objects, entry['component']) for entry in data['m_Component']]
        trees = {comp.path_id: comp.read_typetree() for comp in comps}
        transforms = [comp for comp in comps if comp.type.name == 'Transform']
        if len(transforms) != 1:
            raise UnsupportedPerformance('特效实体缺少唯一 Transform')
        transform = transforms[0]
        for ref in reversed(trees[transform.path_id]['m_Children']):
            child = _local(objects, ref, 'Transform').read_typetree()
            pending.append(_local(objects, child.get('m_GameObject'), 'GameObject'))
        nodes.append((go, data, transform, comps, trees))
    return anchor, nodes


@lru_cache(maxsize=10000)
def _bundle_names(path, fingerprint):
    from addressable_materials import _directory_names
    try:
        return tuple(_directory_names(path))
    except (OSError, ValueError, RuntimeError, struct.error):
        return ()


class EffectMaterials:
    """Look up exactly the CAB names required by the selected effect renderers."""

    def __init__(self, root, reader, image_dir=None):
        self.root = Path(root)
        self.reader = reader
        self.image_dir = image_dir
        self.sources = None
        self.loaded = {}
        self.images = {}
        self.meshes = {}
        self.shader_forms = {}

    def shader_form(self, obj):
        key = obj.assets_file.name, obj.path_id
        if key not in self.shader_forms:
            try:
                form = obj.read_typetree().get('m_ParsedForm') or {}
            except (OSError, ValueError, RuntimeError, TypeError, KeyError):
                form = {}
            self.shader_forms[key] = form
        return self.shader_forms[key]

    def prepare(self, names):
        if self.sources is not None or not names:
            return
        from resource_catalog import bundle_files, fingerprint

        cabinets = defaultdict(set)
        for path in bundle_files(self.root) or sorted(self.root.rglob('*.bundle')):
            try:
                mark = tuple(fingerprint(path))
            except OSError:
                continue
            for name in _bundle_names(path, mark):
                cabinets[name].add(path)
        self.sources = {name: next(iter(paths)) for name, paths in cabinets.items() if len(paths) == 1}

    def object(self, file, ref):
        if not ref or not ref.get('m_PathID'):
            return None
        file_id = ref.get('m_FileID')
        if file_id == 0:
            return file.objects.get(ref['m_PathID'])
        if not 0 < file_id <= len(file.externals):
            return None
        name = file.externals[file_id - 1].name.casefold()
        local = file.environment.get_cab(name)
        if local is not None and hasattr(local, 'objects'):
            return local.objects.get(ref['m_PathID'])
        self.prepare([name])
        path = self.sources.get(name)
        if path is None:
            return None
        if name not in self.loaded:
            env = self.reader.load(str(path))
            choices = [asset for asset in env.assets if asset.name.casefold() == name]
            self.loaded[name] = choices[0] if len(choices) == 1 else None
        owner = self.loaded[name]
        if owner is not None:
            file.environment.register_cab(name, owner)
        return owner.objects.get(ref['m_PathID']) if owner else None

    def _sprite_dependencies(self, sprite):
        data = sprite.m_RD
        atlas = sprite.m_SpriteAtlas
        if atlas and atlas.file_id > 0:
            self.object(atlas.assetsfile, {'m_FileID': atlas.file_id, 'm_PathID': atlas.path_id})
        if atlas:
            data = next(value for key, value in atlas.read().m_RenderDataMap if key == sprite.m_RenderDataKey)
        for pointer in (data.texture, data.alphaTexture):
            if pointer and pointer.file_id > 0:
                self.object(pointer.assetsfile, {'m_FileID': pointer.file_id, 'm_PathID': pointer.path_id})


    def thumbnail(self, obj, *, red_mask=False, packed_coverage=False):
        if self.image_dir is None or obj.type.name not in ('Texture2D', 'Sprite'):
            return None
        key = obj.assets_file.name, obj.path_id, red_mask, packed_coverage
        if key in self.images:
            return self.images[key]
        role = ':red-mask' if red_mask else ':packed-coverage' if packed_coverage else ''
        name = 'performance-fx-' + sha256(f'{key[0]}:{key[1]}{role}'.encode()).hexdigest()[:32] + '.png'
        destination = self.image_dir / name
        temporary = None
        try:
            if not destination.is_file():
                data = obj.read()
                if obj.type.name == 'Sprite':
                    self._sprite_dependencies(data)
                image = data.image.copy()
                if max(image.size) > 8192:
                    return None
                image.thumbnail((256, 256))
                if red_mask:
                    from PIL import Image, ImageChops
                    source = image.convert('RGBA')
                    image = Image.new('RGBA', source.size, 'white')
                    image.putalpha(ImageChops.multiply(source.getchannel('R'), source.getchannel('A')))
                elif packed_coverage:
                    image = _packed_shape_coverage(image)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.tmp', delete=False) as temp:
                    temporary = Path(temp.name)
                    image.save(temp, format='PNG')
                temporary.replace(destination)
            self.images[key] = name
            return name
        except (OSError, ValueError, RuntimeError, AttributeError, NotImplementedError, StopIteration):
            self.images[key] = None
            return None
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)

    def particle_mesh(self, file, data):
        refs = [data.get(key) for key in ('m_Mesh', 'm_Mesh1', 'm_Mesh2', 'm_Mesh3')]
        refs = [ref for ref in refs if ref and ref.get('m_PathID')]
        if len(refs) != 1:
            return None
        mesh = self.object(file, refs[0])
        if mesh is None or mesh.type.name != 'Mesh':
            return None
        key = mesh.assets_file.name, mesh.path_id
        if key not in self.meshes:
            self.meshes[key] = _planar_mesh(mesh)
        return self.meshes[key]


def _planar_mesh(obj):
    """Extract bounded XY meshes with UVs for a transparent 2D projection."""
    from UnityPy.helpers.MeshHelper import MeshHandler

    try:
        data = obj.read()
        if (not data.m_VertexData or not 3 <= data.m_VertexData.m_VertexCount <= 1024
                or len(data.m_SubMeshes) != 1 or data.m_SubMeshes[0].indexCount > 3072
                or data.m_SubMeshes[0].baseVertex != 0):
            return None
        mesh = MeshHandler(data)
        mesh.process()
        points, uv = mesh.m_Vertices, mesh.m_UV0
        if not points or not uv or len(points) != len(uv):
            return None
        if (any(len(p) != 3 or not all(math.isfinite(axis) for axis in p) for p in points)
                or any(len(p) < 2 or not all(math.isfinite(axis) for axis in p[:2]) for p in uv)
                or max(p[2] for p in points) - min(p[2] for p in points) > 0.001):
            return None
        triangles, = mesh.get_triangles()
        if not triangles or any(len(row) != 3 or min(row) < 0 or max(row) >= len(points) for row in triangles):
            return None
        return dict(points=[p[:2] for p in points], uv=[p[:2] for p in uv], triangles=triangles)
    except (AssertionError, AttributeError, IndexError, OSError, RuntimeError, TypeError, ValueError):
        return None


def _forward_blends(form, properties):
    """Resolve blend operands from the transparent color pass, excluding depth passes."""
    pairs = set()
    for sub in form.get('m_SubShaders', []):
        defaults = dict((sub.get('m_Tags') or {}).get('tags') or [])
        for row in sub.get('m_Passes', []):
            state = row.get('m_State') or {}
            tags = {**defaults, **dict((state.get('m_Tags') or {}).get('tags') or [])}
            tags = {key.casefold(): value.casefold() for key, value in tags.items()}
            if tags.get('rendertype') != 'transparent' or tags.get('lightmode') not in (
                    'universalforward', 'universalforwardonly', 'srpdefaultunlit'):
                continue
            blend = state.get('rtBlend0') or {}
            def operand(key):
                term = blend.get(key) or {}
                name = term.get('name') or ''
                return properties.get(name) if name.startswith('_') else term.get('val')
            op, src, dst = (operand(key) for key in ('blendOp', 'srcBlend', 'destBlend'))
            if op == 0 and src is not None and dst is not None:
                pairs.add((src, dst))
    return next(iter(pairs)) if len(pairs) == 1 else None


def _packed_shape_coverage(image):
    """Approximate packed color coverage while leaving ordinary RGBA art intact."""
    from PIL import ImageChops
    source = image.convert('RGBA')
    red, green, blue, alpha = source.split()
    width, height = source.size
    peak = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    corners = [(x, y) for x in (0, width-1) for y in (0, height-1)]
    if (min(width, height) < 8 or min(alpha.getpixel(p) for p in corners) < 192
            or max(peak.getpixel(p) for p in corners) > 16 or peak.getextrema()[1] < 64):
        return image
    outside = [peak.getpixel((x, y)) for x in range(width) for y in (0, height-1)]
    outside.extend(peak.getpixel((x, y)) for y in range(height) for x in (0, width-1))
    if sum(value <= 16 for value in outside) < .6 * len(outside):
        return image
    source.putalpha(ImageChops.multiply(alpha, peak))
    return source


def _has_alpha_controls(colors, keywords, tex_env):
    # Both spellings are serialized Shader Graph dissolve inputs. A material
    # with an empty default slot does not opt in to coverage reconstruction.
    return ('_RemapAlpha' in colors or '_USE_DEPTHFADE_ON' in keywords
            or any(prop.casefold().replace('_', '') == 'dissolvetex'
                   and (value.get('m_Texture') or {}).get('m_PathID')
                   for prop, value in tex_env))


def _material_info(material, materials):
    tree = material.read_typetree()
    saved = tree.get('m_SavedProperties', {})
    # Unity also stores packed shader parameters here. An infinite reciprocal
    # in one optional camera-fade channel must not invalidate the whole scene.
    colors = {name: {channel: value if math.isfinite(value) else None
                     for channel, value in vector.items()}
              for name, vector in saved.get('m_Colors', [])}
    info = dict(_identity(material), name=tree.get('m_Name'), textures=[], colors=colors)
    shader = materials.object(material.assets_file, tree.get('m_Shader'))
    floats = dict(saved.get('m_Floats', []))
    form = materials.shader_form(shader) if shader else {}
    info['shader'] = dict(_identity(shader), name=form.get('m_Name') or shader.peek_name()) if shader else None
    shader_name = ((info['shader'] or {}).get('name') or '').casefold()
    keywords = set(tree.get('m_ValidKeywords') or [])
    floats_and_ints = {**floats, **dict(saved.get('m_Ints', []))}
    forward = _forward_blends(form, floats_and_ints)
    info['redMask'] = ('colormask' in shader_name or
                       ('_R_W_CONVERT' in keywords and floats_and_ints.get('_R_W_CONVERT') == 1))
    tex_env = saved.get('m_TexEnvs', [])
    has_alpha_controls = _has_alpha_controls(info['colors'], keywords, tex_env)
    info['packedCoverage'] = not info['redMask'] and forward == (5, 10) and has_alpha_controls
    info['blendFactors'] = list(forward) if forward else [floats.get('_SrcBlend'), floats.get('_DstBlend')]
    for prop, value in tex_env:
        texture = materials.object(material.assets_file, value.get('m_Texture'))
        if texture is None:
            continue
        texture_metadata = texture.read()
        info['textures'].append(dict(_identity(texture), property=prop, name=texture_metadata.m_Name,
                                     width=getattr(texture_metadata, 'm_Width', None),
                                     height=getattr(texture_metadata, 'm_Height', None),
                                     scale=value.get('m_Scale'), offset=value.get('m_Offset'),
                                     thumb=materials.thumbnail(texture)))
        if info['redMask'] and prop == '_MainTex':
            info['textures'][-1]['maskThumb'] = materials.thumbnail(texture, red_mask=True)
        elif info['packedCoverage'] and prop == '_MainTex':
            info['textures'][-1]['coverageThumb'] = materials.thumbnail(texture, packed_coverage=True)
    return info


def _number(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError('粒子参数缺失或不是有限数值')
    return value


def _particle_range(curve):
    mode = (curve or {}).get('minMaxState')
    if mode not in (0, 3):
        raise ValueError('动态粒子曲线暂未模拟')
    high = _number(curve.get('scalar'))
    return sorted((_number(curve.get('minScalar')) if mode == 3 else high, high))


def _constant(curve):
    low, high = _particle_range(curve)
    if low != high:
        raise ValueError('随机发射时间或频率暂未模拟')
    return high


def _rgba(color):
    return [_number(color[k]) for k in 'rgba']


def _ramp(gradient):
    mode = gradient.get('m_Mode')
    if mode not in (0, 1):
        raise ValueError('粒子渐变的颜色插值模式尚未支持')
    ramp = {'mode': 'linear' if mode == 0 else 'fixed'}
    for key, count, time_key, channels in [('rgb','m_NumColorKeys','ctime','rgb'),
                                           ('alpha','m_NumAlphaKeys','atime','a')]:
        n = gradient.get(count)
        if type(n) is not int or not 1 <= n <= 8:
            raise ValueError('粒子渐变键数量无效')
        stops = []
        for i in range(n):
            time = _number(gradient[f'{time_key}{i}']) / 65535
            if not 0 <= time <= 1 or (stops and time < stops[-1][0]):
                raise ValueError('粒子渐变键时间无效')
            color = gradient[f'key{i}']
            stops.append([time] + [_number(color[k]) for k in channels])
        ramp[key] = stops
    return ramp


def _basis(transform, parent):
    x,y,z,w = (transform['m_LocalRotation'][k] for k in 'xyzw')
    scale = transform['m_LocalScale']
    position = transform['m_LocalPosition']
    rotation = ((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
                (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
                (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)))
    local = [[v*scale[k] for v,k in zip(row,'xyz')] + [position[axis]]
             for row,axis in zip(rotation,'xyz')] + [[0,0,0,1]]
    if parent is None:
        return local
    return [[sum(a*b for a,b in zip(row,col)) for col in zip(*local)] for row in parent]


def _size_keys(curve):
    if curve.get('minMaxState') == 0:
        return [[0, _constant(curve), 0, 0]]
    if curve.get('minMaxState') != 1:
        raise ValueError('拉伸粒子包含随机尺寸曲线')
    multiplier = _number(curve['scalar'])
    keys = []
    for key in curve['maxCurve']['m_Curve']:
        t = _number(key['time'])
        if key.get('weightedMode',0) or not 0 <= t <= 1 or (keys and t <= keys[-1][0]):
            raise ValueError('拉伸粒子包含加权或无效尺寸键')
        keys.append([t] + [multiplier*_number(key[k]) for k in ('value','inSlope','outSlope')])
    if not 1 <= len(keys) <= 128:
        raise ValueError('拉伸粒子缺少可验证的尺寸曲线')
    return keys


def _stretch(data, renderer, matrix):
    if renderer['m_CameraVelocityScale'] or renderer['m_FreeformStretching']:
        raise ValueError('自由或镜头驱动的拉伸暂未模拟')
    if any(renderer[key][axis] for key in ('m_Pivot','m_Flip') for axis in 'xyz'):
        raise ValueError('拉伸粒子的轴心偏移或翻转暂未模拟')
    stretch = dict(lengthScale=_number(renderer['m_LengthScale']), velocityScale=_number(renderer['m_VelocityScale']))
    if min(stretch.values()) < 0:
        raise ValueError('负的拉伸系数暂未模拟')
    initial = data['InitialModule']
    speeds = _particle_range(initial['startSpeed'])
    if speeds == [0,0] or any(_particle_range(initial['gravityModifier'])):
        raise ValueError('拉伸方向无法由初始速度确认')
    for name in ('VelocityModule','ClampVelocityModule','InheritVelocityModule','ForceModule',
                 'ExternalForcesModule','NoiseModule','CollisionModule'):
        if (data.get(name) or {}).get('enabled'):
            raise ValueError('速度由动态模块决定：' + name)
    if abs(matrix[2][2]) > 1e-4 * math.hypot(matrix[0][2],matrix[1][2]) or math.hypot(matrix[0][2],matrix[1][2]) <= 1e-10:
        raise ValueError('拉伸方向超出舞台平面')
    shape = data.get('ShapeModule') or {}
    if shape.get('enabled'):
        if (shape['type'] != 4 or shape['angle'] != 0 or shape['arc']['mode'] != 0
                or shape['arc']['value'] != 360 or any(shape['m_Rotation'].values())
                or any(shape[k] for k in ('randomDirectionAmount','sphericalDirectionAmount','randomPositionAmount'))
                or shape.get('m_Texture',{}).get('m_PathID')):
            raise ValueError('发射形状含未还原的方向或采样规则')
        radius = _number(shape['radius']['value'])
        inner = 1 - _number(shape['radiusThickness'])
        if radius < 0 or not 0 <= inner <= 1:
            raise ValueError('无效的发射半径')
        stretch['disc'] = {axis:[row[j]*radius*_number(shape['m_Scale'][axis]) for row in matrix[:2]]
                           for j,axis in enumerate('xy')}
        stretch['disc']['inner'] = inner
    size = data.get('SizeModule') or {}
    if size.get('enabled'):
        x = _size_keys(size['curve'])
        stretch['sizeOverLife'] = dict(x=x, y=_size_keys(size['y']) if size.get('separateAxes') else x)
    return stretch


def _particle_sprite(data, file, materials, *, red_mask=False, packed_coverage=False):
    """Use the authored sprite when the particle sheet selects one static frame."""
    module = data.get('UVModule') or {}
    sprites = module.get('sprites') or []
    if not module.get('enabled') or module.get('mode') != 1 or len(sprites) != 1:
        return None
    sprite = materials.object(file, sprites[0].get('sprite'))
    if sprite is not None and sprite.type.name == 'Sprite':
        thumb = materials.thumbnail(sprite, red_mask=red_mask, packed_coverage=packed_coverage)
        if thumb:
            return thumb
    return None


def _billboard(data, renderer, matrix, *, sprite=None):
    stretched = renderer['renderMode'] == 1
    mesh = renderer.get('mesh') if renderer['renderMode'] == 4 else None
    if renderer['renderMode'] not in (0,1) and not mesh:
        raise ValueError('网格或其他粒子渲染模式未合成')
    slots = renderer['materialSlots']
    if len(slots) != 1:
        raise ValueError('粒子包含多个材质')
    mat = slots[0]
    textures = {t['property']: t for t in mat.get('textures', []) if t.get('thumb')}
    order = (('_Color_Tex', '_BaseMap', '_BaseColorMap', '_MainTex') if stretched
             else ('_BaseMap', '_MainTex', '_BaseColorMap', '_Color_Tex'))
    texture = {'thumb': sprite} if sprite else next((textures[k] for k in (*order, 'Tex_Main') if k in textures), None)
    if mat.get('redMask') and not sprite:
        main = textures.get('_MainTex') or {}
        texture = {'thumb': main['maskThumb']} if main.get('maskThumb') else None
        if not texture:
            raise ValueError('遮罩材质缺少可读取的主纹理')
    graph_sample = False
    if not texture and mesh and len(textures) == 1 and mat.get('colors', {}).get('Color_Main'):
        prop, sample = next(iter(textures.items()))
        if re.fullmatch(r'_SampleTexture2D_[a-fA-F0-9]{32}_Texture_1_Texture2D', prop):
            texture, graph_sample = sample, True
    if any(key in textures for key in ('_Tex_Distortion', '_DistortionTex')) and not any(key in textures for key in order):
        raise ValueError('屏幕折射材质暂未合成')
    if not texture:
        raise ValueError('没有可确认的粒子颜色贴图')
    emission, initial = data['EmissionModule'], data['InitialModule']
    if not emission['enabled'] or not initial['enabled']:
        raise ValueError('粒子发射已禁用')
    clock = _number(data['simulationSpeed'])
    if clock <= 0 or _constant(emission['rateOverDistance']):
        raise ValueError('暂停或按位移发射的粒子暂未模拟')
    rate = _constant(emission['rateOverTime'])*clock
    duration = _number(data['lengthInSec'])/clock
    bursts = []
    for burst in emission.get('m_Bursts', []):
        cycles = burst.get('cycleCount', 1)
        if burst.get('probability', 1) != 1 or not 1 <= cycles <= 128:
            raise ValueError('不定次数或随机触发的粒子爆发暂未模拟')
        count = _particle_range(burst['countCurve'])
        for cycle in range(cycles):
            time = (_number(burst['time']) + cycle*_number(burst.get('repeatInterval', 0)))/clock
            if time <= duration:
                bursts.append(dict(time=time, count=count))
    color = initial['startColor']
    mode = color.get('minMaxState')
    optional_fields = {}
    if mesh:
        optional_fields['mesh'] = mesh
        alignment = renderer.get('alignment', 2)
        if alignment not in (0, 1, 2):
            raise ValueError('粒子网格朝向由视点或移动决定')
        if alignment == 2:
            optional_fields['meshBasis'] = [row[:3] for row in matrix[:2]]
        if initial.get('rotation3D'):
            optional_fields['rotationXY'] = [_particle_range(initial[f'startRotation{axis}']) for axis in 'XY']
    if stretched:
        optional_fields['stretch'] = _stretch(data, renderer, matrix)
    if mode in (0, 2):
        rgba = _rgba(color['maxColor'])
        if mode == 2:
            optional_fields['colorMin'] = _rgba(color['minColor'])
    elif mode == 1:
        rgba = [1,1,1,1]
        optional_fields['startColorRamp'] = _ramp(color['maxGradient'])
    else:
        raise ValueError('随机渐变初始颜色暂未模拟')
    tint = mat.get('colors', {}).get('_BaseColor') or mat.get('colors', {}).get('_Color')
    optional_fields['materialColor'] = _rgba(tint) if tint else [1,1,1,1]
    life = data.get('ColorModule') or {}
    gradient = life.get('gradient') or {}
    if life.get('enabled') and gradient.get('minMaxState') == 1:
        try:
            optional_fields['lifeColorRamp'] = _ramp(gradient['maxGradient'])
        except (ValueError, KeyError, TypeError):
            pass  # Kept in the unsimulated modules list below.
    scale = [math.sqrt(sum(row[i]**2 for row in matrix[:3])) for i in range(3)]
    if mesh and 'meshBasis' in optional_fields:
        optional_fields['meshScale'] = scale[:2]
    size = _particle_range(initial['startSize'])
    if initial.get('size3D'):
        height = _particle_range(initial['startSizeY'])
        if size[0] != size[1] or size[0] == 0 or height[0] != height[1]:
            optional_fields['sizeY'] = height
        else:
            scale[1] *= height[0]/size[0]
    active_modules = sorted(k for k,v in data.items() if k.endswith('Module') and isinstance(v,dict)
                            and v.get('enabled') and k not in ('InitialModule','EmissionModule'))
    if 'lifeColorRamp' in optional_fields:
        active_modules.remove('ColorModule')
    if sprite and 'UVModule' in active_modules:
        active_modules.remove('UVModule')
    if stretched:
        active_modules = [k for k in active_modules if k not in ('SizeModule','ShapeModule')]
    limitations = ['仅预览主颜色贴图，着色器与材质坐标使用近似效果']
    if mesh:
        limitations.append('预览原始网格的平面投影')
    if graph_sample:
        limitations.append('使用材质唯一的图形贴图采样，游戏着色使用近似效果')
    if mat.get('redMask'):
        limitations.append('按主遮罩红色通道近似透明度，溶解与描边尚未合成')
    if mat.get('packedCoverage'):
        limitations.append('按着色器透明通道和主贴图覆盖范围近似预览')
    if active_modules:
        limitations.append('未模拟粒子模块 ' + ', '.join(active_modules))
    if data.get('ringBufferMode') or data.get('prewarm') or initial.get('rotation3D'):
        limitations.append('预热、环形缓冲或三维朝向使用平面近似')
    blend = 'add' if mat.get('blendFactors',[None,None])[1] == 1 else 'alpha'
    position = [matrix[i][3] for i in range(2)]
    if stretched and (data.get('ShapeModule') or {}).get('enabled'):
        origin = data['ShapeModule']['m_Position']
        position = [v + sum(matrix[i][j]*_number(origin[k]) for j,k in enumerate('xyz')) for i,v in enumerate(position)]
    return dict(texture=texture.get('maskThumb') or texture.get('coverageThumb') or texture['thumb'],
                duration=duration, looping=bool(data.get('looping')),
                delay=_constant(data['startDelay'])/clock, rate=rate, bursts=bursts,
                lifetime=[v/clock for v in _particle_range(initial['startLifetime'])],
                speed=[v*clock for v in _particle_range(initial['startSpeed'])], size=size,
                rotation=_particle_range(initial['startRotation']), color=rgba, blend=blend,
                position=position, scale=scale[:2],
                direction=[matrix[i][2]/scale[2] if scale[2] else 0 for i in range(2)],
                angle=math.atan2(matrix[1][0],matrix[0][0]), maxParticles=initial['maxNumParticles'],
                sortingOrder=renderer.get('sortingOrder',0), limitations=limitations, **optional_fields)


def components(file, effect, materials):
    """Return actual nodes and render assets without implying shader playback."""
    anchor, nodes = _effect_tree(file, effect)
    external_names = set()
    for _, _, _, comps, trees in nodes:
        for comp in comps:
            for ref in trees[comp.path_id].get('m_Materials', []):
                index = ref.get('m_FileID')
                if 0 < index <= len(file.externals):
                    external_names.add(file.externals[index - 1].name)
    materials.prepare(external_names)
    output = []
    matrices = {}
    enabled = {}
    emitters, skipped = [], []
    for go, tree, transform, comps, trees in nodes:
        trans = trees[transform.path_id]
        parent_id = trans['m_Father']['m_PathID']
        matrix = matrices[transform.path_id] = _basis(trans, matrices.get(parent_id))
        # The director explicitly activates the root on this Timeline event.
        enabled[transform.path_id] = parent_id not in matrices or (enabled[parent_id] and tree.get('m_IsActive', 1))
        rows = []
        for comp in comps:
            kind, data = comp.type.name, trees[comp.path_id]
            row = dict(_identity(comp))
            if kind in _RENDERERS:
                row['enabled'] = bool(data.get('m_Enabled', 1))
                row['materialSlots'] = []
                for ref in data.get('m_Materials', []):
                    obj = materials.object(file, ref)
                    row['materialSlots'].append(_material_info(obj, materials) if obj and obj.type.name == 'Material'
                                                else {'file_id': ref['m_FileID'], 'path_id': str(ref['m_PathID'])})
                if kind == 'SpriteRenderer':
                    sprite = materials.object(file, data.get('m_Sprite'))
                    row['sprite'] = (dict(_identity(sprite), name=sprite.peek_name(), thumb=materials.thumbnail(sprite))
                                     if sprite else None)
                    row['color'] = data.get('m_Color')
                if kind == 'ParticleSystemRenderer':
                    row['renderMode'] = data.get('m_RenderMode')
                    row['alignment'] = data.get('m_RenderAlignment', 2)
                    row['sortingOrder'] = data.get('m_SortingOrder',0)
                    if row['renderMode'] == 4:
                        row['mesh'] = materials.particle_mesh(file, data)
                    if row['renderMode'] == 1:
                        for prop in ('m_CameraVelocityScale','m_VelocityScale','m_LengthScale','m_FreeformStretching','m_Pivot','m_Flip'):
                            row[prop] = data.get(prop)
                if kind in ('TrailRenderer', 'LineRenderer'):
                    row['curve'] = data.get('m_Parameters')
            if kind == 'ParticleSystem':
                selected = ('InitialModule', 'EmissionModule', 'ColorModule', 'TrailModule', 'UVModule', 'ShapeModule')
                row['length'] = data.get('lengthInSec')
                row['modules'] = {key: data.get(key) for key in selected}
            rows.append(row)
        system = next((c for c in comps if c.type.name == 'ParticleSystem'), None)
        renderer = next((r for r in rows if r['type'] == 'ParticleSystemRenderer' and r['enabled']), None)
        if system and renderer and enabled[transform.path_id]:
            try:
                data = trees[system.path_id]
                slots = renderer['materialSlots']
                red_mask = len(slots) == 1 and slots[0].get('redMask', False)
                coverage = len(slots) == 1 and slots[0].get('packedCoverage', False)
                emitter = _billboard(data, renderer, matrix,
                                     sprite=_particle_sprite(data, file, materials, red_mask=red_mask,
                                                             packed_coverage=coverage))
                emitters.append(dict(emitter, name=tree['m_Name'], path_id=str(system.path_id)))
            except (ValueError, KeyError, TypeError, OverflowError) as exc:
                skipped.append(dict(name=tree['m_Name'], reason=str(exc)))
        for row in rows:
            row.pop('mesh', None)
        output.append(dict(_identity(go), name=tree['m_Name'], active=bool(tree.get('m_IsActive', 1)),
                           position=trans['m_LocalPosition'], scale=trans['m_LocalScale'],
                           rotation=trans['m_LocalRotation'],
                           parentTransform=str(trans['m_Father']['m_PathID']), components=rows))
    return dict(root=_identity(nodes[0][0]), name=nodes[0][1]['m_Name'], nodes=output,
                controller={k: anchor.get(k) for k in ('CurEffectType', 'disabletime', '_offset', 'FixedPos',
                                                       'isWorldPos', '_effectPositionType', '_isPosUpdate')},
                composited=False, emitters=emitters, skippedEmitters=skipped)


def _color(row, rgb):
    if not isinstance(row, dict) or not all(type(row.get(key)) in (int, float) for key in 'rgba'):
        return False
    brightness = max(row['r'], row['g'], row['b'])
    row.update({key: value * brightness for key, value in zip('rgb', rgb)})
    return True


def _gradient(row, rgb):
    if not isinstance(row, dict):
        return False
    changed = False
    for key, item in row.items():
        if key in ('minColor', 'maxColor') or re.fullmatch(r'key[0-7]', key):
            changed |= _color(item, rgb)
        elif key in ('minGradient', 'maxGradient'):
            changed |= _gradient(item, rgb)
    return changed


def _tint(kind, data, rgb):
    if kind == 'SpriteRenderer':
        return _color(data.get('m_Color'), rgb)
    if kind == 'ParticleSystem':
        changed = _gradient((data.get('InitialModule') or {}).get('startColor'), rgb)
        for key, fields in _GRADIENTS.items():
            module = data.get(key) or {}
            if module.get('enabled'):
                for field in fields:
                    changed |= _gradient(module.get(field), rgb)
        return changed
    if kind in ('TrailRenderer', 'LineRenderer'):
        return _gradient((data.get('m_Parameters') or {}).get('colorGradient'), rgb)
    return False


def apply_colors(file, skills, edits):
    """Clone edited effect entities and redirect only their verified Timeline slot."""
    from frame_pack_model import _copy_object
    from performance_event_model import _belongs, _selection
    from private_server_art import _save
    from skin_assets import _dicts

    objects = file.objects
    events = {(e['source']['track_id'], e['source'].get('clip_index'), e['source'].get('asset_id')):
              e.get('effectReference') for skill in skills for e in skill['events'] if e['track'] == 'effect'}
    uses = Counter((r['director']['path_id'], r['name']) for r in events.values() if r and r.get('director'))
    pending = {}
    for edit in edits:
        source = edit.get('source') or {}
        value = edit.get('color')
        if (edit.get('track') != 'effect' or not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value)
                or source.get('cab') != file.name or source.get('track_file_id') != 0 or source.get('asset_file_id') != 0):
            raise UnsupportedPerformance('特效颜色缺少可验证的本地片段')
        event, _, _ = _selection(skills, edit, source)
        ref = event.get('effectReference') or {}
        director, target = ref.get('director'), ref.get('target')
        if not director or not target or any(item.get('cab') != file.name for item in (director, target)):
            raise UnsupportedPerformance('特效没有可编辑的本地导演绑定')
        key = director['path_id'], ref.get('name')
        if uses[key] != 1:
            raise UnsupportedPerformance('多个特效片段共用同一导演绑定')
        timeline = _local(objects, {'m_FileID': 0, 'm_PathID': int(source['path_id'])}, 'MonoBehaviour')
        track_id = int(source['track_id'])
        if not _belongs(objects, timeline, track_id):
            raise UnsupportedPerformance('特效片段不在所选时间线')
        clips = objects[track_id].read_typetree().get('m_Clips', [])
        index = source['clip_index']
        playable = _local(objects, clips[index]['m_Asset'], 'MonoBehaviour')
        if (str(playable.path_id) != source['asset_id'] or
                (playable.read_typetree().get('exposedReference') or {}).get('exposedName') != key[1]):
            raise UnsupportedPerformance('特效片段的导演绑定已变化')
        pending[key] = int(target['path_id']), tuple(int(value[i:i+2], 16)/255 for i in (1, 3, 5))

    ids = (i for i in range(10**10, 10**10 + 10**7) if i not in objects)
    directors = {}
    updated = []
    for (director_id, slot), (anchor_id, rgb) in pending.items():
        if director_id not in directors:
            obj = _local(objects, {'m_FileID': 0, 'm_PathID': int(director_id)}, 'PlayableDirector')
            directors[director_id] = obj, obj.read_typetree()
        _, director = directors[director_id]
        pointers = [ptr for key, ptr in director['m_ExposedReferences']['m_References'] if key == slot]
        if len(pointers) != 1 or _local(objects, pointers[0]).path_id != anchor_id:
            raise UnsupportedPerformance('特效导演绑定已变化')
        effect = objects[anchor_id]
        _, nodes = _effect_tree(file, effect)
        _, root_data, root_transform, _, root_trees = nodes[0]
        if root_data.get('m_IsActive', 1):
            raise UnsupportedPerformance('特效节点在原始场景中已启用，无法隔离副本的启动时机')
        parent = _local(objects, root_trees[root_transform.path_id]['m_Father'], 'Transform')
        parent_tree = parent.read_typetree()
        owned = {}
        changed = 0
        for go, data, _, comps, trees in nodes:
            owned[go.path_id] = go, data
            for comp in comps:
                tree = trees[comp.path_id]
                owned[comp.path_id] = comp, tree
                changed += int(_tint(comp.type.name, tree, rgb))
        if anchor_id not in owned or not changed:
            raise UnsupportedPerformance('特效实体没有可确认的粒子、拖尾或 Sprite 颜色字段')
        mapped = {pid: next(ids) for pid in owned}
        root_data['m_Name'] += f'_MOS{mapped[root_transform.path_id]}'
        for pid, (component, tree) in owned.items():
            for ptr in _dicts(tree):
                if ptr.get('m_FileID') == 0 and ptr.get('m_PathID') in mapped:
                    ptr['m_PathID'] = mapped[ptr['m_PathID']]
            _copy_object(objects, component, tree, iter((mapped[pid],)))
        parent_tree['m_Children'].append({'m_FileID': 0, 'm_PathID': mapped[root_transform.path_id]})
        _save(parent, parent_tree)
        pointers[0]['m_PathID'] = mapped[anchor_id]
        updated.append({'slot': slot, 'source': str(anchor_id), 'private': str(mapped[anchor_id]), 'tinted': changed})
    for obj, tree in directors.values():
        _save(obj, tree)
    return updated
