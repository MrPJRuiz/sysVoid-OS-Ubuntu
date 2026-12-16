#!/bin/bash
set -euo pipefail
out=$(realpath -m "$1")
mkdir "$out"
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp -R packages/sysvoid-control "$tmp/control"
if [[ -n ${SYSVOID_PERSONAL_CITY_FILE:-} ]]; then
    install -Dm644 "$SYSVOID_PERSONAL_CITY_FILE" "$tmp/control/usr/share/sysvoid/personal-city.json"
fi
install -m755 scripts/release-check.py "$tmp/control/usr/bin/sysvoid-release-check"
cd "$tmp/control"
glib-compile-schemas --strict usr/share/gnome-shell/extensions/rain@sysvoid.local/schemas
find . -type d -exec chmod 755 {} +
find . -type f -exec chmod 644 {} +
chmod 755 usr/bin/* usr/lib/sysvoid/*
find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
SOURCE_DATE_EPOCH=1792108800 dpkg-deb --root-owner-group --build . "$out/sysvoid-control.deb"
