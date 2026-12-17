# sysVoid OS - Ubuntu

Independent operating system distribution project based on the official
Ubuntu 26.10 Desktop amd64 release.
**[Create the Alpha 1 ISO and install from USB](docs/INSTALL-ALPHA-1.md)** · [Release notes](docs/ALPHA-1.md) · [PC test and recovery guide](docs/PC-TEST.md)
Read the [performance and driver cleanup notes](docs/PERFORMANCE.md) for Build 51.
See [first setup and shared computers](docs/FIRST-LOGIN.md) for account, weather and application choices.
Read the [security and privacy review](docs/SECURITY.md) before creating or sharing installation media.
See [desktop updates](docs/UPDATES.md) for the offline upgrade set and sysvoid-python.


**Foundation 0.1 — installation and recovery testing.** See the
[VM runbook](docs/FOUNDATION.md) for BIOS, Secure Boot and recovery checks. The
[branding package](docs/BRANDING.md) provides the installed splash, login
logo and first-login welcome screen. The sysVoid ISO installs it offline. The
[image builder](docs/CUSTOMIZATION.md) accepts additive filesystem profiles.
Use profiles/sysvoid for the themed live image and profiles/qualification
for the minimal test marker. Both are for internal testing. The upstream baseline
remains unchanged. The source lock pins the upstream ISO by SHA-256 and the
fetch script verifies Canonical's signed checksum manifest and the actual
image bytes before use.

The optional [Windows Apps build](docs/WINDOWS.md) adds offline Wine 11
installation and a per-user EXE and MSI launcher. Only run trusted programs.
The [private toolchain package](docs/UPDATES.md#developer-tools-and-ge-proton) includes GCC 16 defaults, LLVM, Go and GE-Proton.

The [Games build](docs/GAMES.md) adds Gaming Center with a saved game library, Steam discovery, an [optional preinstalled Steam launcher](docs/UPDATES.md#steam-for-private-gaming-images), GameMode and a Vulkan performance overlay.

| Property | Baseline |
|---|---|
| Upstream | Ubuntu 26.10 (Stonking Stingray) |
| Architecture | amd64 (x86-64) |
| Release | October 15, 2026 |
| Standard support | Until July 2027 |
| Modifications | None |

## Obtain the original image

On a Linux host with Python 3.11+, curl and GnuPG:

```sh
python3 scripts/fetch-upstream.py
```

The downloaded ISO is kept outside version control in downloads/.
The GitHub workflow verifies the upstream baseline and publishes a small
verification report, not a multi-gigabyte copy of Ubuntu.

- [Pinned upstream release](upstream/ubuntu.lock.json)
- [Upstream documentation and licensing notes](docs/UPSTREAM.md)
- [Original independent sysVoid native OS project](https://github.com/MrPJRuiz/sysVoid-OS)

This is a downstream development repository, not an official Ubuntu flavor
or a fork of a single upstream source repository. Ubuntu and Canonical are
trademarks of Canonical Ltd. Upstream package licenses remain applicable.

## Source engineering

The signed October 13 snapshot resolves all 1,804 ISO DEB entries to
1,012 source versions. The upstream base-files sample rebuild passed on
Ubuntu 26.10 amd64. See [source mirror and downstream builds](docs/SOURCE-MIRROR.md)
for scope and checkpoint instructions.

See [Universal desktop development](docs/UNIVERSAL.md) for App Center, performance profiles, migration, testing and roadmap coverage.

See the [Build 37 hardware test guide](docs/HARDWARE-37.md) for USB preparation, diagnostics and recovery. The [platform guide](docs/PLATFORM.md) covers Build 32 features.
