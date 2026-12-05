"""Export and reimport original sprite crops using their exact source IDs."""
from base64 import b64decode, b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import stat
from zipfile import BadZipFile, ZIP_STORED, ZipFile

from PIL import Image


MAX_BATCH = 32 * 1024 * 1024
MAX_REQUEST = (MAX_BATCH + 2) // 3 * 4 + 2 * 1024 * 1024
MAX_FRAME = 16 * 1024 * 1024
MAX_COUNT = 1024
MANIFEST = 'mos-frames.json'


def _frames(scene, skill_id):
    selected = [skill for skill in scene['skills'] if skill['id'] == skill_id]
    if len(selected) != 1:
        raise ValueError('请选择已读取的技能和条件分支')
    result = {}
    for frame in selected[0]['frames']:
        source = frame.get('key')
        if not source or not frame.get('thumb'):
            continue
        if source != f"{frame['cab']}:{frame['path_id']}":
            raise ValueError('技能帧缺少准确的资源来源')
        name = 'frame-' + sha256(source.encode('utf8')).hexdigest() + '.png'
        previous = result.setdefault(name, frame)
        if previous['key'] != source:
            raise ValueError('技能帧编号重复')
    if not result:
        raise ValueError('当前技能没有可导出的原始 PNG 帧')
    if len(result) > MAX_COUNT:
        raise ValueError('当前技能可导出的独立素材数量超出范围')
    return result


def _original(root, frame):
    name = frame['thumb']
    if not re.fullmatch(r'performance-[0-9a-f]{32}\.png', name):
        raise ValueError('原始帧资源标识无效')
    path = root / name
    if path.resolve() != path or not path.is_file() or path.stat().st_size > MAX_FRAME:
        raise ValueError('原始帧资源不可用')
    return path.read_bytes()


def export_frames(scene, skill_id, thumbnail_root):
    frames = _frames(scene, skill_id)
    root = Path(thumbnail_root).resolve()
    output = BytesIO()
    manifest = {'schema': 1, 'appearance': scene['appearance'], 'skill': skill_id, 'frames': {}}
    with ZipFile(output, 'w', compression=ZIP_STORED) as archive:
        for name, frame in frames.items():
            raw = _original(root, frame)
            if output.tell() + len(raw) > MAX_BATCH:
                raise ValueError('原图超出单次导出上限，请改用单帧下载')
            archive.writestr(name, raw)
            manifest['frames'][name] = {'source': frame['key'], 'name': frame.get('name'),
                                        'size': frame.get('size'), 'pivot': frame.get('pivot')}
        archive.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False).encode('utf8'))
    if output.tell() > MAX_BATCH:
        raise ValueError('原图超出单次导出上限，请改用单帧下载')
    return output.getvalue()


def _pixels(raw):
    if not 0 < len(raw) <= MAX_FRAME:
        raise ValueError('演出帧 PNG 大小超出限制')
    try:
        with Image.open(BytesIO(raw), formats=('PNG',)) as image:
            if max(image.size) > 4096 or getattr(image, 'n_frames', 1) != 1:
                raise ValueError('只接受 4096 像素以内的静态 PNG 帧')
            return image.size, sha256(image.convert('RGBA').tobytes()).digest()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError('演出帧 PNG 无法读取') from exc


def read_files(scene, skill_id, files, thumbnail_root):
    frames = _frames(scene, skill_id)
    root = Path(thumbnail_root).resolve()
    if set(files) - frames.keys():
        raise ValueError('部分 PNG 文件名与所选技能帧不匹配，请保留导出时的文件名')
    if sum(map(len, files.values())) > MAX_BATCH:
        raise ValueError('帧批次超出单次导入上限 32 MiB')
    changed = []
    for name, data in sorted(files.items()):
        frame = frames[name]
        original = _original(root, frame)
        if data == original:
            continue
        size, pixels = _pixels(data)
        original_size, original_pixels = _pixels(original)
        if size != original_size:
            raise ValueError('请保留原始帧尺寸：' + (frame.get('name') or name))
        if pixels == original_pixels:
            continue
        stamp = sha256(data).hexdigest()[:16]
        changed.append({'source': frame['key'], 'asset': f"assets/{name[:38]}-{stamp}.png",
                        'content': b64encode(data).decode('ascii')})
    return changed


def read_frames(scene, skill_id, data, thumbnail_root):
    if not 0 < len(data) <= MAX_BATCH:
        raise ValueError('帧压缩包大小超出限制')
    expected = _frames(scene, skill_id)
    try:
        with ZipFile(BytesIO(data)) as archive:
            infos = archive.infolist()
            names = {info.filename for info in infos}
            if (len(infos) > MAX_COUNT + 1 or len(infos) != len(names)
                    or names - expected.keys() - {MANIFEST} or sum(info.file_size for info in infos) > MAX_BATCH
                    or any(not 0 < info.file_size <= MAX_FRAME or info.filename != info.orig_filename
                           or info.flag_bits & 1 or stat.S_ISLNK(info.external_attr >> 16) for info in infos)):
                raise ValueError('帧 ZIP 结构无效，请保留导出时的文件名与目录')
            if MANIFEST in names:
                info = archive.getinfo(MANIFEST)
                if info.file_size > 1024 * 1024:
                    raise ValueError('帧 ZIP 的素材信息超出限制')
                manifest = json.loads(archive.read(info))
                if (not isinstance(manifest, dict) or manifest.get('schema') != 1
                        or manifest.get('appearance') != scene['appearance'] or manifest.get('skill') != skill_id):
                    raise ValueError('帧 ZIP 来自其他外观或技能，请切换到原选择再导入')
            files = {name: archive.read(name) for name in names if name != MANIFEST}
    except (BadZipFile, RuntimeError, NotImplementedError, UnicodeError, RecursionError) as exc:
        raise ValueError('无法读取帧 ZIP') from exc
    return read_files(scene, skill_id, files, thumbnail_root)


def import_request(scene, skill_id, body, thumbnail_root):
    if isinstance(body.get('data'), str):
        items = read_frames(scene, skill_id, b64decode(body['data'], validate=True), thumbnail_root)
    else:
        raw = body.get('files')
        if (not isinstance(raw, dict) or not 0 < len(raw) <= MAX_COUNT
                or any(not isinstance(data, str) for data in raw.values())):
            raise ValueError('请选择导出的帧 ZIP 或保留原文件名的 PNG')
        items = read_files(scene, skill_id, {name: b64decode(data, validate=True) for name, data in raw.items()},
                           thumbnail_root)
    return {'items': items}
