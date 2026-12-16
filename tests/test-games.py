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

    def test_profile_cache(self):
        env = {"VKD3D_SHADER_CACHE_PATH": "0"}
        games["shader_cache"](env, self.prefix)
        self.assertEqual(env["VKD3D_SHADER_CACHE_PATH"], "0")
        self.assertEqual(env["MESA_SHADER_CACHE_DIR"], str(self.prefix / "shader-cache"))
        (self.lib / "shader-cache").symlink_to(self.prefix)
        with self.assertRaises(ValueError):
            games["shader_cache"]({}, self.lib)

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

    def test_report(self):
        report = """Devices:
GPU0:
    deviceType = PHYSICAL_DEVICE_TYPE_CPU
    deviceName = llvmpipe (LLVM)
    apiVersion = 1.4
    driverInfo = Mesa
GPU1:
    deviceType = PHYSICAL_DEVICE_TYPE_DISCRETE_GPU
    deviceName = Example 123
    apiVersion = 1.3
    driverName = Example
"""
        devices = games["parse_devices"](report)
        self.assertIn("software", devices[0][1])
        self.assertEqual(devices[1], ("Example 123", "DISCRETE_GPU", "1.3", "Example"))
        self.assertEqual(games["select_device"](devices, 1),
                         {"DXVK_FILTER_DEVICE_NAME": "Example 123", "VKD3D_FILTER_DEVICE_NAME": "Example 123"})

    def test_empty_report(self):
        for report in ("", "GPU0:\n deviceName = GPU"):
            with self.assertRaises(ValueError):
                games["parse_devices"](report)

    def test_ambiguous_device(self):
        devices = [("Example",), ("Example 2",)]
        for index in (-1, 0, 2):
            with self.assertRaises(ValueError):
                games["select_device"](devices, index)

    def test_cap_without_overlay(self):
        env = {}
        games["performance"](["game"], env, "standard", False, 120)
        self.assertIn("fps_limit=120", env["MANGOHUD_CONFIG"])
        self.assertIn("no_display", env["MANGOHUD_CONFIG"])
        games["performance"](["game"], env, "quiet", True, 120)
        self.assertIn("fps_limit=40", env["MANGOHUD_CONFIG"])
        self.assertNotIn("fps_limit=120", env["MANGOHUD_CONFIG"])

    def test_game_performance(self):
        env = {}
        args = ["wine", "game.exe"]
        self.assertEqual(games["performance"](args, env, "standard", False), args)
        self.assertEqual(env, {})
        self.assertEqual(games["performance"](args, env, "boost", True),
                         ["/usr/games/gamemoderun", *args])
        self.assertEqual(env["MANGOHUD"], "1")
        self.assertNotIn("no_display", env["MANGOHUD_CONFIG"])
        games["performance"](args, env, "quiet", False)
        self.assertIn("fps_limit=40", env["MANGOHUD_CONFIG"])
        self.assertIn("no_display", env["MANGOHUD_CONFIG"])

    def test_preferred_gpu(self):
        devices = [("Integrated", "INTEGRATED_GPU"), ("Dedicated", "DISCRETE_GPU")]
        choose = games["preferred_gpu"]
        self.assertEqual(choose(devices)["DXVK_FILTER_DEVICE_NAME"], "Dedicated")
        self.assertEqual(choose(devices[:1]), {})
        self.assertEqual(choose(devices + [("Other", "DISCRETE_GPU")]), {})

    def test_adapter_matches_render_device(self):
        check = games["adapter_result"]
        devices = [("AMD Radeon", "INTEGRATED_GPU", "1.4", "Mesa"),
                   ("NVIDIA RTX", "DISCRETE_GPU", "1.4", "NVIDIA")]
        for name, _, _, driver in devices:
            line = f"SVGPU 12.2 0 {name}\n"
            report, ok = check(line, devices, name)
            self.assertTrue(ok)
            self.assertIn(driver, report)
            self.assertFalse(check(line, devices * 2, None)[1])
            self.assertFalse(check(line, devices, "Other")[1])
            self.assertFalse(check(line, [], None)[1])

    def test_software_and_unverified_adapters(self):
        check = games["adapter_result"]
        cpu = [("llvmpipe", "CPU software rendering", "1.4", "Mesa")]
        for line in ("SVGPU 11.1 0 llvmpipe", "SVGPU 12.0 1 WARP"):
            detail, ok = check(line, cpu, None)
            self.assertFalse(ok)
            self.assertIn("software", detail)
        self.assertFalse(check("", cpu, None)[1])

    def test_render_result_levels(self):
        result = games["check_result"]
        self.assertIn("12.0 or higher", result("render12", 0))
        for code, level in [(40, "11.0"), (41, "11.1")]:
            self.assertIn("limited to feature level " + level, result("render12", code))
        self.assertIn("failed", result("render12", 31))

    def test_runtime_result_sources(self):
        result = games["check_result"]
        self.assertIn("native", result("runtime", 0))
        self.assertIn("ucrtbase function failed", result("runtime", 8))
        for mask in range(1, 8):
            report = result("runtime", 16 + mask)
            self.assertNotIn("native", report)
            for bit, name in enumerate(("vcruntime140", "msvcp140", "d3dx9_43")):
                self.assertEqual(name in report, bool(mask & (1 << bit)))

    def test_reject_corrupt_archive(self):
        archive = self.prefix / "dxvk.tar.gz"
        archive.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            builder["verify"](archive)


if __name__ == "__main__":
    unittest.main()
