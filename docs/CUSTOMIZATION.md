# Building a development ISO

Use Ubuntu 26.10 amd64 on native Linux storage. Allow 50 GiB free for the
image, extracted media, SquashFS exports and read-back. Install Python 3.11+,
xorriso, squashfs-tools and grub-common. Run as a normal user. Keep the
original ISO, profiles and output in separate locations.

```bash
cd ~/sysvoid-ubuntu
python3 tests/test-image.py
python3 scripts/build-image.py ~/baseline/ubuntu-26.10-desktop-amd64.iso \
    profiles/qualification ~/qualification-01
(cd ~/qualification-01 && sha256sum -c SHA256SUMS)
```

Each output directory must be new. A successful run writes SHA256SUMS last.
The qualification profile adds /etc/sysvoid-build to the shared minimal
layer. It also exercises a development GRUB label and five-second timeout.
The Ubuntu volume identifier is retained for boot compatibility.
Preserve the entire .disk/info file as upstream provenance. A custom
description triggered an installer error even with the Ubuntu release
prefix. The first token also affects the live account name and Subiquity
uses the second token to select its installer refresh channel. The ISO
filename and GRUB menu distinguish this internal development image.

## sysVoid OS theme

Install dpkg-dev, dconf-cli and GNU cpio in addition to the tools above. Use a native
Linux checkout so the text files retain LF line endings.

```bash
python3 scripts/build-image.py ~/baseline/ubuntu-26.10-desktop-amd64.iso \
    profiles/sysvoid ~/sysvoid-themed-01
(cd ~/sysvoid-themed-01 && sha256sum -c SHA256SUMS)
```

The sysVoid profile supplies a wallpaper, a GNOME wallpaper catalog entry,
an icon theme inheriting Yaru-purple and GTK 4 styling for new accounts.
The builder compiles theme/defaults into a system dconf database. User
preferences take priority. New accounts receive the CSS from /etc/skel.
To disable the CSS for a user, move their ~/.config/gtk-4.0/gtk.css
aside and restart the affected applications. The CSS targets dark mode.
Snap applications and software using other toolkits can render differently.

The sysvoid.png file under usr/share/grub activates the themed build.
Keep theme/ alongside the builder. The ISO loads a GRUB menu from
theme/grub.txt and a Plymouth script from an appended initramfs archive.
The archive uses the script plugin from the verified minimal layer.
The installed system has a GRUB background preference. The live ISO's
Plymouth startup uses that initrd. With --installer the live layer also
selects the sysVoid theme for shutdown. Firmware, signed loaders,
installer identity, package metadata and distribution identifiers stay
upstream. Verify both BIOS and UEFI before promoting an image.

## Adding a profile

Create a new directory under profiles. The relative paths inside it map
to paths in the shared minimal filesystem. For example, add a settings file
under etc/xdg or a background under usr/share/backgrounds. Supply the
profile directory as the second argument. New regular files are installed
as root with mode 0644. New parent directories use mode 0755. Empty
directories are omitted. Links, overwrites and empty profiles are rejected.
Check for shadowing by later language, standard or live layers. Package
changes need a separate package build and updated manifests.

The builder verifies the pinned input hash, exports SquashFS pseudo files
without mounting the image, compares the full base contents and metadata,
and updates size estimates and media checksums. It replays the upstream
boot layout, extracts the resulting ISO and checks the media manifest,
changed files and boot entries. The internal MD5 manifest is for media
compatibility. Use SHA-256 for the ISO and NAS checkpoint.

## Inventory and release scope

upstream-assets.json lists media paths, hashes and links plus selected
SquashFS records for firmware, Snap seeds and .snap files. A regular-file
record ends with the SHA-256 of the payload. Hard links and symlinks
identify their targets. The 41 layers contain 18 distinct Snap payloads,
including Firefox revisions 9036 and 9057, pc and pc-kernel. The manifest
inventory alone lists 15 revisions. The inventory covers 4,557 regular
firmware file records across layers, counting repeated paths per layer.
The kernel, initrd, EFI binaries, installer catalog and seed payloads
are covered as files. Embedded archives are not recursively audited.

Keep images internal pending redistribution review of proprietary firmware,
Snaps, codecs, branding and other third-party assets. The rebuilt ISO has
no Canonical signature. Test live boot and installation on disposable disks
before release. Secure Boot and hardware compatibility require separate tests.

## Saving results

After sha256sum and boot checks, use scripts/checkpoint.py with the output
directory and a new NAS directory under ISO. Confirm /mnt/h is mounted
first. Keep logs and VM evidence separately. See [checkpoint instructions](SOURCE-MIRROR.md).

## Live installer

