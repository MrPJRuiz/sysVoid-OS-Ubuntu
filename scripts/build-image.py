#!/usr/bin/env python3
"""Rootless additive image builder for the pinned Ubuntu 26.10 desktop ISO."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "upstream/ubuntu.lock.json").read_text())
BASE = "casper/minimal.squashfs"
MARK = b"#\n# START OF DATA - DO NOT MODIFY\n#\n"


def run(*args):
    subprocess.run(args, check=True)


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def records(pseudo, full=False):
    """Normalize only data offsets. Include the bytes behind regular files."""
    with pseudo.open("rb") as src:
        rows = []
        for line in src:
            if line == b"#\n":
                if line + src.readline() + src.readline() != MARK:
                    raise ValueError("Unexpected pseudo-file format")
                break
            if full or b".snap " in line or b"/firmware/" in line or b"/snapd/seed/" in line:
                rows.append(line.rstrip(b"\n"))
        else:
            raise ValueError("Missing data marker")
        start = src.tell()
        for row in rows:
            match = re.fullmatch(rb"(.+) R (\d+ \d+ \d+ \d+ \d+) (\d+) (\d+)", row)
            if match:
                name, metadata, offset, sparse = match.groups()
                src.seek(start + int(offset))
                remaining = int(metadata.split()[-1])
                sha = hashlib.sha256()
                while remaining:
                    chunk = src.read(min(remaining, 1024 * 1024))
                    if not chunk:
                        raise ValueError("Truncated pseudo-file")
                    sha.update(chunk)
                    remaining -= len(chunk)
                row = b" ".join([name, b"R", metadata, sparse, sha.hexdigest().encode()])
            yield row.decode()


def profile_files(profile, original):
    occupied = {line.split(" ", 1)[0] for line in original}
    directories = {line.split(" ", 1)[0] for line in original if " D " in line}
    files = {}
    for item in sorted(profile.rglob("*")):
        name = item.relative_to(profile).as_posix()
        if item.is_symlink() or not re.fullmatch(r"[A-Za-z0-9_./+-]+", name):
            raise ValueError(f"Unsupported profile path {name}")
        if item.is_dir() and name in directories:
            continue
        if not item.is_file() or name in occupied:
            raise ValueError(f"Expected a new file under an existing directory: {name}")
        files[name] = item
    if not files:
        raise ValueError("Empty profile")
    return files


def build(iso, profile, out, work):
    if digest(iso) != LOCK["sha256"]:
        raise ValueError("Input differs from pinned ISO")
    tree = work / "tree"
    run("xorriso", "-osirrox", "on", "-indev", iso, "-extract", "/", tree)
    assets = {"media": {}, "layers": {}}
    for item in sorted(tree.rglob("*")):
        name = item.relative_to(tree).as_posix()
        if item.is_symlink():
            assets["media"][name] = {"link": str(item.readlink())}
        elif item.is_file():
            assets["media"][name] = {"bytes": item.stat().st_size, "sha256": digest(item)}
    for layer in sorted((tree / "casper").glob("*.squashfs")):
        print("Inventory", layer.name, flush=True)
        pseudo = work / layer.stem
        run("unsquashfs", "-no-progress", "-pf", pseudo, layer)
        assets["layers"][layer.name] = list(records(pseudo))
        if layer.name != "minimal.squashfs":
            pseudo.unlink()
    (out / "upstream-assets.json").write_text(json.dumps(assets, indent=2) + "\n")
    base = work / "minimal"
    original = set(records(base, full=True))
    files = profile_files(profile, original)
    root = next(line.split() for line in original if line.startswith("/ D "))
    empty = work / "empty"
    empty.mkdir()
    additions = work / "additions"
    with additions.open("w") as definitions:
        for i, (name, path) in enumerate(files.items()):
            data = work / f"payload{i}"
            data.write_bytes(path.read_bytes())
            print(f"{name} F {root[2]} 644 0 0 cat {shlex.quote(str(data))}", file=definitions)
    rebuilt = work / "minimal.squashfs"
    run("mksquashfs", empty, rebuilt, "-noappend", "-no-progress", "-exit-on-error",
        "-comp", "xz", "-root-time", root[2], "-root-mode", root[3],
        "-root-uid", root[4], "-root-gid", root[5], "-pf", base, "-pf", additions)
    check = work / "check"
    run("unsquashfs", "-no-progress", "-pf", check, rebuilt)
    updated = set(records(check, full=True))
    expected = {f"{name} R {root[2]} 644 0 0 {path.stat().st_size} 0 {digest(path)}"
                for name, path in files.items()}
    if updated != original | expected:
        raise ValueError(f"Unexpected filesystem differences: {list(updated ^ (original | expected))[:3]}")
    remaster(iso, tree, rebuilt, files, out, work)


def remaster(iso, tree, rebuilt, files, out, work):
    extra = sum(((p.stat().st_size + 4095) // 4096 + 1) * 4096 for p in files.values())
    changes = {BASE: rebuilt}
    # Sibling .size files describe individual layer deltas.
    size = "casper/minimal.size"
    changes[size] = work / "minimal.size"
    changes[size].write_text(f"{int((tree / size).read_text()) + extra}\n")
    catalog = "casper/install-sources.yaml"
    changes[catalog] = work / "install-sources.yaml"
    changes[catalog].write_text(re.sub(r"(?m)^(\s*size: )(\d+)$",
        lambda m: m[1] + str(int(m[2]) + extra), (tree / catalog).read_text()))
    # Preserve the upstream installer identity. Label development media in GRUB.
    grub = work / "grub.cfg"
    grub.write_text((tree / "boot/grub/grub.cfg").read_text().replace(
        "Try or Install Ubuntu", "sysVoid development image (Ubuntu 26.10)").replace(
        "set timeout=30", "set timeout=5"))
    run("grub-script-check", grub)
    changes["boot/grub/grub.cfg"] = grub
    sums = work / "md5sum.txt"
    with sums.open("w") as output:
        for line in (tree / sums.name).read_text().splitlines():
            checksum, name = line.split("  ./", 1)
            if name in changes:
                checksum = digest(changes[name], "md5")
            print(f"{checksum}  ./{name}", file=output)
    changes[sums.name] = sums
    image = out / "sysvoid-26.10-dev-amd64.iso"
    args = []
    for name, data in changes.items():
        args.extend(["-map", data, "/" + name])
    run("xorriso", "-indev", iso, "-outdev", image, "-overwrite", "on",
        *args, "-boot_image", "any", "replay", "-commit", "-end")
    verify = work / "verify"
    run("xorriso", "-osirrox", "on", "-indev", image, "-extract", "/", verify)
    subprocess.run(["md5sum", "--quiet", "-c", "md5sum.txt"], cwd=verify, check=True)
    if (verify / ".disk/info").read_bytes() != (tree / ".disk/info").read_bytes():
        raise ValueError("Installer media identity changed")
    for name, data in changes.items():
        if digest(verify / name) != digest(data):
            raise ValueError(f"Image read-back failed: {name}")
    report = subprocess.check_output(["xorriso", "-indev", image, "-report_el_torito", "plain"], text=True)
    for firmware in ("BIOS", "UEFI"):
        if not re.search(r"El Torito boot img\s*:\s*\d+\s+" + firmware + r"\s+y", report):
            raise ValueError("Missing boot entry " + firmware)
    (out / "boot.txt").write_text(report)
    (out / "profile.json").write_text(json.dumps({k: digest(v) for k,v in files.items()}, indent=2))
    (out / "SHA256SUMS").write_text(f"{digest(image)}  {image.name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir()
    with tempfile.TemporaryDirectory(dir=args.output.resolve().parent, prefix="sysvoid-") as tmp:
        build(args.iso.resolve(), args.profile, args.output, Path(tmp))
