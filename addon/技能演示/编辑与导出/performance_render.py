"""Encode bounded preview frames supplied by the workbench canvas."""
import base64
import binascii
import io
import zipfile
from PIL import Image

MAX_FRAMES = 300
MAX_BYTES = 24 * 1024 * 1024
MAX_DIMENSION = 512

def render_request(body):
    frames = body.get('frames')
    fps = body.get('fps', 10)
    kind = body.get('format')
    if kind not in ('gif', 'png') or not isinstance(frames, list) or not 1 <= len(frames) <= MAX_FRAMES:
        raise ValueError('导出格式或帧数无效')
    if not isinstance(fps, (int, float)) or isinstance(fps, bool) or not 1 <= fps <= 30:
        raise ValueError('帧率须为 1 至 30')
    decoded = []
    total = 0
    for value in frames:
        if not isinstance(value, str) or len(value) > MAX_BYTES * 4 // 3 + 4:
            raise ValueError('画面数据过大')
        try:
            raw = base64.b64decode(value, validate=True)
            total += len(raw)
            if total > MAX_BYTES:
                raise ValueError('画面数据过大')
            image = Image.open(io.BytesIO(raw))
            if image.format != 'PNG' or max(image.size) > MAX_DIMENSION or min(image.size) < 1:
                raise ValueError('画面须为最大 512 像素的 PNG')
            image.load()
            decoded.append((raw, image.convert('RGBA')))
        except (binascii.Error, OSError) as exc:
            raise ValueError('画面数据无效') from exc
    out = io.BytesIO()
    if kind == 'png':
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
            for index, (raw, _) in enumerate(decoded):
                archive.writestr(f'frame-{index:04d}.png', raw)
    else:
        images = [image for _, image in decoded]
        images[0].save(out, format='GIF', save_all=True, append_images=images[1:], duration=round(1000 / fps), loop=0, disposal=2)
    return out.getvalue()
