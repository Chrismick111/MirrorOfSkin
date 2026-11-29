import ctypes
import importlib.util
import os
from pathlib import Path
import unittest

script = Path(__file__).resolve().parents[1] / 'MirrorOfSkin/Workbench/ui/launch_webview.py'
spec = importlib.util.spec_from_file_location('mos_window', script)
window = importlib.util.module_from_spec(spec)
spec.loader.exec_module(window)


class WindowDpiTest(unittest.TestCase):
    def test_work_area_is_converted_before_pywebview_scales(self):
        for dpi in (96, 120, 144, 192):
            for sw, sh in ((1280, 680), (1920, 1040), (3840, 2070)):
                w, h, x, y = window.window_geometry(sw, sh, dpi=dpi)
                scale = dpi / 96
                self.assertLessEqual((x+w)*scale, sw)
                self.assertLessEqual((y+h)*scale, sh)
                self.assertLessEqual(abs((2*x+w)*scale-sw), 2*scale)
                self.assertLessEqual(abs((2*y+h)*scale-sh), 2*scale)

    @unittest.skipUnless(os.name == 'nt', 'Windows DPI API')
    def test_host_renders_with_per_monitor_awareness(self):
        window.enable_window_dpi()
        user32 = ctypes.windll.user32
        user32.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        context = ctypes.c_void_p(user32.GetThreadDpiAwarenessContext())
        self.assertEqual(user32.GetAwarenessFromDpiAwarenessContext(context), 2)
