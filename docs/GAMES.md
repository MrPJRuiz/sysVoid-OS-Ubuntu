# sysVoid Gaming Center 0.10

Open **sysVoid Gaming Center** and choose **Add game**. You can also use
**Open With** on an EXE or MSI to prefill the form. Opening a file this
way never runs it automatically. Only use trusted software. Wine programs
can access your files and network. Profiles separate settings and saves
but provide no security sandbox.

- **Portable games** — Browse to the EXE. Check the title and profile,
  choose graphics options and select **Save and play**. Keep the game
  folder in place. Saving records its location without copying files.
- **Installers** — Choose a setup EXE or MSI, set a profile and select
  **Run installer**. Complete setup. The file chooser opens the profile’s
  Windows drive when the installer exits successfully. Find the installed
  game EXE, usually under Program Files, Program Files (x86) or
  users/your-user/AppData/Local. Select the EXE, confirm the title and
  choose **Save**. Keep the same profile and renderer. If setup starts a
  background installer, wait until installation finishes before selecting.
- **Settings** — Use **Edit** to update a moved executable, profile,
  renderer, performance preset or overlay. The GPU picker option asks on each launch.
  Changing between Vulkan and Wine changes the Windows drive. **Remove**
  only deletes the library entry. It keeps game files, profiles and saves.
- **Quick play** — Right-click the launcher and select **Play without
  saving** to use the existing Windows Apps confirmation dialog.

The per-user library is stored in `~/.local/share/sysvoid/games.sqlite`.
Close the app before copying the database for backup. Include the games
and their Windows profiles as well. Launcher output is appended to
`~/.local/share/sysvoid/gaming-center.log`. Logs can contain local paths.

## Find installed games

Discovery runs in the background when the library opens. Select **Rescan**
after a game installation or after mounting a library drive. It reads
local metadata and does not download, install or launch anything.

**Windows programs** lists possible games from the dedicated sysVoid Games
Windows drives. Review the executable path, title, profile and renderer
before selecting **Save** or **Save and play**. Installers, common system
directories and linked folders are skipped. Some helpers may appear.
Use **Add game** for titles outside those locations. Removing a saved game
leaves the EXE on disk, so it can appear again as a suggestion.

