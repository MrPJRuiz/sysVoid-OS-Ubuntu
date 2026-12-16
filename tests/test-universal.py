from pathlib import Path
import json
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
USR = ROOT / 'packages/sysvoid-control/usr'
hub, session, transfer, themes, inspect = [runpy.run_path(str(USR / 'bin' / ('sysvoid-' + tool)))
    for tool in ('hub', 'session', 'transfer', 'themes', 'inspect')]
admin = runpy.run_path(str(USR / 'lib/sysvoid/maintenance'))


class Universal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_measurement(self):
        benchmark = runpy.run_path(str(USR / "bin/sysvoid-benchmark"))
        self.assertEqual(benchmark["summarize"]([(50, 0, 1024), (150, 90, 3072)]),
                         {"cpu_percent": 10, "median_used_MiB": 2})

    def test_preserve_shaders(self):
        care = runpy.run_path(str(USR / "bin/sysvoid-care"))
        cache = self.root / "shader-cache"
        cache.mkdir()
        (cache / "data").write_text("content")
        moved = care["retire"](self.root)
        self.assertEqual((moved / "data").read_text(), "content")
        cache.symlink_to(moved)
        with self.assertRaises(ValueError):
            care["retire"](self.root)

    def test_search(self):
        rows = [('Test App', 'Wine', []), ('Test Game', 'Steam', [])]
        self.assertEqual(hub['matches'](rows, 'wine TEST'), rows[:1])

    def test_controller(self):
        pad = hub['pad_action']
        self.assertIsNone(pad(1, 129, 0))
        self.assertIsNone(pad(0, 1, 0))
        self.assertEqual(pad(1, 1, 0), 'accept')
        self.assertEqual(pad(-32767, 2, 7), 'UP')

    def test_profiles(self):
        current = dict(power='balanced', banners='true', animations='true')
        def call(k, value=None):
            if value is None:
                return current[k]
            current[k] = value
        path = self.root / 'session'
        session['apply'](path, 'Gaming', call)
        self.assertEqual(current['banners'], 'false')
        with self.assertRaises(ValueError):
            session['apply'](path, 'Developer', call)
        current['power'] = 'power-saver'
        session['restore'](path, call)
        self.assertEqual(current['power'], 'power-saver')
        self.assertEqual(current['banners'], 'true')
        self.assertFalse(path.exists())

    def test_game_overrides(self):
        plan = session['game_args']
        self.assertEqual(plan('standard', 'vulkan', False, 'Gaming'), ('boost', True))
        self.assertEqual(plan('standard', 'wine', False, 'Efficiency'), ('standard', False))
        self.assertEqual(plan('quiet', 'vulkan', False, 'Competitive'), ('quiet', False))
        self.assertEqual(set(session['MODES']), set(hub['DESCRIPTIONS']))

    def test_migration(self):
        src = self.root / 'user'
        folder = src / 'Documents'
        folder.mkdir(parents=True)
        (folder / 'letter').write_text('hello')
        (folder / 'external').symlink_to('/etc/passwd')
        dest = self.root / 'copy'
        self.assertEqual(transfer['migrate'](src, dest, ['Documents']), 1)
        self.assertEqual((dest / 'Documents/letter').read_text(), 'hello')
        self.assertFalse((dest / 'Documents/external').exists())
        with self.assertRaises(FileExistsError):
            transfer['migrate'](src, dest, ['Documents'])
        with self.assertRaises(ValueError):
            transfer['migrate'](src, folder / 'nested', ['Documents'])

    def test_share(self):
        api = dict(themes, LIBRARY=self.root / 'library.json')
        data = dict(themes['DEFAULT'], wall='/private/name', effect='Snow')
        themes['save'](api['LIBRARY'], 'A', data)
        path = self.root / 'shared.json'
        transfer['exchange'](api, path, 'A', True)
        self.assertNotIn('/private', path.read_text())
        transfer['exchange'](api, path, 'B', False)
        self.assertEqual(json.loads(api['LIBRARY'].read_text())['B']['effect'], 'Snow')
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            transfer['exchange'](api, path, 'C', False)
        del data['effect']
        self.assertEqual(themes['validate'](data)['effect'], 'Rain')

    @patch('subprocess.run')
    @patch('subprocess.check_output')
    def test_remove(self, simulate, run):
        simulate.return_value = 'Remv vlc [3]\nRemv core [1]'
        for args in (['vlc'], [], ['--help'], ['core']):
            with self.assertRaises(ValueError):
                admin['perform']('remove', args)
        run.assert_not_called()
        simulate.return_value = 'Remv vlc [3]'
        admin['perform']('remove', ['vlc'])
        self.assertEqual(run.call_args.args[0][-2:], ('remove', 'vlc'))

    def test_guidance(self):
        tips = inspect['suggestions']({'checks': {'Packages': {'pass': True}, 'Vulkan hardware': {'pass': False}}})
        self.assertEqual(len(tips), 1)
        self.assertIn('GPU', tips[0])


if __name__ == '__main__':
    unittest.main()
