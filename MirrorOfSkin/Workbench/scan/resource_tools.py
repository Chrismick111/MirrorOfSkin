"""UnityPy is part of the launcher host runtime; import it directly.

New launchers embed UnityPy, Pillow and the native texture/audio decoders in
``_internal``, so scripts running in the launcher host (or its inline script
entry) can import UnityPy directly. A caller that reaches this module in an
interpreter without UnityPy gets one clear message instead of a bare
ModuleNotFoundError from a deep call site.
"""
import importlib
import sys
import threading

_lock = threading.Lock()
_unity = None

# Downloaded bundles carry no embedded Unity version, so every reader needs a
# fallback. Setting it here covers the server process, scan subprocesses and
# ProcessPoolExecutor workers, which each import UnityPy independently.
UNITY_FALLBACK = '6000.3.12f1'


def unity():
    """Return the UnityPy module, importing it on first use."""
    global _unity
    with _lock:
        if _unity is None:
            try:
                _unity = importlib.import_module('UnityPy')
            except ImportError as exc:
                raise ImportError(
                    '资源读取组件 UnityPy 不可用；请通过启动器宿主运行工作台'
                ) from exc
            _unity.config.FALLBACK_UNITY_VERSION = UNITY_FALLBACK
        return _unity


def prepare_in_background():
    """Warm the import so the first resource request does not pay for it."""
    def prepare():
        try:
            unity()
        except ImportError as exc:
            # Resource operations retry and surface the same failure to their caller.
            print(str(exc), file=sys.stderr, flush=True)
    threading.Thread(target=prepare, name='appearance-resource-tools', daemon=True).start()
