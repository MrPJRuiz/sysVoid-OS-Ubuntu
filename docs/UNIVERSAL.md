# Universal desktop development branch

Build 30 is a development image. Keep the known-good build 29 and its recovery media.
The branch is local pending review. Physical qualification and publication remain separate.

## First session

Open **sysVoid App Center** from the dock or the applications menu. Library searches
installed desktop launchers, Steam titles, saved Gaming Center games, Windows shortcuts
and MSI records. Combine words such as "Wine editor" to narrow results. Refresh after
installing or removing apps. Searches operate locally and display up to 120 matches.
Different launch methods for a title can appear separately.

- Choose **Install EXE** for a trusted EXE or MSI. Review the suggested profile and
  runtime hints. Detection uses filenames and embedded DLL names and can miss dynamic
  dependencies. See Tools → Launcher compatibility for the local rules. A rule is
  a starting configuration. A successful game launch requires an individual test.
- For Battle.net, keep the suggested profile and install World of Warcraft through
  the same launcher. Reuse it for updates. UMU and Steam can require online setup.
  See [Windows apps](WINDOWS.md) and [gaming](GAMES.md).
- Drives lists initialized Windows profiles. Close every app in the profile before
  Backup. Copies stay under ~/.local/share/sysvoid/backups and can be large. Back
  up external libraries and cloud saves separately. Use Windows programs to restore
  a closed backup into an unused profile. Registry opens regedit inside the selected
  profile. Remove apps opens the profile's vendor uninstaller.
- Linux software manages the curated APT list. Remove selected refuses a simulation
  that would remove other packages. User settings remain. Use the appropriate store
  for other packages. Wine and Proton can access your files. Only run trusted apps.
- Open Console for a fullscreen library. Escape returns to the desktop view. Tab and
  Enter work without a controller. Initial joystick support uses /dev/input/js0 with
  standard axes, button 0 to activate and button 1 to leave. The console releases
  input when unfocused. Controller layouts require testing.
- Tools → Windows migration copies selected folders from a mounted Windows user
  directory to a new Windows import folder. It skips symbolic links, refuses merges
  and marks partial copies INCOMPLETE. Favorites are files only. Browser databases,
  credentials and installed Windows applications stay on the source drive.
- Control Center → Desktop offers Theme Studio, Export and Import. JSON shares only
  settings. Recipients get the system wallpaper and can select their own picture.
  Choose Day cycle, Rain, Snow or Fireflies. The clipboard tool starts off and forgets its list
  when paused or closed. Avoid enabling it while copying credentials.

## Local weather in Theme Studio

[First-login setup](FIRST-LOGIN.md) offers one-time approximate location, ZIP or city search, and a time-only option. Manual search submits the typed location. Select a result and choose **Enable live weather** to start updates.

In Theme Studio, turn on **Match daylight, rain and snow to a city**, search for a city,
check its region and choose **Apply theme**. Choose **Off** under Density for
lighting alone. Five rooftop images follow local sunrise and sunset, with dawn and sunset shown within an hour of each event. Clear daytime uses the full-sun image. A separate translucent cloud layer drifts over the cloudy, dawn and sunset scenes. Birds occasionally cross the sunny sky and bats cross the clear night sky. Rain and snow suppress wildlife. Steam rises from the mug on all six built-in rooftop wallpapers, even without a weather connection. Density Off stops steam and sky motion. Custom images and tiled or spanned layouts omit the steam.

**Match light mode and accents to the sky** follows the selected city or local clock when no city is set. Dawn uses pink, clear day teal, cloudy day blue, sunset orange and night purple. Sunset and night request dark mode. Turn this off and apply to return to manual colors. Apps with their own themes may ignore these preferences. Cloud cover adds a cool tint. Custom wallpapers keep their own image.
Rain and snow use the existing particle effects. Full-screen games suspend
the overlay on that monitor. Animation on battery remains optional.

