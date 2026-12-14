import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
spec = importlib.util.spec_from_file_location("vm", scripts / "foundation-vm.py")
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)


class FoundationTests(unittest.TestCase):
    def test_installed_boot_offline_without_iso(self):
        for mode in ("bios", "secure"):
            args = vm.command(mode, headless=True)
            self.assertNotIn("-cdrom", args)
            self.assertEqual(args[args.index("-nic") + 1], "none")
            self.assertIn("user,model=virtio-net-pci", vm.command(mode, network=True))
            self.assertEqual("-machine" in args, mode == "secure")
            self.assertEqual(any("vars.fd" in arg for arg in args), mode == "secure")
            self.assertIn("-cdrom", vm.command(mode, Path("live.iso")))

    def test_wrong_image_and_concurrent_run_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            iso = root / "media.iso"
            iso.write_bytes(b"test")
            with self.assertRaises(ValueError):
                vm.install(root / "new", "bios", iso, "0" * 64)
            self.assertFalse((root / "new").exists())
            with vm.exclusive(root, "secure"), self.assertRaises(BlockingIOError):
                with vm.exclusive(root, "secure"):
                    self.fail("Acquired second lock")

    @unittest.skipUnless(shutil.which("qemu-img"), "requires qemu-utils")
    def test_cold_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            disk = root / "secure.qcow2"
            subprocess.run(["qemu-img", "create", "-f", "qcow2", disk, "8M"], check=True)
            (root / "vars.fd").write_bytes(b"nvram")
            saved = root / "backup"
            vm.backup(root, "secure", saved)
            restored = root / "restored"
            vm.restore(saved, "secure", restored)
            self.assertEqual(vm.digest(disk), vm.digest(restored / disk.name))
            self.assertFalse(disk.samefile(restored / disk.name))
            self.assertFalse((restored / ".restore-incomplete").exists())
            with self.assertRaises(FileExistsError):
                vm.restore(saved, "secure", restored)
            with self.assertRaises(ValueError):
                vm.restore(saved, "bios", root / "wrong")
            (saved / "files/vars.fd").write_bytes(b"bad")
            with self.assertRaises(ValueError):
                vm.restore(saved, "secure", root / "corrupt")
            self.assertTrue((root / "corrupt/.restore-incomplete").exists())
            (saved / "COMPLETE").unlink()
            with self.assertRaises(ValueError):
                vm.restore(saved, "secure", root / "partial")


if __name__ == "__main__":
    unittest.main()
