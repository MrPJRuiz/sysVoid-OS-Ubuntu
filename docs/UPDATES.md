# Desktop and gaming updates

For each ISO refresh, check stable releases again. Use Ubuntu 26.10 amd64
release, updates and security sources with signed indexes. Keep proposed
packages, development Wine builds and Python prereleases out of this image.
Work on the native Linux filesystem. Start with the verified minimal
desktop squashfs from the pinned ISO.

```sh
unsquashfs -cat "$minimal" var/lib/dpkg/status > baseline.status
sudo apt-get -o APT::Update::Error-Mode=any update
python3 scripts/desktop-updates.py --plan baseline.status > candidate.json
diff -u upstream/desktop-updates.json candidate.json
```

Planning also checks separately pinned Ubuntu gaming dependencies against
APT candidates and stops if the runtime locks need review.
Review versions and additions before accepting the candidate as the new
lock. Use --config for isolated APT lists if needed. Planning includes phased
updates and refuses removals. Use a new directory for each package set.
Keep a verified copy because archive mirrors can retire superseded builds.

```sh
python3 scripts/desktop-updates.py --fetch "$work/pool"
bash scripts/build-python.sh "$work/Python-3.15.3.tar.xz" "$work/pydeb"
```

Use the [CPython source release](https://www.python.org/downloads/release/python-3153/)
and Python build dependencies including libmpdec-dev and tk-dev. Review the
module build summary for missing extensions. Supply the locally built Debian
package directly from the trusted build directory. The image builder checks
its identity and version only. Add both options to the sysvoid image build
with the installer and gaming packages.

```sh
--updates "$work/pool" --python-deb "$work"/pydeb/*.deb
```

The installer upgrades the target offline. The live session retains its
baseline kernel. Keep /usr/bin/python3 managed by Ubuntu. Use
`sysvoid-python -m venv ~/game-tools` for the newer interpreter. Update
the source hash, package version and image validation together on each
CPython release. This interpreter requires a separate package rebuild.

Check WineHQ stable against signed Stonking metadata, then check DXVK,
VKD3D-Proton, GameMode and MangoHud against upstream stable releases.
Review Microsoft runtime signatures and game-specific requirements
before changing pins. Rebuild and boot with Secure Boot, check APT
against refreshed lists, and refresh snaps online. Run
`sysvoid-games --profile NAME --check` with dependencies installed.
Record both architectures, API and feature level. Require a physical GPU
test with a DX12 game before claiming hardware support.
