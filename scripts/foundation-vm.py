#!/usr/bin/env python3
"""Offline QEMU installation tests and independent cold recovery copies."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from checkpoint import checkpoint, digest

OVMF = Path("/usr/share/OVMF")
CODE = OVMF / "OVMF_CODE_4M.secboot.fd"
VARS = OVMF / "OVMF_VARS_4M.ms.fd"


def members(mode):
    return [mode + ".qcow2"] + (["vars.fd"] if mode == "secure" else [])


def check_disk(disk):
    info = json.loads(subprocess.check_output(
        ["qemu-img", "info", "-f", "qcow2", "--output=json", disk]))
    if "backing-filename" in info or info["format-specific"]["data"].get("data-file"):
        raise ValueError("Expected a standalone qcow2 disk")
    subprocess.run(["qemu-img", "check", "-f", "qcow2", disk], check=True)


@contextmanager
def exclusive(run, mode):
    with (run / (mode + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def command(mode, iso=None, headless=False, network=False):
    args = ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "6144",
            "-smp", "4", "-nic", "user,model=virtio-net-pci" if network else "none",
            "-usb", "-device", "usb-tablet",
            "-drive", f"file={mode}.qcow2,format=qcow2,if=virtio",
            "-serial", f"file:{mode}.serial"]
    if headless:
        args += ["-display", "none", "-monitor", f"unix:{mode}.sock,server=on,wait=off"]
    if mode == "secure":
        args += ["-machine", "q35,smm=on", "-global",
                 "driver=cfi.pflash01,property=secure,value=on",
                 "-drive", f"if=pflash,format=raw,readonly=on,file={CODE}",
                 "-drive", "if=pflash,format=raw,file=vars.fd"]
    if iso:
        args += ["-boot", "once=d", "-cdrom", str(iso)]
    return args


def install(run, mode, iso, expected):
    if not iso.is_file() or digest(iso) != expected:
        raise ValueError("ISO verification failed")
    run.mkdir(mode=0o700)
    if mode == "secure":
        shutil.copyfile(VARS, run / "vars.fd")
    subprocess.run(["qemu-img", "create", "-f", "qcow2", run / members(mode)[0], "64G"],
                   check=True)
    (run / "source.sha256").write_text(expected + "\n")


def backup(run, mode, destination):
    disk = run / members(mode)[0]
    check_disk(disk)
    with tempfile.TemporaryDirectory(dir=run.parent) as tmp:
        stage = Path(tmp)
        for name in members(mode):
            source = run / name
            if source.is_symlink() or not source.is_file():
                raise ValueError(name)
            os.link(source, stage / name)
        if (run / "source.sha256").is_file():
            shutil.copyfile(run / "source.sha256", stage / "source.sha256")
        checkpoint(stage, destination)


def restore(source, mode, run):
    if not (source / "COMPLETE").is_file():
        raise ValueError("Missing completion marker")
    rows = (source / "SHA256SUMS").read_text().splitlines()
    hashes = {line[66:]: line[:64] for line in rows}
    required = {"files/" + name for name in members(mode)}
    if len(hashes) != len(rows) or set(hashes) not in (required, required | {"files/source.sha256"}):
        raise ValueError("Wrong firmware or unexpected checkpoint contents")
    run.mkdir(mode=0o700)
    marker = run / ".restore-incomplete"
    marker.touch(exist_ok=False)
    for name, expected in hashes.items():
        src = source / name
        dst = run / src.name
        if src.is_symlink() or not src.is_file():
            raise ValueError(name)
        with src.open("rb") as reader, dst.open("xb") as writer:
            shutil.copyfileobj(reader, writer, 1024 * 1024)
        if digest(dst) != expected:
            raise ValueError("Restored checksum mismatch: " + name)
    check_disk(run / members(mode)[0])
    marker.unlink()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["install", "boot", "backup", "restore"])
    p.add_argument("mode", choices=["bios", "secure"])
    p.add_argument("run", type=Path)
    p.add_argument("--iso", type=Path)
    p.add_argument("--sha256")
    p.add_argument("--checkpoint", type=Path)
    p.add_argument("--headless", action="store_true")
    p.add_argument("--network", action="store_true", help="enable outbound guest NAT for a boot test")
    a = p.parse_args()
    os.umask(0o077)
    if a.network and a.action != "boot":
        p.error("--network is only supported for boot")
    if (a.run / ".restore-incomplete").exists():
        p.error("incomplete restore, use a new directory")
    if a.action in ("restore", "backup") and not a.checkpoint:
        p.error("--checkpoint required")
    if a.action == "restore":
        restore(a.checkpoint, a.mode, a.run)
        return
    if a.action == "install":
        if not a.iso or not a.sha256:
            p.error("--iso and --sha256 required")
        install(a.run, a.mode, a.iso, a.sha256)
    with exclusive(a.run, a.mode):
        if a.action == "backup":
            backup(a.run, a.mode, a.checkpoint)
            return
        iso = a.iso.resolve() if a.action == "install" else None
        subprocess.run(command(a.mode, iso, a.headless, a.network), cwd=a.run, check=True)


if __name__ == "__main__":
    main()