For the branded installer use this build instead of the theme-only example.
Use a native amd64 Linux tree, Git, tar and the Flutter 3.44.1 stable SDK
pinned by bootstrap 26.10.0.1. The Dart snapshot format must match the
engine in snap revision 705. The Linux SDK archive SHA-256 is
`287937458126a53284ed112c8c7dbc647bea2d09ab65d46e2d5cf94e901aac69`.

```bash
bash scripts/build-installer.sh ~/installer-01
(cd ~/installer-01 && sha256sum -c SHA256SUMS)
python3 scripts/build-image.py ~/baseline/ubuntu-26.10-desktop-amd64.iso \
    profiles/sysvoid ~/sysvoid-installer-01 --installer ~/installer-01/libapp.so
(cd ~/sysvoid-installer-01 && sha256sum -c SHA256SUMS)
```

The build fetches Canonical's pinned source, enforces its dependency lock,
and changes the flavor and new system labels in a private source copy.
Archive the exact UI build with its notices and sources. Separate Flutter
builds can produce different hashes. Only supply trusted build outputs.

The live layer adds the UI and a post-seeding hook. The hook checks the
active snap revision and original UI hash before mounting the rebuilt UI
read-only over the live Flutter library. The snap file, installer backend,
release identity and installed filesystem are unchanged by this hook.
A failed check leaves the stock UI available. Requalify after a snap
refresh. Verify the language title and Try or Install choices on an
offline VM. Product names such as Ubuntu Pro retain their upstream names.


## Offline branding installation

The sysVoid profile builds sysvoid-branding from the same checkout and
stages the package with an executable /curtin/curtin-hooks in the base
layer. The builder rejects existing curtin paths and verifies the staged
modes and hashes. The qualification profile does not include this step.

The hook runs on the live system with /target mounted. It first invokes
Curtin's built-in hooks with the rendered installation configuration and
target hook discovery disabled to avoid recursion. It then installs the
local package via curtin in-target, including the initramfs trigger.
Failures stop installation. Success removes the two staging files from
the target. No extra repository, network access or first-boot service is
required. The three custom installation slides are in English for all locales.

For each new base or installer revision test with a blank VM disk offline.
After booting without the ISO, verify the package and Plymouth selection
as described in [BRANDING.md](BRANDING.md). Check that /curtin/curtin-hooks
and /curtin/sysvoid-branding.deb are absent, log in and confirm that
Continue opens the next eligible GNOME setup page.

## Chrome and ChatGPT on the installed desktop

For private builds, pass `--chrome /path/to/chrome.deb` to build-image.py
with profiles/sysvoid. Use the Google Stable amd64 package pinned in
upstream/chrome.json. Verify Google's signed InRelease, Packages hash and
package SHA-256 before updating that lock. Chrome installs its APT update
source. The target hook removes the transitional Firefox deb and schedules
one removal of the Firefox snap after seeding. The upstream live environment
retains its original snap seed. Existing installations are unaffected.

Chrome reads initial_preferences on first run. Users can change the theme
and home page. The ChatGPT dock entry opens https://chatgpt.com/ in a
Chrome app window and requires internet access. No credentials, separate
AI runtime or Microsoft redistributables are bundled.

## Theme Studio and live rain

Open Control Center → Desktop → Theme Studio. Choose a local picture, accent,
icons, light or dark appearance, dock position, animations and rain density.
Save copy creates a named preset. Apply theme changes the current desktop.
Select sysVoid OS, Load and Apply theme to restore the shipped appearance.
Keep source pictures in place. Presets store paths and settings in
`~/.config/sysvoid/themes.json` and contain no executable code.

The GNOME 51 extension rain@sysvoid.local draws at most 180 moving streaks
per output over the wallpaper. It targets 20 updates per second when visible,
skips fullscreen monitors and pauses under covering windows. Battery rain is
opt-in. Choose Off for a static desktop. Verify layer order and fullscreen
handling again after GNOME upgrades because the background group is private.

## Full offline media

Full builds also require libglib2.0-bin, gpg and gpgv. With both the installer
and offline updates enabled, the builder checks for the locked NVIDIA 620 open
driver and module metapackage. It removes superseded 580 and 615 packages and
their old kernel signature package from the pinned restricted pool. The live
kernel, recovery support, shared graphics libraries and Broadcom package remain.
The Windows stage installs shared byte-identical libraries before the updates
stage. See cleanup.json for the exact inventory.

The builder regenerates the restricted package lists and signs the disc Release
with an ephemeral key. The public key is pinned only in the disc source. The installer
handles that source during setup. No signing secret ships. The signature checks internal consistency.
Authenticate the whole ISO separately. Expect different digests across builds.
