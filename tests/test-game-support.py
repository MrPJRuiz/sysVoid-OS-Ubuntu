import io
from pathlib import Path
import runpy
import tempfile
import unittest

support = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                              "packages/sysvoid-games/usr/share/sysvoid-games/support.py"))


class GameSupport(unittest.TestCase):
    def test_local_network(self):
        source = self.root / "dev"
        sample, report = support["network_sample"], support["network_report"]
        self.assertEqual(sample(source), {})
        def write(rx, tx, drops):
            line = f"{rx} 1 0 {drops} 0 0 0 0 {tx} 2 0 0 0 0 0 0"
            source.write_text(f"lo: {line}\neth0: {line}\nbad: 1")
            return sample(source)
        before = write(30, 20, 1)
        after = write(2000030, 500020, 4)
        self.assertEqual(list(before), ["eth0"])
        text = report(before, after, 2)
        for token in ("8.00 Mbps", "2.00 Mbps", "3 local drops"):
            self.assertIn(token, text)
        self.assertEqual(report(after, before, 2), "Sampling…")
        self.assertEqual(report({}, before, 2), "Sampling…")
        self.assertEqual(report(before, after, 0), "Sampling…")

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_refuse_invalid_runtime(self):
        for cpu in ("x86", "x64"):
            with self.assertRaisesRegex(ValueError, "Checksum"):
                support["fetch"](cpu, self.root, lambda *a, **kw: io.BytesIO(b"bad"))
        self.assertFalse(list(self.root.iterdir()))

    def test_reject_bad_directx_before_extraction(self):
        (self.root / "directx_Jun2010_redist.exe").write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "Checksum"):
            support["native_directx"](self.root, self.root / "unused")
        self.assertFalse((self.root / "unused").exists())

    def test_cache_integrity(self):
        target = self.root / "vc_redist.x64.exe"
        target.write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "Checksum"):
            support["fetch"]("x64", self.root)
        self.assertEqual(target.read_bytes(), b"damaged")

    def test_machine(self):
        file = self.root / "game.exe"
        for code, arch in [(0x14c, "x86"), (0x8664, "x64"), (0, None)]:
            file.write_bytes(b"MZ" + bytes(58) + (64).to_bytes(4, "little") +
                             b"PE\0\0" + code.to_bytes(2, "little"))
            self.assertEqual(support["architecture"](file), arch)
        file.write_bytes(b"MZ")
        self.assertIsNone(support["architecture"](file))

    def test_directx(self):
        game = self.root / "bin/x64/game.exe"
        installer = self.root / "_CommonRedist/DirectX/Jun2010/DXSETUP.exe"
        installer.parent.mkdir(parents=True)
        installer.touch()
        self.assertEqual(support["directx"](game), installer)

    def test_controller_filter(self):
        for n, kind in enumerate(("KEYBOARD", "JOYSTICK")):
            event = self.root / f"event{n}"
            (event / "device").mkdir(parents=True)
            (event / "device/name").write_text(kind)
            (event / "dev").write_text(f"13:{n}")
            (self.root / f"c13:{n}").write_text(f"E:ID_INPUT_{kind}=1\n")
        rows = support["controllers"](self.root, self.root)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0].startswith("JOYSTICK"))


if __name__ == "__main__":
    unittest.main()
