#!/usr/bin/env bash
# Rootless, deterministic Debian package build. Never install on the build host.
set -euo pipefail
umask 022
root="$(cd -- "$(dirname -- "$0")/.." && pwd)"
[[ $# == 1 ]] || { echo "Usage: bash scripts/build-branding.sh OUTPUT_DIRECTORY" >&2; exit 2; }
out="$(realpath -m -- "$1")"
mkdir -p -- "$out"
cd "$root"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1792108800}"
export LC_ALL=C
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
stage="$work/package"
cp -R packages/sysvoid-branding "$stage"
find "$stage" -type f -name '*.py[co]' -delete
find "$stage" -depth -type d -name __pycache__ -empty -delete
theme="$stage/usr/share/plymouth/themes/sysvoid"
mkdir -p "$theme"
cp theme/{sysvoid.script,fill.png,track.png} profiles/sysvoid/usr/share/grub/sysvoid.png "$theme/"
mkdir -p "$stage/usr/share/backgrounds"
cp profiles/sysvoid/usr/share/backgrounds/sysvoid.png "$stage/usr/share/backgrounds/"
cp profiles/sysvoid/usr/share/pixmaps/sysvoid-mascot.svg "$stage/usr/share/sysvoid/mascot.svg"
cp profiles/sysvoid/usr/share/desktop-provision/images/sysvoid.png "$stage/usr/share/sysvoid/setup.png"
sed 's|/themes/bgrt|/themes/sysvoid|g' theme/sysvoid.plymouth > "$theme/sysvoid.plymouth"
find "$stage" -type d -exec chmod 0755 {} +
find "$stage" -type f -exec chmod 0644 {} +
for script in preinst postinst prerm postrm; do
    sh -n "$stage/DEBIAN/$script"
    chmod 0755 "$stage/DEBIAN/$script"
done
(
    cd "$stage"
    find usr etc -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
)
dpkg-deb --root-owner-group --build "$stage" "$work/"
deb="$(find "$work" -maxdepth 1 -name '*.deb' -print -quit)"
name="${deb##*/}"
# Publish exclusively, even on a repeated build of the same revision.
( set -C; cat "$deb" > "$out/$name" )
( cd "$out"; set -C; sha256sum "$name" > "$name.sha256"; sha256sum -c "$name.sha256" )
