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

## Steam for private gaming images

For development image 26 and later the Wine and Steam package sets
must agree on the FFmpeg codec library. Start with the amd64
libavcodec-extra62 build and its dependencies in windows-runtime.json.
Use a status file with that library installed when resolving the i386
Steam dependencies. Mixing libavcodec62 and libavcodec-extra62 across
architectures can cause APT to remove a runtime. Keep --no-remove.
Use a fresh installation for this transition.

Build on the updated gaming baseline. Use an isolated APT configuration
with its own lists, sources and cache, a copy of /var/lib/dpkg/status from
the updated target before Steam installation, and the following setting.

```
APT::Architectures { "amd64"; "i386"; };
```

Include the signed Ubuntu sources and [Valve’s stable repository](https://repo.steampowered.com/steam/)
for amd64 and i386. Scope the Valve signing key to that source with
signed-by. Refresh both sets of lists with the same configuration.

```sh
apt-get -c "$config" -o APT::Update::Error-Mode=any update
python3 scripts/steam-runtime.py --plan "$config" > steam-candidate.json
diff -u upstream/steam-runtime.json steam-candidate.json
```

Review changes before updating the lock. Run
`python3 scripts/steam-runtime.py --fetch "$work/steam"` and add
`--steam "$work/steam"` to the full gaming image command along with
--installer, --windows, --games, --updates and --python-deb. The builder
verifies Ubuntu SHA512 and Valve SHA256 digests before staging.
Keep the private ISO and packages on internal storage. Review Valve
distribution terms before any public release.

The target hook enables i386 and uses only the local package pool after
desktop upgrades. It skips existing Debian Steam installations. It never
scans user homes or edits libraries. The launcher includes Valve’s stable
APT source. Client updates and Proton downloads require internet access.
Test Open Steam, sign-in, library rescan and game launches separately.

## Developer tools and GE-Proton

Install native build dependencies including zstd. After reviewing the stable
Go, LLVM and GE-Proton URLs and digests in upstream/tools.json, run

```sh
mkdir -p "$work/tools"
bash scripts/build-extras.sh "$work/tools" "$work/extras"
```

Use a filesystem with space for at least 15 GiB of extracted files plus the
archives, deb and image build intermediates. Add
`--extras "$work"/extras/sysvoid-extras*.deb` to the full Steam build.
The desktop update plan installs gcc-16, g++-16 and make. The private extras
package puts developer commands in /opt/sysvoid/bin on login. Test
`python --version`, `gcc --version`, `clang --version` and `go version` in a
new session. Ubuntu retains python3. Use `python -m venv` for new projects.

GE-Proton is a community Steam compatibility tool. Check the game properties
in Steam to select it. Steam manages its own official Proton and Experimental
builds and can download supporting Linux runtimes. Local EXEs use Wine.
Refresh pinned archives and bump the extras package version for each tool
update. The custom CPython, LLVM, Go and GE-Proton builds require a new
package for updates. Check the source archive root names, Steam tool path
and tests on each refresh. Keep private packages outside source control.

## Non-Steam Proton integration

Use the [UMU 1.4.4 release](https://github.com/Open-Wine-Components/umu-launcher/releases/tag/1.4.4)
zipapp with the extras package. The build checks the archive SHA256 before
extracting the bundled Python launcher. No binary or vendor installer goes
in the source repository.

```sh
curl -fL https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4/umu-launcher-1.4.4-zipapp.tar -o "$work/umu.tar"
```

Pass `--umu "$work/umu.tar"` to the image builder, or pass that archive as
the second argument of scripts/build-windows.sh for package testing.
The login session uses Ubuntu's python3 to invoke UMU. Steam account
credentials are unnecessary for this separate launcher path.

## Desktop choices for development image 26

The offline package plan includes the OpenJDK 27 JDK and graphical JRE,
FFmpeg extra codecs, filters and formats, GStreamer base, good, bad,
ugly, extra and libav plugins, plus DVD navigation and reading libraries.
It excludes encrypted disc decryption, subscription DRM and vendor
applications. Check distribution rights before publishing an image.

On the target the installer matches NVIDIA display PCI aliases to the
Modaliases field of the pinned driver. It selects the 620 open kernel
driver with precompiled Ubuntu modules only when every NVIDIA display
device matches. NVIDIA userspace and firmware are vendor binaries.
Keep the driver and signed kernel module packages in sync when refreshing
the plan. A new branch requires reviewing the NVIDIA tuple, package
metadata and selection tests. Other systems keep the Ubuntu graphics
stack, including amdgpu, AMD firmware, Mesa Vulkan and VA-API.
Test physical devices separately.

For a fresh target without custom precedence entries, the installer
writes the IPv6-first glibc address selection table to /etc/gai.conf.
Both IP families remain active. Route availability and application
connection racing can still favor IPv4. Test on dual-stack and IPv4-only
networks before release.

GNOME animations default to off. Files limits local thumbnails to 10 MB.
Chrome starts with background mode disabled in new profiles. These are
user preferences. Re-enable animations under Accessibility if desired.
Measure idle memory and launch times on identical hardware before
claiming a speedup.

## Workstation tools in development image 27

The Ubuntu 7.3.0-15-generic kernel has CONFIG_RUST=y and was compiled with
Rust 1.97.1. Keep the signed kernel, shim and GRUB packages under Ubuntu
maintenance. The separate Rust 1.100.1 package supplies rustc, rustdoc,
Cargo and the native standard library. Login sessions append its bin
directory to PATH. Existing user toolchains have priority. Use the
sysvoid-rustc and sysvoid-cargo commands for explicit selection.

For the next refresh verify the stable channel manifest and detached
signature at https://static.rust-lang.org/dist/ using the Rust signing key
108F66205EAEB0AAA8DD5E1C85AB96E6FA1BE5FE. Compare each xz_url and xz_hash
in upstream/rust.json with the corresponding x86_64-unknown-linux-gnu
component. Update the version checks and tests together. Use a new directory
for each set of inputs and outputs.

```bash
mkdir rust-input
python3 - <<'PY'
from pathlib import Path
import json, subprocess
for name, spec in json.loads(Path('upstream/rust.json').read_text()).items():
    subprocess.run(['curl', '-fsSL', spec['xz_url'], '-o', f'rust-input/{name}.tar.xz'], check=True)
PY
bash scripts/build-rust.sh rust-input rust-output
```

Pass --rust rust-output/sysvoid-rust.deb alongside --extras and --updates.
In a fresh desktop session run bash tests/workstation-smoke.sh. It builds
a local release binary for the guest CPU, checks image conversion and
reads the memory and storage settings. Use target-cpu=native only for
binaries staying on their build machine. Distributed packages retain
their normal x86-64 compatibility.

The customized udev rule selects none on local PCIe NVMe and mq-deadline
on SATA SSDs if available. It skips rotating and removable disks. Leave
the existing periodic TRIM timer in place. The memory policy starts
background reclaim earlier and limits swap readahead to two pages.
These settings are workload dependent. To compare with Ubuntu defaults
move the two 65-sysvoid files out of /etc/sysctl.d and /etc/udev/rules.d
on a disposable machine and reboot. Measure latency, throughput and memory
pressure on the same workload. Control Center samples CPU, available RAM,
swap and whole-device sector counters every two seconds on Performance.

## Media regression tests

Run `bash tests/media-smoke.sh` in the installed desktop alongside
`tests/desktop-smoke.sh` and `tests/workstation-smoke.sh`. The media test
checks 8-bit and 10-bit HEVC MP4 streams with FFmpeg and GStreamer, and
compares 8-bit and 16-bit RGBA PNG samples byte for byte. It also exercises
AV1, H.264, VP8, VP9, MPEG-2, MPEG-4 Part 2, FFV1, MJPEG, ProRes, GIF, BMP
and TGA. The samples are generated locally. This covers software paths.
Hardware acceleration, encrypted content and application-specific codec
support require separate checks.