City search sends the query to [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api)
using GeoNames data. While enabled, the desktop requests [current conditions](https://open-meteo.com/en/docs)
at the selected city's coordinates rounded to two decimals every 15 minutes.
No GPS permission is needed. The city stays outside theme files. Disable the
checkbox and apply to clear the selection and stop requests. Without recent
data the desktop uses the computer clock with no particles. Dawn starts at 06:00, day at 08:00, sun from 11:00 to 16:00, sunset at 18:00 and night at 20:00.
Review [provider terms](https://open-meteo.com/en/terms) before commercial distribution.

## Performance and maintenance

Profiles persist until Restore. Each records previous settings before applying changes.
Restore leaves later user edits intact where their values differ from the profile.
Unavailable power controls are reported. Gaming and Competitive request performance
power, disable banners and animations, and select GameMode for standard sysVoid Games
launches. Gaming also requests Vulkan metrics. Efficiency requests a 40 FPS cap on
standard Vulkan launches. Explicit per-game presets take precedence over the
automatic preset. These launch options do not affect independent Steam processes.

Tools offers a lower audio latency request for newly launched sysVoid Games and a
cache reset that moves old shader data to a previous-* folder inside the profile.
Disable the audio option if playback crackles. Close games first and retain old caches
until rebuilding succeeds. Update availability lists APT cache, store checks and
firmware information. Use Control Center for APT updates and Timeshift recovery.
Health diagnostics stay local. Review hardware identifiers before sharing output.

Run these commands on the test system as a regular desktop user.

```bash
sysvoid-benchmark --seconds 60
sysvoid-inspect --text
sysvoid-release-check hardware.json --collect hardware-test
```

Repeat measurements on AC power with the same display configuration, with live
effects off and on. Record CPU, RAM, storage, driver, game version, GPU, resolution,
frame times, audio and controller behavior. The benchmark samples the whole system.
Use a physical PC for firmware timing, desktop login, game performance and audio.
A virtual machine cannot establish the proposed idle limits or real GPU compatibility.

## Roadmap coverage

The following tracks the numbered proposals. Existing features count as available
only within their documented scope. Open work remains part of the roadmap.

| Items | Available in this branch | Remaining work |
| --- | --- | --- |
| 1–4 | App Center, launcher rules, built-in Steam and game discovery, gaming profiles | Automatic store reconciliation, process-based switching and independent game qualification |
| 5–10 | Per-profile shader reset, dependency hints, manual backups, monitoring, portable themes, GPU selection | Automatic save protection, complete live GPU dashboard and measured hardware policies |
| 11–14 | C: drive browser, vendor uninstall, curated APT removal, runtime hints, registry | Reconcile app leftovers and unsupported installer types |
| 15–18 | File migration, desktop handlers, local launcher recommendations | Browser import, game-specific evidence and isolation of untrusted Windows programs |
| 19–22 | Power requests, pressure and swap reports, TRIM status, GPU controls | Test compressed memory, storage policy and hardware-specific tuning |
| 23–30 | MangoHud, display settings, basic joystick handling, audio option and game presets | Automatic HDR/VRR, network prioritization, DirectStorage diagnostics, graphics tuning and service profiling |
| 31–36 | Searchable library, layouts, desktop tiling settings, clipboard and banners | Integrated start menu and combined file and settings search |
| 37–40 | Rain, snow, fireflies and sound settings | Widgets, video, lightning, custom sound bundles and RGB devices |
| 41–45 | Update availability, pre-upgrade snapshots, recovery tools and cache management | Unified installs, tested boot rollback, driver rollback and dependency cleanup |
| 46–50 | Permissions panel, crash listing, storage health and Secure Boot checks | Broader permissions and recovery workflows, factory reset and disk restore tests |
| 51–55 | Local troubleshooting rules, six profiles, console, compatibility launcher and benchmark | Assisted repairs, game regressions, physical input tests and comparative benchmarks |

## Development checks

Run tests/test-universal.py and the existing package and image suites in native
Ubuntu storage. The integration tests use a disposable overlay of the prior Secure
Boot installation. Preserve the installed disk and personal files when testing
migration, recovery and uninstall. See [release checks](RELEASE.md) for required
manual evidence. Never treat a VM-only result as hardware approval.

### Installed integration checks

In a disposable logged-in test session use /usr/bin/python3 tests/check-universal-desktop.py.
The check switches to Gaming and restores the prior settings. It requires the English
GNOME session used for ISO qualification. For the Windows regression build probes
with bash tests/windows/build-probes.sh NEW_DIRECTORY on Linux. Copy the probes
and tests/windows/smoke.sh to a test disc, mount it at /mnt and run
bash /mnt/smoke.sh /mnt as the test desktop user. The probes return 37 by design.

Build 30 passed a clean offline Secure Boot KVM install on a blank virtual disk.
The installer printed a chroot argument error during earlier dracut processing.
The updated kernel 7.3.0-15-generic booted, both initramfs images existed and
dpkg --audit and apt-get check were clean. Investigate that message and test the
fallback kernel before release. The VM lacked the performance power plan.
Windows x86 and x64 probes, MSI install, repair, removal, registry cleanup, separate
drives, desktop discovery, theme exchange, profile restore and extension activation
passed. The probes do not exercise commercial launchers, GPU drivers or anti-cheat.

One pair of 30-second KVM samples with a mostly unobstructed desktop measured
4.43% total CPU and 1508.5 MiB median used RAM with light rain, then 0.13% and
1515.8 MiB with density Off. Boot to graphical target was 30.847 seconds.
The run used virtual graphics and four virtual CPUs. This comparison is directional.
The animated desktop exceeded the proposed idle CPU target in the VM. Use Density
Off on a software renderer. Verify motion cost with hardware acceleration separately.

## Build 32 follow-up

See the [platform guide](PLATFORM.md) for save recovery, offline trials,
profile switching and validation. Outstanding work includes store reconciliation,
per-game ratings and tuning, network prioritization, HDR and VRR automation,
RGB controls, video and lightning effects, guided repairs and full system rollback.
Test Battle.net, World of Warcraft and graphics performance on physical hardware.
