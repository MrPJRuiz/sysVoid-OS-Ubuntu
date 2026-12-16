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
with a letter or digit. On first login sysVoid sets per-user file associations for supported types
when no explicit preference was found in the standard user mimeapps files.
Open With remains available. With the optional GE-Proton and UMU packages, Windows Apps suggests
proton-battlenet for Battle.net, proton-gog for GOG Galaxy and
proton-ubisoft for Ubisoft Connect. For an existing Ubisoft installation
in game-vulkan-ubisoft, enter that name to update it in place. Other
recognized game launchers use a Vulkan profile. The first UMU run requires
internet access to download and verify the Steam Linux Runtime. Allow time
for this before setup opens. See launcher.log in the profile if it fails.
Existing Wine profiles remain separate. To try GE-Proton for another
program choose a new name beginning with proton-. Use Windows Apps for
these profiles. Gaming Center's local presets target its Wine profiles.
Use the same game profile for a launcher, its patches and its games. Select
the launcher from the installed application's menu to install games in it.

For Battle.net, copy the installer to Downloads before opening it. During
VM testing the update agent stalled at 45% when started from a read-only
DVD. A local copy in a fresh proton-battlenet-local profile completed
installation. Keep any existing profile containing games or saves.

Windows Apps scans the first 16 MiB of EXEs for common DLL names and can
offer verified Microsoft Visual C++ v14 or legacy DirectX setup. These are
hints. Packed executables, MSI dependencies, .NET and nested installers
may require manual configuration. Skip the prompt if the runtime already
works. After automatic setup, Windows Apps checks the program's architecture
and calls functions in vcruntime140, msvcp140, d3dx9_43 and UCRT. It records
each requested package only when its sampled DLLs pass without Wine fallback.
The check samples D3DX9 for legacy DirectX and cannot confirm every DLL used
by a game. Older setup markers may cause a one-time repeat prompt.
Gaming Center has separate dependency controls.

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
Applications may require additional components.

## App Manager

Open **sysVoid App Manager** from Applications or **Apps** in Gaming Center.
Choose a task and then a profile. **Uninstall an MSI program** and **Repair
an MSI program** use registered Windows Installer product IDs and require
confirmation. Other programs use **Add or remove programs** and the vendor's
own wizard. Some offer only repair or require original media. Removing a
Gaming Center entry keeps the program installed.

The login helper checks standard Windows Desktop and Start Menu folders
every 45 seconds for .lnk shortcuts. It creates native entries and removes
its managed entries when source links disappear. It ignores Startup links.
Icons use extracted Wine artwork where available, with a generic fallback.
Desktop launchers can be pinned from an existing Start Menu shortcut.
For known Battle.net and GOG Galaxy launcher paths the Proton profile
also creates desktop entries directly. For other programs without a link,
launch the installed EXE from Files.
Review shortcuts before launching. They run with your account permissions.

Close all applications in a profile before backing it up. Backups are local
copies in ~/.local/share/sysvoid/backups. Restore to an unused profile name.
Symlinks and registry values are preserved. External files, Steam libraries,
the Gaming Center database and files reached through symlinks are outside
the backup. Some absolute paths may require the original profile name.
No automatic deletion of leftover files or shared profiles is attempted.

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

Automatic Windows Apps setup uses DirectX's silent installer after the
user chooses Install. To review the interactive setup, choose Skip and use
Gaming Center instead. A successful check samples D3DX9 on each architecture.

## Local compatibility subsystem · Build 36

Open a trusted EXE from Files. For new applications with direct imports of
Direct3D 8 through 12, sysVoid suggests a dedicated Vulkan profile when
Gaming Center is installed. The confirmation window shows the detected API.
A program inside an existing managed C: drive keeps that profile. Known store
launchers retain their existing rules. A program that loads graphics dynamically
may need manual selection. Reuse the same profile for setup, updates and play.

Both Files and sysvoid-windows run now route game-vulkan and game-wine
profiles through sysVoid Games when installed. That keeps the renderer,
runtime overrides, shader cache and save protection consistent. Gaming Center
library entries also carry presets and frame caps. Steam still manages its
own Proton versions, game profiles and publisher-supported anti-cheat.

Open **App Center → Drives → Inspect** to check folders, registry hives,
NT synchronization access, Vulkan library links and registered user-mode
services. Startup policy comes from Wine's saved registry and can lag behind
a running process. For a live query, use the exact service name in a trusted,
initialized Wine profile. Querying starts Wine if necessary.

    sysvoid-windows inspect demo
    sysvoid-windows service demo RpcSs

The live query is unavailable for GE-Proton profiles. It cannot install or
reconfigure services. Inspect reads the profile without executing Windows code.
Use Gaming Center → Dependencies to run the separate Direct3D 12 rendering
checks. File presence alone does not verify hardware acceleration.

The package requests Linux's ntsync module at boot. Check access after a
restart. An accessible device lets compatible runtimes use kernel NT
synchronization primitives. It does not establish that a specific process
uses them or improve every workload. No custom kernel or Windows kernel
drivers are installed. Current Call of Duty titles requiring RICOCHET still
need a supported Windows installation. This build adds no cloud launcher.

## Build 37 · Graphics detection and resource use

When an EXE opens, sysVoid checks both its regular import table and its
delay-load descriptors for Direct3D. An EXE that imports D3D11 immediately
and D3D12 on demand will report D3D12. This is a suggestion for new profiles.
The program can still choose a different API at runtime. Explicit profiles and
existing C: drives keep their original settings.

Runtime hints and the App Center game report scan at most the first 16 MiB
in 256 KiB chunks with overlap. The open dialog reuses its dependency scan
for the runtime setup prompt. The scanners read data without running the EXE.

App Center → Tools → Performance widget shows the Linux 10-second average
for memory stalls when available. This measures time when at least one task
was waiting on memory pressure. Compare it with stutters during play.
The sysvoid-benchmark JSON field memory_pressure_10s also includes full stalls
when all non-idle tasks are waiting. Missing counters are reported as null.
No background monitor is installed.
