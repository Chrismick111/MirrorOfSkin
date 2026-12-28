"""Install missing bundled animation timings while retaining discovered and updated files."""
import hashlib
import os
import re
import tempfile
import tarfile
from pathlib import Path

# Only replace a byte-identical previous factory timing with its verified
# successor. Locally discovered assets (including new game builds) win.
_RETIMED = {
    'story_native/story_400001_JiashichunAppearance.bin': ('7384d75a3e09f240e847508f96a0640bea7e9622ba262f6614e381fdad8e71c9', '559077cb1063db6c371f0976ab60ebc90e1450452c32248bf76ebb5c22b78dee'),
    'story_native/story_400002_LindaiyuAppearance.bin': ('7d017f7d216149e5f4da9c9c4dd16fd1975424cdb359a4352decbc5e42ceb51c', '2159610b115849124cb199592ce216e80fef033d80bb62da5ea8a8bcf886694b'),
    'story_native/story_400005_Jiashichun_CultivationAppearance.bin': ('7a65b5e9a4077c8168c3f9d12b329e4b7487a91a873200a0bcb981b7932a7515', '0738e197231f1b001c32164b5673520bf3399fc26b660d60518efdd907af782e'),
    'story_native/story_400007_LCE_AlyssaAppearance.bin': ('70fb39a8628ac0ca202059efa51e44d55f5521f71e8faccfb6963ef70e4499e6', '5f717cebab63f86096a97a233d6f92f20ef58ca9fc996720f40a711cae2194b0'),
    'story_native/story_400037_MiddleFinger_discipleAllyAppearance.bin': ('2940f93a426f2cdc62ec04c1b2b2435ca36edc68f05ca42785d1db518bdff062', '2547f8ec51854eb964b68c5af8907b3def71d2757c7f2962ce62c94b873aa64c'),
    'story_native/story_400038_LCD_AengduAppearance.bin': ('14fc0d406dc24df8648f4bae65e24d7d9e0fa23cd4344ea687af269f75fc7575', 'd204abbe4d62449046ca5b4e38fc7fb498cd0ee7995866a1fe10ee96af02c119'),
    'story_native/story_400040_LCD_KimSatGatAppearance.bin': ('727ef88b05c730747b1818348188ce943dbd4b1f722076e837d19fc528af633e', 'f27edaefd373e82bf462f98dd382078dc26fe8aabe2c455b5b69257c1744507e'),
}

def matches_motion_layout(look,expected,actual):
    # The listed factory revisions have identical ordered slot headers.
    return expected==actual or _RETIMED.get('story_native/'+look+'.bin')==(expected,actual)

_UPGRADES = {
    **_RETIMED,
    'story_native/story_11016_Sinclair_Buffet_PerfectAppearance.bin': (
        'ac9b043b9dc73bae651a0de688d2a4db2b5be7fc666a089df3c5e1095afb9575',
        'e4cab48d49b9ebe9c038cc897ed1245ddc29e8252ac8757c80f5380d8d54fc85'),
}


def restore(root, *, stories_only=False):
    root = Path(root)
    runtime = root / 'Assets/runtime'
    with tarfile.open(runtime/'motion-defaults.tar.xz', mode='r|xz') as source:
        for member in source:
            if not member.isfile() or not re.fullmatch(
                    r'(story_native/story_[A-Za-z0-9_]+|archive-times-candidate/[0-9a-f]{16})\.bin',member.name):
                raise ValueError('Invalid bundled animation: '+member.name)
            if stories_only and not member.name.startswith('story_native/'):
                continue
            destination = (runtime if member.name.startswith('story_native/') else root)/member.name
            prior = None
            upgrade = _UPGRADES.get(member.name)
            if destination.is_file():
                if not upgrade or destination.resolve() != destination.absolute() or destination.stat().st_size > 1200000:
                    continue
                prior = destination.read_bytes()
                if hashlib.sha256(prior).hexdigest() != upgrade[0]:
                    continue
            destination.parent.mkdir(exist_ok=True)
            data = source.extractfile(member).read()
            if upgrade and hashlib.sha256(data).hexdigest() != upgrade[1]:
                raise ValueError('默认动作更新内容与工作台版本不符')
            fd, tmp = tempfile.mkstemp(dir=destination.parent, suffix='.tmp')
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(data)
                # A local scan can supply a newer file. Callers hold the
                # same workbench lock used for publishing discovered assets.
                if prior is None:
                    if os.path.lexists(destination):
                        continue
                elif destination.resolve()!=destination.absolute() or destination.read_bytes()!=prior:
                    continue
                os.replace(tmp, destination)
            finally:
                Path(tmp).unlink(missing_ok=True)


