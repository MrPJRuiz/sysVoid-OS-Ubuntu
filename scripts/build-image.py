#!/usr/bin/env python3
"""Rootless additive image builder for the pinned Ubuntu 26.10 desktop ISO."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "upstream/ubuntu.lock.json").read_text())
BASE = "casper/minimal.squashfs"
LIVE = "casper/minimal.standard.live.squashfs"
THEME = ROOT / "theme"
ART = "usr/share/grub/sysvoid.png"
MARK = b"#\n# START OF DATA - DO NOT MODIFY\n#\n"


def run(*args):
    subprocess.run(args, check=True)


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def records(pseudo, full=False):
    """Normalize only data offsets. Include the bytes behind regular files."""
    with pseudo.open("rb") as src:
        rows = []
        for line in src:
            if line == b"#\n":
                if line + src.readline() + src.readline() != MARK:
                    raise ValueError("Unexpected pseudo-file format")
                break
            if full or b".snap " in line or b"/firmware/" in line or b"/snapd/seed/" in line:
                rows.append(line.rstrip(b"\n"))
        else:
            raise ValueError("Missing data marker")
        start = src.tell()
        for row in rows:
            match = re.fullmatch(rb"(.+) R (\d+ \d+ \d+ \d+ \d+) (\d+) (\d+)", row)
            if match:
                name, metadata, offset, sparse = match.groups()
                src.seek(start + int(offset))
                remaining = int(metadata.split()[-1])
                sha = hashlib.sha256()
                while remaining:
                    chunk = src.read(min(remaining, 1024 * 1024))
                    if not chunk:
                        raise ValueError("Truncated pseudo-file")
                    sha.update(chunk)
                    remaining -= len(chunk)
                row = b" ".join([name, b"R", metadata, sparse, sha.hexdigest().encode()])
            yield row.decode()


def profile_files(profile, original):
    occupied = {line.split(" ", 1)[0] for line in original}
    directories = {line.split(" ", 1)[0] for line in original if " D " in line}
    files = {}
    for item in sorted(profile.rglob("*")):
        name = item.relative_to(profile).as_posix()
        if item.is_symlink() or not re.fullmatch(r"[A-Za-z0-9_./+-]+", name):
            raise ValueError(f"Unsupported profile path {name}")
        if item.is_dir() and (name in directories or name not in occupied):
            continue
        if not item.is_file() or name in occupied:
            raise ValueError(f"Expected a new file under an existing directory: {name}")
        files[name] = item
    if not files:
        raise ValueError("Empty profile")
    return files


def themed_boot(tree, files, work, changes):
    """Append a live-only newc archive, preserving the original early microcode."""
    changes["boot/grub/sysvoid.png"] = files[ART]
    changes["boot/grub/sysvoid.txt"] = THEME / "grub.txt"
    module = "usr/lib/x86_64-linux-gnu/plymouth/script.so"
    folder = "usr/share/plymouth/themes/bgrt/"
    payload = {
        module: subprocess.check_output(["unsquashfs", "-cat", tree / BASE, module]),
        folder + "bgrt.plymouth": (THEME / "sysvoid.plymouth").read_bytes(),
        folder + "sysvoid.script": (THEME / "sysvoid.script").read_bytes(),
        folder + "sysvoid.png": files[ART].read_bytes(),
        folder + "track.png": (THEME / "track.png").read_bytes(),
        folder + "fill.png": (THEME / "fill.png").read_bytes(),
    }
    stage = work / "splash"
    for name, content in payload.items():
        target = stage / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        target.chmod(0o644)
    archive = subprocess.check_output(
        ["cpio", "-o", "-H", "newc", "--owner=0:0", "--reproducible"],
        cwd=stage, input=("\n".join(payload) + "\n").encode())
    initrd = work / "initrd"
    data = (tree / "casper/initrd").read_bytes()
    initrd.write_bytes(data + bytes(-len(data) % 4) + archive)
    changes["casper/initrd"] = initrd


HOOK = "curtin/curtin-hooks"
PACKAGE = "curtin/sysvoid-branding.deb"


def stage_branding(files, original, work):
    if any(row.startswith(("curtin ", "curtin/")) for row in original) or any(
            key == "curtin" or key.startswith("curtin/") for key in files):
        raise ValueError("Existing curtin configuration")
    output = work / "branding"
    run("bash", ROOT / "scripts/build-branding.sh", output)
    package, = output.glob("sysvoid-branding_*_all.deb")
    files[HOOK] = THEME / "curtin-hooks.sh"
    files[PACKAGE] = package


def file_mode(name):
    return "755" if name == HOOK else "644"


def stage_windows(files, runtime, work, umu=None):
    locked = json.loads((ROOT / "upstream/windows-runtime.json").read_text())
    by_hash = {digest(path): path for path in runtime.glob("*.deb")}
    for name, metadata in locked.items():
        path = by_hash.get(metadata["sha256"])
        if path is None:
            raise ValueError(f"Missing or mismatched runtime package: {name}")
        files[f"curtin/windows/{name}.deb"] = path
    output = work / "windows"
    run("bash", ROOT / "scripts/build-windows.sh", output, *([umu] if umu else []))
    launcher, = output.glob("sysvoid-windows_*_amd64.deb")
    files["curtin/windows/sysvoid-windows.deb"] = launcher


def stage_browser(files, chrome):
    lock = json.loads((ROOT / "upstream/chrome.json").read_text())
    if digest(chrome) != lock["sha256"]:
        raise ValueError("Chrome checksum mismatch")
    files["curtin/browser/chrome.deb"] = chrome
    for item in sorted((THEME / "browser").iterdir()):
        files["curtin/browser/" + item.name] = item


def check_steam_versions(desktop, steam):
    # APT requires identical versions for co-installed Multi-Arch: same libraries.
    for key, record in steam.items():
        name, arch = key.rsplit("_", 1)
        if arch in ("amd64", "i386") and name in desktop:
            if record["Version"] != desktop[name]["Version"]:
                raise ValueError(f"Refresh the Steam and desktop locks together: {key}")


def stage_steam(files, pool):
    lock = json.loads((ROOT / "upstream/steam-runtime.json").read_text())
    check_steam_versions(json.loads((ROOT / "upstream/desktop-updates.json").read_text())["packages"], lock)
    for name, record in lock.items():
        path = pool / (name + ".deb")
        algorithm = "sha256" if name.startswith("steam-") else "sha512"
        if digest(path, algorithm) != record[algorithm.upper()]:
            raise ValueError(f"Steam package mismatch: {name}")
        files[f"curtin/steam/{name}.deb"] = path
    files["curtin/install-steam.sh"] = THEME / "install-steam.sh"


def stage_updates(files, pool, python_deb, work):
    snapshot = json.loads((ROOT / "upstream/desktop-updates.json").read_text())
    for name, record in snapshot["packages"].items():
        deb = pool / (name + ".deb")
        if digest(deb, "sha512") != record["SHA512"]:
            raise ValueError(f"Ubuntu update mismatch: {name}")
        files[f"curtin/updates/{name}.deb"] = deb
    version = subprocess.check_output(["dpkg-deb", "-f", python_deb, "Version"], text=True).strip()
    package = subprocess.check_output(["dpkg-deb", "-f", python_deb, "Package"], text=True).strip()
    if (package, version) != ("sysvoid-python", "3.15.3-1"):
        raise ValueError("Unexpected Python build")
    files["curtin/updates/sysvoid-python.deb"] = python_deb
    files["curtin/apply-updates.sh"] = THEME / "apply-updates.sh"
    for key in ("manual", "nvidia"):
        listing = work / (key + ".list")
        listing.write_text("".join(name + "\n" for name in snapshot[key]))
        files["curtin/" + key] = listing
    for item in ("nvidia-match.py", "address-policy", "trim-target.py"):
        files["curtin/" + item] = THEME / item
    additions = work / "additions.list"
    additions.write_text("".join(name + "\n" for name in snapshot["additions"]))
    files["curtin/additions"] = additions


def clean_media(tree, files, changes, work, out):
    """Retire only superseded branches on the pinned desktop disc."""
    for package in ("nvidia-driver-620-open", "linux-modules-nvidia-620-open-generic"):
        if f"curtin/updates/{package}.deb" not in files:
            raise ValueError("Missing replacement " + package)
    base = "dists/stonking/"
    index = "restricted/binary-amd64/Packages"
    removed, retained = [], []
    for block in (tree / (base + index)).read_text().strip().split("\n\n"):
        name = re.search(r"^Filename: (.+)$", block, re.M)[1]
        if not name.startswith("pool/restricted/") or ".." in Path(name).parts:
            raise ValueError(name)
        if name.startswith("pool/restricted/l/linux-restricted-signatures/linux-signatures-nvidia-7.3.0-9-") or re.search(r"nvidia.*-(580|615)(?:[-_])", Path(name).name):
            removed.append(name)
        else:
            retained.append(block)
    if len(removed) != 36 or len(retained) != 1:
        raise ValueError("Unexpected restricted driver inventory")
    raw = work / "Packages"
    raw.write_text("\n\n".join(retained) + "\n\n")
    zipped = work / "Packages.gz"
    zipped.write_bytes(gzip.compress(raw.read_bytes(), mtime=0))
    changes[base + index] = raw
    changes[base + index + ".gz"] = zipped
    release = work / "Release"
    header = (tree / (base + "Release")).read_text().split("SHA256:")[0]
    with release.open("w") as stream:
        print(header.replace("Ubuntu", "sysVoid OS") + "SHA256:", file=stream)
        for component in ("main", "restricted"):
            for suffix in ("", ".gz"):
                rel = f"{component}/binary-amd64/Packages{suffix}"
                data = changes.get(base + rel, tree / base / rel)
                print(f" {digest(data)} {data.stat().st_size:16} {rel}", file=stream)
    signature = work / "Release.gpg"
    public = work / "sysvoid-media.gpg"
    with tempfile.TemporaryDirectory() as home:
        gpg = ["gpg", "--homedir", home, "--batch", "--pinentry-mode", "loopback", "--passphrase", ""]
        run(*gpg, "--quick-generate-key", "sysVoid OS installation media", "ed25519", "sign", "0")
        run(*gpg, "--output", public, "--export")
        armor = subprocess.check_output([*gpg, "--armor", "--export"], text=True)
        run(*gpg, "--output", signature, "--armor", "--detach-sign", release)
    run("gpgv", "--keyring", public.resolve(), signature, release)
    # Subiquity copies the embedded key in cdrom.sources. Scope it to this disc.
    source = "etc/apt/sources.list.d/cdrom.sources"
    pinned = subprocess.check_output(["unsquashfs", "-cat", tree / BASE, source], text=True)
    header, marker, _ = pinned.partition("Signed-By:\n")
    if not marker or "URIs: file:///cdrom\n" not in header:
        raise ValueError("Unexpected disc signing policy")
    files[source] = work / "cdrom.sources"
    files[source].write_text(header + marker + "".join(" " + (line or ".") + "\n"
                                                       for line in armor.splitlines()))
    changes[base + "Release"] = release
    changes[base + "Release.gpg"] = signature
    # The Windows layer is always installed before the offline update pass.
    installed = {digest(p) for n, p in files.items() if n.startswith("curtin/windows/")}
    copies = [n for n, p in files.items() if n.startswith("curtin/updates/") and digest(p) in installed]
    for name in copies:
        del files[name]
    # Reuse identical amd64 packages at install time without changing the Steam plan.
    shared = []
    for name in list(files):
        if not name.startswith("curtin/steam/") or not name.endswith("_amd64.deb"):
            continue
        package = Path(name).name.removesuffix("_amd64.deb")
        update = f"curtin/updates/{package}.deb"
        if update in files and digest(files[name]) == digest(files[update]):
            shared.append(package)
            del files[name]
    if shared:
        listing = work / "shared-steam"
        listing.write_text("".join(name + "\n" for name in sorted(shared)))
        files["curtin/shared-steam"] = listing
    report = dict(steam_from_updates=sorted(shared), removed=removed, bytes=sum((tree / n).stat().st_size for n in removed),
                  duplicate_updates=copies)
    (out / "cleanup.json").write_text(json.dumps(report, indent=2) + "\n")
    return removed


def build(iso, profile, out, work, installer=None, windows=None, games=None, updates=None, python_deb=None, steam=None, extras=None, umu=None, chrome=None, rust=None):
    if digest(iso) != LOCK["sha256"]:
        raise ValueError("Input differs from pinned ISO")
    tree = work / "tree"
    run("xorriso", "-osirrox", "on", "-indev", iso, "-extract", "/", tree)
    assets = {"media": {}, "layers": {}}
    for item in sorted(tree.rglob("*")):
        name = item.relative_to(tree).as_posix()
        if item.is_symlink():
            assets["media"][name] = {"link": str(item.readlink())}
        elif item.is_file():
            assets["media"][name] = {"bytes": item.stat().st_size, "sha256": digest(item)}
    for layer in sorted((tree / "casper").glob("*.squashfs")):
        print("Inventory", layer.name, flush=True)
        pseudo = work / layer.stem
        run("unsquashfs", "-no-progress", "-pf", pseudo, layer)
        assets["layers"][layer.name] = list(records(pseudo))
        if layer.name != "minimal.squashfs" and not (installer and layer.name == Path(LIVE).name):
            pseudo.unlink()
    (out / "upstream-assets.json").write_text(json.dumps(assets, indent=2) + "\n")
    base = work / "minimal"
    original = set(records(base, full=True))
    files = profile_files(profile, original)
    # Flutter reads SVGs from memory without a relative file resolver.
    slide = "usr/share/desktop-provision/images/install.svg"
    if slide in files:
        data = base64.b64encode(files[slide.replace("install.svg", "sysvoid.png")].read_bytes())
        layout = work / "install.svg"
        layout.write_bytes(files[slide].read_bytes().replace(b'sysvoid.png', b'data:image/png;base64,' + data))
        files[slide] = layout
    if bool(updates) != bool(python_deb) or (updates and ART not in files):
        raise ValueError("Offline upgrades require the sysVoid profile, --updates and --python-deb")
    if chrome and ART not in files:
        raise ValueError("Chrome requires the sysVoid desktop")
    if rust:
        if not extras or not updates:
            raise ValueError("Rust requires the developer tools and offline upgrades")
        for field, expected in (("Package", "sysvoid-rust"), ("Version", "1.100.1-1"), ("Architecture", "amd64")):
            if subprocess.check_output(["dpkg-deb", "-f", rust, field], text=True).strip() != expected:
                raise ValueError("Unexpected Rust build")
    if umu and not extras:
        raise ValueError("UMU requires GE-Proton in the extras package")
    if extras and not steam:
        raise ValueError("Extras require the updated Steam image")
    if steam:
        if not (games and updates and installer):
            raise ValueError("Steam requires an updated gaming image with the installer")
    if games and not windows:
        raise ValueError("Games require the Windows runtime")
    if windows and ART not in files:
        raise ValueError("Windows support requires the sysVoid profile")
    if ART in files:
        stage_branding(files, original, work)
        if rust:
            files["curtin/sysvoid-rust.deb"] = rust
        if chrome:
            stage_browser(files, chrome)
        if steam:
            stage_steam(files, steam)
            if extras:
                name = subprocess.check_output(["dpkg-deb", "-f", extras, "Package"], text=True).strip()
                if name != "sysvoid-extras":
                    raise ValueError("Unexpected extras package")
                files["curtin/sysvoid-extras.deb"] = extras
        if updates:
            stage_updates(files, updates, python_deb, work)
            run("bash", ROOT / "scripts/build-control.sh", work / "control")
            files["curtin/sysvoid-control.deb"] = work / "control/sysvoid-control.deb"
        if windows:
            stage_windows(files, windows, work, umu)
            if games:
                output = work / "games"
                run("python3", ROOT / "scripts/build-games.py", games, output)
                package, = output.glob("sysvoid-games_*_amd64.deb")
                files["curtin/windows/sysvoid-games.deb"] = package
                for dependency in output.glob("*.deb"):
                    if dependency != package:
                        files[f"curtin/windows/{dependency.name}"] = dependency
        database = work / "sysvoid.db"
        defaults = THEME / "defaults"
        if chrome or not updates:
            defaults = shutil.copytree(defaults, work / "defaults")
            dock = defaults / "00-sysvoid"
            text = dock.read_text()
            if chrome:
                text = text.replace("'firefox_firefox.desktop'", "'google-chrome.desktop','sysvoid-chatgpt.desktop'")
            dock.write_text(text)
        run("dconf", "compile", database, defaults)
        if any(row.startswith("etc/dconf/db/sysvoid ") for row in original) or "etc/dconf/db/sysvoid" in files:
            raise ValueError("dconf database already exists")
        files["etc/dconf/db/sysvoid"] = database
    changes = {}
    removed = clean_media(tree, files, changes, work, out) if installer and updates else []
    if ART in files:
        themed_boot(tree, files, work, changes)
    # Release the extracted copies once boot assets and pseudo-files are ready.
    # xorriso replays the original ISO, and readback still checks every MD5.
    casper = tree / "casper"
    casper.chmod(0o755)
    for layer in casper.glob("*.squashfs"):
        layer.unlink()
    if removed:
        # Offsets in the pseudo file are relative to the data marker.
        source = "etc/apt/sources.list.d/cdrom.sources R "
        old, = (row for row in original if row.startswith(source))
        original.remove(old)
        filtered = work / "minimal-filtered"
        with base.open("rb") as stream, filtered.open("wb") as output:
            for line in stream:
                if not line.startswith(source.encode()):
                    output.write(line)
                if line == b"#\n":
                    shutil.copyfileobj(stream, output, 1024 * 1024)
                    break
        base.unlink()
        base = filtered
    changes[BASE] = add_layer(base, original, files, work)
    if installer:
        live = work / Path(LIVE).stem
        rows = set(records(live, full=True))
        if not any("ubuntu-desktop-bootstrap_705.snap R " in row for row in rows):
            raise ValueError("Expected bootstrap revision 705")
        additions = profile_files(THEME / "live", rows)
        if updates:
            additions["usr/share/applications/org.sysvoid.Recovery.desktop"] = THEME / "recovery.desktop"
            additions["usr/share/sysvoid-installer/recovery.sh"] = THEME / "recovery.sh"
        target = "usr/share/sysvoid-installer/libapp.so"
        if any(row.startswith(target + " ") for row in rows):
            raise ValueError("Installer payload already present")
        additions[target] = installer
        # Use the same transparent mascot as GDM for the small storage icon.
        mascot = files["usr/share/pixmaps/sysvoid-mascot.svg"].read_text()
        png = work / "mascot.png"
        png.write_bytes(base64.b64decode(mascot.split("base64,", 1)[1].split('"', 1)[0], validate=True))
        additions["usr/share/desktop-provision/images/mascot.png"] = png
        # Live shutdown starts a fresh Plymouth daemon outside the initrd.
        payload = work / "deb"
        run("dpkg-deb", "-x", files[PACKAGE], payload)
        for item in (payload / "usr/share/plymouth/themes/sysvoid").iterdir():
            additions[item.relative_to(payload).as_posix()] = item
        folder = work / "installer"
        folder.mkdir()
        changes[LIVE] = add_layer(live, rows, additions, folder)
        key = "casper/minimal.standard.live.size"
        changes[key] = folder / "size"
        changes[key].write_text(str(int((tree / key).read_text()) + layer_size(additions)) + "\n")
    remaster(iso, tree, changes, files, out, work, removed)


def add_layer(base, original, files, work):
    root = next(line.split() for line in original if line.startswith("/ D "))
    empty = work / "empty"
    empty.mkdir()
    additions = work / "additions"
    dirs = {row.split(" ", 1)[0] for row in original if " D " in row}
    new_dirs = {p.as_posix() for name in files for p in Path(name).parents
                if str(p) != "." and p.as_posix() not in dirs}
    directory_rows = {f"{name} D {root[2]} 755 0 0" for name in new_dirs}
    with additions.open("w") as definitions:
        for row in sorted(directory_rows):
            print(row, file=definitions)
        for i, (name, path) in enumerate(files.items()):
            data = work / f"payload{i}"
            shutil.copyfile(path, data)
            print(f"{name} F {root[2]} {file_mode(name)} 0 0 cat {shlex.quote(str(data))}", file=definitions)
    rebuilt = work / "rebuilt.squashfs"
    run("mksquashfs", empty, rebuilt, "-noappend", "-no-progress", "-exit-on-error",
        "-comp", "xz", "-root-time", root[2], "-root-mode", root[3],
        "-root-uid", root[4], "-root-gid", root[5], "-pf", base, "-pf", additions)
    # Both callers pass disposable pseudo-files created in this build.
    base.unlink()
    # Discard only temporary copies after the compressor has exited.
    for i in range(len(files)):
        (work / f"payload{i}").unlink()
    check = work / "check"
    run("unsquashfs", "-no-progress", "-pf", check, rebuilt)
    updated = set(records(check, full=True))
    check.unlink()
    expected = {f"{name} R {root[2]} {file_mode(name)} 0 0 {path.stat().st_size} 0 {digest(path)}"
                for name, path in files.items()}
    expected.update(directory_rows)
    if updated != original | expected:
        raise ValueError(f"Unexpected filesystem differences: {list(updated ^ (original | expected))[:3]}")
    return rebuilt


def layer_size(files):
    return sum(((p.stat().st_size + 4095) // 4096 + 1) * 4096 for p in files.values())


def remaster(iso, tree, changes, files, out, work, removed):
    extra = layer_size(files)
    if "curtin/sysvoid-extras.deb" in files:
        # Allow for the expanded developer tools while the package is still staged.
        extra += 15 * 1024 ** 3
    # Sibling .size files describe individual layer deltas.
    size = "casper/minimal.size"
    changes[size] = work / "minimal.size"
    changes[size].write_text(f"{int((tree / size).read_text()) + extra}\n")
    catalog = "casper/install-sources.yaml"
    changes[catalog] = work / "install-sources.yaml"
    changes[catalog].write_text(re.sub(r"(?m)^(\s*size: )(\d+)$",
        lambda m: m[1] + str(int(m[2]) + extra), (tree / catalog).read_text()))
    # Preserve the upstream installer identity. Label development media in GRUB.
    grub = work / "grub.cfg"
    grub.write_text((tree / "boot/grub/grub.cfg").read_text().replace(
        "Try or Install Ubuntu", "sysVoid development image (Ubuntu 26.10)").replace(
        "set timeout=30", "set timeout=5"))
    if ART in files:
        config = grub.read_text().replace("sysVoid development image (Ubuntu 26.10)", "sysVoid OS")
        config = config.replace("Ubuntu (safe graphics)", "sysVoid OS (safe graphics)")
        grub.write_text(config.replace("loadfont unicode", """loadfont unicode
