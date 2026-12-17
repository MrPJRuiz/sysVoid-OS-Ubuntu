# sysVoid OS Alpha 1 installation guide

**Availability** — [GitHub release assets](https://github.com/MrPJRuiz/sysVoid-OS-Ubuntu/releases/tag/v26.10-alpha.1) currently contain the checksum only. Public ISO distribution is pending review. GitHub's automatic source archives cannot be flashed or joined into an ISO. If you already have the complete test ISO, skip to verification.

## 1. Prepare the download

For split media, put all six files named `sysVoid-OS-26.10-Alpha-1-amd64.iso.001` through `sysVoid-OS-26.10-Alpha-1-amd64.iso.006` together in one new, empty folder. Keep their original names. Allow 24 GB of free disk space before downloading. Use NTFS, exFAT, APFS or a Linux filesystem. FAT32 cannot hold the assembled file.

## 2. Join the six parts

Run the command once in the folder containing the parts. If a complete ISO already exists, verify it first. Reassembly can overwrite an existing file.

**Windows** — Open the folder in File Explorer, type `cmd` in the address bar and press Enter. Paste this entire line into Command Prompt.

```bat
copy /b sysVoid-OS-26.10-Alpha-1-amd64.iso.001+sysVoid-OS-26.10-Alpha-1-amd64.iso.002+sysVoid-OS-26.10-Alpha-1-amd64.iso.003+sysVoid-OS-26.10-Alpha-1-amd64.iso.004+sysVoid-OS-26.10-Alpha-1-amd64.iso.005+sysVoid-OS-26.10-Alpha-1-amd64.iso.006 sysVoid-OS-26.10-Alpha-1-amd64.iso
```

**Linux or macOS** — Open a terminal in the folder and run

```sh
cat sysVoid-OS-26.10-Alpha-1-amd64.iso.00[1-6] > sysVoid-OS-26.10-Alpha-1-amd64.iso
```

## 3. Verify before flashing

The assembled ISO should be **11,275,665,408 bytes**. Run the command for your system in the ISO folder.

| System | Command |
| --- | --- |
| Windows Command Prompt | `certutil -hashfile sysVoid-OS-26.10-Alpha-1-amd64.iso SHA256` |
| Linux | `sha256sum sysVoid-OS-26.10-Alpha-1-amd64.iso` |
| macOS | `shasum -a 256 sysVoid-OS-26.10-Alpha-1-amd64.iso` |

Compare the entire result with the published SHA-256 below, ignoring letter case.

```text
7646b7648d1ca7627822f7cd73c6325171bdf32943bfdae244a3677eefbebced
```

**Stop if the hash differs.** Check for missing, duplicate or renamed parts. Download damaged files again and repeat the join in a clean folder.

## 4. Make a bootable USB

1. Back up anything on a spare USB drive of at least 16 GB. **Flashing erases the selected device.**
2. Open [balenaEtcher](https://etcher.balena.io/). Choose **Flash from file** and select `sysVoid-OS-26.10-Alpha-1-amd64.iso`. Never select an individual part.
3. Choose **Select target** and verify the USB model and capacity. Choose **Flash** and wait for validation to finish. Decline any Windows prompt to format the drive.

## 5. Test and install on a separate SSD

This alpha targets modern x86-64 UEFI PCs with at least 16 GB RAM. Use a spare empty SSD. Keep a backup of your files and Windows recovery key outside the test PC.

1. Shut down and isolate the Windows drive and other data disks before installing. If you cannot isolate them, stay in the live session.
2. Use the firmware's one-time boot menu to start the UEFI USB entry with Secure Boot enabled. Choose **sysVoid OS**. If graphics fail, try **sysVoid OS (safe graphics)** and record the issue.
3. Choose the live trial first. Check display, keyboard, network and audio. Open Disks and identify the spare SSD by model, serial number, capacity and partitions.
4. Start the installer. Select language, keyboard, interactive installation and the default app selection for the tested path. The offline VM used no optional proprietary software.
5. **Erase disk and install** removes everything on the target. Select only the verified empty SSD. Stop if another disk appears in the proposed changes or if the target is unclear.
6. Create your account, choose the time zone, review the summary and install. Restart when prompted. Remove the USB when requested. The live session took about 90 seconds to close in testing.
7. Boot from the SSD alone. Confirm login works before reconnecting other drives with the PC powered off. If offline location detection fails, choose **Use local time only** during [first login](FIRST-LOGIN.md).

See the [known issues](ALPHA-1.md) and [hardware checklist](PC-TEST.md). Include the hardware model, boot mode, steps and exact error in reports. Review screenshots and logs for personal information before posting.
