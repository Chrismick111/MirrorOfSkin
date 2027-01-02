# -*- coding: utf-8 -*-
"""Runtime resolution tests for launcher-embedded UnityPy/helper scripts."""
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNTIME_PATH = ROOT / 'MirrorOfSkin' / 'Workbench' / 'core' / 'launcher_runtime.py'


def load_runtime():
    spec = importlib.util.spec_from_file_location('_test_launcher_runtime', RUNTIME_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def touch(path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'')
    return path


class LauncherRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.runtime = load_runtime()
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name).resolve()
        self.addon = self.root / 'addons' / 'MirrorOfSkin'
        self.addon.mkdir(parents=True)
        self.env_patch = mock.patch.dict(os.environ, {}, clear=False)
        self.env_patch.start()
        for key in ('FAUST_MOS_PYTHON', 'FAUST_MOS_LAUNCHER_COMMAND', 'FAUST_MOS_INLINE_FLAG',
                    'FAUST_MOS_LAUNCHER_ROOT', 'FAUST_LAUNCHER_ROOT'):
            os.environ.pop(key, None)

    def tearDown(self):
        self.env_patch.stop()
        self.temp.cleanup()

    def test_source_checkout_uses_current_python(self):
        self.assertEqual(self.runtime.find_python(self.addon), sys.executable)
        info = self.runtime.resolve(self.addon)
        self.assertEqual(info['prefix'], [sys.executable])
        self.assertFalse(info['inline'])

    def test_inline_flag_discovered_from_source(self):
        source = self.root / 'functions/base/startup/app_initializer.py'
        source.parent.mkdir(parents=True)
        source.write_text(
            "LAUNCH_MODE = {'--mod-loader': None}\n"
            "if '--run-script' in sys.argv:\n    pass\n",
            encoding='utf-8')
        self.assertEqual(self.runtime.inline_script_flag(self.addon), '--run-script')

    def test_inline_flag_discovered_from_loaded_module(self):
        fake = types.ModuleType('functions.base.startup.app_initializer')
        fake.LAUNCH_MODE = {'--addon-script': lambda debug=False: None}
        with mock.patch.dict(sys.modules, {'functions.base.startup.app_initializer': fake}):
            self.assertEqual(self.runtime.inline_script_flag(self.addon), '--addon-script')

    def test_frozen_launcher_uses_inline_command(self):
        exe = touch(self.root / 'FaustLauncher.exe')
        source = self.root / 'functions/base/startup/app_initializer.py'
        source.parent.mkdir(parents=True)
        source.write_text("if '--inline-script' in sys.argv: pass\n", encoding='utf-8')
        script = self.root / 'Workbench' / 'workbench.py'
        touch(script)
        with mock.patch.object(self.runtime, 'is_frozen_launcher', return_value=True), \
                mock.patch.object(sys, 'executable', str(exe)):
            command = self.runtime.command(self.addon, script, '--addon', str(self.addon),
                                           python_flags=('-B',))
            self.assertEqual(command, [str(exe), '--inline-script', str(script),
                                       '--addon', str(self.addon)])
            env = self.runtime.child_env(self.addon)
            self.assertEqual(json.loads(env['FAUST_MOS_LAUNCHER_COMMAND']),
                             [str(exe), '--inline-script'])
            self.assertNotIn('FAUST_MOS_PYTHON', env)

    def test_frozen_launcher_falls_back_to_host_inline(self):
        exe = touch(self.root / 'FaustLauncher.exe')
        script = self.root / 'Workbench' / 'workbench.py'
        touch(script)
        with mock.patch.object(self.runtime, 'is_frozen_launcher', return_value=True), \
                mock.patch.object(sys, 'executable', str(exe)):
            info = self.runtime.resolve(self.addon)
            self.assertTrue(info['inline'])
            self.assertTrue(info['host'])
            self.assertIsNone(info['prefix'])
            self.assertEqual(info['source'], 'launcher-host')
            with self.assertRaises(RuntimeError):
                self.runtime.command(self.addon, script)
            env = self.runtime.child_env(self.addon)
            self.assertNotIn('FAUST_MOS_LAUNCHER_COMMAND', env)
            self.assertNotIn('FAUST_MOS_PYTHON', env)
            python = touch(self.root / 'custom-python/python.exe')
            os.environ['FAUST_MOS_PYTHON'] = str(python)
            self.assertEqual(self.runtime.command(self.addon, script, python_flags=('-B',)),
                             [str(python), '-B', str(script)])
            self.assertFalse(self.runtime.is_host_mode(self.addon))

    def test_env_command_takes_precedence(self):
        prefix = [str(self.root / 'FaustLauncher.exe'), '--addon-script']
        os.environ['FAUST_MOS_LAUNCHER_COMMAND'] = json.dumps(prefix)
        script = self.root / 'scan.py'
        touch(script)
        self.assertEqual(self.runtime.command(self.addon, script, '--weekly', python_flags=('-B',)),
                         [*prefix, str(script), '--weekly'])
        self.assertEqual(json.loads(self.runtime.child_env(self.addon)['FAUST_MOS_LAUNCHER_COMMAND']),
                         prefix)

    def test_env_python_override(self):
        python = touch(self.root / 'custom-python/python.exe')
        os.environ['FAUST_MOS_PYTHON'] = str(python)
        self.assertEqual(self.runtime.find_python(self.addon), str(python))
        with mock.patch.object(self.runtime, 'is_frozen_launcher', return_value=True):
            self.assertEqual(self.runtime.command(self.addon, self.root / 's.py'),
                             [str(python), str(self.root / 's.py')])

    def test_write_config(self):
        data_root = self.root / 'MOS_data'
        config = self.runtime.write_config(self.addon, data_root)
        saved = json.loads((data_root / 'launcher_runtime.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['schema'], 1)
        self.assertEqual(saved['command_prefix'], config['command_prefix'])
        self.assertEqual(saved['python'], sys.executable)
        self.assertFalse(saved['host'])

    def test_write_config_in_host_mode(self):
        data_root = self.root / 'MOS_data'
        exe = touch(self.root / 'FaustLauncher.exe')
        with mock.patch.object(self.runtime, 'is_frozen_launcher', return_value=True), \
                mock.patch.object(sys, 'executable', str(exe)):
            config = self.runtime.write_config(self.addon, data_root)
        saved = json.loads((data_root / 'launcher_runtime.json').read_text(encoding='utf-8'))
        self.assertTrue(saved['host'])
        self.assertEqual(saved['command_prefix'], [])
        self.assertIsNone(saved['python'])


if __name__ == '__main__':
    unittest.main()
