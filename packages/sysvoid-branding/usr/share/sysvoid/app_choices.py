"""First-login app selection. Only the existing package helper runs as root."""
import hashlib
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
from urllib.request import urlopen

APPS = {
    "steam": ("Steam", "Open the included client to download games", "steam", "steam"),
    "battle": ("Battle.net", "Download Blizzard setup and finish it in Proton or Wine", None, None),
    "vlc": ("VLC", "Play music and video", "vlc", "vlc"),
    "7zip": ("7-Zip", "Inspect archives and install the 7z command", "7z", "package-x-generic"),
    "gimp": ("GIMP", "Edit photos and artwork", "gimp", "gimp"),
    "obs-studio": ("OBS Studio", "Record your screen or stream games", "obs", "com.obsproject.Studio"),
    "libreoffice": ("LibreOffice", "Create documents, spreadsheets and presentations", "libreoffice", "libreoffice-startcenter"),
}

URL = "https://downloader.battle.net/download/installer/win/1.0.69/Battle.net-Setup.exe"
DIGEST = "f4643a2086c0cecb1ab68cc601bf38c1a0a6f7ef5914ad03375cc9449385bec6"


def battle():
    windows = runpy.run_path("/usr/bin/sysvoid-windows")
    manager = runpy.run_path("/usr/bin/sysvoid-app-manager")
    profile = windows["launcher_profile"]("battlenet")
    base = manager["ROOT"] / profile

    def pin():
        for key, (_, title, _) in manager["targets"](base).items():
            if title.casefold() in ("battle.net", "battle.net launcher"):
                manager["refresh"](base, key)
                return True
        return False

    if pin():
        return
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "Battle.net-Setup.exe"
        with urlopen(URL, timeout=30) as response:
            data = response.read(32 * 1024 * 1024)
        if hashlib.sha256(data).hexdigest() != DIGEST:
            raise ValueError("Unexpected Battle.net download")
        path.write_bytes(data)
        subprocess.run(["/usr/bin/sysvoid-windows", "run", profile, path], check=True)
    if not pin():
        raise ValueError("Complete Battle.net setup and retry")


def shortcut(key, desktop):
    title, _, command, icon = APPS[key]
    if not desktop.is_absolute() or desktop == Path.home():
        raise ValueError("No desktop folder")
    desktop.mkdir(exist_ok=True, parents=True)
    path = desktop / ("sysvoid-" + key + ".desktop")
    execute = "/usr/bin/" + command
    if key == "7zip":
        execute = "/usr/bin/python3 -I /usr/share/sysvoid/app_choices.py archive"
    text = ("[Desktop Entry]\nType=Application\nName=" + title + "\nIcon=" + icon +
            "\nExec=" + execute + "\nTerminal=false\n")
    try:
        with path.open("x") as out:
            os.fchmod(out.fileno(), 0o700)
            out.write(text)
    except FileExistsError:
        if path.is_symlink() or not path.is_file() or path.read_text() != text:
            raise ValueError("Desktop shortcut already exists")
    subprocess.run(["gio", "set", path, "metadata::trusted", "true"], check=True)


def install(selected):
    if not set(selected) <= APPS.keys():
        raise ValueError("Unknown application")
    packages = [key for key in selected if key not in ("steam", "battle")
                and not Path("/usr/bin", APPS[key][2]).is_file()]
    if packages:
        subprocess.run(["pkexec", "/usr/lib/sysvoid/maintenance", "install", *packages])
    desktop = Path(subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).strip())
    failed = []
    for key in selected:
        try:
            if key == "battle":
                battle()
            elif Path("/usr/bin", APPS[key][2]).is_file():
                shortcut(key, desktop)
            else:
                failed.append(key)
        except (OSError, ValueError, subprocess.SubprocessError):
            failed.append(key)
    return failed


def archive():
    result = subprocess.run(["zenity", "--file-selection", "--title=Choose an archive"],
                            capture_output=True, text=True)
    if result.returncode:
        return
    with subprocess.Popen(["7z", "l", "--", result.stdout.rstrip("\n")],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as listing:
        subprocess.run(["zenity", "--text-info", "--title=7-Zip · Archive contents",
                        "--width=800", "--height=520"], stdin=listing.stdout)
        listing.stdout.close()


if __name__ == "__main__":
    archive()
