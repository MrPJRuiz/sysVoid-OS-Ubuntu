# Windows applications on sysVoid OS

The Windows-enabled development ISO installs sysvoid-windows and WineHQ
stable 11 for Ubuntu 26.10 amd64 during a normal offline desktop install.
Test after booting the installed disk. The live session does not install
the runtime for itself.

## Open a trusted installer

Start **sysVoid Windows Apps** from Activities and select a local EXE or
MSI. Or choose **Open With** in Files and select sysVoid Windows Apps.
Check the displayed path, choose a short profile name and click Run.
Use the same profile for the installer, the installed program and any
updates. Choose another name for an independent Windows environment.
Names accept lowercase letters, digits, hyphens and underscores, beginning
with a letter or digit. No system-wide default file handler is forced.

Files may offer Linux's **Run** action for an EXE marked executable, for
example on an optical disc. Use **Open With** or select the file directly
from sysVoid Windows Apps. Windows programs do not need the Linux executable
permission to run through this launcher.

The launcher runs with your Linux account's permissions. Profiles separate
Windows settings, installed files and registry state. They do **not** prevent
an application from accessing your other files, removable drives or network.
Use only trusted programs. Never run the launcher with sudo.

## Terminal

```bash
sysvoid-windows list
sysvoid-windows init editor
sysvoid-windows run editor "$HOME/Downloads/setup.exe"
sysvoid-windows run editor "$HOME/Downloads/update.msi" /qn
sysvoid-windows run editor "$HOME/.local/share/sysvoid/windows/editor/prefix/drive_c/Program Files/Editor/Editor.exe"
```

Adapt file names to your application. The CLI runs immediately. Arguments
following the file are passed directly to Wine. MSI files use msiexec /i.
For an unattended MSI only use /qn if supported by the publisher.

Each profile lives in ~/.local/share/sysvoid/windows/PROFILE. Wine initializes
prefix/drive_c, the Windows system folders, Program Files and the user tree,
along with system.reg, user.reg and userdef.reg. The adjacent home directory
holds profile-specific Wine settings. To back up an app, close it, let its
Wine processes exit and preserve the whole profile, including symlinks.
Removing the launcher package leaves user profiles in place.

Wine translates Windows APIs. Compatibility varies. The tests cover small
x86 and x64 console executables, a per-user MSI, a graphical editor and
independent registry and file state. No claim is made for drivers, games,
anti-cheat, .NET, browser engines or arbitrary commercial applications.
Automatic Mono and Gecko downloads are suppressed during initial setup.
Applications may require additional components. Automatic Windows menu
imports are disabled. Open installed executables from Files or the CLI.

## Rebuild

Use a native Ubuntu 26.10 amd64 checkout and the prerequisites from
[CUSTOMIZATION.md](CUSTOMIZATION.md). Obtain the installer UI using the
pinned Flutter toolchain described there. Each output directory must be new.

```bash
python3 scripts/fetch-windows-runtime.py ~/windows-runtime
bash scripts/build-windows.sh ~/windows-launcher
python3 scripts/build-image.py ~/baseline/ubuntu-26.10-desktop-amd64.iso \
    profiles/sysvoid ~/windows-image --installer ~/installer-01/libapp.so \
    --windows ~/windows-runtime
(cd ~/windows-image && sha256sum -c SHA256SUMS)
```

The runtime lock records 21 Ubuntu packages and wine-stable from WineHQ's
stonking archive. The fetch script uses configured Ubuntu repositories and
downloads the WineHQ deb directly. It never changes host package sources.
The image builder checks SHA-256 again and builds the launcher from source.
If an upstream version disappears use the matching NAS checkpoint. To update
the lock verify WineHQ's signed InRelease and Packages index, resolve
dependencies against the pinned minimal SquashFS dpkg status, verify the
Ubuntu package hashes and retest offline. Retain these images for internal
testing pending redistribution and licensing review.

Omit --windows for the normal branding-only image. The installer runs dpkg
on the staged Windows packages inside the target after the branding package.
A failed installation stops the hook. Successful installation removes the
staged debs. The launcher does not register a binfmt_misc handler for EXEs.

## Qualification

Run python3 tests/test-windows.py on Linux. For the integration check,
install clang, lld and wixl on a build system. Run
`bash tests/windows/build-probes.sh ~/probes`. Transfer only your own
probe directory and tests/windows/smoke.sh to a disposable installed VM.
Run `bash smoke.sh /path/to/probes` as its regular desktop user. The test
creates two disposable profiles, checks the exit code 37 in both architectures,
installs a local MSI, checks its file and HKCU entry and confirms separation.
Also check desktop cancellation and a trusted GUI application. Keep guest
credentials and Windows profile contents outside Git.
