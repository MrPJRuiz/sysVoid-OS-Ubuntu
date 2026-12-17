# sysVoid OS 26.10 Alpha 1

[Join the six download parts, verify the ISO and install from USB](INSTALL-ALPHA-1.md)

16 December 2026 · amd64 · private hardware testing

Alpha 1 promotes standard Build 52 from source commit
`ef6f2fa8fb822aca6a9546399bb30e9b3b45fd25`. The filename changed for
testing. The bytes match the original Build 52 image. No personal weather
seed is included. The ISO is held separately from the source repository.

| Image | Size in bytes |
| --- | ---: |
| sysVoid-OS-26.10-Alpha-1-amd64.iso | 11,275,665,408 |

SHA-256

```text
7646b7648d1ca7627822f7cd73c6325171bdf32943bfdae244a3677eefbebced
```

## First boot

1. Run `Get-FileHash .\sysVoid-OS-26.10-Alpha-1-amd64.iso` in PowerShell
   from the image directory. Compare all 64 digits with the digest above.
2. Use Etcher to flash the ISO directly to a spare USB drive of at least
   16 GB. Check the USB model and capacity before flashing. This erases
   the selected device. Let Etcher finish validation.
3. Back up your data and Windows recovery key. Isolate the Windows drive
   before installing. Boot the USB in UEFI mode with Secure Boot enabled.
4. Check graphics, networking and storage in the live session. Confirm the
   intended empty SSD by model, serial number and partition layout. Stop
   if uncertain. Follow the [PC checklist](PC-TEST.md) for installation,
   independent boot and recovery.

## Software snapshot

The Ubuntu update plan includes kernel 7.3.0-15, NVIDIA 620.73.04 open
kernel modules for supported hardware, Mesa 26.2.4, GCC 16.2 and OpenJDK
27.0.1.1. The separate development tools include Python 3.15.3 and Rust
1.100.1. Ubuntu keeps its distribution Python for system tools.

Gaming components include Wine stable 11.0, GE-Proton 11-19, DXVK 3.2.1
and VKD3D-Proton 3.2. Compatibility varies by title. Kernel anti-cheat
requirements can prevent games from starting.

## Test coverage

All 159 automated tests passed. Fresh Ubuntu indexes produced the same
desktop update plan. All 464 Ubuntu package digests matched the lock.
Offline dependency simulations passed with and without NVIDIA packages.
The ISO package check verified 125 pool entries and
the four custom packages. The release file booted as USB storage in a
Secure Boot VM. Both USB boots logged
`error: file /boot/ not found` on the serial console before reaching
the desktop. The offline installation completed on a blank virtual disk.
Allow about 90 seconds for the live session to close. The installed disk
booted independently through the sysVoid EFI loader without USB media.
Secure Boot was enabled, kernel 7.3.0-15 loaded and dpkg audit was clean.

GeoClue timed out in the VM with no network adapter, including after a
manual retry. Selecting **Use local time only** advanced to app selection.
Automatic location and live weather still need a connected hardware test.

Physical NVIDIA acceleration, DX12 games, Windows boot coexistence and
recovery on real storage remain unverified. See [gaming](GAMES.md),
[first login](FIRST-LOGIN.md) and [security](SECURITY.md).
