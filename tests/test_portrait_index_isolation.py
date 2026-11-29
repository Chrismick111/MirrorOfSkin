import json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]/'MirrorOfSkin'/'Workbench'
sys.path.insert(0,str(ROOT));import _module_paths
import auto_artwork

class PortraitIndexIsolationTest(unittest.TestCase):
 def test_backfill_does_not_modify_packaged_index_and_is_read(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);wb=root/'Workbench';(wb/'data').mkdir(parents=True)
   base=wb/'data/portrait_source_paths.json';base.write_text('{"10101":"Assets/base.png"}',encoding='utf8')
   original=base.read_bytes()
   auto_artwork.save_source_backfill(root,{'10101':'Assets/replacement.png','10102':'Assets/new.png'}, {'10101':'x','10102':'y'})
   self.assertEqual(base.read_bytes(),original)
   self.assertEqual(auto_artwork.load_source_paths(root),{'10101':'Assets/base.png','10102':'Assets/new.png'})
   self.assertTrue((wb/'portrait_source_paths.local.json').is_file())
 def test_local_index_survives_empty_backfill(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);wb=root/'Workbench';wb.mkdir();(wb/'portrait_source_paths.local.json').write_text('{"a":"Assets/a.png"}',encoding='utf8')
   auto_artwork.save_source_backfill(root,{}, {})
   self.assertEqual(auto_artwork.load_source_paths(root),{'a':'Assets/a.png'})
