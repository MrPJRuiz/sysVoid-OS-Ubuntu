#!/usr/bin/env python3
"""Fetch the pinned, byte-for-byte Ubuntu desktop ISO. No OS changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "upstream/ubuntu.lock.json").read_text())


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def download(url, target, limit):
    run("curl", "--fail", "--silent", "--show-error", "--proto", "=https",
        "--connect-timeout", "30", "--max-time", "1800", "--max-filesize",
        str(limit), "--output", str(target), url)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=ROOT / "downloads")
    p.add_argument("--metadata-only", action="store_true",
                   help="Verify signed manifest and locked hash; do not download ISO")
    args = p.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    base = LOCK["base_url"]
    name = LOCK["iso"]
    expected = LOCK["sha256"]
    fingerprint = LOCK["signing_key_fingerprint"]
    assert re.fullmatch(r"[a-zA-Z0-9.-]+\.iso", name)
    assert re.fullmatch(r"[0-9a-f]{64}", expected)
    assert re.fullmatch(r"[0-9A-F]{40}", fingerprint)
    with tempfile.TemporaryDirectory(prefix=".upstream-", dir=out) as tmp:
        work = Path(tmp)
        keys = work / "gnupg"
        keys.mkdir(mode=0o700)
        download(base + "SHA256SUMS", work / "SHA256SUMS", 65536)
        download(base + "SHA256SUMS.gpg", work / "SHA256SUMS.gpg", 65536)
        # Trust the published full fingerprint, not the key server or a short ID.
        run("gpg", "--batch", "--homedir", str(keys), "--keyserver",
            "hkps://keyserver.ubuntu.com", "--recv-keys", fingerprint)
        result = run("gpg", "--batch", "--homedir", str(keys), "--with-colons",
                     "--fingerprint", fingerprint, capture_output=True, text=True)
        primary = [line.split(":")[9] for line in result.stdout.splitlines()
                   if line.startswith("fpr:")]
        if not primary or primary[0] != fingerprint:
            raise ValueError("Unexpected upstream signing key")
        keyring = work / "trusted.gpg"
        with keyring.open("wb") as f:
            run("gpg", "--batch", "--homedir", str(keys), "--export", fingerprint, stdout=f)
        run("gpgv", "--keyring", str(keyring), str(work / "SHA256SUMS.gpg"),
            str(work / "SHA256SUMS"))
        matches = []
        for line in (work / "SHA256SUMS").read_text().splitlines():
            m = re.fullmatch(r"([0-9a-f]{64}) [ *]([A-Za-z0-9._-]+)", line)
            if m and m[2] == name:
                matches.append(m[1])
        if matches != [expected]:
            raise ValueError("Signed upstream manifest differs from the pinned release")
        report = {"release": LOCK["release"], "architecture": LOCK["architecture"],
                  "filename": name, "sha256": expected, "signature_verified": True,
                  "iso_verified": False, "customizations": []}
        if not args.metadata_only:
            dest = out / name
            if dest.is_symlink():
                raise ValueError("Refusing symlink ISO destination")
            if dest.exists():
                if not dest.is_file() or digest(dest) != expected:
                    raise ValueError("Existing ISO differs from pinned release; refusing overwrite")
            else:
                download(base + name, work / name, 9 * 1024**3)
                if digest(work / name) != expected:
                    raise ValueError("ISO checksum mismatch")
                os.link(work / name, dest)
            report["iso_verified"] = True
            report["bytes"] = dest.stat().st_size
        (work / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
        for item in ("SHA256SUMS", "SHA256SUMS.gpg", "verification.json"):
            os.replace(work / item, out / item)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
