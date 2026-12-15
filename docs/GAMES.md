# sysVoid Games 0.2

On the installed gaming image, open **sysVoid Games**, select a trusted
Windows executable or installer, choose a short profile name and select
**Play**. The confirmation dialog uses the Windows Apps title. Reuse
the same profile name and renderer when opening the installed game.
Use a lowercase name of up to 36 letters, digits, underscores or hyphens,
starting with a letter or digit. The launcher runs Wine directly on Linux.
It does not require Windows. Games can access your data and network.
Profiles separate settings and saves but provide no security sandbox.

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

## Graphics devices

Right-click **sysVoid Games** in the application menu and choose **Choose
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

Start with the [Windows Apps build](WINDOWS.md). Install zstd and use
fresh output directories. Only the first step needs access to the upstream
game libraries. The package includes their licenses and source references.

```sh
python3 scripts/build-games.py ~/games-cache ~/games-build --fetch
python3 scripts/build-image.py "$BASE_ISO" profiles/sysvoid ~/games-image \
  --installer "$BRANDED_INSTALLER" --windows "$WINE_CACHE" --games ~/games-cache
```

On an existing sysVoid Windows Apps installation with sysvoid-windows
0.1.0-2 installed, use `sudo apt install ./vulkan-tools.deb ./sysvoid-games_0.2.0-1_amd64.deb`
from the package directory. The launcher is for regular desktop users.

## Graphics verification

Install Clang, LLD and the MinGW-w64 x86 and x64 development headers
and import libraries. Build the original Orbit arcade fixture with
`bash tests/games/build.sh /usr "$HOME/orbit"`. Transfer the six generated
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
