from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
games = runpy.run_path(str(ROOT / "packages/sysvoid-games/usr/bin/sysvoid-games"))
builder = runpy.run_path(str(ROOT / "scripts/build-games.py"))


class Games(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.prefix = Path(tmp.name)
        self.lib = self.prefix / "lib"
        self.windows = self.prefix / "drive_c/windows"
        for arch, folder in (("x64", "system32"), ("x32", "syswow64")):
            (self.windows / folder).mkdir(parents=True)
            (self.lib / arch).mkdir(parents=True)
            for stem in games["DLLS"]:
                (self.lib / arch / (stem + ".dll")).write_text(arch)

    def test_rerun_and_architecture(self):
        path = self.windows / "system32/d3d9.dll"
        original = bytes(64) + b"Wine builtin DLL"
        path.write_bytes(original)
        for _ in range(2):
            games["configure"](self.prefix, self.lib)
        self.assertEqual(path.with_suffix(".dll.sysvoid-original").read_bytes(), original)
        self.assertEqual(path.read_text(), "x64")
        self.assertEqual((self.windows / "syswow64/d3d12.dll").read_text(), "x32")

    def test_conflict_before_any_changes(self):
        path = self.windows / "syswow64/d3d12core.dll"
        path.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            games["configure"](self.prefix, self.lib)
        self.assertEqual(path.read_bytes(), b"existing")
        self.assertFalse(list((self.windows / "system32").iterdir()))

    def test_distinct_profiles(self):
        name = games["profile_id"]
        self.assertNotEqual(name("wine", "abc"), name("vulkan", "abc"))
        for invalid in ("", "../game", "x" * 37):
            with self.assertRaises(ValueError):
                name("wine", invalid)

    def test_reject_corrupt_archive(self):
        archive = self.prefix / "dxvk.tar.gz"
        archive.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            builder["verify"](archive)


if __name__ == "__main__":
    unittest.main()
