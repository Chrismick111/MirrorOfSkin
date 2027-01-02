# -*- coding: utf-8 -*-
"""Unit tests for the scr.py helpers that do not require a launcher host."""
import ast
import pathlib
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

SCR = pathlib.Path(__file__).resolve().parents[1] / 'MirrorOfSkin' / 'scr.py'


def load_helpers():
    tree = ast.parse(SCR.read_text(encoding='utf-8'))
    names = {'_same_process_family', '_resolve_il2cpp_mapping'}
    nodes = [
        node for node in tree.body
        if (isinstance(node, ast.FunctionDef) and node.name in names)
        or (isinstance(node, ast.Assign)
            and any(getattr(target, 'id', None) == '_EXPORT_FALLBACK' for target in node.targets))
    ]
    module = ast.Module(body=nodes, type_ignores=[])
    namespace = {'pathlib': pathlib, 'time': time}
    exec(compile(module, str(SCR), 'exec'), namespace)
    return namespace


class ProcessFamilyTests(unittest.TestCase):
    def setUp(self):
        self.helpers = load_helpers()

        class Row:
            def __init__(self, pid, parent):
                self.pid = pid
                self.parent = parent

        self.rows = [Row(200, 100), Row(100, 50), Row(50, 0), Row(300, 300)]
        self.helpers['snapshot'] = lambda *args, **kwargs: list(self.rows)
        self.helpers['Process'] = object

    def test_direct_child_and_descendant(self):
        same = self.helpers['_same_process_family']
        self.assertTrue(same(200, 200))
        self.assertTrue(same(200, 100))
        self.assertTrue(same(200, 50))
        self.assertFalse(same(200, 300))
        self.assertFalse(same(None, 100))
        self.assertFalse(same(300, 200))


class ExportMappingFallbackTests(unittest.TestCase):
    def setUp(self):
        self.helpers = load_helpers()
        self.helpers['_EXPORT_FALLBACK'].update(key=None, mapping=None, retry_at=0.0)
        self.temp = tempfile.TemporaryDirectory()
        self.game_dir = pathlib.Path(self.temp.name)
        self.gameassembly = self.game_dir / 'GameAssembly.dll'
        self.gameassembly.write_bytes(b'MZ')
        self.mods = {'gameassembly.dll': types.SimpleNamespace(path=str(self.gameassembly))}

    def tearDown(self):
        self.temp.cleanup()

    def test_uses_warphook_mapping_when_available(self):
        class Warp:
            def resolve_exports(self):
                return {'il2cpp_domain_get': 'A'}

        mapping = self.helpers['_resolve_il2cpp_mapping'](Warp(), self.mods)
        self.assertEqual(mapping, {'il2cpp_domain_get': 'A'})

    def test_falls_back_to_launcher_runtime_module(self):
        class Warp:
            def resolve_exports(self):
                return {}

            def names_table(self):
                return ''

        fake = types.ModuleType('functions.base.runtime.il2cpp_exports')
        fake.resolve = lambda game, refresh=False, names_path='': {
            'ok': True, 'mapping': {'il2cpp_domain_get': 'B'}}
        with mock.patch.dict(sys.modules, {'functions.base.runtime.il2cpp_exports': fake}):
            mapping = self.helpers['_resolve_il2cpp_mapping'](Warp(), self.mods)
        self.assertEqual(mapping, {'il2cpp_domain_get': 'B'})

    def test_failure_is_cached_briefly(self):
        class Warp:
            def resolve_exports(self):
                return {}

            def names_table(self):
                return ''

        calls = []
        fake = types.ModuleType('functions.base.runtime.il2cpp_exports')
        fake.resolve = lambda *args, **kwargs: calls.append(1) or {'ok': False}
        with mock.patch.dict(sys.modules, {'functions.base.runtime.il2cpp_exports': fake}):
            self.assertEqual(self.helpers['_resolve_il2cpp_mapping'](Warp(), self.mods), {})
            self.assertEqual(self.helpers['_resolve_il2cpp_mapping'](Warp(), self.mods), {})
        self.assertEqual(len(calls), 1)


if __name__ == '__main__':
    unittest.main()
