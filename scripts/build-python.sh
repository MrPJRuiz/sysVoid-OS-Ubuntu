#!/usr/bin/env bash
# Build beside Ubuntu's interpreter. Distro scripts must keep /usr/bin/python3.
set -euo pipefail
version=3.15.3
sha=56662f9aa410e0477977b21dcda5f81884e5e0083c915e7259d2f4ccde4fb1a8
archive=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
echo "$sha  $archive" | sha256sum -c -
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
tar xf "$archive" -C "$stage"
cd "$stage/Python-$version"
prefix=/opt/sysvoid/python-3.15
./configure --prefix="$prefix" --with-ensurepip=install --with-system-libmpdec
make -j"${JOBS:-8}"
./python -c 'import _decimal, ssl, sqlite3, bz2, lzma, zlib, ctypes, readline, uuid, compression.zstd, venv'
make -j4 altinstall DESTDIR="$stage/pkg"
cd "$stage/pkg"
mkdir -p DEBIAN usr/bin usr/share/doc/sysvoid-python
cp "$stage/Python-$version/LICENSE" usr/share/doc/sysvoid-python/copyright
ln -s "$prefix/bin/python3.15" usr/bin/sysvoid-python
ln -s "$prefix/bin/python3.15" usr/bin/sysvoid-python3.15
cat >DEBIAN/control <<CONTROL
Package: sysvoid-python
Version: $version-1
Architecture: amd64
Section: python
Priority: optional
Maintainer: sysVoid OS <packages@sysvoid.invalid>
Depends: libc6, libbz2-1.0, libffi8, libgdbm6t64, libgdbm-compat4t64, liblzma5, libmpdec4, libncursesw6, libreadline8t64, libsqlite3-0, libssl4, libtinfo6, libtk8.6, libuuid1, libzstd1, zlib1g
Description: Current CPython alongside Ubuntu's platform interpreter
CONTROL
dpkg-deb --root-owner-group --build "$stage/pkg" "$out"
