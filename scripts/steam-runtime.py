#!/usr/bin/env python3
"""Resolve from signed Ubuntu and Valve stable indexes or fetch a reviewed Steam pool."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

LOCK = Path(__file__).resolve().parents[1] / "upstream/steam-runtime.json"
ROOTS = ("steam-launcher", "steam-libs-amd64", "steam-libs-i386:i386",
         "mesa-vulkan-drivers:i386", "libvulkan1:i386", "libasound2-plugins:i386", "libavcodec-extra62:i386")
VALVE = "https://repo.steampowered.com/steam/"
UBUNTU = "https://archive.ubuntu.com/ubuntu/"


def plan(config):
    opts = ["-c", str(config.resolve(strict=True))]
    output = subprocess.check_output(["apt-get", *opts, "-s", "--no-remove", "install", *ROOTS], text=True)
    names = {}
    for line in output.splitlines():
        if line.startswith("Inst "):
            match = re.fullmatch(r"Inst (\S+) \((\S+) .+ \[(amd64|all|i386)\]\)(?: \[.*\])?", line)
            if not match:
                raise ValueError(f"Review APT change before proceeding: {line}")
            name, version, arch = match.groups()
            names[name.split(":")[0] + "_" + arch] = (name, version)
    if not set(ROOTS) <= {n for n, v in names.values()}:
        raise ValueError("Expected the updated sysVoid baseline before Steam installation")
    metadata = subprocess.check_output(["apt-cache", *opts, "--no-all-versions", "show",
                                        *(n for n, v in names.values())], text=True)
    packages = {}
    for block in metadata.strip().split("\n\n"):
        fields = dict(re.findall(r"^([\w-]+): (.*)$", block, re.M))
        key = fields["Package"] + "_" + fields["Architecture"]
        if names[key][1] != fields["Version"]:
            raise ValueError(key)
        algo = "SHA256" if fields["Package"].startswith("steam-") else "SHA512"
        packages[key] = {k: fields[k] for k in ("Version", "Filename", algo)}
    if packages.keys() != names.keys():
        raise ValueError("Incomplete package metadata")
    return dict(sorted(packages.items()))


def fetch(pool, name, record):
    path = pool / (name + ".deb")
    algo = "SHA256" if name.startswith("steam-") else "SHA512"
    def verify(file):
        with file.open("rb") as src:
            if hashlib.file_digest(src, algo.lower()).hexdigest() != record[algo]:
                raise ValueError(f"Steam package mismatch: {name}")
    if path.exists():
        verify(path)
        return
    url = (VALVE if name.startswith("steam-") else UBUNTU) + record["Filename"]
    with tempfile.TemporaryDirectory(dir=pool) as tmp:
        target = Path(tmp) / path.name
        with urllib.request.urlopen(url, timeout=180) as src, target.open("xb") as dst:
            while chunk := src.read(1024 * 1024):
                dst.write(chunk)
        verify(target)
        path.hardlink_to(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--plan", type=Path, help="isolated APT config with target status and signed indexes")
    action.add_argument("--fetch", type=Path)
    args = parser.parse_args()
    if args.plan:
        print(json.dumps(plan(args.plan), indent=2))
    else:
        args.fetch.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(8) as workers:
            jobs = [workers.submit(fetch, args.fetch, name, record)
                    for name, record in json.loads(LOCK.read_text()).items()]
            for job in jobs:
                job.result()
