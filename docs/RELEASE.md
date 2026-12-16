# sysVoid OS 26.10 development image 22

The image combines milestones 14 through 22. It is a private development
build. Use a separate test disk. Verify the ISO against SHA256SUMS first.

## Recovery and updates (14)

Open Control Center → Recovery. Configure Timeshift on a separate Linux
disk and set a retention schedule. On an unconfigured ext4 system the
manual snapshot uses the root filesystem and estimates space for a full
copy plus 5 GiB. Snapshot storage on the same disk cannot cover disk loss.
Use Backups (Déjà Dup) to protect personal files on another device.
Test restoring a sample folder to a different location.

Check available packages before selecting Update. The Control Center APT
upgrade and the integrated NVIDIA action create a Timeshift snapshot
before making changes. Failure stops the change. This does not intercept
other APT clients, background upgrades, Store installs or snap refreshes.
Manage on-demand snapshots in Timeshift. Custom Wine, GE-Proton and
developer packages still require versioned builds. Keep a working kernel.

To recover, try Advanced options in GRUB and select an earlier installed
kernel or recovery mode. If necessary boot the USB, choose Try, close the
installer and open sysVoid System Recovery. Select the snapshot device
in Timeshift and verify the destination and boot disk before restoring.
Test on a spare disk first. Avoid restoring over the only copy of user data.

## Graphics, Windows and games (15–17)

Open Gaming Center → Graphics. Review the driver and Vulkan adapters
before a driver change. On physical hardware test the display panel,
refresh rates, controller, HUD and power modes. Per-profile caches for
Mesa and VKD3D-Proton preserve explicit overrides. Report measured frame
times with the driver, resolution, game version and preset.
Open Windows Apps → Installed software for grouped profile and engine
details. MSI products have repair and remove actions. Shortcuts open the
program, pin a desktop entry or open the vendor uninstall panel.
Keep launchers and games together in one profile. Gaming Center rescans
these shortcuts alongside Steam. A launcher login is not a gameplay test.

## Desktop and applications (18–20)

Open sysVoid Control Center from the dock. Overview runs local checks.
Desktop applies the compact dock or a full-width taskbar. Software offers
a selection of Ubuntu packages. Review installed dependencies and free
space first. The App Center, Steam and Windows links use the corresponding
system applications. Installing Flatpak does not add a third-party remote.
The software catalog needs network access and administrator approval.
Control Center logs are under ~/.local/state/sysvoid-control.

## Performance and release review (21–22)

Run the following from an installed user's graphical session in the source
checkout. Choose a Vulkan game profile with the Microsoft runtimes installed.
Use a new file per run. Review reports before sharing.

```sh
sysvoid-report
python3 scripts/release-check.py --collect demo results.json
python3 scripts/release-check.py results.json
```

The collector exits nonzero for unfinished checks. Record manual results
only with test evidence, including the hardware and image hash. Keep
failures in the record. Repeat the checks after every candidate change.
A passing record is a review input. Distribution permission and package
licenses need separate review before public distribution.

## Multi-GPU qualification

With sysvoid-control 0.2 or later, Control Center → Gaming → Test DX12
runs both Windows architectures on every integrated and discrete Vulkan
adapter in the diagnostics profile. Logs opens the report directory.
A new profile uses Wine replacements until the Microsoft components are
installed. To check an existing Vulkan game profile, run as its owner:

```sh
sysvoid-release-check --collect demo --diagnostics demo-gpu.json
sysvoid-release-check demo-gpu.json
```

The first command evaluates GPU and runtime results. The second includes
the manual release checklist. Each command exits nonzero on outstanding
checks. Use a new filename per run. Older records without individual
adapter results need recollection. If the guest only exposes a CPU device,
the automatic probe still exercises rendering and leaves qualification open.
The optional SYSVOID_PROBE_DXGI_INDEX variable selects a numeric DXGI
adapter for standalone render12 tests. The collector ignores this variable
because Vulkan and DXGI can enumerate adapters in different orders.

## Offline startup and live shutdown

The sysVoid GeoClue service override limits startup to 20 seconds per
attempt and retries failures after two seconds. The unit permits three
starts in 120 seconds. Persistent faults remain visible in the system
report. Check the journal with `journalctl -b -u geoclue`. This does not
turn on location sharing or change the provider configuration.

For nonpersistent live sessions booted from a QEMU optical drive, the
live service leaves the image mounted through shutdown to avoid reads
after ejection. Use the VM tool's one-time DVD boot or detach the ISO
after poweroff. Physical discs, USB, persistent sessions and unknown
devices retain Ubuntu's shutdown handler.
