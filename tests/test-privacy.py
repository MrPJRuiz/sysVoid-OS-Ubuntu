import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
transfer = runpy.run_path(str(ROOT / "packages/sysvoid-control/usr/bin/sysvoid-transfer"))


class Privacy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def package(self, city=None):
        env = os.environ.copy()
        env.pop("SYSVOID_PERSONAL_CITY_FILE", None)
        if city is not None:
            path = self.root / "input"
            path.write_text(city)
            env["SYSVOID_PERSONAL_CITY_FILE"] = str(path)
        out = self.root / "out"
        subprocess.run(["bash", "scripts/build-control.sh", out], cwd=ROOT, env=env, check=True)
        subprocess.run(["dpkg-deb", "-R", out / "sysvoid-control.deb", self.root / "pkg"], check=True)
        return self.root / "pkg"

    def test_standard_contains_no_location(self):
        self.assertFalse(list(self.package().rglob("personal-city.json")))

    def test_private_defaults_to_root_only(self):
        pkg = self.package('["Example", 10, 20]')
        self.assertEqual((pkg / "usr/share/sysvoid/personal-city.json").stat().st_mode & 0o777, 0o600)
        self.assertIn("u:1000:r--,g::---,m::r--,o::---", (pkg / "DEBIAN/postinst").read_text())

    def test_reject_extra_fields(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.package('["Example", 10, 20, "extra"]')

    def test_folder_replaced_during_confirmation(self):
        source = self.root / "source"
        folder = source / "Documents"
        folder.mkdir(parents=True)
        (folder / "note").touch()
        dest = self.root / "copy"

        def swap(*args):
            folder.rename(self.root / "original")
            folder.symlink_to(self.root / "original")

        with self.assertRaises(OSError):
            transfer["migrate"](source, dest, ["Documents"], swap)
        self.assertFalse((dest / "Documents/note").exists())
        self.assertTrue((dest / "INCOMPLETE").exists())


if __name__ == "__main__":
    unittest.main()
