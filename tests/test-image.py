import importlib.util
from pathlib import Path
import hashlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("image", Path(__file__).resolve().parents[1] / "scripts/build-image.py")
image = importlib.util.module_from_spec(spec)
spec.loader.exec_module(image)


class ImageTests(unittest.TestCase):
    def test_record_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample"
            header = b"etc D 1 755 0 0\netc/a R 1 644 0 0 3 1 0\n"
            path.write_bytes(header + image.MARK + b"_abc")
            self.assertEqual(list(image.records(path, True)), [
                "etc D 1 755 0 0", "etc/a R 1 644 0 0 3 0 " + hashlib.sha256(b"abc").hexdigest()])
            path.write_bytes(header + image.MARK + b"_a")
            with self.assertRaises(ValueError):
                list(image.records(path, True))

    def test_new_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            (profile / "etc").mkdir()
            file = profile / "etc/marker"
            file.write_text("dev")
            base = {"etc D 1 755 0 0"}
            self.assertEqual(image.profile_files(profile, base), {"etc/marker": file})
            with self.assertRaises(ValueError):
                image.profile_files(profile, base | {"etc/marker S 1 777 0 0 other"})
            (profile / "link").symlink_to(file)
            with self.assertRaises(ValueError):
                image.profile_files(profile, base)


if __name__ == "__main__":
    unittest.main()
