import pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1] / 'MirrorOfSkin/Workbench'
sys.path.insert(0, str(ROOT))
import _module_paths
import imported_catalog


class RolandCatalogVisibility(unittest.TestCase):
    def test_hidden_without_bundle_and_visible_after_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            catalog = {'story_BRolandBaseAppearance': {'name': '罗兰'}}
            imported_catalog.mark_unavailable(catalog, root, root)
            self.assertTrue(catalog['story_BRolandBaseAppearance'].get('unavailable'))

            (root / 'Assets/Roland').mkdir(parents=True)
            (root / 'Assets/Roland/BRoland.bundle').write_bytes(b'x')
            catalog = {'story_BRolandBaseAppearance': {'name': '罗兰'}}
            imported_catalog.mark_unavailable(catalog, root, root)
            self.assertNotIn('unavailable', catalog['story_BRolandBaseAppearance'])

    def test_locator_alone_marks_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'Workbench').mkdir()
            (root / 'Workbench/BRolandBaseAppearance.loc').write_text('Assets/Roland', encoding='utf8')
            catalog = {'story_BRolandBaseAppearance': {}}
            imported_catalog.mark_unavailable(catalog, root, pathlib.Path(tmp) / 'other')
            self.assertNotIn('unavailable', catalog['story_BRolandBaseAppearance'])
