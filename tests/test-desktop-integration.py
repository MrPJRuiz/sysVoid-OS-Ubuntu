from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "packages/sysvoid-control/usr/bin"
WIN = ROOT / "packages/sysvoid-windows/usr/bin"
hub = runpy.run_path(str(BIN / "sysvoid-hub"))
guide = runpy.run_path(str(BIN / "sysvoid-guide"))
transfer = runpy.run_path(str(BIN / "sysvoid-transfer"))
manager = runpy.run_path(str(WIN / "sysvoid-app-manager"))
launcher = runpy.run_path(str(WIN / "sysvoid-windows"))


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_native(self):
        self.assertIn(["gnome-control-center"], [r[2] for r in hub["START"]])
        defaults = (ROOT / "theme/defaults/00-sysvoid").read_text()
        self.assertIn("command='resources'", defaults)
        self.assertNotIn("org.sysvoid.Hub.desktop", defaults)
        self.assertIn("toggle-quick-settings", defaults)
        self.assertFalse((BIN.parent / "share/applications/org.sysvoid.Software.desktop").exists())
        self.assertNotIn("--watch", (WIN.parents[1] / "etc/xdg/autostart/org.sysvoid.Apps.desktop").read_text())

    def test_progress(self):
        progress = self.root / "state/setup.json"
        first, second = [r[0] for r in hub["SETUP"][:2]]
        hub["mark_step"](progress, first, True)
        hub["mark_step"](progress, second, True)
        hub["mark_step"](progress, first, False)
        self.assertEqual(hub["completed"](progress), {second})
        progress.write_text("incomplete")
        self.assertFalse(hub["completed"](progress))

    def test_rank(self):
        items = [("A", "Displays", []), ("Displays and sound", "", []), ("Displays", "", [])]
        self.assertEqual(hub["matches"](items, "displays"), items[::-1])

    def test_drivers(self):
        for name, vendor in [("card0", "0x10de"), ("card1", "0x8086")]:
            folder = self.root / name
            folder.mkdir()
            (folder / "vendor").write_text(vendor)
            (folder / "class").write_text("0x030000")
        def lookup(cmd, *args):
            return "nvidia-driver-620-open" if cmd == "ubuntu-drivers" else "installed"
        result = guide["driver_advice"](self.root, lookup)
        self.assertIn("620-open · installed", result)
        self.assertIn("Mesa", result)
        self.assertIn("No confirmed", guide["driver_advice"](self.root, lambda *args: None))

    def test_repair_simulation(self):
        check = guide["recovery"]
        with patch.dict(check.__globals__, capture=lambda *args: "" if args[0] == "dpkg" else "Conf sample"):
            self.assertIn("Conf sample", check())
        with patch.dict(check.__globals__, capture=lambda *args: None):
            self.assertIn("could not be confirmed", check())

    def test_migration_preview(self):
        folder = self.root / "Windows/Desktop"
        folder.mkdir(parents=True)
        (folder / "a.txt").write_text("abc")
        dest = self.root / "Imported"
        def decline(count, size):
            self.assertEqual((count, size), (1, 3))
            raise SystemExit(0)
        with self.assertRaises(SystemExit):
            transfer["migrate"](folder.parent, dest, ["Desktop"], decline)
        self.assertFalse(dest.exists())

    def test_runtime_cache(self):
        marker = self.root / "Visual C++ v14-x64.verified"
        other = self.root / "other.verified"
        marker.touch()
        other.touch()
        manager["invalidate_runtime_checks"](self.root)
        self.assertFalse(marker.exists())
        self.assertTrue(other.exists())
        path = self.root / "demo.exe"
        path.write_bytes(b"x" * (256 * 1024 - 2) + b"VCOMP140.dll d3dcompiler_43.dll")
        self.assertEqual(launcher["dependency_hints"](path), {"Visual C++ v14", "DirectX June 2010"})

    def test_targeted_msi(self):
        collect = hub["managed"]
        with patch.dict(collect.__globals__, BIN=WIN), patch("runpy.run_path") as run, patch("shutil.which", return_value=None):
            run.side_effect = [{"ROOT": self.root, "inventory": lambda _: [("Sample", "my-app", "Wine", "MSI", "id")]}, {"CATALOG": {}}]
            row = collect()[0]
            self.assertEqual([a[1][-3:] for a in row[2]], [["my-app", "id", "repair"], ["my-app", "id", "msi"]])


if __name__ == "__main__":
    unittest.main()
