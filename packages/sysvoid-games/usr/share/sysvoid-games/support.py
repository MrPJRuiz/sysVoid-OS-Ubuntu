"""Game profile runtime downloads and Linux joystick discovery."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import urllib.request

# Microsoft Visual C++ v14, 14.52.37025.0, Authenticode verified on Windows.
VC = {
    "x86": ("9b86116f-5f77-4f8f-8eba-bcea3cbdddc6",
            "067b997e8e2d444eda6f5adce816fcab23154192c4c04f8eebb24b01a757f4bf"),
    "x64": ("c5d455ba-0384-409f-a5c4-c8faba4b0205",
            "7aca0477c32519e54d888102ecf02495c8c05f83d61858a73bf75958ddc29835"),
}


def fetch(arch, cache, opener=urllib.request.urlopen):
    release, expected = VC[arch]
    url = (f"https://download.visualstudio.microsoft.com/download/pr/{release}/"
           f"{expected.upper()}/VC_redist.{arch}.exe")
    return verified_download(url, expected, cache / f"vc_redist.{arch}.exe", opener)


def native_directx(cache, destination):
    archive = verified_download(
        "https://download.microsoft.com/download/8/4/a/84a35bf1-dafe-4ae8-82af-ad2ae20b6b14/directx_Jun2010_redist.exe",
        "053f76dcbb28802e23341b6a787e3b0791c0fa5c8d4d011b1044172dbf89c73b",
        cache / "directx_Jun2010_redist.exe", urllib.request.urlopen, limit=128 * 1024 * 1024)
    subprocess.run(["/usr/bin/cabextract", "-q", "-d", destination, archive], check=True)
    # Managed DirectX requires a .NET assembly cache. Keep native components only.
    for name in ("Apr2006_MDX1_x86.cab", "Apr2006_MDX1_x86_Archive.cab"):
        (destination / name).unlink()
    return destination / "DXSETUP.exe"


def verified_download(url, expected, target, opener, limit=64 * 1024 * 1024):
    cache = target.parent
    cache.mkdir(mode=0o700, exist_ok=True, parents=True)

    def verify(file):
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Checksum mismatch. Check the runtime cache at {cache}.")

    if target.is_symlink():
        raise ValueError("Unexpected runtime cache link.")
    if target.exists():
        verify(target)
        return target
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        file = Path(tmp) / target.name
        with opener(url, timeout=45) as response, file.open("xb") as out:
            while chunk := response.read(256 * 1024):
                if out.tell() + len(chunk) > limit:
                    raise ValueError("Unexpected runtime download size.")
                out.write(chunk)
        verify(file)
        os.link(file, target)
    return target


def architecture(file):
    """Determine the EXE machine type, not whether it needs a runtime."""
    try:
        if not file.is_file():
            return None
        with file.open("rb") as stream:
            header = stream.read(64)
            if len(header) != 64 or header[:2] != b"MZ":
                return None
            stream.seek(struct.unpack_from("<I", header, 60)[0])
            machine = stream.read(6)
            if machine[:4] == b"PE\0\0":
                return {b"\x4c\x01": "x86", b"\x64\x86": "x64"}.get(machine[4:])
    except OSError:
        pass
    return None


def directx(file):
    for folder in [file.parent, *list(file.parents)[1:3]]:
        if folder == folder.parent or folder.name.lower() == "drive_c":
            break
        for suffix in ("_CommonRedist/DirectX/Jun2010", "Redist/DirectX", "DirectX", "redist/directx"):
            path = folder / suffix / "DXSETUP.exe"
            if path.is_file() and not path.is_symlink():
                return path
    return None


def controllers(sysfs=Path("/sys/class/input"), udev=Path("/run/udev/data")):
    devices = []
    for event in sorted(sysfs.glob("event*")):
        try:
            dev = (event / "dev").read_text().strip()
            properties = (udev / ("c" + dev)).read_text().splitlines()
            if "E:ID_INPUT_JOYSTICK=1" not in properties:
                continue
            name = (event / "device/name").read_text().strip()
            access = os.access(Path("/dev/input") / event.name, os.R_OK)
            devices.append(name + (" · readable" if access else " · no access"))
        except OSError:
            continue
    return devices


def network_sample(source=Path("/proc/net/dev")):
    """Read cumulative bytes and local error/drop counters per interface."""
    sample = {}
    try:
        lines = source.read_text().splitlines()
    except OSError:
        return sample
    for line in lines:
        name, _, raw = line.partition(":")
        name = name.strip()
        fields = raw.split()
        if not name or name == "lo" or len(fields) < 16:
            continue
        try:
            sample[name] = tuple(int(fields[i]) for i in (0, 8, 2, 3, 10, 11))
        except ValueError:
            continue
    return sample


def network_report(previous, current, seconds):
    rows = []
    for name, values in sorted(current.items()):
        if name not in previous or seconds <= 0:
            continue
        delta = [new - old for new, old in zip(values, previous[name])]
        if min(delta) < 0:
            continue
        down, up = (n * 8 / seconds / 1_000_000 for n in delta[:2])
        rows.append(f"{name}   ↓ {down:.2f} Mbps   ↑ {up:.2f} Mbps")
        faults = sum(delta[2:])
        if faults:
            rows.append(f"   {faults} local drops or errors. Check the link and pause large transfers.")
    return "\n".join(rows) or ("Sampling…" if current else "No network counters available.")
