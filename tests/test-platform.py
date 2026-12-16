import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "packages"
CONTROL = ROOT / "sysvoid-control/usr"
session, hub, transfer = (runpy.run_path(str(CONTROL / "bin" / ("sysvoid-" + x)))
                          for x in ("session", "hub", "transfer"))
save = runpy.run_path(str(ROOT / "sysvoid-windows/usr/bin/sysvoid-saves"))
admin = runpy.run_path(str(CONTROL / "lib/sysvoid/maintenance"))


class Platform(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.base = self.root / "game-wine-demo"
        self.folder = self.base / "prefix/drive_c/users/user/Saved Games"
        self.folder.mkdir(parents=True)
        (self.base / "ready").touch()
        self.vault = self.root / "vault"
        self.file = self.folder / "slot"

    def snap(self):
        return save["snapshot"](self.base, self.vault)

    def test_save_versions(self):
        self.assertIsNone(self.snap())
        self.file.write_bytes(b"one")
        first = self.snap()
        self.assertEqual(first, self.snap())
        (self.folder / "two").write_bytes(b"second")
        second = self.snap()
        slot = Path("files") / self.file.relative_to(self.base)
        self.assertTrue((first / slot).samefile(second / slot))
        self.file.write_bytes(b"changed")
        dest = self.root / "recovered"
        save["recover"](first, dest)
        self.assertEqual((dest / self.file.relative_to(self.base)).read_bytes(), b"one")
        self.assertEqual(self.file.read_bytes(), b"changed")
        with self.assertRaises(ValueError):
            save["recover"](first, dest)

    def test_corrupt_or_external(self):
        outside = self.root / "secret"
        outside.write_text("secret")
        self.file.symlink_to(outside)
        self.assertIsNone(self.snap())
        self.file.unlink()
        self.file.write_text("ok")
        v = self.snap()
        for bad in ({"../escape": "digest"}, {str(self.file): "digest"},
                    {str(self.file.relative_to(self.base)): "bad"}):
            (v / "manifest.json").write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                save["recover"](v, self.root / "restore")
            self.assertFalse((self.root / "restore").exists())

    def test_game_lease(self):
        state = self.root / "session"
        values = session["settings"]("Balanced")
        def call(k, v=None):
            if v is None:
                return values[k]
            values[k] = v
        def game():
            self.assertEqual(values, session["settings"]("Gaming"))
            session["launch_game"](lambda: 0, state, call)
            self.assertEqual(values, session["settings"]("Gaming"))
            raise RuntimeError("launch failed")
        with self.assertRaises(RuntimeError):
            session["launch_game"](game, state, call)
        self.assertEqual(values, session["settings"]("Balanced"))
        self.assertFalse(state.exists())
        session["apply"](state, "Developer", call)
        session["launch_game"](lambda: 0, state, call)
        self.assertEqual(values, session["settings"]("Developer"))

    def test_search(self):
        docs = self.root / "Documents"
        docs.mkdir()
        (docs / "sample").touch()
        (docs / ".secret").touch()
        (docs / "link").symlink_to(docs / "sample")
        rows = list(hub["local_files"](self.root))
        self.assertEqual([r[0] for r in rows], ["sample"])
        self.assertEqual(rows[0][2][0][1][:2], ["nautilus", "--select"])

    def test_bookmarks(self):
        src = self.root / "Bookmarks"
        dest = self.root / "copy.html"
        children = [dict(type="url", name="<Name>", url=url) for url in
                    ("https://example.org/", "file:///invalid", "https://secret@example.org/")]
        src.write_text(json.dumps(dict(roots=dict(bar=dict(type="folder", children=children)))))
        self.assertEqual(transfer["bookmarks"](src, dest), 1)
        self.assertIn("&lt;Name&gt;", dest.read_text())
        self.assertNotIn("secret", dest.read_text())
        with self.assertRaises(FileExistsError):
            transfer["bookmarks"](src, dest)

    def test_trial_policy(self):
        trial = runpy.run_path(str(ROOT / "sysvoid-windows/usr/bin/sysvoid-trial"))
        args = trial["command"](self.root, "trial.msi")
        self.assertEqual(args[-3:], ["msiexec.exe", "/i", "/input/trial.msi"])
        self.assertIn("--unshare-all", args)
        self.assertIn("--clearenv", args)
        self.assertNotIn("--share-net", args)
        self.assertNotIn(str(Path.home()), args)
        self.assertNotIn("--bind", args)

    def test_storage_hints(self):
        care = runpy.run_path(str(CONTROL / "bin/sysvoid-care"))
        exe = self.root / "sample.exe"
        exe.write_bytes(b"DSTORAGE.DLL")
        (self.root / "d3d12.dll").touch()
        report = care["game_report"](exe)
        self.assertIn("DirectStorage", report)
        self.assertIn("Direct3D 12", report)
        self.assertNotIn("Direct3D 11", report)

    def test_kernel(self):
        choose = admin["previous_kernel"]
        config = "submenu 'Options' 'gnulinux-advanced-aaaa' {\n"
        for version in ("7.3.0-15-generic", "7.3.0-9-generic"):
            config += f"  menuentry 'kernel' 'gnulinux-{version}-advanced-aaaa' {{\n"
        with self.assertRaises(ValueError):
            choose(config, "7.3.0-15-generic", self.root)
        for stem in ("initrd.img-", "vmlinuz-"):
            (self.root / (stem + "7.3.0-9-generic")).touch()
        self.assertEqual(choose(config, "7.3.0-15-generic", self.root),
                         "gnulinux-advanced-aaaa>gnulinux-7.3.0-9-generic-advanced-aaaa")
        with self.assertRaises(ValueError):
            choose(config, "7.3.0-9-generic", self.root)


if __name__ == "__main__":
    unittest.main()
