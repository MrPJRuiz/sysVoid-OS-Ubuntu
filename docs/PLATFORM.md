# Build 32 testing guide

This local development branch extends [Build 30](UNIVERSAL.md). Keep the previous
working image. Complete the hardware checks in [Release](RELEASE.md) before publishing.

## App Center

- Search combines apps, settings, tools and up to 3,000 regular files in the common
  personal folders. Files opens the containing folder and selects the match. It
  skips dotfiles and symlink entries. No search database runs in the background.
- Browser migration converts a local Chrome or Edge Bookmarks JSON file into a
  new HTML import file. Import it in the destination browser. HTTP and HTTPS
  bookmarks without embedded credentials are included. Treat the exported URLs
  as personal data. Cookies, passwords and session state stay on the source.
- Offline Windows trial uses Bubblewrap with temporary Wine storage and a read-only
  copy of one installer. It does not expose the normal home directory or network.
  The Wayland socket is shared. Use trusted software only. Programs that depend on
  companion files, GPU acceleration, downloads or persistent storage may fail.
  There is no fallback to an unrestricted launch. A tested console exit code does
  not establish graphical program compatibility or malware containment.
- Game diagnostics looks for DirectStorage, Direct3D and runtime references in
  the first 16 MiB and adjacent files. It reports the installation volume. These
  are static hints. Validate gameplay, shader behavior and real storage throughput
  separately.
- The performance widget samples CPU and RAM every two seconds. GPU activity, VRAM
  and sensor readings appear where the kernel exposes them. Closing it stops sampling.
- Sound theme can select an installed event theme or make a custom alert from a
  small local WAV. Desktop reset stores appearance settings before resetting them.
  Run it again to restore the last values. This does not erase accounts or files.

## Save protection

Use Tools → Save protection to copy supported data from a closed Windows profile.
The same snapshot routine runs before sysVoid Games launches, managed Windows
shortcut launches, MSI repairs and removals, and before opening Windows registry,
configuration or uninstall tools. Backups only include real files below Saved Games,
Documents/My Games, AppData/LocalLow and standard WoW WTF directories inside the
profile. Linked folders, custom libraries, Steam Cloud and game-specific folders
elsewhere need separate backups. These copies do not protect against drive loss.
Avoid launching while a game is writing files.

The vault is ~/.local/share/sysvoid/saved-games. Versions use SHA-256 manifests
and hard-link identical files from the preceding copy. Never edit the vault in place.
Recovered copies go to a new folder after checksum verification. Close the game
and review the files before copying them back. No versions are automatically deleted.
If protection fails, close the game, check free space and retry the operation.

## Session and recovery

Automatic gaming is opt-in under Tools. Standard sysVoid Games processes request
Gaming mode. Overlapping launches share a lease until the last launcher returns.
Manual profiles and Quiet have priority. Detached processes, Steam and independent
launchers may outlive this window. Use Profiles → Restore after a forced termination.
Power settings depend on driver support.

New accounts use the animated Day cycle without a city. A local clock
selects dawn at 06:00, cloudy day at 08:00, sunshine at 11:00, cloudy day
at 16:00, sunset at 18:00 and night at 20:00. The wallpaper follows the compositor frame clock and targets up to 60 fps.
Actual frame rate depends on the display, GPU and system load. Density Off pauses motion. Older explicitly saved preferences still apply.

Control Center → Recovery can request the previous kernel for one boot on a
recognized GRUB configuration. It checks for matching kernel and initramfs files,
a running default kernel and no pending next entry. It does not change the default
kernel, replace drivers or restore a snapshot. Use the GRUB advanced menu if startup
fails. Updates provides separate APT, Snap and optional per-user Flatpak actions.
Only the APT upgrade path creates a Timeshift snapshot. Cache cleanup removes obsolete
APT downloads and previews unused dependencies without uninstalling them.

## Implementation and verification

The desktop uses system Python with PyGObject, GTK 4 and Gio. The live wallpaper
uses GJS in GNOME Shell. Keep GTK tools on the distro interpreter so the system
bindings load correctly. The separate developer Python package is independent.
The Linux build releases scratch copies after compression and verification.

Run the test-*.py suites on native Linux. In the disposable desktop run the
Build 30 checks and then /usr/bin/python3 tests/check-platform-desktop.py PROBE_DIR
with the generated x86_64.exe and i686.exe probes. The latter resets and restores
the test user's preferences and must not run against a personal desktop.

## Validation scope

Build 31 installed offline on a blank 16 GiB RAM Secure Boot VM. After the
install, we updated sysvoid-windows to 0.6.1-1+umu1.4.4 to recognize backups
from both App Center layouts. Both Windows executable probes, MSI repair and
removal, save recovery and desktop restoration passed. Build 32 incorporates
that fix. Compare the three package hashes with the VM test packages before
using the new ISO. The full installation test used Build 31 plus the update.

A separate virtual desktop test using the previous image and updated packages
measured 0.15% idle CPU and 1397.5 MiB median RAM over 30 seconds. Rain now
defaults off without a render device. The previous kernel booted once under
Secure Boot and the subsequent restart returned to the default kernel.
Physical GPU performance and commercial games still need testing.
