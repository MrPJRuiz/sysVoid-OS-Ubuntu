"""Read local game metadata without running any discovered files."""
import os
from pathlib import Path
import re
import stat


def pairs(path):
    """Read quoted scalar fields from Steam's text KeyValues files."""
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 4 * 1024 * 1024:
            return
        with path.open(encoding="utf-8-sig") as stream:
            for line in stream:
                match = re.fullmatch(r'\s*"([\w]+)"\s+"((?:[^"\\]|\\.)*)"\s*', line)
                if match:
                    yield match[1].lower(), re.sub(r'\\(["\\])', r'\1', match[2])
    except (OSError, UnicodeError):
        return


def steam_uri(appid):
    if not re.fullmatch("[1-9][0-9]{0,9}", appid) or int(appid) > 4294967295:
        raise ValueError("Invalid Steam app ID")
    return "steam://rungameid/" + appid


def steam_inventory(home):
    roots = [home / suffix for suffix in (
        ".local/share/Steam", ".steam/steam", ".steam/root",
        ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        "snap/steam/common/.local/share/Steam")]
    libraries = set()
    for root in roots:
        try:
            if not root.is_dir():
                continue
            libraries.add(root.resolve())
            for key, value in pairs(root / "steamapps/libraryfolders.vdf"):
                if (key == "path" or key.isdigit()) and value.startswith("/") and "\0" not in value:
                    libraries.add(Path(value))
        except (OSError, RuntimeError):
            continue

    found = {}
    proton = set()
    for root in [*libraries, Path("/usr/share/steam")]:
        for tool in (root / "compatibilitytools.d").glob("GE-Proton*"):
            if (tool / "proton").is_file() and (tool / "compatibilitytool.vdf").is_file():
                proton.add(tool.name)
    for root in sorted(libraries):
        apps = root / "steamapps"
        for manifest in apps.glob("appmanifest_*.acf"):
            data = dict(pairs(manifest))
            appid = data.get("appid", "")
            name = data.get("name", "").strip()
            folder = data.get("installdir", "")
            try:
                steam_uri(appid)
                if (manifest.name != f"appmanifest_{appid}.acf" or not name or
                        not int(data.get("stateflags", "0")) & 4 or
                        folder in ("", ".", "..") or "/" in folder or
                        not (apps / "common" / folder).is_dir()):
                    continue
                if (apps / "common" / folder / "proton").is_file() and name.lower().startswith("proton "):
                    proton.add(name)
                elif not name.lower().startswith(("proton ", "steam linux runtime", "steamworks common redistributables")):
                    found[appid] = name
            except (ValueError, OSError):
                continue
    return sorted(found.items(), key=lambda pair: pair[1].casefold()), sorted(proton, key=str.casefold)


def steam_games(home):
    return steam_inventory(home)[0]


def windows_games(root):
    """Suggest EXEs from dedicated game drives only, skipping links and system files."""
    found = []
    for profile in root.glob("game-*"):
        match = re.fullmatch(r"game-(vulkan|wine)-([a-z0-9][a-z0-9_-]{0,35})", profile.name)
        drive = profile / "prefix/drive_c"
        if not match or any(p.is_symlink() for p in (profile, drive.parent, drive)):
            continue
        for base, dirs, files in os.walk(drive):
            dirs[:] = [d for d in dirs if not d.startswith(".") and
                       d.lower() not in {"windows", "programdata", "common files", "temp", "microsoft",
                                         "windows nt", "internet explorer", "windows media player",
                                         "windows multimedia platform", "windows photo viewer",
                                         "windows portable devices", "windows powershell"}]
            for name in files:
                if not name.lower().endswith(".exe") or name.lower().startswith(
                        ("unins", "setup", "vc_redist", "vcredist", "dxsetup", "crashreport")):
                    continue
                path = Path(base) / name
                if not path.is_symlink() and path.is_file():
                    found.append((path, match[2], 2 if match[1] == "wine" else 0))
    return sorted(found, key=lambda item: item[0].name.casefold())
