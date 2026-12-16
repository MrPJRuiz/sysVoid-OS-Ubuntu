#!/usr/bin/env python3
"""Plan from refreshed, signed Ubuntu lists or fetch the reviewed desktop lock."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request

LOCK = Path(__file__).resolve().parents[1] / "upstream/desktop-updates.json"
EXTRA = {"libmpdec4", "libtk8.6", "libxss1"}


MEDIA = ("libheif-plugins-all", "libheif-examples", "heif-gdk-pixbuf", "heif-thumbnailer",
         "webp", "webp-pixbuf-loader", "libjxl-tools", "libavif-bin", "libjpeg-turbo-progs",
         "libtiff-tools", "libopenjp2-tools", "imagemagick", "libraw-bin",
         "openjdk-27-jdk", "ffmpeg", "libavcodec-extra", "libavformat-extra",
         "libavfilter-extra", "gstreamer1.0-plugins-base", "gstreamer1.0-plugins-good",
         "gstreamer1.0-plugins-bad", "gstreamer1.0-plugins-ugly", "gstreamer1.0-plugins-extra",
         "gstreamer1.0-libav", "gstreamer1.0-tools", "libdvdnav4", "libdvdread8t64",
         "mesa-va-drivers", "mesa-vulkan-drivers", "libgl1-mesa-dri",
         "linux-firmware-amd-graphics", "linux-firmware-hwe-amd-graphics")
FILES = ("python3-nautilus", "gnome-sushi", "clamav")
NVIDIA = ("nvidia-driver-620-open", "linux-modules-nvidia-620-open-generic")


def audit_runtime(opts):
    # These packages are installed separately from the base desktop.
    windows = json.loads((LOCK.parent / "windows-runtime.json").read_text())
    games = json.loads((LOCK.parent / "games.json").read_text())
    expected = {name: ("Version", rec["version"]) for name, rec in windows.items() if name != "wine-stable"}
    for rec in games.values():
        if rec["url"].startswith("https://archive.ubuntu.com/ubuntu/"):
            expected[Path(rec["url"]).name.split("_")[0]] = ("Filename", rec["url"].split("/ubuntu/")[1])
    metadata = subprocess.check_output(["apt-cache", *opts, "--no-all-versions", "show",
                                        *sorted(expected)], text=True)
    actual = {}
    for block in metadata.strip().split("\n\n"):
        fields = dict(re.findall(r"^([\w-]+): (.*)$", block, re.M))
        actual[fields["Package"]] = fields
    stale = sorted(name for name in expected if actual.get(name, {}).get(expected[name][0]) != expected[name][1])
    if stale:
        raise ValueError(f"Review Ubuntu gaming packages before building: {stale}")


def plan(status, config=None):
    # APT's simulation runs against the release image's dpkg status, never WSL's.
    opts = ["-c", str(config.resolve())] if config else []
    opts += ["-o", f"Dir::State::status={status.resolve(strict=True)}",
             "-o", "APT::Get::Always-Include-Phased-Updates=true"]
    audit_runtime(opts)
    summary = subprocess.check_output(["apt-get", *opts, "-s", "--no-install-recommends",
                                       "--no-remove", "dist-upgrade"], text=True)
    summary += subprocess.check_output(["apt-get", *opts, "-s", "--no-install-recommends",
                                        "--no-remove", "install", "gcc-16", "g++-16", "make",
                                        "libc6-dev", "binutils", "timeshift", "deja-dup", *MEDIA, *FILES], text=True)
    drivers = subprocess.check_output(["apt-get", *opts, "-s", "--no-install-recommends",
                                       "--no-remove", "install", *NVIDIA], text=True)
    common = {line.split()[1] for line in summary.splitlines() if line.startswith("Inst ")}
    optional = {line.split()[1] for line in drivers.splitlines() if line.startswith("Inst ")} - common
    summary += drivers
    updates = {}
    additions = set(EXTRA)
    for line in summary.splitlines():
        if line.startswith("Inst "):
            item = re.fullmatch(r"Inst (\S+)( \[[^]]+\])? \((\S+) .+", line)
            if not item:
                raise ValueError(f"Unknown APT format: {line}")
            updates[item[1]] = item[3]
            if not item[2]:
                additions.add(item[1])
    names = sorted(set(updates) | EXTRA)
    metadata = subprocess.check_output(["apt-cache", *opts, "--no-all-versions", "show", *names], text=True)
    records = {}
    for block in metadata.strip().split("\n\n"):
        fields = dict(re.findall(r"^([\w-]+): (.*)$", block, re.M))
        name = fields["Package"]
        if name in updates and fields["Version"] != updates[name]:
            raise ValueError(f"Unexpected version: {name}")
        records[name] = {k: fields[k] for k in ("Filename", "SHA512", "Version")}
    if sorted(records) != names:
        raise ValueError("Incomplete package metadata")
    return {"release": "stonking", "snapshot": date.today().isoformat(),
            "nvidia": sorted(optional), "manual": sorted(MEDIA + NVIDIA + FILES),
            "additions": sorted(additions), "packages": dict(sorted(records.items()))}


def fetch(pool, name, item):
    dest = pool / f"{name}.deb"

    def verify(path):
        with path.open("rb") as src:
            if hashlib.file_digest(src, "sha512").hexdigest() != item["SHA512"]:
                raise ValueError(f"Digest mismatch: {name}")

    if dest.exists():
        verify(dest)
        return
    url = "https://archive.ubuntu.com/ubuntu/" + item["Filename"]
    with tempfile.TemporaryDirectory(dir=pool) as tmp:
        path = Path(tmp) / dest.name
        with urllib.request.urlopen(url, timeout=180) as src, path.open("xb") as out:
            shutil.copyfileobj(src, out)
        verify(path)
        dest.hardlink_to(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--fetch", type=Path, help="local Ubuntu package pool")
    group.add_argument("--plan", type=Path, help="baseline dpkg status file")
    parser.add_argument("--config", type=Path, help="isolated APT config with fresh Stonking indexes")
    args = parser.parse_args()
    if args.plan:
        print(json.dumps(plan(args.plan, args.config), indent=2))
    else:
        args.fetch.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(6) as workers:
            jobs = [workers.submit(fetch, args.fetch, name, item)
                    for name, item in json.loads(LOCK.read_text())["packages"].items()]
            for job in jobs:
                job.result()
