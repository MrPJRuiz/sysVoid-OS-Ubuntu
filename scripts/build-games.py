#!/usr/bin/env python3
"""Package hash-locked Windows graphics libraries for sysVoid Games."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "upstream/games.json").read_text())


def verify(path):
    expected = LOCK[path.name]["sha256"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch: {path.name}")


def build(cache, output, fetch=False):
    if fetch:
        cache.mkdir(exist_ok=True)
    for name, info in LOCK.items():
        path = cache / name
        if fetch and not path.exists():
            with urllib.request.urlopen(info["url"], timeout=90) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        verify(path)
    output.mkdir()
    for name in LOCK:
        if name.endswith(".deb"):
            shutil.copyfile(cache / name, output / name)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        pkg = work / "pkg"
        shutil.copytree(ROOT / "packages/sysvoid-games", pkg,
                        ignore=shutil.ignore_patterns("__pycache__", "*.py[co]"))
        for archive in ("dxvk.tar.gz", "vkd3d.tar.zst"):
            subprocess.run(["tar", "-xf", cache / archive, "-C", work], check=True)
        for arch in ("x64", "x32"):
            dest = pkg / "usr/lib/sysvoid-games" / arch
            dest.mkdir(parents=True)
            for dll in ("d3d8", "d3d9", "d3d10core", "d3d11", "dxgi"):
                shutil.copyfile(work / "dxvk-3.2.1" / arch / (dll + ".dll"), dest / (dll + ".dll"))
            for dll in ("d3d12", "d3d12core"):
                folder = "x86" if arch == "x32" else arch
                shutil.copyfile(work / "vkd3d-proton-3.2" / folder / (dll + ".dll"), dest / (dll + ".dll"))
        checks = pkg / "usr/lib/sysvoid-games/checks"
        checks.mkdir()
        subprocess.run(["bash", ROOT / "tests/games/build.sh",
                        os.environ.get("MINGW_ROOT", "/usr"), work / "probes"], check=True)
        for arch in ("x86_64", "i686"):
            for program in ("runtime", "render12"):
                name = f"{program}-{arch}.exe"
                shutil.copyfile(work / "probes" / name, checks / name)
        docs = pkg / "usr/share/doc/sysvoid-games"
        docs.mkdir(parents=True)
        for name in ("dxvk.LICENSE", "vkd3d.LICENSE", "AUTHORS"):
            shutil.copyfile(cache / name, docs / name)
        shutil.copyfile(ROOT / "upstream/games.json", docs / "sources.json")
        shutil.copyfile("/usr/share/common-licenses/LGPL-2.1", docs / "LGPL-2.1")
        with (pkg / "DEBIAN/md5sums").open("w") as sums:
            for path in sorted((pkg / "usr").rglob("*")):
                if path.is_file():
                    sums.write(f"{hashlib.md5(path.read_bytes()).hexdigest()}  {path.relative_to(pkg)}\n")
        for path in [pkg, *pkg.rglob("*")]:
            path.chmod(0o755 if path.is_dir() or path.parent == pkg / "usr/bin" else 0o644)
            os.utime(path, (1792108800, 1792108800))
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", pkg, output],
                       env=dict(os.environ, SOURCE_DATE_EPOCH="1792108800"), check=True)
        debs = sorted(output.glob("*.deb"))
        (output / "SHA256SUMS").write_text("".join(
            f"{hashlib.sha256(deb.read_bytes()).hexdigest()}  {deb.name}\n" for deb in debs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    build(args.cache, args.output, args.fetch)
