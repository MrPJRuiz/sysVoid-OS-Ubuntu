from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest

center = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                            "packages/sysvoid-games/usr/bin/sysvoid-gaming-center"))


class Center(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root / "Arcade & Friends.EXE"
        self.game.touch()

    def test_persistent_edit(self):
        db = center["library"](self.root)
        values = ("Arcade", str(self.game), "demo", 0, False)
        key = center["save"](db, None, values)
        with self.assertRaises(sqlite3.IntegrityError):
            center["save"](db, None, values)
        center["save"](db, key, (*values[:3], 1, True))
        db.close()
        db = center["library"](self.root)
        rows = db.execute("SELECT * FROM games").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(tuple(rows[0]), (key, *values[:3], 1, 1, "standard"))
        db.close()

    def test_per_game_graphics(self):
        self.assertEqual(center["command"](self.game, "demo", 1, True),
                         [center["LAUNCHER"], "--profile", "demo", "--choose-gpu", "--hud", str(self.game)])
        self.assertEqual(center["command"](self.game, "demo", 2, True),
                         [center["LAUNCHER"], "--profile", "demo", "--renderer", "wine", str(self.game)])

    def test_performance_profile(self):
        db = center["library"](self.root)
        values = ("Arcade", str(self.game), "demo", 0, 2)
        center["save"](db, None, values, "boost")
        db.close()
        db = center["library"](self.root)
        row = db.execute("SELECT * FROM games").fetchone()
        self.assertEqual(row["preset"], "boost")
        self.assertEqual(row["hud"], 2)
        self.assertEqual(center["command"](self.game, "demo", 0, 2, "boost"),
                         [center["LAUNCHER"], "--profile", "demo", "--preset", "boost",
                          "--metrics", str(self.game)])
        with self.assertRaises(ValueError):
            center["command"](self.game, "demo", 2, 0, "quiet")
        db.close()

    def test_recommendation_filter(self):
        lookup = center["recommended_nvidia"]
        self.assertEqual(lookup("nvidia-driver-600-open linux-modules-nvidia"), "nvidia-driver-600-open")
        self.assertIsNone(lookup("nvidia-driver-600-server"))
        self.assertIsNone(lookup("other-driver"))

    def test_input(self):
        installer = self.root / "setup.msi"
        installer.touch()
        self.assertEqual(center["command"](installer, "install", 0, False)[-1], str(installer))
        with self.assertRaises(FileNotFoundError):
            center["command"](self.root / "missing.exe", "demo", 0, False)
        for file, name in [(self.root, "demo"), (self.game, "../demo"), (Path(__file__), "demo")]:
            with self.assertRaises(ValueError):
                center["command"](file, name, 0, False)


if __name__ == "__main__":
    unittest.main()
