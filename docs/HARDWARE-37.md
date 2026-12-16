# sysVoid OS · Build 37 hardware test

Private test image · amd64 · Ubuntu 26.10 · source c929cc4
ISO SHA-256
693da30138ef83a3956bb5d6752acd1dbb4a2f1b13844faf53bd0f1308c18be2

## 1. Prepare the USB in Windows

Use an expendable 16 GB or larger flash drive. Rufus erases the selected device.
Back up important files and have the Windows BitLocker recovery key available
before changing boot settings or hardware. Use a separate drive for results.

1. Disconnect other removable drives. Open the included Rufus Portable.
2. Match Device to the USB by model and capacity. Stop if uncertain.
3. Select sysvoid-26.10-dev-amd64.iso. Click Start. If Rufus offers ISO
   or DD mode, select DD to preserve the tested partition layout byte for byte.
4. Wait for Ready and safely eject. Decline any Windows prompt to format
   partitions afterwards. Use the PC's one-time UEFI boot menu to boot the USB.
   Keep Secure Boot enabled. Do not clear the TPM or change storage modes.

## 2. First boot without installation

Select sysVoid OS. If the display goes blank, try sysVoid OS (safe graphics).
Select language, keyboard and network. On the Try or install screen select
**Try sysVoid OS**. Install is preselected. Stop if you see disk setup.
Safe graphics is a troubleshooting mode. Retest normal boot before judging GPU speed.

Check the display and refresh rate, keyboard, mouse, audio, Wi-Fi or Ethernet,
Bluetooth, controller and external displays. Verify the intended NVMe is
visible in Disks. Do not format it. Check shutdown and a second USB boot.

For optional diagnostics copy hardware-check.sh from the test kit to a second
USB. In Files open that folder in Terminal. Run as your regular user.

    bash hardware-check.sh .

The script writes a new report folder there. If using your home directory,
copy results out before restarting a live session. Missing installed tools are
expected on live media. Review the report for machine details before sharing.
A command exit code of zero is not proof that gameplay passed.

## 3. Optional installation on a spare disk only

Skip this section if you cannot isolate a disk you are willing to erase.
Shut down completely. Disconnect the Windows and data drives where practical.
Remove the results drive. Leave the installer USB and the empty test disk.
Boot the installer again. The offline baseline uses interactive installation,
default applications and no optional third-party downloads. Choose encryption
according to your test needs. Keep credentials and any recovery keys safe.

**Erase disk** destroys the selected disk. Verify the model and capacity against
the physical spare disk. Stop on a mismatch or if the target is ambiguous.
Read the final partition summary before confirming. Remove installer media
when requested. Prove the PC can start from the spare disk alone.

## 4. Installed system

1. Record the PC model, CPU, RAM, GPU, display resolution, refresh rate and
   driver. Repeat hardware-check.sh. Check secure-boot.txt, drivers.txt,
   failed-units.txt, packages.txt, graphics.txt and system.txt. Review errors
   before making changes. Desktop tools and drivers can differ from live mode.
2. In Control Center → Recovery configure snapshots on separate storage.
   Make a snapshot before a driver or system update. Keep backups of personal
   files separately. Test a reboot, suspend/resume, audio and networking again.
3. Open Control Center → Gaming → Test DX12. Save the report from Logs.
   Check adapter name, hardware type, feature level, draw and presentation for
   each architecture. CPU software rendering does not qualify. If the report
   shows Wine replacements, review Gaming Center → Dependencies for the same
   profile, then retest. Save the first report as well.
4. Launch a known compatible local game. Test Steam/Proton, then Battle.net
   and World of Warcraft in one launcher profile. Record time, FPS, stutter,
   audio, controller, quit/relaunch and save persistence. A launcher opening
   is not a gameplay pass. Current RICOCHET-dependent games remain unsupported.

## 5. Recovery

If a driver update breaks startup, try the prior kernel in GRUB Advanced
options if available. For recovery boot the USB in Try mode and verify the
snapshot disk and restore target before using Timeshift. Never restore over
your Windows drive. To return to Windows, power down, remove the test media,
reconnect the original disk and choose Windows Boot Manager.

Reference guides
- https://ubuntu.com/desktop/docs/en/latest/how-to/create-a-bootable-usb-stick/
- https://github.com/pbatard/rufus/wiki/FAQ
- https://support.microsoft.com/en-us/windows/security/encryption/find-your-bitlocker-recovery-key
