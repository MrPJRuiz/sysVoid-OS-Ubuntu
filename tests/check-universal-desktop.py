#!/usr/bin/python3 -I
"""Run as an unprivileged user in a disposable graphical VM after installation."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    Gtk.init()
    hub = runpy.run_path("/usr/bin/sysvoid-hub")
    for page in ("Library", "Drives", "Profiles", "Tools", "Console"):
        rows = hub["collect"](page, Gio)
        if page == "Library":
            require(any("Theme Studio" in title for title, *_ in rows), "Missing desktop entry")
        if page == "Console":
            require(any("Steam Big Picture" == r[0] for r in rows), "Missing Steam console")
        if page == "Tools":
            import shutil
            missing = [title for title, _, actions in rows if not shutil.which(actions[0][1][0])]
            print("Unavailable optional tools", missing)
        print(page, len(rows))
    print("PASS library discovery")
    app = runpy.run_path("/usr/bin/sysvoid-session")
    path = app["STATE"]
    require(not path.exists(), "Restore existing performance settings first")
    before = {k: app["change"](k) for k in app["KEYS"]}
    try:
        subprocess.run(["sysvoid-session", "Gaming"], check=True)
        require(app["change"]("banners") == "false", "Banner suppression")
    finally:
        subprocess.run(["sysvoid-session", "Restore"], check=True)
    require(before == {k: app["change"](k) for k in before}, "Desktop restore")
    print("PASS gaming preferences restored")
    api = runpy.run_path("/usr/bin/sysvoid-themes")
    transfer = runpy.run_path("/usr/bin/sysvoid-transfer")
    with tempfile.TemporaryDirectory() as temp:
        api["LIBRARY"] = Path(temp) / "themes.json"
        shared = Path(temp) / "settings.json"
        api["save"](api["LIBRARY"], "Evening", dict(api["DEFAULT"], effect="Fireflies"))
        transfer["exchange"](api, shared, "Evening", True)
        transfer["exchange"](api, shared, "Imported", False)
        require("Imported" in api["LIBRARY"].read_text(), "Missing imported theme")
    print("PASS theme exchange")
    require(not Path("/curtin").exists(), "Staging directory remains")
    info = subprocess.check_output(["gnome-extensions", "info", api["UUID"]], text=True)
    require("ACTIVE" in info, "Live wallpaper extension unavailable")
    print("PASS setup cleanup and live wallpaper")


if __name__ == "__main__":
    main()
