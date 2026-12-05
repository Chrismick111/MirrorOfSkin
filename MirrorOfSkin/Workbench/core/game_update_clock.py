"""Read-only compatibility detection. The existing release gate grants loading."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
import struct
from pathlib import Path


RULE_VERSION = 1
POLL_INTERVAL = 8
RETRY_INTERVAL = 60
MAX_RETRIES = 3
READ_BLOCK = 12 * 1024 * 1024
CLOCK = timezone(timedelta(hours=8), 'Asia/Shanghai')
FMOD = 'LimbusCompany_Data/Plugins/x86_64/fmodstudio.dll'


def weekly_window(wall):
    local = datetime.fromtimestamp(wall, CLOCK)
    day = local.date() - timedelta(days=(local.weekday() - 3) % 7)
    if day == local.date() and local.hour < 11:
        day -= timedelta(days=7)
    return day.isoformat()


def file_stamp(path):
    info = path.stat()
    if not path.is_file() or not info.st_size:
        raise OSError(f'暂不可读取：{path.name}')
    return info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino


def steam_progress(game):
    if game.parent.name.casefold() != 'common':
        return None, True
    path = game.parent.parent / 'appmanifest_1973530.acf'
    if not path.is_file():
        return None, True
    before = file_stamp(path)
    values = dict(re.findall(r'"([A-Za-z]+)"\s+"(\d+)"', path.read_text(encoding='utf-8-sig')))
    state = values.get('StateFlags')
    done = state == '4' and (
        not values.get('TargetBuildID') or values.get('TargetBuildID') in ('0', values.get('buildid')))
    for total, current in (('BytesToDownload', 'BytesDownloaded'), ('BytesToStage', 'BytesStaged')):
        if int(values.get(current, 0)) < int(values.get(total, 0)):
            done = False
    return values.get('buildid'), done and before == file_stamp(path)