if [ "$grub_platform" = "pc" ]; then
    insmod all_video
fi
insmod gfxterm
insmod png
insmod gfxmenu
set gfxmode=1920x1080,1280x720,auto
terminal_output gfxterm
set theme=($root)/boot/grub/sysvoid.txt
export theme"""))
    run("grub-script-check", grub)
    changes["boot/grub/grub.cfg"] = grub
    sums = work / "md5sum.txt"
    with sums.open("w") as output:
        for line in (tree / sums.name).read_text().splitlines():
            checksum, name = line.split("  ./", 1)
            if name in removed:
                continue
            if name in changes:
                checksum = digest(changes[name], "md5")
            print(f"{checksum}  ./{name}", file=output)
        for name, data in changes.items():
            if name not in (BASE, LIVE) and not (tree / name).exists():
                print(f"{digest(data, 'md5')}  ./{name}", file=output)
    changes[sums.name] = sums
    image = out / "sysvoid-26.10-dev-amd64.iso"
    args = ["-rm", *("/" + n for n in removed), "--"] if removed else []
    for name, data in changes.items():
        args.extend(["-map", data, "/" + name])
    run("xorriso", "-indev", iso, "-outdev", image, "-overwrite", "on",
        "-file_size_limit", "16g", "--", *args, "-boot_image", "any", "replay", "-commit", "-end")
    # Keep the expected hashes while releasing the temporary base before readback.
    expected = {name: digest(data) for name, data in changes.items()}
    if changes.get(BASE) == work / "rebuilt.squashfs":
        changes[BASE].unlink()
    verify = work / "verify"
    run("xorriso", "-osirrox", "on", "-indev", image, "-extract", "/", verify)
    subprocess.run(["md5sum", "--quiet", "-c", "md5sum.txt"], cwd=verify, check=True)
    if any((verify / name).exists() for name in removed):
        raise ValueError("Superseded installer payload retained")
    if (verify / ".disk/info").read_bytes() != (tree / ".disk/info").read_bytes():
        raise ValueError("Installer media identity changed")
    for name, data in changes.items():
        if digest(verify / name) != expected[name]:
            raise ValueError(f"Image read-back failed: {name}")
    report = subprocess.check_output(["xorriso", "-indev", image, "-report_el_torito", "plain"], text=True)
    for firmware in ("BIOS", "UEFI"):
        if not re.search(r"El Torito boot img\s*:\s*\d+\s+" + firmware + r"\s+y", report):
            raise ValueError("Missing boot entry " + firmware)
    (out / "boot.txt").write_text(report)
    (out / "profile.json").write_text(json.dumps({k: digest(v) for k,v in files.items()}, indent=2))
    (out / "SHA256SUMS").write_text(f"{digest(image)}  {image.name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--installer", type=Path, help="sysVoid Flutter libapp.so for bootstrap 705")
    parser.add_argument("--windows", type=Path, help="directory of locked Wine runtime packages")
    parser.add_argument("--games", type=Path, help="verified game runtime cache (requires --windows)")
    parser.add_argument("--updates", type=Path, help="locked Ubuntu update directory")
    parser.add_argument("--python-deb", type=Path, help="trusted local sysVoid CPython package")
    parser.add_argument("--steam", type=Path, help="verified Steam pool for private gaming images")
    parser.add_argument("--extras", type=Path, help="locally built developer tools and GE-Proton")
    parser.add_argument("--umu", type=Path, help="locked UMU launcher zipapp tar archive")
    parser.add_argument("--chrome", type=Path, help="pinned Google Chrome Stable deb for private images")
    parser.add_argument("--rust", type=Path, help="trusted local sysVoid Rust package")
    args = parser.parse_args()
    args.output.mkdir()
    with tempfile.TemporaryDirectory(dir=args.output.resolve().parent, prefix="sysvoid-") as tmp:
        build(args.iso.resolve(), args.profile, args.output, Path(tmp), args.installer, args.windows, args.games, args.updates, args.python_deb, args.steam, args.extras, args.umu, args.chrome, args.rust)
