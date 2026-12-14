# Foundation 0.1 installation and recovery checks

Run these checks on native Ubuntu 26.10 amd64 storage with KVM access,
Python 3.11+, qemu-system-x86, qemu-utils and the Ubuntu ovmf package.
The VM uses four virtual CPUs, 6 GiB RAM and a new sparse 64 GiB disk.
The secure profile pairs Q35/SMM with Secure Boot firmware and the
Microsoft-enrolled variable template. Never attach a host disk. The
installer is interactive. By default the guest has no network interface.

## Install and cold boot

Choose a new directory for each firmware mode. Run as a normal user with
access to /dev/kvm. Use a graphical session or add --headless and drive
the QEMU monitor socket in the private run directory. Obtain the expected
SHA-256 from the trusted release record.

```bash
cd ~/sysvoid-ubuntu
vm=scripts/foundation-vm.py
mode=secure  # repeat with bios
run="$HOME/test-$mode-01"
python3 "$vm" install "$mode" "$run" --iso "$ISO" --sha256 "$SHA256"
```

Select the offline default desktop and check that the target is the new
virtual disk. Create a disposable guest account with a unique password.
At completion, choose Continue testing, shut down the guest and eject
the virtual disc if prompted. Wait for QEMU to exit. Then run

```bash
python3 "$vm" boot "$mode" "$run"
```

This command attaches no ISO. Save serial evidence before starting
another boot, since QEMU reuses the serial log. Log in and check that
the theme, panel and applications load. Run inside the guest

```bash
findmnt -n /
mokutil --sb-state
dpkg --audit
systemctl --failed --no-pager
```

Expect an ext4 root on the virtual disk and no package audit output.
Secure mode should report SecureBoot enabled. Legacy BIOS has no EFI
variables. Record service failures with journalctl. Repeat on a disposable
copy using boot --network for outbound NAT if a test depends on DNS.
Keep real user data and private account credentials out of test images.

## Cold backup and restore

Stop the guest before copying it. The script takes an advisory lock
and checks the standalone qcow2 image. Secure backups include the
writable firmware variables. Keep the original firmware version available.
Use a trusted checkpoint location with appropriate access controls.
Hashes detect corruption. They do not authenticate untrusted disk images.

```bash
mountpoint -q /mnt/h || exit 1
nas=/mnt/h/Development/sysVoid-OS-Ubuntu
saved="$nas/Backups/vm-$mode-$(date -u +%Y%m%dT%H%M%SZ)"
copy="$HOME/recovered-$mode-01"
python3 "$vm" backup "$mode" "$run" --checkpoint "$saved"
python3 "$vm" restore "$mode" "$copy" --checkpoint "$saved"
python3 "$vm" boot "$mode" "$copy"
```

A restore needs a new native directory. Never boot a partial restore.
The VM tool verifies hashes and checks the disk before clearing the
incomplete marker. Repeat login and health checks, then reboot. Rollback
means booting the verified restored copy. The old directory stays intact.
This procedure recovers test VMs only. It does not restore physical PCs.

## First qualification

The theme build at 00a1eec installed offline on both firmware profiles.
The original ISO SHA-256 was
`c86a5ad983d613cec7a56172145a614af609d200089a3847f11180b6e4ce0c57`.
Both reached GNOME without installation media. The installed EFI entry
was sysVoid OS. Ubuntu branding remains in GDM and first-run setup.

The original EFI serial log showed a GRUB policy warning. Restricting
the all_video module request to BIOS cleared the warning when retested.
The revised ISO SHA-256 is
`1eec7a4d1ba98a4d6a5cd56ec0c2d54ea7124d35dc2a41f768ea566fc14effd3`.
The two minimal layers had identical normalized records and file hashes
across 176,861 entries. The revised ISO was live-boot tested separately.
The installed disk and recovery tests used the original installation.

An offline certificate update failed DNS lookup and GeoClue timed out on
one BIOS run. Both services started successfully on a networked copy.
A restored Secure Boot guest reached GNOME from the NAS checkpoint and
rebooted with no installation medium. Hardware validation, recovery of
installed physical systems and complete downstream branding remain open.

## Integrated branding checks

Test the live installer offline. Check the new system label on the disk
review, the three installation slides and the completion page. Before
booting the disk, disconnect the ISO. Verify the installed splash, login
mascot, first-login greeting and transition to Location Services. Run the
package checks in [BRANDING.md](BRANDING.md) and check for a clean shutdown.

In two Secure Boot QEMU tests the live session reached system power-off
after unmounting the installed target, then reported optical read errors
on sr0 after virtual DVD ejection. QEMU remained running. Keep this as an
open live-media issue. Check the console with Escape and preserve the logs.
Do not interrupt installation or stop a VM while the target is mounted.
The BIOS live shutdown test completed normally.
