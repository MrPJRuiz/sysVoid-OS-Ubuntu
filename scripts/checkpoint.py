#!/usr/bin/env python3
"""Save a finished native build directory to a new, immutable-by-convention checkpoint."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checkpoint(source, destination):
    source = source.resolve(strict=True)
    if not source.is_dir() or destination.resolve().is_relative_to(source):
        raise ValueError("Choose a directory outside the source tree")
    destination.mkdir()
    payload = destination / "files"
    payload.mkdir()
    records = []
    for item in sorted(source.rglob("*")):
        if item.is_symlink():
            raise ValueError(f"Unexpected link {item}")
        if item.is_dir():
            continue
        relative = item.relative_to(source)
        if not item.is_file() or any(c in str(relative) for c in "\r\n\\"):
            raise ValueError(f"Unsupported file {item}")
        target = payload / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with item.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        checksum = digest(item)
        if digest(target) != checksum:
            raise OSError(f"Checkpoint mismatch for {relative}")
        records.append(f"{checksum}  files/{relative}\n")
    if not records:
        raise ValueError("Empty checkpoint")
    with (destination / "SHA256SUMS").open("x") as manifest:
        manifest.writelines(records)
        manifest.flush()
        os.fsync(manifest.fileno())
    (destination / "COMPLETE").touch(exist_ok=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    checkpoint(args.source, args.destination)
