#!/usr/bin/python3 -I
"""Run only on the disposable sysVoid test desktop with locally built test probes."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import sys

BIN = Path("/usr/bin")


def check(value, reason):
    if not value:
        raise RuntimeError(reason)


def main():
    hub = runpy.run_path(str(BIN / "sysvoid-hub"))
    from gi.repository import Gio
    results = hub["collect"]("Search", Gio)
    check(hub["matches"](results, "power settings"), "Settings search failed")
    print("PASS search")
    care = runpy.run_path(str(BIN / "sysvoid-care"))
    desktop = care["desktop"]
    desktop.__globals__["ask"] = lambda *args: ""
    state = Path.home() / ".local/state/sysvoid/desktop-backup.json"
    check(not state.exists(), "Restore your existing settings first")
    get = ["gsettings", "get", "org.gnome.desktop.interface", "accent-color"]
    before = subprocess.check_output(get)
    desktop()
    check(state.exists(), "Missing desktop backup")
    desktop()
    check(not state.exists() and before == subprocess.check_output(get), "Desktop restore failed")
    print("PASS desktop reset and restore")
    for exe in ("x86_64.exe", "i686.exe"):
        path = Path(sys.argv[1]) / exe
        result = subprocess.run([BIN / "sysvoid-trial", path], timeout=120)
        check(result.returncode == 37, f"Trial returned {result.returncode}")
        print("PASS offline trial", exe)
    saves = runpy.run_path(str(BIN / "sysvoid-saves"))
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source = root / "game"
        path = Path("home/Saved Games/slot")
        (source / path.parent).mkdir(parents=True)
        (source / "ready").touch()
        (source / path).write_bytes(b"complete")
        version = saves["snapshot"](source, root / "versions")
        saves["recover"](version, root / "recovered")
        check((root / "recovered" / path).read_bytes() == b"complete", "Save contents changed")
    print("PASS save recovery")


if __name__ == "__main__":
    main()
