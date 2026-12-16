import runpy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

BIN = Path(__file__).resolve().parents[1] / "packages/sysvoid-windows/usr/bin"
manager = runpy.run_path(str(BIN / "sysvoid-app-manager"))
launcher = runpy.run_path(str(BIN / "sysvoid-windows"))


class Manager(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.base = root / "test"
        self.menu = root / "apps"
        self.desktop = root / "Desktop"
        self.links = self.base / "prefix/drive_c/users/test/Desktop"
        self.links.mkdir(parents=True)
        (self.base / "ready").touch()

    @patch("subprocess.run")
    def test_native_links_and_cleanup(self, proc):
        link = self.links / "Example 100% $HOME.lnk"
        link.touch()
        for _ in range(2):
            manager["sync"](self.base, self.menu, self.desktop)
        for folder in (self.menu, self.desktop):
            path, = folder.glob("*.desktop")
            self.assertEqual(path.stat().st_mode & 0o777, 0o700)
            command, = [s for s in path.read_text().splitlines() if s.startswith("Exec=")]
            self.assertRegex(command, r"^Exec=/usr/bin/sysvoid-app-manager --launch test [0-9a-f]{24}$")
        self.assertEqual(proc.call_count, 1)
        other = self.menu / "untouched.desktop"
        other.touch()
        link.unlink()
        manager["sync"](self.base, self.menu, self.desktop)
        self.assertEqual(list(self.menu.glob("*")), [other])
        self.assertFalse(list(self.desktop.glob("*")))

    def test_skip_untrusted_links(self):
        (self.links / "Link.lnk").symlink_to("/etc/hosts")
        (self.links / "Uninstall Game.lnk").touch()
        (self.links / "Startup").mkdir()
        (self.links / "Startup/Ignore.lnk").touch()
        self.assertEqual(manager["targets"](self.base), {})

    def test_inventory_separates_profiles(self):
        (self.links / "Test.lnk").touch()
        manager["backup"](self.base, self.base.parent / "proton-test")
        (self.base.parent / "proton-test/umu").touch()
        rows = manager["inventory"](self.base.parent)
        self.assertEqual([(r[1], r[2]) for r in rows],
                         [("proton-test", "GE-Proton"), ("test", "Wine")])

    def test_msi_registry(self):
        guid = "{323020A8-0868-4982-8608-122298945ACB}"
        for branch in ("", "Wow6432Node\\\\"):
            path = self.base / "prefix/system.reg"
            path.write_text("[Software\\\\" + branch +
                            r"Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + guid + "] 123\n"
                            '"DisplayName"="Demo"\n"WindowsInstaller"=dword:00000001\n')
            self.assertEqual(manager["msi_products"](self.base), {guid: "Demo"})
            path.write_text(path.read_text().replace(guid, "unsafe"))
            self.assertEqual(manager["msi_products"](self.base), {})

    @patch("subprocess.run")
    def test_msi_maintenance(self, run):
        service = manager["service_msi"]
        guid = "{323020A8-0868-4982-8608-122298945ACB}"
        app = dict(launcher, prepare=lambda name: {})
        with patch.dict(service.__globals__, msi_products=lambda base: {guid: "Demo"},
                        dialog=lambda *args: None, refresh=lambda base: None):
            service(self.base, app, "repair", guid)
            self.assertEqual(run.call_args.args[0][2:], [
                "/i", guid, "REINSTALL=ALL", "REINSTALLMODE=omus", "/passive", "/norestart"])
            service(self.base, app, "msi", guid)
            self.assertEqual(run.call_args.args[0][2:], ["/x", guid, "/passive", "/norestart"])
            with self.assertRaises(ValueError):
                service(self.base, app, "repair", "unknown")
            self.assertEqual(run.call_count, 2)

    def test_both_backup_formats(self):
        archive = self.base.parent / "archives"
        for target in (archive / "game-a-20261216-100000", archive / "123456789" / "game-b"):
            manager["backup"](self.base, target)
        (archive / "game-c-20261216-100000").symlink_to(self.base)
        entries = manager["archive_entries"](archive)
        self.assertEqual(sorted(name for _, name, _ in entries), ["game-a", "game-b"])
        for path, name, _ in entries:
            dest = self.base.parent / name
            manager["backup"](path, dest)
            self.assertTrue((dest / "ready").is_file())

    def test_backup_is_additive(self):
        destination = self.base.parent / "copy"
        (self.base / "link").symlink_to("ready")
        manager["backup"](self.base, destination)
        self.assertTrue((destination / "link").is_symlink())
        with self.assertRaises(ValueError):
            manager["backup"](self.base, destination)

    def test_keep_wine_profiles(self):
        name = self.base.parent / "proton-battlenet"
        self.assertTrue(launcher["proton_profile"](name))
        name.mkdir()
        (name / "ready").touch()
        self.assertFalse(launcher["proton_profile"](name))
        (name / "umu").touch()
        self.assertTrue(launcher["proton_profile"](name))

    @patch("subprocess.run")
    def test_proton_launcher(self, proc):
        (self.base / "umu").touch()
        path = self.base / "prefix/drive_c/Program Files (x86)/Battle.net/Battle.net Launcher.exe"
        path.parent.mkdir(parents=True)
        path.touch()
        manager["sync"](self.base, self.menu, self.desktop)
        shortcut, = self.desktop.glob("*.desktop")
        key = shortcut.read_text().split(" --launch test ")[1].splitlines()[0]
        manager["launch"](self.base, key, {"proton_run": proc})
        proc.assert_called_with(self.base, path, [])
        path.unlink()
        manager["sync"](self.base, self.menu, self.desktop)
        self.assertFalse(shortcut.exists())

    def test_game_setup(self):
        for file, name in [("Battle.net-Setup.exe", "battlenet"), ("EpicInstaller.msi", "epic"),
                           ("EAappInstaller.exe", "ea"), ("UbisoftConnectInstaller.exe", "ubisoft"),
                           ("GOG_Galaxy.exe", "gog"), ("other.exe", None)]:
            self.assertEqual(launcher["recommendation"](Path(file)), name)

    def test_launcher_profiles(self):
        choose = launcher["launcher_profile"]
        for available in (True, False):
            with patch.dict(choose.__globals__, proton_available=lambda: available):
                for game in ("battlenet", "gog", "ubisoft"):
                    prefix = "proton-" if available else "game-vulkan-"
                    self.assertEqual(choose(game), prefix + game)
                for game in ("ea", "epic"):
                    self.assertEqual(choose(game), "game-vulkan-" + game)

    @patch("subprocess.run")
    def test_runtime_verification(self, run):
        verify = launcher["verified_runtimes"]
        vc, dx = "Visual C++ v14", "DirectX June 2010"
        for code, expected in [(0, {vc, dx}), (17, {dx}), (18, {dx}), (19, {dx}),
                               (20, {vc}), (21, set()), (22, set()), (23, set()),
                               (8, set()), (16, set()), (127, set()), (-9, set())]:
            run.return_value.returncode = code
            self.assertEqual(verify("x86", {}), expected)
            self.assertTrue(run.call_args.args[0][1].endswith("/runtime-i686.exe"))
        run.side_effect = FileNotFoundError()
        self.assertFalse(verify("x64", {}))
        self.assertTrue(run.call_args.args[0][1].endswith("/runtime-x86_64.exe"))

    def test_runtime_hints(self):
        exe = self.base / "test.exe"
        exe.write_bytes(b"MZ\0VCRUNTIME140_1.DLL\0d3dx9_43.dll")
        self.assertEqual(launcher["dependency_hints"](exe), {"Visual C++ v14", "DirectX June 2010"})
        exe.write_bytes(b"MZ d3d12.dll")
        self.assertFalse(launcher["dependency_hints"](exe))


if __name__ == "__main__":
    unittest.main()
