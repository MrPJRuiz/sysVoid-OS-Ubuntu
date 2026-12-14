# Installed sysVoid OS branding

The sysvoid-branding Debian package targets installed sysVoid OS desktops
based on Ubuntu 26.10. Version 0.1.0-2 was tested on a disposable Secure
Boot VM restored from the Foundation checkpoint. The existing ISO still
ships its own live splash. This package is a separate post-install step.

## Build and verify

Use a normal account on the native WSL filesystem. Build into a fresh
directory. The script uses Bash, GNU coreutils and dpkg-deb. It sets
SOURCE_DATE_EPOCH to a fixed release timestamp unless explicitly supplied.

```bash
cd ~/sysvoid-ubuntu
python3 tests/test-branding.py
bash scripts/build-branding.sh ~/sysvoid-pkg-02
cd ~/sysvoid-pkg-02
sha256sum -c sysvoid-branding_0.1.0-2_all.deb.sha256
dpkg-deb --info sysvoid-branding_0.1.0-2_all.deb
```

Use only trusted artifacts. The sidecar checksum checks transfer integrity.
There is no public signed APT repository yet.

## Install inside a disposable guest

Create a cold backup using [the VM runbook](FOUNDATION.md) first. Copy the
package to the guest or attach it as read-only media. Run these commands
in the guest from the directory containing the package.

```bash
sudo apt install ./sysvoid-branding_0.1.0-2_all.deb
sudo dpkg --verify sysvoid-branding
readlink -f /etc/alternatives/default.plymouth
sudo lsinitrd | grep sysvoid
```

Wait for the initramfs update to finish before rebooting. A manual
Plymouth alternative selection takes priority over the package default.
On a new login, GDM should display the sysVoid OS wordmark. A first-time
GNOME account gets an introduction before Ubuntu's existing setup wizard.
Continue or close the window to proceed. The upstream first-login condition
controls when this runs. Existing accounts that finished setup can preview
it with `python3 -I /usr/share/sysvoid/welcome.py`. The desktop wallpaper
comes from the sysVoid image profile. Other desktops get a wordmark fallback.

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
