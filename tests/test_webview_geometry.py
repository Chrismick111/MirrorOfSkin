import importlib.util,pathlib,unittest
path=pathlib.Path(__file__).resolve().parents[1]/'MirrorOfSkin/Workbench/ui/launch_webview.py'
spec=importlib.util.spec_from_file_location('launch_webview_geometry',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class WindowGeometryTests(unittest.TestCase):
 def test_fits_small_and_large_screens(self):
  for sw,sh in [(800,600),(1024,768),(1920,1080),(3840,2160)]:
   with self.subTest(sw=sw,sh=sh):
    w,h,x,y=module.window_geometry(sw,sh,-1920,50)
    self.assertTrue(0<w<=sw and 0<h<=sh)
    self.assertTrue(-1920<=x and x+w<=-1920+sw)
    self.assertTrue(50<=y and y+h<=50+sh)
 def test_zero_origin_is_preserved(self):
  self.assertEqual(module.window_geometry(800,600)[:],(800,600,0,0))
