# Installed sysVoid OS branding

The sysvoid-branding Debian package targets installed sysVoid OS desktops
based on Ubuntu 26.10. The ISO profile includes the GDM mascot and green OS lettering on the wallpaper. The themed installer automatically installs the package for the boot splash and introduction.

## Build and verify

Use a normal account on the native WSL filesystem. Build into a fresh
directory. The script uses Bash, GNU coreutils and dpkg-deb. It sets
SOURCE_DATE_EPOCH to a fixed release timestamp unless explicitly supplied.

```bash
cd ~/sysvoid-ubuntu
python3 tests/test-branding.py
bash scripts/build-branding.sh ~/sysvoid-pkg-05
cd ~/sysvoid-pkg-05
sha256sum -c sysvoid-branding_0.1.0-9_all.deb.sha256
dpkg-deb --info sysvoid-branding_0.1.0-9_all.deb
```

Use only trusted artifacts. The sidecar checksum checks transfer integrity.
There is no public signed APT repository yet.

## Manual installation on earlier test images

Create a cold backup using [the VM runbook](FOUNDATION.md) first. Copy the
package to the guest or attach it as read-only media. Run these commands
in the guest from the directory containing the package.

```bash
sudo apt install ./sysvoid-branding_0.1.0-9_all.deb
sudo dpkg --verify sysvoid-branding
readlink -f /etc/alternatives/default.plymouth
sudo lsinitrd | grep sysvoid
```

Wait for the initramfs update to finish before rebooting. A manual
Plymouth alternative selection takes priority over the package default.
On a new login, GDM should display the 112 px sysVoid mascot. A first-time
GNOME account gets an introduction before Ubuntu's existing setup wizard.
Continue or close the window to proceed. The upstream first-login condition
controls when this runs. Existing accounts that finished setup can preview
it with `python3 -I /usr/share/sysvoid/welcome.py`. The desktop wallpaper
is also bundled for older installations. A dpkg diversion preserves the previous wallpaper and restores it on removal.

To upgrade, install the newer local package with apt. To remove it, use
`sudo apt purge sysvoid-branding` and reboot after the initramfs rebuild.
Removal unregisters the alternative and removes the package-owned GDM
settings and user service drop-in. It leaves the desktop profile in place.
The system retains Ubuntu's release identity, bootloader signatures,
setup wizard and existing preferences.

## Qualification scope

The offline VM installed 0.1.0-1, upgraded to 0.1.0-2, purged it,
verified that the original bgrt alternative returned, then reinstalled
0.1.0-2 through APT. The installed system rebooted with Secure Boot
enabled and displayed the branded Plymouth, GDM and GNOME introduction.
The Ubuntu wizard opened on Continue. The VM disk was unencrypted.
Encrypted unlock prompts, physical systems and subsequent kernel updates
still require qualification.

## First login in 0.2.1

In existing-user mode, sysVoid handles the welcome and location pages.
GNOME still handles reporting preferences. See [first setup](FIRST-LOGIN.md).
During upgrades, review local changes to vendor.conf before adopting the new list.

## Setup artwork in 0.1.0-4

The image profile supplies the language page logo through desktop-provision
whitelabel settings for both color schemes. The stock installer controls
its title through the Ubuntu flavor list. The signed snap is unchanged.
The package uses the same horizontal logo on a separate gradient panel
before GNOME initial setup. GRUB on the ISO and both Plymouth themes
share the stacked artwork from the profile.

## First login in 0.1.0-5

The package ships /etc/gnome-initial-setup/vendor.conf as a dpkg conffile.
The new_user_only list restricts the stock welcome page to account
creation. The installed desktop uses existing-user mode, so Continue
opens the next eligible setup page (Location Services on the test VM).
The account creation, location and reporting choices stay with GNOME.
Keep any local vendor customizations when merging this setting. Purging
the package also removes the conffile.

Use the [live installer build](CUSTOMIZATION.md#live-installer) for
the sysVoid OS installer title. For existing installations use the manual upgrade instructions above.

## First login in 0.1.0-6

Continue offers optional city weather when Theme Studio is installed. See [Local weather](UNIVERSAL.md#local-weather-in-theme-studio). Skip and window close both continue setup.
