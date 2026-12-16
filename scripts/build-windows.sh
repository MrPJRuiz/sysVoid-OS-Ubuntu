#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 || $# == 2 ]] || { echo "Usage: bash scripts/build-windows.sh NEW_DIRECTORY [UMU_ARCHIVE]" >&2; exit 2; }
out=$(realpath -m "$1")
mkdir "$out"
if [[ $# == 2 ]]; then archive=$(realpath "$2"); fi
cd "$(dirname "$0")/.."
export SOURCE_DATE_EPOCH=1792108800 LC_ALL=C
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -R packages/sysvoid-windows "$work/pkg"
cd "$work/pkg"
if [[ $# == 2 ]]; then
    echo "eb590691841f7fad3fc3ad8fd5db4ccb87849fe7948e62b28ece7a4ee48cc851  $archive" | sha256sum -c -
    mkdir -p usr/lib/sysvoid-windows
    tar -xOf "$archive" umu/umu-run > usr/lib/sysvoid-windows/umu-run
    sed -i 's/^Version: .*/Version: 0.3.0-1+umu1.4.4/' DEBIAN/control
fi
find . -type d -exec chmod 755 {} +
find . -type f -exec chmod 644 {} +
chmod 755 usr/bin/sysvoid-*
find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
dpkg-deb --root-owner-group --build . "$out/"
cd "$out"
sha256sum *.deb > SHA256SUMS
sha256sum -c SHA256SUMS
