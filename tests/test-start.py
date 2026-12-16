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
            with self.assertRaises(ValueError):
                files["command"]("preview", exe)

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
        self.assertIn("org.sysvoid.Explorer.desktop", data)
        self.assertIn("home=@as []", data)
        self.assertIn("binding='<Super>e'\ncommand='sysvoid-explorer'", data)


if __name__ == "__main__":
    unittest.main()
