"""Read-only, single-request adapter for the existing MOS workbench."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import threading

_PINS = {'MosMvpNative.dll': '5f7e8bfa351afbe6e0665a60712f8f72dd61b73abc9cab706b20d8eb32dfd9a0', 'MosPoolQuery.deps.json': '78e8c27ea06ae3669c78c9136dde1a0d60b0b12933cbdc433586cbca25aab7af', 'MosPoolQuery.dll': '42923934b31618c701a3be1b3d17a3a7de118ebfdbf907042fa4d788f1c015b9', 'MosPoolQuery.exe': 'cd2693b0803ec709d310969d78829ab01ce0c503746784e07840bbb3e4bc8f73', 'MosPoolQuery.runtimeconfig.json': 'c230a317a54dd960bcbeb5f347f52e18dc665a26f7efda2159fced9a5ac7e097'}
_BUSY = threading.BoundedSemaphore(1)


def validate(body):
    if not isinstance(body, dict) or type(body.get("sinner")) is not int or not 101 <= body["sinner"] <= 112:
        raise ValueError("罪人编号应为 101 至 112。")
    op = body.get("op")
    keys = {"op", "sinner"}
    if op in ("saved", "trial", "pool"):
        keys.update(("revision", "roll"))
        if not isinstance(body.get("revision"), str) or not re.fullmatch("[0-9a-f]{64}", body["revision"]):
            raise ValueError("请先重新读取外观池。")
        roll = body.get("roll")
        if roll is not None and (type(roll) not in (float, int) or not 0 <= roll < 1 or not math.isfinite(roll)):
            raise ValueError("抽样值应大于等于 0 且小于 1。")
    elif op != "list":
        raise ValueError("不支持的预览方式。")
    if op == "pool":
        keys.add("scope")
        scope=body.get("scope")
        if type(scope) is not str or (scope and not re.fullmatch(str(body["sinner"])+r"[0-9]{2}",scope)):
            raise ValueError("请重新选择该罪人的人格。")
    if op == "trial":
        keys.add("pair")
        pair = body.get("pair")
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("试配需要两项外观。")
        for item in pair:
            if (not isinstance(item, dict) or set(item) != {"id", "weight"} or
                    not isinstance(item["id"], str) or not 1 <= len(item["id"].encode("utf8")) <= 63 or
                    type(item["weight"]) is not int or not 1 <= item["weight"] <= 10000):
                raise ValueError("请检查外观，权重应为 1 到 10000 的整数。")
        if pair[0]["id"] == pair[1]["id"]:
            raise ValueError("请选择两项不同的外观。")
    if set(body) != keys:
        raise ValueError("预览参数不完整或包含未支持的字段。")
    return dict(body, roll=secrets.randbits(53) / (1 << 53)) if op != "list" and roll is None else dict(body)


def _retired(root, identities):
    """Only explicit removals absent from today's catalog are retired trial options."""
    files = Path(root)
    try:
        raw = (files / "imported-skin-deletions.json").read_bytes()
    except FileNotFoundError:
        return set()
    try:
        deleted = json.loads(raw)
        if not isinstance(deleted, list) or not all(
            isinstance(value, str) and (re.fullmatch(r"story_WBImp_[0-9a-f]{24}", value)
                                        or value == "story_BRolandBaseAppearance") for value in deleted
        ):
            raise ValueError
        matches = set(deleted).intersection(identities)
        if matches:
            catalog = json.loads((files / "Assets/runtime/all_sinners_pools.json").read_bytes())
            if not isinstance(catalog, dict) or not catalog:
                raise ValueError
            for group in catalog.values():
                if not isinstance(group["entries"], list):
                    raise ValueError
                for row in group["entries"]:
                    matches.discard(row["identity_id"])
        return matches
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise ValueError("无法核对外观目录和删除记录，请刷新工作台后重试。") from error


def _trial_deleted(root, request):
    return request["op"] == "trial" and bool(_retired(root, (row["id"] for row in request["pair"])))


def query(root, body):
    request = validate(body)
    if not _BUSY.acquire(timeout=3):
        raise ValueError("上次预览还未完成，请稍后重试。")
    try:
        if _trial_deleted(root, request):
            return {"changed": True}
        folder = Path(__file__).resolve().parent / "query-runtime"
        if not _PINS:
            raise ValueError("预览组件尚未构建。")
        for filename, digest in _PINS.items():
            file = folder / filename
            if not file.is_file() or file.stat().st_size > 4_194_304 or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                raise ValueError("预览组件缺失或版本不一致，请恢复工作台预览组件。")
        request["appHash"] = _PINS["MosPoolQuery.exe"]
        result = subprocess.run([str(folder / "MosPoolQuery.exe"), str(Path(root).resolve())],
            input=json.dumps(request, allow_nan=False).encode("utf8"), cwd=folder, capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=12)
        if not result.stdout:
            raise ValueError("预览组件未启动，请确认已安装 .NET 10 x64 运行时。")
        obj = json.loads(result.stdout.decode("utf8"))
        if not isinstance(obj, dict):
            raise ValueError("预览组件返回格式错误。")
        if error := obj.get("error"):
            if error == "changed":
                return {"changed": True}
            raise ValueError({
                "missing": "尚无外观池快照。请先在 MOS 生成外观池。",
                "read": "无法读取外观池，请稍后重试。",
                "snapshot": "外观池快照无效，请重新生成。",
                "request_4": "原生预览拒绝了外观池快照，请重新生成。",
                "invalid": "预览外观无效，请重新读取外观池。"
            }.get(error, "预览失败（%s）。" % error))
        if result.returncode or (request["op"] != "list" and obj.get("revision") != request["revision"]):
            raise ValueError("预览未正常完成，请重试。")
        events = [json.loads(line) for line in result.stderr.decode("utf8").splitlines()]
        count=2 if request['op']=='pool' else 1
        if ([e.get("event") for e in events] != ["dll_loaded","initialized"]+["preview"]*count+["shutdown"]
                or any(e.get('scope')!='workbench_readonly' or e.get('in_game') is not False for e in events)
                or any(e['request_id']!=n or e['sinner_id']!=request['sinner'] or e['status'] not in ('ok','empty')
                       for n,e in enumerate(events[2:-1],1))
                or events[-1]["status"] != "stopped_released" or len({e["pid"] for e in events}) != 1):
            raise ValueError("未确认预览会话已正常关闭。")
        if request['op']=='pool':
            if (obj.get('scope')!=request['scope'] or obj.get('op')!='pool'
                    or obj.get('eligible')!=events[-2]['eligible']):
                raise ValueError('抽取来源不一致，请重新读取外观池。')
        snapshot=Path(root)/'native_pools.bin'
        with snapshot.open('rb') as stream:
            if hashlib.sha256(stream.read(16+4096*476+1)).hexdigest()!=obj.get('revision'):
                return {'changed':True}
        if request["op"] == "list":
            removed = _retired(root, (row["id"] for row in obj["choices"]))
            obj["choices"] = [row for row in obj["choices"] if row["id"] not in removed]
        elif _trial_deleted(root, request):
            return {"changed": True}
        return obj
    except subprocess.TimeoutExpired as exc:
        raise ValueError("预览超时，请重试。") from exc
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("无法执行本地预览，请检查工作台预览组件。") from exc
    finally:
        _BUSY.release()
