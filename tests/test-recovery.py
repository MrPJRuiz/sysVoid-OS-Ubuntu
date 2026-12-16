"""Run a local restic backup, integrity check and non-destructive restore."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Recovery(unittest.TestCase):
    @unittest.skipUnless(shutil.which("restic"), "install restic to exercise backup and recovery")
    def test_restore_personal_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            sample = home / "sample"
            (sample / "Save Games").mkdir(parents=True)
            (sample / ".config").mkdir()
            (sample / "Save Games/slot 1").write_bytes(os.urandom(1024 * 1024))
            (sample / ".config/settings").write_text("preferences")
            (sample / "settings").symlink_to(".config/settings")
            key = root / "key"
            key.write_text(os.urandom(32).hex())
            env = {"HOME": str(home), "PATH": os.environ["PATH"],
                   "RESTIC_REPOSITORY": str(root / "repository"),
                   "RESTIC_PASSWORD_FILE": str(key)}
            for args in (["init"], ["backup", "sample"], ["check", "--read-data"],
                         ["restore", "latest", "--target", "recover", "--verify"]):
                subprocess.run(["restic", *args], cwd=home, env=env, check=True, timeout=120)
            restored = home / "recover/sample"
            self.assertEqual((restored / "settings").readlink(), Path(".config/settings"))
            for name in ("Save Games/slot 1", ".config/settings"):
                self.assertEqual((sample / name).read_bytes(), (restored / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
