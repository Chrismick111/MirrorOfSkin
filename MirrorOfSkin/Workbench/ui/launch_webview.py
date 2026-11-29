# -*- coding: utf-8 -*-
"""Open the workbench in an independent pywebview window."""
import argparse
import pathlib
import sys
import threading
import os

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "core"))
from host_lifetime import Process


def _alive(pid):
    try:
        import ctypes
        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    except Exception:
        return False


def _focus_existing():
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, "镜像幻化")
        if hwnd:
            user32.ShowWindow(hwnd, 9)
            user32.SetForegroundWindow(hwnd)
            return True
    except Exception:
        pass
    return False


def _read_lock(path):
    try:
        import json
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _acquire_lock(path, server_pid):
    import json
    import os

    for _ in range(2):
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "server_pid": server_pid}).encode("utf-8"))
            os.close(fd)
            return True
        except FileExistsError:
            info = _read_lock(path)
            if info.get("server_pid") == server_pid and _alive(info.get("pid", 0)):
                _focus_existing()
                return False
            try:
                path.unlink()
            except OSError:
                pass
        except OSError:
            return False
    return False


def enable_window_dpi():
    import ctypes
    user32 = ctypes.windll.user32
    try:
        # The GUI thread is created by pywebview after this call.
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except AttributeError:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        user32.SetProcessDPIAware()


def window_geometry(sw, sh, sx=0, sy=0, dpi=96):
    # pywebview takes logical units and converts them when creating its HWND.
    scale = max(1, dpi) / 96
    sw, sh = max(1, int(sw / scale)), max(1, int(sh / scale))
    width = min(sw, max(min(1100, sw), min(1400, int(sw * .82))))
    height = min(sh, max(min(760, sh), min(1200, max(1, sh - 40))))
    return width, height, round(sx / scale) + (sw-width)//2, round(sy / scale) + (sh-height)//2


def primary_geometry():
    import ctypes
    from ctypes.wintypes import RECT
    user32 = ctypes.windll.user32
    area = RECT()
    if not user32.SystemParametersInfoW(48, 0, ctypes.byref(area), 0):  # SPI_GETWORKAREA
        raise ctypes.WinError()
    dpi = user32.GetDpiForSystem() if hasattr(user32, "GetDpiForSystem") else 96
    return window_geometry(area.right-area.left, area.bottom-area.top, area.left, area.top, dpi)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--addon", required=True)
    parser.add_argument("--server-pid", type=int, required=True)
    parser.add_argument("--data-root", required=True)
    args = parser.parse_args()
    try:
        server = Process(args.server_pid)
    except ValueError:
        return 0
    enable_window_dpi()
    import webview

    addon = pathlib.Path(args.addon).resolve()
    launcher = addon.parent.parent
    lock = pathlib.Path(args.data_root) / "Workbench/webview-window.json"
    if not _acquire_lock(lock, args.server_pid):
        server.close()
        return 0
    width, height, x, y = 0, 0, 0, 0
    try:
        width, height, x, y = primary_geometry()
    except OSError:
        pass
    icon = launcher / "assets/images/icon/icon.ico"
    window = webview.create_window(
        "镜像幻化",
        args.url,
        width=width or 1280,
        height=height or 900,
        x=x if width else None,
        y=y if height else None,
        min_size=(min(1000, width) if width else 1000, min(650, height) if height else 650),
        background_color="#17191d",
        text_select=True,
    )
    finished = threading.Event()

    def watch_server():
        try:
            while not finished.is_set():
                if server.exited(200):
                    window.destroy()
                    return
        finally:
            server.close()

    try:
        webview.start(watch_server, gui="edgechromium", icon=str(icon) if icon.is_file() else None)
    finally:
        finished.set()
        try:
            if _read_lock(lock).get("pid") == os.getpid():
                lock.unlink()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
