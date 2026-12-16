import json
import runpy
from unittest.mock import patch
import importlib.util
from pathlib import Path
import hashlib
import subprocess
import tempfile
import unittest
import configparser
import xml.etree.ElementTree as ET

spec = importlib.util.spec_from_file_location("image", Path(__file__).resolve().parents[1] / "scripts/build-image.py")
image = importlib.util.module_from_spec(spec)
spec.loader.exec_module(image)


class ImageTests(unittest.TestCase):
    def test_cleanup_preserves_boot_and_desktop(self):
        trim = runpy.run_path(str(image.THEME / "trim-target.py"))
        installed = set(trim["LEGACY"] + trim["OLD"]) | {
            "ubuntu-desktop-minimal", "printer-driver-pnm2ppa", "cups", "linux-image-7.3.0-9-generic",
            "linux-modules-7.3.0-9-generic", "linux-image-7.3.0-15-generic", "linux-headers-7.3.0-15-generic"}
        self.assertEqual(trim["candidates"](installed, False), list(trim["LEGACY"]))
        installed.add("linux-modules-7.3.0-15-generic")
        self.assertEqual(trim["candidates"](installed, True), list(trim["LEGACY"]))
        self.assertEqual(trim["candidates"](installed, False), list(trim["LEGACY"] + trim["OLD"]))

    def test_cleanup_rejects_cascading_changes(self):
        safe = runpy.run_path(str(image.THEME / "trim-target.py"))["safe_plan"]
        planned = "Purg cups-browsed [2.1]\n"
        self.assertTrue(safe(planned, ["cups-browsed"]))
        for line in ("Remv cups", "Purg ubuntu-desktop-minimal", "Inst other", "Conf other"):
            self.assertFalse(safe(planned + line, ["cups-browsed"]))
        self.assertFalse(safe("", ["cups-browsed"]))

    def test_steam_and_desktop_versions(self):
        desktop = json.loads((image.ROOT / "upstream/desktop-updates.json").read_text())["packages"]
        steam = json.loads((image.ROOT / "upstream/steam-runtime.json").read_text())
        image.check_steam_versions(desktop, steam)
        steam["libjxl0.11_i386"]["Version"] = "obsolete"
        with self.assertRaisesRegex(ValueError, "libjxl"):
            image.check_steam_versions(desktop, steam)

    def test_driver_cleanup_requires_replacement(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "Missing replacement"):
                image.clean_media(root, {}, {}, root, root)
            self.assertFalse(list(root.iterdir()))


    def test_optical_shutdown(self):
        script = image.THEME / "live/usr/share/sysvoid-installer/check-optical.sh"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / "sys/class/block/sr0/device/model"
            model.parent.mkdir(parents=True)
            (root / "proc").mkdir()
            (root / "etc").mkdir()
            def check(code):
                self.assertEqual(subprocess.run(["sh", script, tmp]).returncode, code)
            check(0)
            (root / "proc/cmdline").write_text("boot=casper quiet\n")
            (root / "proc/mounts").write_text("/dev/sr0 /cdrom iso9660 ro 0 0\n")
            check(0)
            model.write_text("DVD RW\n")
            check(0)
            model.write_text("QEMU DVD-ROM    \n")
            check(1)
            (root / "proc/cmdline").write_text("boot=casper persistent\n")
            check(0)
            (root / "proc/cmdline").write_text("boot=casper\n")
            (root / "etc/casper.conf").write_text("ROOTSNAP=/dev/vdb1\n")
            check(0)
            (root / "etc/casper.conf").write_text("")
            (root / "proc/mounts").write_text("/dev/sdb1 /cdrom iso9660 ro 0 0\n")
            check(0)

    def test_browser(self):
        browser = image.THEME / "browser"
        with self.assertRaisesRegex(ValueError, "Chrome checksum"):
            image.stage_browser({}, browser / "start.html")
        prefs = json.loads((browser / "initial_preferences").read_text())
        self.assertEqual(prefs["homepage"], "file:///usr/share/sysvoid/start.html")
        self.assertIn("user_color_theme_id", prefs["extensions"]["theme"].values())
        parser = configparser.ConfigParser()
        parser.read(browser / "sysvoid-chatgpt.desktop")
        self.assertEqual(parser["Desktop Entry"]["Exec"],
                         "/usr/bin/google-chrome-stable --app=https://chatgpt.com/")
        parser.read(browser / "mimeapps.list")
        for scheme in ("http", "https"):
            self.assertEqual(parser["Default Applications"]["x-scheme-handler/" + scheme],
                             "google-chrome.desktop")
        subprocess.run(["sh", "-n", browser / "install.sh"], check=True)

    def test_runtime_candidate_drift(self):
        spec = importlib.util.spec_from_file_location("updates", image.ROOT / "scripts/desktop-updates.py")
        updates = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(updates)
        with patch.object(updates.subprocess, "check_output",
                          return_value="Package: libavcodec-extra62\nVersion: newer\n"):
            with self.assertRaisesRegex(ValueError, "libavcodec-extra62"):
                updates.audit_runtime([])

    def test_steam_lock(self):
        lock = json.loads((image.ROOT / "upstream/steam-runtime.json").read_text())
        for key in ("steam-launcher_amd64", "steam-libs-amd64_amd64",
                    "steam-libs-i386_i386", "libvulkan1_i386", "mesa-vulkan-drivers_i386"):
            self.assertIn(key, lock)
        for name, rec in lock.items():
            self.assertRegex(name, r"^[a-z0-9][a-z0-9.+-]+_(amd64|i386|all)$")
            self.assertTrue(rec["Filename"].startswith("pool/"))
            self.assertNotIn("..", Path(rec["Filename"]).parts)
            algo = "SHA256" if name.startswith("steam-") else "SHA512"
            self.assertEqual(len(bytes.fromhex(rec[algo])), 32 if algo == "SHA256" else 64)
        subprocess.run(["sh", "-n", image.THEME / "install-steam.sh"], check=True)

    def test_steam_rejects_corrupt_package(self):
        lock = json.loads((image.ROOT / "upstream/steam-runtime.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            pool = Path(directory)
            (pool / (next(iter(lock)) + ".deb")).write_bytes(b"bad package")
            with self.assertRaisesRegex(ValueError, "Steam package mismatch"):
                image.stage_steam({}, pool)

    def test_desktop_snapshot(self):
        lock = json.loads((image.ROOT / "upstream/desktop-updates.json").read_text())
        self.assertEqual(lock["release"], "stonking")
        self.assertTrue(set(lock["additions"]) <= lock["packages"].keys())
        for name, rec in lock["packages"].items():
            self.assertRegex(name, r"^[a-z0-9][a-z0-9.+-]+$")
            self.assertRegex(rec["SHA512"], r"^[a-f0-9]{128}$")
            self.assertTrue(rec["Filename"].startswith("pool/"))
            self.assertNotIn("..", Path(rec["Filename"]).parts)
        subprocess.run(["sh", "-n", image.THEME / "apply-updates.sh"], check=True)
        subprocess.run(["bash", "-n", image.ROOT / "scripts/build-python.sh"], check=True)

    def test_graphics_selection(self):
        supported = runpy.run_path(str(image.THEME / "nvidia-match.py"))["supported"]
        pattern = "nvidia(pci:v000010DEd00001E02sv*sd*bc03sc*i*)"
        gpu = "pci:v000010DEd00001E02sv00000000sd00000000bc03sc00i00"
        older = gpu.replace("1E02", "0A65")
        amd = gpu.replace("10DE", "1002")
        self.assertTrue(supported(pattern, [gpu, amd]))
        for devices in ([], [older], [amd], [gpu, older], [gpu.replace("bc03", "bc04")]):
            self.assertFalse(supported(pattern, devices))
        self.assertFalse(supported("", [gpu]))

    def test_desktop_components(self):
        lock = json.loads((image.ROOT / "upstream/desktop-updates.json").read_text())
        self.assertTrue(set(lock["nvidia"]) <= set(lock["additions"]))
        self.assertIn("nvidia-driver-620-open", lock["nvidia"])
        self.assertIn("linux-modules-nvidia-620-open-generic", lock["nvidia"])
        for package in ("gnome-sushi", "python3-nautilus", "clamav", "openjdk-27-jdk", "ffmpeg", "libavcodec-extra62",
                        "gstreamer1.0-plugins-bad", "gstreamer1.0-plugins-ugly",
                        "linux-firmware-amd-graphics", "mesa-va-drivers"):
            self.assertIn(package, lock["packages"])
            self.assertNotIn(package, lock["nvidia"])
        self.assertNotIn("ea", lock["packages"]["openjdk-27-jdk"]["Version"])
        priorities = dict((line.split()[1], int(line.split()[2])) for line in
                          (image.THEME / "address-policy").read_text().splitlines()
                          if line.startswith("precedence "))
        self.assertGreater(priorities["::/0"], priorities["::ffff:0:0/96"])

    def test_reject_corrupt_update(self):
        lock = json.loads((image.ROOT / "upstream/desktop-updates.json").read_text())
        first = next(iter(lock["packages"]))
        with tempfile.TemporaryDirectory() as directory:
            pool = Path(directory)
            (pool / (first + ".deb")).write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "Ubuntu update mismatch"):
                image.stage_updates({}, pool, pool / "python.deb", pool)

    def test_sysvoid_profile(self):
        profile = image.ROOT / "profiles/sysvoid"
        defaults = configparser.ConfigParser()
        defaults.read(image.THEME / "defaults/00-sysvoid")
        background = defaults["org/gnome/desktop/background"]
        path = ET.parse(profile / "usr/share/gnome-background-properties/sysvoid.xml").findtext("wallpaper/filename")
        self.assertEqual(background["picture-uri"], f"'file://{path}'")
        self.assertEqual(background["picture-uri-dark"], background["picture-uri"])
        for asset in (profile / image.ART, profile / path.lstrip("/")):
            self.assertEqual(asset.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(defaults["org/gnome/shell/extensions/dash-to-dock"]["dock-position"], "'BOTTOM'")
        icons = profile / "usr/share/icons" / defaults["org/gnome/desktop/interface"]["icon-theme"].strip("'")
        self.assertTrue((icons / "index.theme").is_file())
        for icon in icons.rglob("*.svg"):
            self.assertEqual(ET.parse(icon).getroot().tag, "{http://www.w3.org/2000/svg}svg")
        for name in ("fill.png", "track.png", "sysvoid.script", "sysvoid.plymouth", "grub.txt"):
            self.assertTrue((image.THEME / name).is_file())

    def test_installer_branding(self):
        provision = image.ROOT / "profiles/sysvoid/usr/share/desktop-provision"
        config = (provision / "whitelabel.yaml").read_text()
        self.assertIn("app-name: sysVoid OS", config)
        for page in ("locale", "try-or-install", "refresh", "done"):
            self.assertIn(f"  {page}:\n    image: install.svg\n    image-dark: install.svg", config)
        live = image.profile_files(image.THEME / "live", set())
        hook = live["usr/share/sysvoid-installer/activate.sh"]
        subprocess.run(["sh", "-n", hook], check=True)
        subprocess.run(["bash", "-n", image.ROOT / "scripts/build-installer.sh"], check=True)
        self.assertIn("sha256sum -c", hook.read_text())
        self.assertFalse((image.ROOT / "profiles/sysvoid/usr/share/sysvoid-installer").exists())

    def test_live_slides(self):
        provision = Path("usr/share/desktop-provision")
        slides = image.THEME / "live" / provision / "slides"
        for index in range(1, 4):
            slide = ET.parse(slides / str(index) / "slide_en_US.html")
            src = slide.find(".//img").attrib["src"]
            base = image.ROOT / "profiles/sysvoid"
            asset = (base / provision / "slides" / str(index) / src).resolve()
            self.assertTrue(asset.is_relative_to(base) and asset.is_file())

    def test_offline_branding(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {}
            image.stage_branding(files, set(), Path(tmp))
            self.assertEqual(image.file_mode(image.HOOK), "755")
            self.assertEqual(image.file_mode(image.PACKAGE), "644")
            subprocess.run(["sh", "-n", files[image.HOOK]], check=True)
            package = subprocess.check_output(
                ["dpkg-deb", "-f", files[image.PACKAGE], "Package"], text=True)
            self.assertEqual(package.strip(), "sysvoid-branding")
            # Never invoke curtin or dpkg against the build machine.
            result = subprocess.run(["/bin/sh", files[image.HOOK]], env={
                "TARGET_MOUNT_POINT": "/", "PATH": tmp})
            self.assertNotEqual(result.returncode, 0)

    def test_curtin_collisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            for files, original in (({}, {"curtin S 1 777 0 0 other"}),
                                    ({image.HOOK: Path(tmp)}, set())):
                with self.assertRaisesRegex(ValueError, "Existing curtin"):
                    image.stage_branding(files, original, Path(tmp))

    def test_new_directory_cannot_replace_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            (profile / "etc/new").mkdir(parents=True)
            (profile / "etc/new/file").write_text("new")
            original = {"etc D 1 755 0 0"}
            self.assertIn("etc/new/file", image.profile_files(profile, original))
            with self.assertRaises(ValueError):
                image.profile_files(profile, original | {"etc/new S 1 777 0 0 other"})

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
