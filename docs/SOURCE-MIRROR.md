# Source snapshot and downstream package builds

The source of truth is the verified Ubuntu 26.10 amd64 ISO plus signed
Ubuntu archive metadata. This is a package-level mirror, not a fork of
one giant upstream Git repository.

## Inventory and mirror

The indexer reads manifests embedded inside the checksum-locked ISO
and resolves exact binary package versions to their exact source versions
using signed binary and source indexes at snapshot 20261016T000000Z.
It records every unresolved entry instead of selecting an approximate
version. This snapshot time is an initial release-era choice, not proof
that every ISO package remains in that snapshot. If versions are missing,
additional authenticated historical snapshots are needed.

On a Linux build host with Python 3.11+, curl, GnuPG, xorriso, ubuntu-keyring
and dpkg-dev:

    python3 scripts/fetch-upstream.py
    python3 scripts/index-sources.py

The resulting output/source-lock.json contains source filenames, sizes,
SHA-256 checksums, binary-to-source mappings and all gaps.

Plan a full mirror on persistent storage with adequate space:

    python3 scripts/mirror-sources.py --lock output/source-lock.json --output /path/to/source-mirror --max-bytes 107374182400

Add --apply only after verifying the plan and storage capacity. It refuses
an incomplete lock unless an explicit --package subset is requested.
Existing verified objects are reused; mismatched objects are rejected.
The budget is a ceiling, not an estimate of actual required storage.
Keep the lock alongside the mirror. Do not commit multi-gigabyte tarballs
to Git. GitHub Actions retains a source sample and metadata for inspection;
it is not durable storage for the entire archive.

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
  Provisioning the isolated build environment, recording dependency locks,
  and qualifying package builds are still open work.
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
