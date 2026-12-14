#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 ]] || { echo "Usage: bash scripts/build-windows.sh NEW_DIRECTORY" >&2; exit 2; }
out=$(realpath -m "$1")
mkdir "$out"
cd "$(dirname "$0")/.."
export SOURCE_DATE_EPOCH=1792108800 LC_ALL=C
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -R packages/sysvoid-windows "$work/pkg"
cd "$work/pkg"
find . -type d -exec chmod 755 {} +
find . -type f -exec chmod 644 {} +
chmod 755 usr/bin/sysvoid-windows
find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
dpkg-deb --root-owner-group --build . "$out/"
cd "$out"
sha256sum *.deb > SHA256SUMS
sha256sum -c SHA256SUMS
