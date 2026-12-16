# Build 52 hardware test candidate

This is private test media. A successful boot does not certify the installer,
graphics hardware, updates or application compatibility.

## Before installing

Verify the ISO against the supplied SHA256SUMS. Back up Windows, its recovery
key and any personal files. Use a separate empty SSD and isolate the Windows
disk during installation. Check the target model, capacity and partition list
again in the live session. Stop if anything differs. Use UEFI with Secure Boot.
Try safe graphics if the regular boot fails. Record that as a graphics failure.

## Test sequence

1. Confirm that the installed SSD boots independently without USB media.
   After reconnecting other storage, check both boot choices in firmware.
2. Create a standard secondary account. Confirm it must set its own password,
   has no administrator access and sees its own first-run choices.
   Check location denial, manual city, offline startup and time zone.
3. Wait five minutes after updates finish. Close apps, leave the wallpaper
   running and use **sysVoid Tools → Overview → Save report**. Leave input
   idle during the first ten seconds. Repeat three times at the same resolution.
   Use the median. The local report includes hardware identifiers and may
   include service logs. Review it before sharing. No automatic upload occurs.
4. Check baseline.txt, boot.txt, trim.txt, schedulers.txt, secure-boot.txt,
   failed-units.txt, desktop-units.txt and packages.txt. Inspect status.tsv
   for unavailable commands or nonzero exits. Empty failed-unit output is
   desirable. Virtual machines cannot establish physical performance.
5. Verify the loaded GPU driver and Vulkan adapter match the physical GPU.
   Check native refresh, HDR and variable refresh controls in Settings on
   supported displays. Exercise scaling, hotplug, audio and suspend/resume.
6. Use the wallpaper FPS script. Check transitions with and without internet.
   Check fullscreen pause on one display with animation still visible on another.
7. Install a compatible Steam Proton game. Test Battle.net and a game separately.
   Compare frame times at identical settings with Standard, Boost and Quiet
   in supported local profiles. Check overlay, controller and shortcut removal.
8. Check Chrome and ChatGPT, file associations, previews, high contrast and
   keyboard navigation. Read FIRST-LOGIN.md for more account checks.
9. Configure a separate Timeshift destination and personal backups. Restore a
   sample to a different directory. Exercise kernel fallback and snapshot recovery
   on a disposable disk. Never use an existing Windows drive for recovery tests.

## Recovery

Recovery → Repair packages creates a Timeshift snapshot before asking APT
to resolve broken dependencies without removing packages. The operation can
install packages and run configuration scripts. It cannot recover every interrupted
dpkg operation. Review the log on failure. Use the previous kernel for boot
regressions and the live session for Timeshift recovery. A snapshot does not
replace a separate backup of personal files.

## Signed test channel

Run `bash scripts/build-update-channel.sh FINGERPRINT DEB_DIRECTORY NEW_OUTPUT`
on a trusted build host with dpkg-dev, GnuPG and a signing key. Supply the four
reviewed sysvoid-{branding,control,games,windows}.deb files. Increase package
versions for changes. The flat APT repository uses an InRelease signature
with 14-day expiry. Verify the signing fingerprint independently and use a
source-specific Signed-By keyring. Never trust a key just because it was
downloaded alongside packages. No permanent key, public endpoint or automatic
client enrollment is part of this test. Never distribute personal builds.
