# Security and privacy review • 16 December 2026

## Location and installation media

Standard builds omit the weather seed. To build for one consenting user,
provide SYSVOID_PERSONAL_CITY_FILE outside the checkout. The builder accepts
a JSON array containing a city label, latitude and longitude. It rejects
unexpected fields and invalid coordinates. Never distribute a personalized
ISO, extracted package, USB or backup. Anyone who can read the media can
extract the location. Hashes verify integrity and provide no confidentiality.

On installation the private package starts with root-only file access and
grants read access to numeric UID 1000 through a POSIX ACL. This assumes the
first account belongs to the consenting person. The permission follows that
UID if it is reused. Use a standard image for shared deployments. If ACLs
are unavailable, configure weather manually. Weather queries send coordinates
to Open-Meteo. Turning weather off stops automatic updates but does not erase
the seed from disk or existing backups. Administrators can remove
`/usr/share/sysvoid/personal-city.json` after setup.

## Local applications

- Wine and Proton run with the user's access. Install trusted software only.
  A separate prefix isolates configuration, but programs can still access
  personal data. On-demand scanning cannot establish that a file is safe.
- Newly created Windows launchers are owner-only. Existing launchers remain
  unchanged. Review them before sharing desktop folders.
- Personal file import reopens each folder with symlink following disabled
  after confirmation and copies regular files into a new private directory.
  An INCOMPLETE marker indicates an interrupted import.
- Review reports, logs and screenshots before sharing. They may identify
  accounts, software or hardware. Administrative actions use the installed
  maintenance helper and require authorization.

## Verification

Refresh the desktop package lock using the process in [Updates](UPDATES.md).
Compare SHA-512 digests against the lock before building. Run the Python
tests under tests/ including test-privacy.py and test-app-manager.py.
Check both offline dependency plans, verify the ISO against SHA256SUMS and
boot the exact image in a disposable UEFI VM with Secure Boot enabled.
Repeat installation and GPU testing on target hardware separately.

This review covers selected packaging and desktop paths. It does not certify
third-party binaries, game compatibility or the absence of vulnerabilities.
