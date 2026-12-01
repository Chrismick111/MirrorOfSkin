import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'MirrorOfSkin'


class ModuleNamespaceTest(unittest.TestCase):
    def test_workbench_uses_flat_imports(self):
        pattern = re.compile(r'^\s*(?:from|import)\s+(?:core|pool|scan|fx|tools)(?:\.|$)', re.M)
        offenders = []
        for path in (ROOT / 'Workbench').rglob('*.py'):
            text = path.read_text(encoding='utf-8', errors='replace')
            if pattern.search(text):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [])

    def test_host_registers_own_module_dirs(self):
        text = (ROOT / 'scr.py').read_text(encoding='utf-8', errors='replace')
        for folder in ('core', 'pool', 'scan', 'fx', 'tools'):
            self.assertIn(f"'{folder}'", text)
        self.assertIn('sys.path.insert(0, str(_path))', text)
