"""Launcher tests never execute Windows software on the build host."""
import importlib.util
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "packages/sysvoid-windows/usr/bin/sysvoid-windows"
app = runpy.run_path(str(LAUNCHER))
spec = importlib.util.spec_from_file_location("image", ROOT / "scripts/build-image.py")
image = importlib.util.module_from_spec(spec)
spec.loader.exec_module(image)


class WindowsTests(unittest.TestCase):
    def test_names(self):
        for name in ("", ".", "..", "../x", "/tmp", "a/b", "app\n", "a" * 49):
            with self.assertRaises(ValueError):
                app["location"](name)
        self.assertNotEqual(app["location"]("demo"), app["location"]("demo-2"))

    def test_args(self):
        with tempfile.TemporaryDirectory() as d:
            for ext, args in (("ExE", []), ("MSI", ["msiexec.exe", "/i"])):
                path = Path(d) / f"setup $x ; test.{ext}"
                path.touch()
                cmd = app["command"](app["program"](path), ["/qn", "one two"])
                self.assertEqual(cmd[1:], [*args, str(path.resolve()), "/qn", "one two"])
            bad = Path(d) / "bad.exe.txt"
            bad.touch()
            with self.assertRaises(ValueError):
                app["program"](bad)

    def test_failed_init_is_retryable(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, HOME=d), \
                patch("subprocess.run") as run:
            with self.assertRaises(ValueError):
                app["prepare"]("test")
            self.assertFalse((app["location"]("test") / "ready").exists())
            self.assertIn("mscoree,mshtml=", run.call_args_list[0].kwargs["env"]["WINEDLLOVERRIDES"])

    def test_runtime_lock(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "wine.deb").write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "mismatched"):
                image.stage_windows({}, path, path)

    def test_package(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            builds = []
            for name in ("one", "two"):
                subprocess.run(["bash", ROOT / "scripts/build-windows.sh", work / name], check=True)
                builds.append(next((work / name).glob("*.deb")))
            self.assertEqual(builds[0].read_bytes(), builds[1].read_bytes())
            subprocess.run(["dpkg-deb", "-x", builds[0], work / "pkg"], check=True)
            binary = work / "pkg/usr/bin/sysvoid-windows"
            self.assertTrue(os.access(binary, os.X_OK))
            self.assertEqual(binary.read_bytes(), LAUNCHER.read_bytes())
            entry = work / "pkg/usr/share/applications/org.sysvoid.Windows.desktop"
            self.assertIn("Exec=/usr/bin/sysvoid-windows open %f", entry.read_text())


if __name__ == "__main__":
    unittest.main()
