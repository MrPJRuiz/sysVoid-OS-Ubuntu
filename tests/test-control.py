from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
USR = ROOT / "packages/sysvoid-control/usr"
admin = runpy.run_path(str(USR / "lib/sysvoid/maintenance"))
control = runpy.run_path(str(USR / "bin/sysvoid-control"))
report = runpy.run_path(str(USR / "bin/sysvoid-report"))


class Control(unittest.TestCase):
    @patch("subprocess.run")
    def test_catalog(self, run):
        self.assertEqual(set(control["CATALOG"]), admin["APPS"])
        for args in [("install", []), ("install", ["--help"]), ("update", ["vlc"]),
                     ("install", ["/tmp/foo.deb"]), ("other", [])]:
            with self.assertRaises(ValueError):
                admin["perform"](*args)
        run.assert_not_called()
        admin["perform"]("install", ["gimp"])
        self.assertEqual(run.call_args.args[0][-2:], ("install", "gimp"))

    @patch("subprocess.run")
    def test_failure_stops_changes(self, run):
        fn = admin["perform"]
        for op in ["update", "driver"]:
            run.reset_mock()
            run.side_effect = [None, subprocess.CalledProcessError(1, "timeshift")]
            with patch.dict(fn.__globals__, snapshot_args=lambda _: ["timeshift", "--create"]):
                with self.assertRaises(subprocess.CalledProcessError):
                    fn(op, [])
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args.args[0][0], "timeshift")

    @patch("subprocess.run")
    def test_snapshot_before_upgrade(self, run):
        fn = admin["perform"]
        with patch.dict(fn.__globals__, snapshot_args=lambda _: ["timeshift", "--create"]):
            fn("update", [])
        self.assertEqual([item.args[0][0] for item in run.call_args_list], ["apt-get", "timeshift", "apt-get"])
        self.assertIn("--no-remove", run.call_args.args[0])

    @patch("os.statvfs")
    def test_snapshot_target(self, stats):
        stats.return_value.f_bavail = 20
        stats.return_value.f_frsize = 1024**3
        stats.return_value.f_blocks = 80
        stats.return_value.f_bfree = 22
        fn = admin["snapshot_args"]
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "config"
            with patch.dict(fn.__globals__, CONFIG=config):
                with patch("subprocess.check_output", side_effect=["overlay", "overlay"]):
                    with self.assertRaises(ValueError):
                        fn("manual")
                with patch("subprocess.check_output", side_effect=["ext4", "/dev/vda2"]):
                    with self.assertRaisesRegex(ValueError, "separate Timeshift"):
                        fn("manual")
                config.write_text('{"backup_device_uuid":"existing"}')
                self.assertNotIn("--snapshot-device", fn("manual"))

    def test_release_requires_manual_evidence(self):
        gate = runpy.run_path(str(ROOT / "scripts/release-check.py"))
        fn = report["report"]
        with patch.dict(fn.__globals__, capture=lambda *args: (0, "")):
            data = fn()
        for check in data["checks"].values():
            check["pass"] = True
        result = {"desktop": data, "dx12_exit": 0, "manual": {}}
        self.assertIn("wow-gameplay", gate["missing"](result))
        result["manual"] = {key: {"pass": True, "evidence": "fixture"} for key in gate["MANUAL"]}
        self.assertEqual(gate["missing"](result), [])
        result["dx12_exit"] = 1
        self.assertIn("DX12 and Windows runtimes", gate["missing"](result))

    def test_vm_not_qualified(self):
        fn = report["report"]
        with patch.dict(fn.__globals__, capture=lambda *args: (0, "llvmpipe CPU software rendering")):
            self.assertFalse(fn()["checks"]["Vulkan hardware"]["pass"])

    def test_reproducible_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = []
            for name in ("a", "b"):
                out = Path(tmp) / name
                subprocess.run(["bash", ROOT / "scripts/build-control.sh", out], check=True)
                results.append((out / "sysvoid-control.deb").read_bytes())
            self.assertEqual(*results)


if __name__ == "__main__":
    unittest.main()