**Steam** lists installed apps separately. **Get Steam** opens
[Valve’s download page](https://store.steampowered.com/about/) when no
Steam URI handler is registered. Private images built with `--steam`
include [Valve’s stable launcher](https://repo.steampowered.com/steam/)
and 32-bit libraries. Open Steam from Applications or Gaming Center while
online. Steam may ask you to authenticate a package list refresh, then
downloads client updates. Sign in, install a game and choose
**Rescan**. **Play in Steam** sends the app ID to the registered Steam
handler. Steam manages its own updates, controller configuration and
[Proton compatibility](https://github.com/ValveSoftware/Proton).
Gaming Center lists recognized Steam-managed and GE-Proton tools on rescan.
It checks Steam manifests and the presence of a proton executable.
This list does not indicate which tool a particular game uses.
Steam normally selects Proton automatically for Windows-only games. To override
the version, open the game’s Properties → Compatibility in Steam. Gaming
Center’s Wine renderer, HUD and prefix settings apply only to local entries.

The scanner checks standard Linux, Flatpak and Snap Steam locations plus
mounted libraries listed in steamapps/libraryfolders.vdf. It reads local
appmanifest files and checks for an installed directory. It cannot check
ownership, distinguish every tool from a game, or guarantee that the
selected Steam client can access every library. If multiple Steam clients
are installed, the desktop’s default Steam handler receives the request.
Missing or offline games disappear on rescan without changing saved entries.

## Windows dependencies

In **Add game** or **Edit**, select the game EXE, profile and renderer
before opening **Dependencies**. Only install components the game needs.
The executable header identifies x86 or x64, which may differ from the
architecture of a launcher or installer. This check does not establish
that any particular runtime is missing.

- **Visual C++ v14** downloads the selected Microsoft installer on demand.
  The first download needs internet access. Gaming Center verifies the
  pinned SHA-256 on every use, including cached copies under
  `~/.cache/sysvoid/vc14/14.52.37025`. Complete setup interactively.
  The two installers are pinned to 14.52.37025.0 from
  [Microsoft's Visual C++ downloads](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
  To update the pins, check the Microsoft Authenticode signatures,
  version and SHA-256 of both architectures before changing support.py.
- **Legacy DirectX** checks common game redistributable directories for
  DXSETUP.exe. Only run a local installer if you trust its source.
  Alternatively **Download and run native DirectX setup** checks the SHA-256
  of [Microsoft’s June 2010 package](https://www.microsoft.com/en-us/download/details.aspx?id=8109)
  and launches its interactive setup from a temporary directory. This skips
  the two optional MDX1 archives that need a .NET assembly cache.
  It provides legacy components such as D3DX9, not the Direct3D 12 runtime.
  From a terminal, use `sysvoid-games --profile demo --directx-setup`.

The OS image does not include Microsoft installers. Installation runs
inside the chosen Wine profile. A successful exit alone does not prove
that setup finished. Check the game afterward.

## Gamepads

Select **Controllers** to list gamepads identified by Linux and see
whether the desktop user can read their input devices. The list updates
every two seconds while open. Connect over USB or pair with Bluetooth
in Settings. This screen does not remap inputs or grant device access.

Orbit accepts the first XInput controller’s left stick and D-pad in addition
to the keyboard. A lime indicator near the upper left shows a connected
controller. To reproduce the virtual controller check, compile
`cc -Wall -Wextra tests/games/virtual-pad.c -o virtual-pad`. Only in a
disposable test guest, run `sudo ./virtual-pad` with /dev/uinput available.
The test device alternates horizontal input for one minute. Start Orbit
during that minute and confirm the paddle moves without pressing keys.
Physical Xbox and PlayStation controllers still need separate testing.

## Command line

Use a lowercase profile name of up to 36 letters, digits, underscores or
hyphens, starting with a letter or digit. Wine runs directly on Linux.

For example, for a game that installs into Program Files, use the following
commands as a desktop user. An explicit profile skips the confirmation.

```sh
sysvoid-games --profile racer ~/Downloads/setup.exe
base="$HOME/.local/share/sysvoid/windows/game-vulkan-racer"
sysvoid-games --profile racer --hud "$base/prefix/drive_c/Program Files/Racer/game.exe"
```

The default renderer uses DXVK 3.2.1 for Direct3D 8–11 and VKD3D-Proton
3.2 for Direct3D 12. Use a compatible Vulkan driver. The optional DXVK
overlay shows the selected device and frame rate. Look for graphics logs in
the profile directory beside the prefix. Wine's original DLLs are retained
with a .sysvoid-original suffix. If another DLL already exists, choose a
fresh profile. Reserve game-vulkan-* and game-wine-* names in Windows Apps
for this launcher. Back up the entire profile before upgrades.

For a portable game, try `sysvoid-games --renderer wine --profile racer ./game.exe`
to use Wine's built-in graphics. This creates a separate game-wine-racer
profile. Repeat installation there if needed. Store clients, additional
runtimes and game-specific compatibility fixes are outside this package.

## Performance settings

Choose **Edit** on a saved Windows game. Older entries keep their previous
FPS preference and default to Standard. These settings apply to local games.
Steam games use Steam’s launch options.

| Preset | Behavior |
| --- | --- |
| Standard | Keep the existing renderer defaults. |
| Boost | Request GameMode for the game process. On Vulkan systems with multiple devices, prefer a single unambiguous discrete GPU unless a device was explicitly selected. |
| Quiet | Limit the Vulkan frame rate to 40 FPS through MangoHud. |

Choose **Off**, **FPS** for the compact DXVK display or **Performance**
for MangoHud frame times, CPU, RAM and available GPU metrics. GPU statistics
depend on the driver. Quiet uses MangoHud even with its display hidden.
The Wine fallback supports Standard and Boost without an overlay.
These presets do not overclock hardware or change persistent power settings.
Wine helper processes may keep GameMode active briefly after closing a game.

```sh
sysvoid-games --profile racer --preset boost --metrics ./game.exe
sysvoid-games --profile racer --preset quiet ./game.exe
gamemoded -s
```

## Graphics devices

Open **Graphics** to check Vulkan devices and Ubuntu driver recommendations.
Where Ubuntu returns a supported NVIDIA desktop recommendation, the
installation button requests administrator authorization and invokes
`ubuntu-drivers install --no-oem nvidia`. It requires working software
sources. Restart after changing drivers. Never install a host GPU driver
inside a guest that only exposes a virtual display. Intel and AMD Mesa
drivers are maintained through system updates. See
[Ubuntu driver selection](https://documentation.ubuntu.com/server/how-to/graphics/install-nvidia-drivers/).


Right-click **sysVoid Gaming Center** in the application menu and choose **Choose
graphics device and play**. Select a device for this launch or leave
selection automatic. The default launcher continues to use automatic
selection. No persistent system driver settings are changed.

```sh
sysvoid-games --list-gpus
sysvoid-games --profile racer --gpu 0 --hud ./game.exe
```

Check the current list before choosing a number. It can change between boots.
A CPU software renderer such as llvmpipe can run diagnostics but is unsuitable
for demanding games. If your GPU is missing, check `vulkaninfo --summary`
on the installed OS. A virtual machine may expose different devices from
the host. The report shows Vulkan enumeration, not game compatibility.

Explicit selection passes device name filters to
[DXVK](https://github.com/doitsujin/dxvk) and
[VKD3D-Proton](https://github.com/HansKristian-Work/vkd3d-proton).
If a name matches multiple devices, use automatic selection.
Games using other graphics libraries may select their own devices.
The Wine fallback does not use these filters.

## Build on a native Linux filesystem

Start with the [Windows Apps build](WINDOWS.md). Install zstd, clang, lld,
mingw-w64-i686-dev and mingw-w64-x86-64-dev. Set MINGW_ROOT if the
toolchain sysroots are outside /usr. The package includes locally compiled
diagnostic programs for both architectures. Use
fresh output directories. Only the first step needs access to the upstream
game libraries. The package includes their licenses and source references.

```sh
python3 scripts/build-games.py ~/games-cache ~/games-build --fetch
python3 scripts/build-image.py "$BASE_ISO" profiles/sysvoid ~/games-image \
  --installer "$BRANDED_INSTALLER" --windows "$WINE_CACHE" --games ~/games-cache
```

On an existing sysVoid Windows Apps installation with sysvoid-windows
0.1.0-2 installed, use `sudo apt install ./vulkan-tools.deb ./libfmt10.deb ./libspdlog1.15.deb ./mangohud.deb ./cabextract.deb ./libmspack0t64.deb ./sysvoid-games_0.7.0-1_amd64.deb`
from the package directory. The launcher is for regular desktop users.

## Graphics verification

Install Clang, LLD and the MinGW-w64 x86 and x64 development headers
and import libraries. Build the original Orbit arcade fixture with
`bash tests/games/build.sh /usr "$HOME/orbit"`. Transfer the generated
executables to the test system and run from their directory.

```sh
for exe in ./check*.exe; do
    sysvoid-games --profile demo "$exe" || exit 1
done
sysvoid-games --profile demo --hud ./orbit-i686.exe
sysvoid-games --profile demo --hud ./orbit-x86_64.exe
```

Move the paddle with the arrow keys. Press Esc to exit each run.
Both Direct3D 9 games rendered in an installed Secure Boot guest with
Mesa llvmpipe. Keyboard input moved the paddle. Both architectures
read back a green 16 by 16 Direct3D 11 texture and signaled a Direct3D 12
queue fence. A nonzero exit identifies the failed stage in tests/games/device.c.
These checks do not exercise full
D3D11/12 gameplay. Test commercial games on real graphics hardware
before drawing performance or compatibility conclusions.

## MSI installation test

After compiling Orbit, install wixl on the build host. Run from the
repository root with the output directory from the graphics verification.

```sh
cp tests/games/orbit.wxs "$HOME/orbit/"
(cd "$HOME/orbit" && wixl -o demo.msi orbit.wxs)
```

Open demo.msi with Gaming Center, use a test profile, and run the
installer. Select users/your-user/AppData/Local/sysVoidOrbit/orbit-i686.exe
inside the profile. Save and play, then quit the game and reopen Gaming
Center. Confirm the entry launches without the MSI. Removing the entry
should leave the installed EXE intact.


## Runtime verification

For a Vulkan profile, open **Edit → Dependencies → Check Direct3D 12 and
runtimes** or run `sysvoid-games --profile demo --check`. Replace demo
with the profile used for installation. A new profile starts without
Microsoft redistributables. Check each profile that will run games.

Both architectures call the C runtime, VC++ v14 and legacy D3DX9.
Wine’s built-in Universal CRT is supported. The launcher prefers installed
VC++ v14 DLLs with Wine fallback. Calls that use Wine’s replacements for
vcruntime140, msvcp140 or d3dx9_43 are reported separately. The check
identifies Wine’s built-in marker. It cannot authenticate third-party
app-local DLLs. Only use software you trust.

The D3D12 check creates a DXGI swap chain and a graphics pipeline, compiles
vertex and pixel shaders, draws a triangle, reads pixels back and presents
a frame. Look for the green center and purple rings. The window shows the
adapter feature level reported through VKD3D-Proton. Rendering with level
11.1 does not establish support for games that require 12.0, ray tracing
or newer shader models. Verify on the actual GPU.

The combined command exits zero only when both architectures report native
runtime checks, feature level 12.0 or higher and a verified integrated or
discrete adapter. The probe matches the D3D12 device LUID to a DXGI adapter.
The launcher then checks its name against the Vulkan device list. Duplicate
or translated names can leave real hardware unverified. A driver string is
reported only for a unique match. Software rendering fails the hardware check.

Use `sysvoid-games --list-gpus` and run
`sysvoid-games --profile demo --gpu 0 --check` with the desired index.
The Gaming Center check uses the GPU chooser and Boost adapter preference.
Verify that each architecture reports the expected device and driver. A nonzero exit includes
partial results. Look in checks.log beside the profile prefix. The standalone
render12 probes return 40 or 41 after successful rendering at 11.0 or 11.1.
Other errors identify stages in tests/games/render12.c. Runtime probes
use stages 1–8 for missing exports or failed calls and codes 17–23 for a
bitmask of Wine replacements.

## Modern PC target

Target 16 GB or more of RAM, NVMe storage, a recent x86-64 processor and a
Vulkan-capable GPU. Control Center → Overview reports usable memory and NVMe
namespaces. This is guidance, so small test VMs and recovery boots still work.

Open trusted EXE and MSI installers from Files. Keep the suggested profile for
known launchers. For a new game you can name a fresh profile proton-my-game
for GE-Proton or game-vulkan-my-game for Wine with Vulkan. Reuse that profile
for patches. Use Control Center → Windows → Manage for installed programs.
Profiles separate settings but programs can still access your files.
Windows kernel drivers, some anti-cheat systems and some DRM remain compatibility
limits. Verify each game and its launcher before claiming support.

## Build 33 per-game settings

In Gaming Center, edit a saved Windows game and select **FPS cap**. Default
keeps existing behavior. Select a target from 30 to 360 FPS for Vulkan with
Standard or Boost. Quiet uses 40 FPS. Efficiency can turn Standard into Quiet,
so choose Boost for an explicit cap during Efficiency. Choose Default for Wine.
MangoHud applies the limit even with its metrics hidden. The setting requests
a ceiling and does not guarantee a particular frame rate. Installers skip it.

Choose **My compatibility rating** after playing. The rating stays in the
local library and does not affect launching or publish a score. Existing entries
start at Untested and Default. Gaming Center and App Center both pass the
saved limit when launching the same library entry. Independent Steam entries
and Windows shortcuts have their own launch paths.

For hardware testing, compare the same scene with Default and 60 FPS using
the Performance overlay, then restart from App Center and repeat. Check frame
times and input latency before choosing a permanent setting.

## Build 34 launcher discovery

Open Gaming Center and select Rescan, or refresh App Center. Library, Search
and Console also list detected launcher games. Select Open Battle.net or Open
Epic Games, then select the title in that launcher. Each result stays with
its Windows profile. Login, updates and game selection remain with the store.
No background service runs, and rescanning does not edit saved game entries.

- World of Warcraft detection checks retail, Classic and Classic Era under
  World of Warcraft on C: or in Games, Program Files or Program Files (x86).
  The profile must have a Battle.net launcher entry.
- Epic detection requires an Epic Games Launcher shortcut, a local .item
  manifest in the standard ProgramData folder and an existing game executable.
  Incomplete installs and linked or external paths are skipped. The scanner
  never executes commands from a manifest.

Refresh after moving or uninstalling a title. An Epic move requires the
launcher to update its manifest. Separately saved entries and shortcuts may
still appear. Detection verifies file presence only. Test sign-in, launch,
updates and removal separately with each real store.


## Build 35 Steam compatibility and network activity

Install Windows-only Steam titles from the Linux Steam library. Steam downloads
the game and its selected Proton runtime, then manages the game's Windows files.
An available Install button does not guarantee that a title will run.

The [current Call of Duty entry](https://store.steampowered.com/app/1938090/)
requires RICOCHET. Valve documents [kernel anti-cheat limitations](https://partner.steamgames.com/doc/steamhardware/proton).
When sysVoid detects Steam app 1938090, Gaming Center and App Center offer
**View in Steam** and explain the Windows requirement. This applies to that app
ID only. It does not change Steam, intercept installations or rate other titles.
Recheck the publisher and Valve guidance when refreshing the advisory.

In Gaming Center, open **Network activity** beside Steam. The panel samples
local interface counters every two seconds while open. It shows traffic for
all processes, including downloads, and reports local errors and dropped packets.
VPN interfaces can count the same traffic twice. If activity spikes during lag,
pause downloads and compare the same game session. For server latency and packet
loss, use the game's own diagnostics. No network probes or settings changes occur.
