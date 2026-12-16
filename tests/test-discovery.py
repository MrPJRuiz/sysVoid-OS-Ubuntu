from pathlib import Path
import runpy
import tempfile
import unittest

tools = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                          "packages/sysvoid-games/usr/share/sysvoid-games/discovery.py"))


class Discovery(unittest.TestCase):
    def test_battle_profiles(self):
        scan = tools["store_games"]
        root = self.home
        drive = root / "proton-battlenet/prefix/drive_c"
        game = drive / "Program Files (x86)/World of Warcraft/_retail_/Wow.exe"
        game.parent.mkdir(parents=True)
        game.touch()
        shortcut = ("Battle.net", "proton-battlenet", "GE-Proton", "shortcut", "abc")
        links = [shortcut, ("Battle.net", "other", "Wine", "shortcut", "xyz")]
        expected = [("World of Warcraft", "Battle.net", "proton-battlenet", "abc")]
        self.assertEqual(scan(root, links * 2), expected)
        self.assertEqual(scan(root, links[1:]), [])
        moved = drive / "Games/World of Warcraft/_retail_/Wow.exe"
        moved.parent.mkdir(parents=True)
        game.rename(moved)
        self.assertEqual(scan(root, links), expected)
        moved.unlink()
        self.assertEqual(scan(root, links), [])

    def test_epic_refresh(self):
        import json
        drive = self.home / "epic/prefix/drive_c"
        manifests = drive / "ProgramData/Epic/EpicGamesLauncher/Data/Manifests"
        manifests.mkdir(parents=True)
        game = drive / "Games/Demo/Bin/demo.exe"
        game.parent.mkdir(parents=True)
        game.touch()
        record = dict(DisplayName="Demo", InstallLocation=r"C:\Games\Demo",
                      LaunchExecutable=r"Bin\demo.exe", LaunchCommand="ignore")
        links = [("Epic Games Launcher", "epic", "Wine", "shortcut", "key")]
        def scan():
            for name in ("one.item", "two.item"):
                (manifests / name).write_text(json.dumps(record))
            return tools["store_games"](self.home, links)
        (manifests / "broken.item").write_text("{")
        self.assertEqual(scan(), [("Demo", "Epic Games", "epic", "key")])
        record["bIsIncompleteInstall"] = True
        self.assertEqual(scan(), [])
        record["bIsIncompleteInstall"] = False
        record["LaunchExecutable"] = "../Demo/Bin/demo.exe"
        self.assertEqual(scan(), [])
        record["LaunchExecutable"] = "Bin/demo.exe"
        game.parent.rename(game.parent.with_name("real"))
        game.parent.symlink_to("real")
        self.assertEqual(scan(), [])

    def test_steam_advisory(self):
        self.assertIn("RICOCHET", tools["steam_warning"]("1938090"))
        self.assertEqual(tools["steam_action"]("1938090"), ("View in Steam", "steam://store/1938090"))
        self.assertFalse(tools["steam_warning"]("10180"))
        self.assertEqual(tools["steam_action"]("10180"), ("Play in Steam", "steam://rungameid/10180"))
        with self.assertRaises(ValueError):
            tools["steam_action"]("1938090/extra")

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.apps = self.home / ".local/share/Steam/steamapps"
        self.apps.mkdir(parents=True)

    def manifest(self, apps, key, flags=4, name="My Game"):
        (apps / "common" / name).mkdir(parents=True, exist_ok=True)
        (apps / f"appmanifest_{key}.acf").write_text(
            f'"appid" "{key}"\n"name" "{name}"\n"StateFlags" "{flags}"\n"installdir" "{name}"\n')

    def test_installed_proton_tools(self):
        self.manifest(self.apps, 123)
        self.manifest(self.apps, 456, name="Proton Experimental")
        self.manifest(self.apps, 789, name="Proton Incomplete")
        (self.apps / "common/Proton Experimental/proton").touch()
        self.assertEqual(tools["steam_inventory"](self.home),
                         ([("123", "My Game")], ["Proton Experimental"]))

    def test_multiple_libraries_and_deduplication(self):
        extra = self.home / "External Drive"
        self.manifest(self.apps, 123)
        self.manifest(extra / "steamapps", 123)
        self.manifest(extra / "steamapps", 456, 6, "Another")
        (self.apps / "libraryfolders.vdf").write_text(f'\t"path"\t"{extra}"\n')
        self.assertEqual(tools["steam_games"](self.home), [("456", "Another"), ("123", "My Game")])

    def test_skip_incomplete_and_invalid(self):
        self.manifest(self.apps, 123, 2)
        self.manifest(self.apps, 456, name="Proton Experimental")
        (self.apps / "appmanifest_789.acf").write_bytes(b"\xff")
        self.manifest(self.apps, 111, name="Missing")
        (self.apps / "common/Missing").rmdir()
        self.assertEqual(tools["steam_games"](self.home), [])

    def test_launch_id(self):
        self.assertEqual(tools["steam_uri"]("42"), "steam://rungameid/42")
        for key in ["", "0", "1/foo", "2 --flag", "4294967296", "1\n"]:
            with self.assertRaises(ValueError):
                tools["steam_uri"](key)

    def test_profile_scan(self):
        for renderer in ("wine", "vulkan"):
            drive = self.home / f"game-{renderer}-demo/prefix/drive_c"
            (drive / "windows").mkdir(parents=True)
            for path in ["windows/system.exe", "unins000.exe", "Arcade.EXE", "setup.exe"]:
                (drive / path).touch()
            (drive / "loop").symlink_to(drive, target_is_directory=True)
            (drive / "linked.exe").symlink_to(drive / "Arcade.EXE")
        rows = tools["windows_games"](self.home)
        self.assertEqual(sorted((p.name, name, mode) for p, name, mode in rows),
                         [("Arcade.EXE", "demo", 0), ("Arcade.EXE", "demo", 2)])


if __name__ == "__main__":
    unittest.main()
