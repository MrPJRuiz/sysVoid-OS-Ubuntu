# Source snapshot and downstream package builds

The source of truth is the verified Ubuntu 26.10 amd64 ISO plus signed
Ubuntu archive metadata. This is a package-level mirror, not a fork of
one giant upstream Git repository.

## Inventory and mirror

The indexer reads manifests embedded inside the checksum-locked ISO
and resolves exact binary package versions to their exact source versions
using signed binary and source indexes at snapshot 20261013T120000Z.
It records every unresolved entry instead of selecting an approximate
version. The October 16 snapshot lacked version 0.230ubuntu of both
language-selector-common and language-selector-gnome. The October 13
snapshot resolves all 1,804 entries to 1,012 source versions across 24
authenticated indexes. Seven unrelated source records failed strong
checksum consistency checks. See rejected_sources under index_evidence.
A rejected package/version stays excluded across all suites and components.
If an ISO binary requires it, the full mirror gate remains closed.

On a Linux build host with Python 3.11+, curl, GnuPG, xorriso, ubuntu-keyring
and dpkg-dev:

    python3 scripts/fetch-upstream.py
    python3 scripts/index-sources.py

The resulting output/source-lock.json contains source filenames, sizes,
strong checksums, binary-to-source mappings and all gaps.

Plan a full mirror on persistent storage with adequate space:

    python3 scripts/mirror-sources.py --lock output/source-lock.json --output /path/to/source-mirror --max-bytes 107374182400

Add --apply only after verifying the plan and storage capacity. Use
--jobs 6 for six concurrent transfers (default one, maximum eight).
The mirror refuses
an incomplete lock unless an explicit --package subset is requested.
Existing verified objects are reused; mismatched objects are rejected.
The budget is a ceiling, not an estimate of actual required storage.
Keep the lock alongside the mirror. Do not commit multi-gigabyte tarballs
to Git. GitHub Actions retains a source sample and metadata for inspection;
it is not durable storage for the entire archive.

## WSL checkpoints

Run builds, ISO downloads and mirror operations on native Linux storage.
The H drive mount rejected hard links during qualification. Confirm that
the intended share is mounted with `findmnt /mnt/h` before saving results.
Use a new checkpoint directory for each completed, stationary input tree.

    nas=/mnt/h/Development/sysVoid-OS-Ubuntu
    mountpoint -q /mnt/h || exit 1
    dest="$nas/State/$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
    python3 scripts/checkpoint.py output "$dest"
    (cd "$dest" && test -f COMPLETE && sha256sum -c SHA256SUMS)

Use Builds for package results, ISO for verified images, Logs for run logs
and Backups for Git bundles. Each checkpoint contains files/ and a checksum
manifest. The writer refuses existing destinations and symlinks. Ignore
directories without COMPLETE after interruption. Use tar first for a
large pool or when permissions and empty directories must be preserved.

## Downstream package build model

- Preserve downloaded upstream .dsc and tarballs unchanged.
- Extract a selected source with dpkg-source -x into a disposable build
  workspace; never modify the pristine mirror.
- Maintain downstream patches and package revisions in this Git repository.
  Record the source version, checksums, patch order and license for each.
- Build changed packages in a disposable amd64 Ubuntu 26.10 sbuild
  environment using a verified archive snapshot for dependencies. For a
  prepared source package, the standard invocation is
  `sbuild --dist=stonking --arch=amd64 path/to/package.dsc`.
  The base-files 14.2ubuntu2 sample built in a disposable Ubuntu 26.10
  amd64 chroot with snapshot APT sources and a recorded package inventory.
  Reproducibility and general sbuild provisioning remain open.
- Test rebuilt packages before publishing a signed downstream APT
  repository; do not replace upstream package signatures or disable
  signature checks.

No downstream packages have been changed yet. Snap payloads, firmware,
installer assets outside DEB manifests, and restricted/non-source
redistribution terms need a separate inventory. A fully resolved DEB source
lock is not proof of a complete mirror of all software in the ISO.

References:
- https://ubuntu.com/project/docs/how-ubuntu-is-made/concepts/package-archive/
- https://ubuntu.com/project/docs/contributors/setup/get-the-source-of-a-package/
- https://snapshot.ubuntu.com/
- https://wiki.debian.org/sbuild

## Actual installation inventory qualification

The initial source snapshot workflow discovered that Casper stores header-only
set deltas (not just ordinary package lists or positional unified diffs).
The retained inventory from run 48102882921, artifact 16184754339, was
independently reconstructed by applying every added/removed full record to
its named parent. All 41 manifest layers resolved without duplicate or
missing-parent delta records. The union contains 1,804 distinct DEB
package/version records (including architecture suffixes) and 15 distinct
Snap channel/revision records. All DEB rows match the expected record syntax.
The production parser now supports this exact format, and keeps Snap revisions
separately rather than treating them as failed DEB records. The count is not
a count of unique source packages; archive matching and materialization
remain separate qualification stages. The corrected CI run is 48107155515.
