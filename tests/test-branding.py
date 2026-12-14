"""Run with a native dpkg toolchain. Never execute package hooks on the host."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class BrandingTests(unittest.TestCase):
    def test_reproducible_build_and_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            results = []
            for name in ("first", "second"):
                output = tmp / name
                subprocess.run(["bash", ROOT / "scripts/build-branding.sh", output], check=True)
                deb, = output.glob("sysvoid-branding_*_all.deb")
                results.append(deb)
                subprocess.run(["sha256sum", "-c", deb.name + ".sha256"], cwd=output, check=True)
            self.assertEqual(results[0].read_bytes(), results[1].read_bytes())
            extracted = tmp / "pkg"
            subprocess.run(["dpkg-deb", "-R", results[0], extracted], check=True)
            subprocess.run(["md5sum", "--quiet", "-c", "DEBIAN/md5sums"], cwd=extracted, check=True)
            for hook in ("postinst", "prerm", "postrm"):
                path = extracted / "DEBIAN" / hook
                self.assertTrue(path.stat().st_mode & 0o111)
                subprocess.run(["sh", "-n", path], check=True)
            for line in (extracted / "usr/share/plymouth/themes/sysvoid/sysvoid.plymouth").read_text().splitlines():
                if line.startswith(("ImageDir=", "ScriptFile=")):
                    self.assertTrue((extracted / line.split("=")[1].lstrip("/")).exists())
            ET.parse(extracted / "usr/share/sysvoid/wordmark.svg")
            src = extracted / "usr/share/sysvoid/welcome.py"
            compile(src.read_bytes(), str(src), "exec")
            self.assertFalse((extracted / "etc/os-release").exists())
            self.assertFalse((extracted / "usr/lib/os-release").exists())


if __name__ == "__main__":
    unittest.main()
