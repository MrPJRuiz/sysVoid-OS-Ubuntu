#!/usr/bin/env python3
"""Collect the SHA-256 pinned amd64 runtime without changing host APT sources."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
WINE = "https://dl.winehq.org/wine-builds/ubuntu/pool/main/w/wine/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    dest = parser.parse_args().output.resolve()
    dest.mkdir()
    lock = json.loads((ROOT / "upstream/windows-runtime.json").read_text())
    packages = []
    for name, item in lock.items():
        if name == "wine-stable":
            filename = f"{name}_{item['version']}_{item['architecture']}.deb"
            with urllib.request.urlopen(WINE + filename, timeout=90) as src, (dest / filename).open("xb") as out:
                shutil.copyfileobj(src, out)
        else:
            packages.append(f"{name}={item['version']}")
    subprocess.run(["apt-get", "download", *packages], cwd=dest, check=True)
    for path in dest.glob("*.deb"):
        name = path.name.split("_", 1)[0]
        with path.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != lock.pop(name)["sha256"]:
                raise ValueError(f"Digest mismatch for {name}")
    if lock:
        raise ValueError(f"Missing runtime packages: {sorted(lock)}")


if __name__ == "__main__":
    main()