# Explicit desktop maintenance. Never accept a file path from a browser request.
def check_stock(root, repair=False):
    import io
    import json
    root = Path(root).resolve(strict=True)
    base = root/'Assets/runtime'
    folder = base/'story_native'
    archive = base/'motion-defaults.tar.xz'
    for part in (root/'Assets', base, folder, archive, root/'compatibility.json'):
        if os.path.lexists(part) and (part.is_symlink() or part.resolve() != part or
                getattr(part.lstat(), 'st_file_attributes', 0) & 1024):
            raise ValueError('请检查插件的动作目录，不能通过目录链接修复')
    manifest = json.loads((root/'compatibility.json').read_bytes())['package_files']
    expected = {Path(k).name: v for k, v in manifest.items()
                if re.fullmatch(r'Assets/runtime/story_native/story_[A-Za-z0-9_]+\.bin', k)}
    if not expected or len({k.casefold() for k in expected}) != len(expected):
        raise ValueError('动作文件清单无效，请重新安装完整插件包')
    def inspect():
        missing, changed = [], []
        for name, digest in expected.items():
            path = folder/name
            if not os.path.lexists(path):
                missing.append(name)
            elif (path.is_symlink() or getattr(path.lstat(), 'st_file_attributes', 0) & 1024 or
                  not path.is_file() or path.stat().st_size > 1200000 or
                  hashlib.sha256(path.read_bytes()).hexdigest() != digest):
                changed.append(name)
        return missing, changed
    missing, changed = inspect()
    fixed = 0
    if repair and missing:
        if (not archive.is_file() or archive.stat().st_size > 16777216):
            raise ValueError('动作恢复包缺失或过大，请重新安装完整插件包')
        raw = archive.read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest.get('Assets/runtime/motion-defaults.tar.xz'):
            raise ValueError('动作恢复包校验失败，未写入文件，请重新安装完整插件包')
        needed = {'story_native/'+name for name in missing}
        ready = {}
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r|xz') as source:
            for member in source:
                if member.name not in needed:
                    continue
                name = Path(member.name).name
                if not member.isfile() or member.size > 1200000 or name in ready:
                    raise ValueError('动作恢复包条目无效，未写入文件')
                data = source.extractfile(member).read()
                if hashlib.sha256(data).hexdigest() != expected[name]:
                    raise ValueError('动作文件版本不匹配，未写入文件')
                ready[name] = data
        if set(ready) != set(missing):
            raise ValueError('动作恢复包不完整，未写入文件，请重新安装完整插件包')
        folder.mkdir(exist_ok=True)
        for name, data in ready.items():
            destination = folder/name
            fd, tmp = tempfile.mkstemp(dir=folder, suffix='.tmp')
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(data)
                try:
                    # Publish complete files only. Never replace a concurrent user scan.
                    if os.name == 'nt':
                        os.rename(tmp, destination)
                    else:
                        os.link(tmp, destination)
                    fixed += 1
                except FileExistsError:
                    pass
            finally:
                Path(tmp).unlink(missing_ok=True)
        missing, changed = inspect()
    return dict(total=len(expected), missing=missing, changed=changed, fixed=fixed)
