"""Read local game metadata without running any discovered files."""
import json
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


def inside(root, relative):
    """Reject links in every component of a Windows installation path."""
    path = root
    for part in relative.split("/"):
        if part in ("", ".", "..") or ":" in part or "\0" in part:
            raise ValueError("Invalid game path")
        path = path / part
        if path.is_symlink():
            raise ValueError("Linked game path")
    return path


def epic_titles(drive):
    try:
        manifests = inside(drive, "ProgramData/Epic/EpicGamesLauncher/Data/Manifests")
    except (ValueError, OSError):
        return
    for item in manifests.glob("*.item"):
        try:
            info = item.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 * 1024:
                continue
            data = json.loads(item.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict) or data.get("bIsIncompleteInstall"):
                continue
            name, folder, exe = (data.get(k) for k in ("DisplayName", "InstallLocation", "LaunchExecutable"))
            if not all(isinstance(v, str) and v.isprintable() for v in (name, folder, exe)):
                continue
            name = name.strip()
            folder = folder.replace("\\", "/").rstrip("/")
            if not name or len(name) > 150 or not folder.lower().startswith("c:/") or not exe.lower().endswith(".exe"):
                continue
            if inside(drive, folder[3:] + "/" + exe.replace("\\", "/")).is_file():
                yield name
        except (OSError, ValueError, RecursionError):
            continue


def store_games(root, shortcuts):
    """Return only existing launcher shortcuts. Manifest text never becomes a command."""
    stores = {"battle.net": "Battle.net", "battle.net launcher": "Battle.net",
              "epic games launcher": "Epic Games", "epicgameslauncher": "Epic Games"}
    launchers = {}
    for title, profile, engine, kind, key in shortcuts:
        store = stores.get(title.strip().casefold())
        if store and kind == "shortcut" and re.fullmatch("[a-z0-9][a-z0-9_-]{0,47}", profile):
            launchers.setdefault((profile, store), key)
    results = set()
    for (profile, store), key in launchers.items():
        try:
            drive = inside(root, profile + "/prefix/drive_c")
        except (ValueError, OSError):
            continue
        if store == "Epic Games":
            for name in epic_titles(drive):
                results.add((name, store, profile, key))
            continue
        for folder in ("Program Files (x86)", "Program Files", "Games", ""):
            base = (folder + "/" if folder else "") + "World of Warcraft/"
            for client, title in (("_retail_/Wow.exe", "World of Warcraft"),
                                  ("_classic_/WowClassic.exe", "World of Warcraft Classic"),
                                  ("_classic_era_/WowClassic.exe", "World of Warcraft Classic Era")):
                try:
                    if inside(drive, base + client).is_file():
                        results.add((title, store, profile, key))
                except (ValueError, OSError):
                    continue
    return sorted(results, key=lambda row: (row[0].casefold(), row[1:]))


def steam_warning(appid):
    # Scope this advisory to the current Call of Duty app, not the franchise.
    if appid == "1938090":
        return "Windows required · RICOCHET kernel anti-cheat is unsupported by Proton."
    return ""


def steam_action(appid):
    uri = steam_uri(appid)
    if steam_warning(appid):
        return "View in Steam", "steam://store/" + appid
    return "Play in Steam", uri
