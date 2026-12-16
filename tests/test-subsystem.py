import runpy
import struct
from pathlib import Path
import tempfile
from unittest import TestCase, main
from unittest.mock import patch

app = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                         "packages/sysvoid-windows/usr/bin/sysvoid-windows"))


class Subsystem(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        home = patch.object(Path, "home", return_value=self.home)
        home.start()
        self.addCleanup(home.stop)
        self.file = self.home / "My Game.exe"

    def test_pe_imports(self):
        for magic, offset in ((0x10b, 96), (0x20b, 112)):
            data = bytearray(1024)
            data[:2] = b"MZ"
            struct.pack_into("<I", data, 60, 128)
            struct.pack_into("<4sHH", data, 128, b"PE\0\0", 0, 1)
            struct.pack_into("<HHH", data, 148, 240, 0, magic)
            struct.pack_into("<I", data, 152 + offset - 4, 16)
            struct.pack_into("<II", data, 152 + offset + 8, 4096, 40)
            struct.pack_into("<III", data, 392 + 12, 4096, 512, 512)
            struct.pack_into("<I", data, 524, 4160)
            data[576:586] = b"D3D12.DLL\0"
            self.file.write_bytes(data)
            self.assertEqual(app["graphics_api"](self.file), "Direct3D 12")
            self.file.write_bytes(data[:580])
            self.assertIsNone(app["graphics_api"](self.file))
        self.file.write_bytes(b"ordinary text about d3d12.dll")
        self.assertIsNone(app["graphics_api"](self.file))

    def test_delay_imports(self):
        for magic, offset, flags in ((0x10b, 96, 0), (0x10b, 96, 1), (0x20b, 112, 1)):
            data = bytearray(1024)
            data[:2] = b"MZ"
            struct.pack_into("<I", data, 60, 128)
            struct.pack_into("<4sHH", data, 128, b"PE\0\0", 0, 1)
            struct.pack_into("<HHH", data, 148, 240, 0, magic)
            struct.pack_into("<I", data, 180, 0x400000)
            struct.pack_into("<I", data, 152 + offset - 4, 16)
            struct.pack_into("<II", data, 152 + offset + 104, 4096, 64)
            struct.pack_into("<III", data, 392 + 12, 4096, 512, 512)
            struct.pack_into("<II", data, 512, flags, 4160 if flags else 0x401040)
            data[576:586] = b"d3d12.dll\0"
            self.file.write_bytes(data)
            self.assertEqual(app["graphics_api"](self.file), "Direct3D 12")
            struct.pack_into("<I", data, 512, 7)
            self.file.write_bytes(data)
            self.assertIsNone(app["graphics_api"](self.file))

    def test_chunk_edges(self):
        block = 256 * 1024
        with self.file.open("wb") as stream:
            stream.seek(block - 3)
            stream.write(b"VCRUNTIME140_1.dll")
            stream.seek(2 * block - 1)
            stream.write(b"D3DX9_43.DLL")
        self.assertEqual(app["dependency_hints"](self.file), {"Visual C++ v14", "DirectX June 2010"})

    def test_pressure(self):
        probe = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                              "packages/sysvoid-control/usr/bin/sysvoid-benchmark"))["pressure"]
        self.assertIsNone(probe(self.file))
        self.file.write_text("some avg10=1.3 avg60=0\nfull avg10=0.05\n")
        self.assertEqual(probe(self.file), {"some": 1.3, "full": 0.05})
        self.file.write_text("some avg10=NaN\nfull avg10=0\n")
        self.assertIsNone(probe(self.file))

    def test_preserve_existing_profile(self):
        suggest = app["suggested_profile"]
        self.assertEqual(suggest(self.file, True, "Direct3D 11"), "game-vulkan-my-game")
        self.assertEqual(suggest(self.file, False, "Direct3D 11"), "my-game")
        app["location"]("my-game").mkdir(parents=True)
        self.assertEqual(suggest(self.file, True, "Direct3D 11"), "my-game")
        file = app["location"]("demo") / "prefix/drive_c/game.exe"
        self.assertEqual(suggest(file, True, "Direct3D 12"), "demo")

    def test_route_arguments(self):
        args = ["--preset", "one two"]
        cmd = app["game_command"]("game-vulkan-demo", self.file, args)
        self.assertEqual(cmd[1:], ["--renderer", "vulkan", "--profile", "demo", self.file, *args])
        self.assertIsNone(app["game_command"]("office", self.file, []))

    def test_registry_and_services(self):
        base = app["location"]("test")
        (base / "prefix").mkdir(parents=True)
        (base / "ready").touch()
        hive = base / "prefix/system.reg"
        hive.write_text(r'''[System\\ControlSet001\\Services\\RpcSs] 0
"Type"=dword:00000020
"Start"=dword:00000003
[System\\ControlSet001\\Services\\DemoDriver] 1
"Type"=dword:00000001
[System\\ControlSet001\\Services\\Other\\Parameters] 2
"Type"=dword:00000010
''')
        self.assertEqual(app["service_inventory"](hive), {"RpcSs": "Manual"})
        self.assertIn("RpcSs · Manual", app["profile_report"]("test"))
        self.assertEqual(app["service_name"](base, "rpcss"), "RpcSs")
        with self.assertRaises(ValueError):
            app["service_name"](base, "DemoDriver")
        (base / "umu").touch()
        with self.assertRaises(ValueError):
            app["service_name"](base, "RpcSs")
        hive.rename(base / "old")
        hive.symlink_to(base / "old")
        self.assertEqual(app["service_inventory"](hive), {})


if __name__ == "__main__":
    main()
