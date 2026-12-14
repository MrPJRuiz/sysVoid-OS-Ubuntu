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
            for hook in ("preinst", "postinst", "prerm", "postrm"):
                path = extracted / "DEBIAN" / hook
                self.assertTrue(path.stat().st_mode & 0o111)
                subprocess.run(["sh", "-n", path], check=True)
            for line in (extracted / "usr/share/plymouth/themes/sysvoid/sysvoid.plymouth").read_text().splitlines():
                if line.startswith(("ImageDir=", "ScriptFile=")):
                    self.assertTrue((extracted / line.split("=")[1].lstrip("/")).exists())
            ET.parse(extracted / "usr/share/sysvoid/wordmark.svg")
            profile = ROOT / "profiles/sysvoid"
            mascot = profile / "usr/share/pixmaps/sysvoid-mascot.svg"
            for base, filename in ((profile, "94-sysvoid"), (extracted, "95-sysvoid")):
                config = (base / "usr/share/gdm/dconf" / filename).read_text()
                asset = base / config.split("logo='/")[1].split("'")[0]
                self.assertEqual(asset.read_bytes(), mascot.read_bytes())
                svg = ET.parse(asset).getroot()
                for dimension in ("width", "height"):
                    self.assertTrue(64 <= int(svg.get(dimension)) <= 128)
            wallpaper = "usr/share/backgrounds/sysvoid.png"
            self.assertEqual((extracted / wallpaper).read_bytes(), (profile / wallpaper).read_bytes())
            src = extracted / "usr/share/sysvoid/welcome.py"
            compile(src.read_bytes(), str(src), "exec")
            self.assertFalse((extracted / "etc/os-release").exists())
            self.assertFalse((extracted / "usr/lib/os-release").exists())


if __name__ == "__main__":
    unittest.main()
