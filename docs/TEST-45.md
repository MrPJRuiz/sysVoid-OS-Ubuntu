# Build 45 desktop integration

Use the installed session for these checks. Build 44 is the fallback. Keep the personalized installer private.

## Native desktop

1. **Settings** opens Ubuntu’s GNOME Settings from the dock and Start. **sysVoid Tools** keeps profile, game, repair and maintenance actions. Ctrl + Shift + Esc opens the distro's Resources app. Network and performance shortcuts from earlier releases still redirect.
2. Settings, Disks, Resources, Terminal and Text Editor have sysVoid icons. Native apps follow supported desktop accent and appearance preferences. Some applications supply their own styles.
3. The extra Software launcher and duplicate monitor and network pages are gone. Start contains the app library. The dock keeps one Settings icon and one Tools icon.

## Windows applications and startup

4. Open Start → Manage. MSI applications expose Repair and Uninstall for a specific product and profile. EXE shortcuts open the appropriate vendor uninstaller list. Confirm the profile before removal.
5. The Wine launcher and Gaming Center detect additional Visual C++ and legacy DirectX dependencies. Existing profiles get a runtime check before an offered download. Uninstalling clears cached verification. Microsoft setup still requires consent. This does not resolve every dependency or change Proton's runtime management.
6. Sign-in performs one shortcut refresh. Normal launcher and management operations refresh affected profiles. If a third-party installer finishes later, use Windows Apps → Refresh menu and desktop shortcuts. No permanent 45-second polling process is required.

## Navigation and software

7. Test Super + Left and Right, edge snapping and suggested adjacent windows. The Ubuntu tiling extension uses a six-pixel gap and groups tiled windows.
8. Alt + Space opens Start. Ctrl + F focuses search. Exact names and title prefixes take priority. Enter activates the first search result. Escape clears a query. Application results can appear before local files finish loading.
9. Super + S opens Quick Settings and Super + M opens notifications. Check tray indicators, dock window selection, middle-click and workspace scrolling. Existing personal settings may override these defaults.
10. Use App Center for native store apps. Start → Manage lists supported software sources. Tools → Updates links Ubuntu Software Updater and separate system, Snap and optional Flatpak actions. Use the sysVoid system update action for pre-upgrade snapshots.

## Games, setup and recovery

11. In Gaming Center, edit a game to choose Balanced, Boost + FPS or Quiet. Quick choices reset manual caps. Console can open the first accessible joystick even when js0 is absent. Test controller pairing and Steam settings with physical devices.
12. Setup checks display adapters and asks Ubuntu for a recommended NVIDIA driver. The Drivers guide gives the same advice on demand. AMD and Intel updates use Ubuntu’s Mesa and kernel packages. No automatic driver replacement.
13. Finish setup saves manually reviewed steps per user. Migration shows the number and size of files before copying, includes Desktop and Downloads and refuses to merge into an earlier import.
14. After failed sysVoid system or driver updates, review the diagnostic prompt and logs. It runs a package audit and a repair simulation. Use Recovery for Timeshift or a one-time previous-kernel boot. Restoring a snapshot requires confirmation and separate backups of personal data. No automatic rollback.
15. The media builder removes superseded packages and shares matching dependency payloads. Build 45 reuses two desktop packages for Steam. Recheck both offline installation plans after any package refresh. This change does not guarantee a smaller compressed ISO.

## Wallpaper, displays and accessibility

16. Check that the wallpaper pauses when covered or locked and resumes when visible. The target remains 60 redraws per second. Measure actual frame rate and power on hardware.
17. Open the Display guide for refresh rate, HDR, VRR and primary monitor setup. Available modes depend on the connected equipment and drivers.
18. Review keyboard focus and search labels, the scrollable navigation strip and high contrast in Tools, Library, Theme Studio and Gaming Center. Test screen reader output, large text and fractional scaling on the installed session.

## Verification scope

Automated tests include native routes, search ranking, saved setup progress, driver advice, simulated recovery, Windows runtime detection, targeted MSI management and migration cancellation. A virtual GTK session can exercise individual views with local test assets. It does not reproduce every installed desktop service. A Secure Boot installer check does not establish that a full installation or a game works. Security review and physical benchmarks are separate milestones.
