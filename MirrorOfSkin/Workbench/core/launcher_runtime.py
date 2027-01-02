# -*- coding: utf-8 -*-
"""Resolve the launcher runtime used to run MOS helper scripts.

New FaustLauncher builds keep UnityPy and the other Mod-loader dependencies
inside the launcher's embedded ``_internal`` runtime instead of a standalone
mod-loader venv.  Addon scripts run inline in the launcher host, so helper
processes run through the launcher's inline script entry (a new launcher host
process that imports UnityPy directly from ``_internal``) or the current Python
in a source checkout.

Every MOS entry point (``scr.py``, ``weekly_discovery.py``, ``workbench.py``,
``fx_handoff.py`` and the PowerShell helpers) goes through this module so the
lookup order stays consistent.  The launcher-side inline flag is discovered
from the loaded launcher modules, from their source files in a checkout, or
from an explicit environment override.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import time
import types

_ENV_PYTHON = 'FAUST_MOS_PYTHON'
_ENV_COMMAND = 'FAUST_MOS_LAUNCHER_COMMAND'
_ENV_FLAG = 'FAUST_MOS_INLINE_FLAG'
_ENV_ROOT = 'FAUST_MOS_LAUNCHER_ROOT'
_CONFIG_NAME = 'launcher_runtime.json'

_PREFERRED_FLAGS = (
    '--addon-script',
    '--run-script',
    '--inline-script',
    '--addon-python',
    '--run-python',
    '--inline-python',
    '--addon-exec',
    '--exec-script',
    '--run-addon-script',
    '--python-script',
)

# Launcher entry points that are not generic script runners.  They are ignored
# when scanning the launcher module/source for an inline script flag.
_NON_SCRIPT_FLAGS = {
    '--achievement-hook',
    '--achievement-keepalive',
    '--acquire-steam-ticket',
    '--addon-host',
    '--cdn-optimizer-elevated-hosts',
    '--cdn-optimizer-window',
    '--custom-translation-window',
    '--debug',
    '--file-mode',
    '--game-handoff',
    '--launcher-mode',
    '--mod-loader',
    '--mod-loader-progress',
    '--mod-manager-window',
    '--no-clean',
    '--nyos-window',
    '--only-clean',
    '--package-dir',
    '--quiet-console',
    '--threads',
    '--tk-ui',
    '--update-payload',
    '--update-window',
    '--web-ui',
    '--work-dir',
    '--workdir',
    '--yisang-worker',
    '--yisang-workflow',
}

_FLAG_RE = re.compile(r'--[A-Za-z0-9][A-Za-z0-9_-]*')


def _path(value):
    return pathlib.Path(value).expanduser()


def launcher_root(addon_root=None):
    """Return the FaustLauncher install/source root for ``addon_root``."""
    override = os.environ.get(_ENV_ROOT) or os.environ.get('FAUST_LAUNCHER_ROOT')
    if override:
        candidate = _path(override)
        if candidate.is_dir():
            return candidate.resolve()
    if addon_root is not None:
        root = _path(addon_root).resolve()
        return root.parent.parent
    if getattr(sys, 'frozen', False):
        return pathlib.Path(sys.executable).resolve().parent
    return pathlib.Path(sys.executable).resolve().parent


def is_frozen_launcher():
    """Whether this process is the packaged FaustLauncher executable."""
    if not getattr(sys, 'frozen', False):
        return False
    name = pathlib.Path(sys.executable).name.lower()
    return name.startswith('faustlauncher')


def find_python(addon_root=None):
    """Return an explicitly configured/current Python interpreter, if any.

    Packaged launchers no longer expose a separate Python executable: helper
    scripts run inline in the launcher host (or a new launcher process through
    the inline script entry), where UnityPy is importable from ``_internal``.
    """
    override = os.environ.get(_ENV_PYTHON)
    if override:
        path = _path(override)
        if path.is_file():
            return str(path)
    if not is_frozen_launcher():
        exe = pathlib.Path(sys.executable)
        if exe.is_file() and exe.name.lower().startswith('python'):
            return str(exe)
    return None


def _strings_from_code(code):
    found = set()
    if code is None:
        return found
    for const in getattr(code, 'co_consts', ()):
        if isinstance(const, str) and const.startswith('--'):
            found.add(const)
        elif hasattr(const, 'co_consts'):
            found.update(_strings_from_code(const))
    return found


def _flags_from_launcher_module(module):
    flags = set()
    launch_mode = getattr(module, 'LAUNCH_MODE', None)
    if isinstance(launch_mode, dict):
        for key, value in launch_mode.items():
            if isinstance(key, str) and key.startswith('--'):
                flags.add(key)
            code = getattr(value, '__code__', None)
            if code is not None:
                flags.update(_strings_from_code(code))
    for value in vars(module).values():
        if isinstance(value, types.FunctionType):
            if getattr(value, '__module__', None) == getattr(module, '__name__', None):
                flags.update(_strings_from_code(getattr(value, '__code__', None)))
    return flags


def _all_strings_from_code(code):
    found = set()
    if code is None:
        return found
    for const in getattr(code, 'co_consts', ()):
        if isinstance(const, str):
            found.add(const)
        elif hasattr(const, 'co_consts'):
            found.update(_all_strings_from_code(const))
    return found


def _bare_script_supported(root):
    """Detect a launcher entry that runs ``FaustLauncher.exe script.py``."""
    for path in (pathlib.Path(root) / 'functions' / 'base' / 'startup' / 'app_initializer.py',
                 pathlib.Path(root) / 'main.py'):
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if ('runpy' in text or 'run_path' in text) and (
                "endswith('.py')" in text or 'endswith(".py")' in text or "'.py'" in text or '".py"' in text):
            return True
    for module_name in ('functions.base.startup.app_initializer', '__main__'):
        module = sys.modules.get(module_name)
        if module is None:
            continue
        for name in ('launch_app', 'run_inline_script', 'run_script', 'main'):
            function = getattr(module, name, None)
            if function is not None:
                consts = _all_strings_from_code(getattr(function, '__code__', None))
                if any(value.lower().endswith('.py') or value == '.py' for value in consts):
                    return True
    return False


def _flags_from_source(root):
    root = pathlib.Path(root)
    paths = [root / 'main.py', root / 'functions' / 'base' / 'startup' / 'app_initializer.py']
    try:
        paths.extend(sorted((root / 'functions' / 'base' / 'startup').glob('*.py')))
    except OSError:
        pass
    flags = set()
    seen = set()
    for path in paths:
        try:
            key = str(path.resolve()).lower()
        except OSError:
            key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        flags.update(match.group(0) for match in _FLAG_RE.finditer(text))
    return flags


def _is_script_flag(flag):
    if not isinstance(flag, str) or not flag.startswith('--'):
        return False
    if flag in _NON_SCRIPT_FLAGS:
        return False
    if flag in _PREFERRED_FLAGS:
        return True
    low = flag.lower()
    if 'host' in low:
        return False
    return any(word in low for word in ('script', 'python', 'inline', 'exec', 'addon'))


def inline_script_flag(addon_root=None):
    """Find the launcher CLI flag that runs a Python script inline."""
    override = os.environ.get(_ENV_FLAG)
    if override and override.startswith('--'):
        return override

    root = launcher_root(addon_root)
    flags = set()
    for name, module in list(sys.modules.items()):
        if not isinstance(name, str) or module is None:
            continue
        if name in ('__main__', 'functions.base.startup.app_initializer') or name.startswith((
                'functions.base.startup.', 'functions.extension.addon.')):
            try:
                flags.update(_flags_from_launcher_module(module))
            except Exception:
                continue
    flags.update(_flags_from_source(root))

    candidates = {flag for flag in flags if _is_script_flag(flag)}
    for preferred in _PREFERRED_FLAGS:
        if preferred in candidates:
            return preferred
    if not candidates:
        return None

    def rank(flag):
        low = flag.lower()
        score = 0
        if 'script' in low:
            score += 4
        if 'python' in low:
            score += 3
        if 'inline' in low:
            score += 2
        if 'addon' in low:
            score += 1
        return (-score, len(flag), flag)

    return sorted(candidates, key=rank)[0]


def inline_prefix(addon_root=None):
    """Return ``[FaustLauncher.exe, <inline-flag>]`` when available."""
    root = launcher_root(addon_root)
    flag = inline_script_flag(addon_root)
    if is_frozen_launcher():
        exe = pathlib.Path(sys.executable)
    else:
        exe = root / 'FaustLauncher.exe'
    if not exe.is_file():
        return None
    if flag:
        return [str(exe), flag]
    if _bare_script_supported(root):
        return [str(exe)]
    return None


def _env_command_prefix():
    raw = os.environ.get(_ENV_COMMAND)
    if not raw:
        return None
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if isinstance(value, list) and value and all(isinstance(item, str) and item for item in value):
        return value
    return None


def resolve(addon_root=None):
    """Describe how helper scripts should be started in this process.

    Returns a dict with ``prefix`` (command list without the script path),
    ``python`` (interpreter path when using Python directly, else None),
    ``inline`` (whether the prefix is the launcher inline entry) and
    ``source`` (diagnostic label).
    """
    env_prefix = _env_command_prefix()
    if env_prefix:
        return {'prefix': env_prefix, 'python': None, 'inline': True, 'source': 'env-command'}

    if not is_frozen_launcher():
        exe = pathlib.Path(sys.executable)
        if exe.is_file() and exe.name.lower().startswith('python'):
            return {'prefix': [str(exe)], 'python': str(exe), 'inline': False, 'source': 'current-python'}

    prefix = inline_prefix(addon_root)
    if prefix:
        return {'prefix': prefix, 'python': None, 'inline': True, 'source': 'launcher-inline'}
    python = find_python(addon_root)
    if python:
        return {'prefix': [python], 'python': python, 'inline': False, 'source': 'configured-python'}
    if is_frozen_launcher():
        # The packaged launcher embeds Python and UnityPy in ``_internal`` but
        # exposes no standalone interpreter or generic script CLI.  Addon code
        # already runs inside that host, so helper work must be executed
        # inline in the launcher process instead of spawning another process.
        return {'prefix': None, 'python': None, 'inline': True, 'host': True,
                'source': 'launcher-host'}
    raise RuntimeError(
        '未找到可用的 Python 运行时；请通过 FaustLauncher 运行，'
        '或通过 FAUST_MOS_PYTHON 指定带 UnityPy 的 Python'
    )


def is_host_mode(addon_root=None):
    """Whether helper work must run inside the current launcher host process."""
    try:
        info = resolve(addon_root)
    except RuntimeError:
        return False
    return bool(info.get('host'))


def command(addon_root, script, *args, python_flags=()):
    """Build the command line that runs ``script`` with ``args``."""
    info = resolve(addon_root)
    if info.get('host') or not info.get('prefix'):
        raise RuntimeError('当前启动器宿主没有独立脚本进程，请在宿主进程内联运行脚本')
    cmd = list(info['prefix'])
    if not info['inline'] and python_flags:
        cmd.extend(str(flag) for flag in python_flags)
    cmd.append(str(script))
    cmd.extend(str(arg) for arg in args)
    return cmd


def python_executable(addon_root=None):
    """Return the interpreter path when one is used, otherwise None."""
    try:
        return resolve(addon_root).get('python')
    except RuntimeError:
        return None


def child_env(addon_root=None, base=None):
    """Return an environment carrying the resolved runtime for child processes."""
    env = dict(os.environ if base is None else base)
    env.setdefault('PYTHONIOENCODING', 'utf-8')
    env.setdefault('PYTHONUTF8', '1')
    try:
        info = resolve(addon_root)
    except RuntimeError:
        info = None
    if info:
        if info.get('python'):
            env[_ENV_PYTHON] = info['python']
        else:
            env.pop(_ENV_PYTHON, None)
        if info.get('inline') and info.get('prefix'):
            env[_ENV_COMMAND] = json.dumps(info['prefix'], ensure_ascii=False)
        else:
            env.pop(_ENV_COMMAND, None)
    return env


def runtime_config(addon_root, data_root=None):
    info = resolve(addon_root)
    return {
        'schema': 1,
        'source': info['source'],
        'inline': bool(info['inline']),
        'host': bool(info.get('host')),
        'python': info.get('python'),
        'command_prefix': info.get('prefix') or [],
        'updated': int(time.time()),
    }


def write_config(addon_root, data_root):
    """Persist the resolved runtime for standalone PowerShell entry points."""
    config = runtime_config(addon_root, data_root)
    root = pathlib.Path(data_root)
    root.mkdir(parents=True, exist_ok=True)
    target = root / _CONFIG_NAME
    temp = target.with_name(target.name + '.tmp')
    temp.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temp, target)
    return config
