import runpy
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "packages/sysvoid-control/usr/bin"


class Start(unittest.TestCase):
    def test_setup(self):
        hub = runpy.run_path(str(BIN / "sysvoid-hub"))
        control = runpy.run_path(str(BIN / "sysvoid-control"))
        rows = hub["collect"]("Setup", None)
        self.assertGreaterEqual(len(rows), 7)
        for _, detail, command in hub["START"] + hub["SETUP"] + hub["TOOLS"]:
            self.assertTrue(detail)
            if command[0] == "sysvoid-control" and len(command) > 1:
                self.assertIn(command[1], control["SECTIONS"])
        self.assertTrue(hub["matches"](rows, "import windows"))

    def test_concurrent_bookmarks(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "gtk-3.0/bookmarks"

            def create(_):
                target.parent.mkdir(exist_ok=True)
                target.write_text("file:///custom")
                return None

            glib = SimpleNamespace(get_user_config_dir=lambda: tmp, get_user_special_dir=create,
                                   UserDirectory=SimpleNamespace(**{"DIRECTORY_" + k: k for k in
                                   "DESKTOP DOCUMENTS DOWNLOAD PICTURES MUSIC VIDEOS".split()}))
            with patch.dict("sys.modules", {"gi.repository": SimpleNamespace(GLib=glib)}):
                runpy.run_path(str(BIN / "sysvoid-files"))["bookmarks"]()
            self.assertEqual(target.read_text(), "file:///custom")

    def test_files(self):
        files = runpy.run_path(str(BIN / "sysvoid-files"))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            other = folder / "sysVoid - Preview file"
            other.write_text("preserve")
            files["configure"](folder, True)
            self.assertEqual(len(list(folder.iterdir())), 3)
            files["configure"](folder, False)
            self.assertEqual(other.read_text(), "preserve")
            exe = folder / "a file; test.EXE"
            exe.touch()
            self.assertEqual(files["command"]("windows", exe), ["sysvoid-windows", "open", str(exe)])
            self.assertEqual(files["command"]("install", exe),
                             ["sysvoid-windows", "open", "--install", str(exe)])
            self.assertEqual(files["command"]("scan", exe)[-2:], ["--", str(exe)])
            share = folder / "a #1"
            share.mkdir()
            self.assertEqual(files["command"]("admin", share),
                             ["nautilus", "--new-window", "admin:" + share.as_uri()[5:]])
            link = folder / "alias"
            link.symlink_to(share)
            with self.assertRaises(ValueError):
                files["command"]("scan", link)
            with self.assertRaises(ValueError):
                files["command"]("admin", exe)
            with self.assertRaises(ValueError):
                files["command"]("preview", exe)

    def test_files_integration(self):
        hub = runpy.run_path(str(BIN / "sysvoid-hub"))
        self.assertEqual(next(cmd[0] for name, _, cmd in hub["START"] if name == "Files"), "nautilus")
        extension = BIN.parent / "share/nautilus-python/extensions/sysvoid.py"
        compile(extension.read_bytes(), str(extension), "exec")
        self.assertFalse((BIN.parent / "share/applications/org.sysvoid.Explorer.desktop").exists())

    def test_managed_catalog(self):
        from unittest.mock import patch
        hub = runpy.run_path(str(BIN / "sysvoid-hub"))
        with patch.dict(hub["managed"].__globals__, BIN=BIN), patch("shutil.which", side_effect=lambda c: c == "dpkg-query"), patch("subprocess.run") as run:
            run.return_value.stdout = "ii  vlc\nrc  gimp\nii  unknown\n"
            rows = hub["managed"]()
            self.assertEqual([r[0] for r in rows], ["VLC media player"])

    def test_navigation_title(self):
        import types
        control = runpy.run_path(str(BIN / "sysvoid-control"))
        def nested(code, name):
            return next(obj for obj in code.co_consts if isinstance(obj, types.CodeType) and obj.co_name == name)
        activate = nested(control["main"].__code__, "activate")
        select = nested(activate, "select")
        self.assertIn("title", select.co_freevars, "Section renderer must use the existing title widget")

    def test_defaults(self):
        data = (ROOT / "theme/defaults/00-sysvoid").read_text()
        for shortcut in ("<Super>e", "<Super>v", "<Alt>space", "<Control><Shift>Escape"):
            self.assertEqual(data.count(shortcut), 1)
        self.assertIn("org.sysvoid.Search.desktop", data)
        self.assertIn("org.gnome.Nautilus.desktop", data)
        self.assertIn("home=['<Super>e']", data)
        self.assertFalse((BIN / "sysvoid-explorer").exists())
        self.assertNotIn("sysvoid-explorer", data)


if __name__ == "__main__":
    unittest.main()
