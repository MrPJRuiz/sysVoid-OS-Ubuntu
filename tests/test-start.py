import runpy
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

    def test_defaults(self):
        data = (ROOT / "theme/defaults/00-sysvoid").read_text()
        for shortcut in ("<Super>e", "<Super>v", "<Alt>space", "<Control><Shift>Escape"):
            self.assertEqual(data.count(shortcut), 1)
        self.assertIn("org.sysvoid.Search.desktop", data)


if __name__ == "__main__":
    unittest.main()
