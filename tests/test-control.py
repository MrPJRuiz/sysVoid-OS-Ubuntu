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
    def test_studio_presets(self):
        studio = runpy.run_path(str(USR / "bin/sysvoid-themes"))
        default = studio["DEFAULT"]
        for invalid in (dict(rain=True), dict(rain=4), dict(wall="~/wall"),
                        dict(command="run"), dict(accent="unknown")):
            with self.assertRaises(ValueError):
                studio["validate"](default | invalid)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config/themes.json"
            studio["save"](path, "Night", default)
            saved = path.read_bytes()
            for name in ("Night", "", "sysVoid OS"):
                with self.assertRaises(ValueError):
                    studio["save"](path, name, default | dict(rain=0))
            self.assertEqual(saved, path.read_bytes())


    @patch("subprocess.run")
    def test_catalog(self, run):
        self.assertEqual(set(control["CATALOG"]) | {"gufw"}, admin["APPS"])
        for args in [("install", []), ("install", ["--help"]), ("update", ["vlc"]),
                     ("install", ["/tmp/foo.deb"]), ("other", [])]:
            with self.assertRaises(ValueError):
                admin["perform"](*args)
        run.assert_not_called()
        admin["perform"]("install", ["gimp"])
        self.assertEqual(run.call_args.args[0][-2:], ("install", "gimp"))

    def test_catalog_descriptions(self):
        self.assertNotIn("gufw", control["CATALOG"])
        self.assertIn("Security", control["SECTIONS"])
        for title, description in control["CATALOG"].values():
            self.assertTrue(title and len(description.split()) >= 6)

    def test_resource_rates(self):
        mem = {"MemTotal": 1024, "MemAvailable": 256, "SwapTotal": 0, "SwapFree": 0}
        first = (10, 100, 20, mem, {"vda": (2, 5), "sda": (30, 50)})
        second = (12, 200, 60, mem, {"vda": (4098, 8197), "sdb": (900, 550)})
        result = control["measurements"](first, second)
        self.assertAlmostEqual(result["CPU"][0], 0.6)
        self.assertEqual(result["Memory"][0], 0.75)
        self.assertEqual(result["Swap"][1], "Disabled")
        self.assertEqual(result["Disk activity"][1], "Read 1.0 MiB/s   •   Write 2.0 MiB/s")
        self.assertEqual(control["measurements"](first, first)["CPU"][0], 0)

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
    def test_repair_requires_snapshot(self, run):
        fn = admin["perform"]
        with patch.dict(fn.__globals__, snapshot_args=lambda _: ["timeshift", "--create"]):
            fn("repair", [])
            self.assertEqual([c.args[0][0] for c in run.call_args_list], ["timeshift", "apt-get", "apt-get"])
            self.assertIn("--no-remove", run.call_args_list[1].args[0])
            self.assertIn("--fix-broken", run.call_args_list[1].args[0])
            run.reset_mock()
            run.side_effect = subprocess.CalledProcessError(1, "timeshift")
            with self.assertRaises(subprocess.CalledProcessError):
                fn("repair", [])
            run.assert_called_once()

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
        data["checks"]["Vulkan hardware"]["detail"] = "0  Example | DISCRETE_GPU | Vulkan 1.4 | Test"
        result = {"desktop": data, "dx12_exit": 0, "manual": {}}
        self.assertIn("Incomplete GPU coverage", gate["missing"](result, True))
        result["gpu_runs"] = [{"index": 0, "name": "Example", "exit": 0}]
        self.assertEqual(gate["missing"](result, True), [])
        self.assertIn("wow-gameplay", gate["missing"](result))
        result["manual"] = {key: {"pass": True, "evidence": "fixture"} for key in gate["MANUAL"]}
        self.assertEqual(gate["missing"](result), [])
        result["dx12_exit"] = 1
        self.assertIn("DX12 and Windows runtimes", gate["missing"](result))

    @patch("subprocess.run")
    def test_hybrid_gpu_collection(self, run):
        gate = runpy.run_path(str(ROOT / "scripts/release-check.py"))
        listing = ("0  NVIDIA | DISCRETE_GPU | Vulkan 1.4 | nvidia\n"
                   "1  llvmpipe | CPU software rendering | Vulkan 1.4 | Mesa\n"
                   "2  Intel | INTEGRATED_GPU | Vulkan 1.4 | Intel")
        data = {"checks": {"Vulkan hardware": {"detail": listing}}}
        run.side_effect = [subprocess.TimeoutExpired("test", 600),
                           subprocess.CompletedProcess([], 0, "draw passed", "")]
        rows = gate["collect_dx"](data, "demo")
        self.assertEqual([r["exit"] for r in rows], [124, 0])
        self.assertEqual([c.args[0][-2:] for c in run.call_args_list],
                         [["--gpu", "0"], ["--gpu", "2"]])

    @patch("subprocess.run")
    def test_software_probe(self, run):
        gate = runpy.run_path(str(ROOT / "scripts/release-check.py"))
        data = {"checks": {"Vulkan hardware": {"detail": "No device"}}}
        run.return_value = subprocess.CompletedProcess([], 1, "", "driver error")
        row, = gate["collect_dx"](data, "demo")
        self.assertIsNone(row["index"])
        self.assertIn("driver error", row["output"])
        self.assertNotIn("--gpu", run.call_args.args[0])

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
