#!/bin/bash
# Build the three upstream components pinned from Rust's signed stable manifest.
set -euo pipefail
archives=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 - "$archives" <<'PY'
import hashlib, json, sys
from pathlib import Path
for component, spec in json.loads(Path('upstream/rust.json').read_text()).items():
    with (Path(sys.argv[1]) / (component + '.tar.xz')).open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != spec['xz_hash']:
            raise ValueError(component)
PY
stage=$work/pkg
prefix=/opt/sysvoid/rust
for part in rustc rust-std cargo; do
    mkdir "$work/$part"
    tar xf "$archives/$part.tar.xz" -C "$work/$part" --strip-components=1
    "$work/$part/install.sh" --destdir="$stage" --prefix="$prefix" --disable-ldconfig
done
cd "$stage"
mkdir -p DEBIAN etc/profile.d usr/bin
for tool in rustc rustdoc cargo; do
    ln -s "$prefix/bin/$tool" "usr/bin/sysvoid-$tool"
done
echo 'export PATH="$PATH:/opt/sysvoid/rust/bin"' >etc/profile.d/sysvoid-rust.sh
echo /etc/profile.d/sysvoid-rust.sh >DEBIAN/conffiles
cat >DEBIAN/control <<CONTROL
Package: sysvoid-rust
Version: 1.100.1-1
Architecture: amd64
Maintainer: sysVoid OS <packages@sysvoid.invalid>
Depends: libc6, gcc-16, libc6-dev, libgcc-s1, zlib1g
Description: Stable Rust compiler, standard library and Cargo
CONTROL
export PATH="$stage$prefix/bin:$PATH"
rustc -V | grep '^rustc 1.100.1 '
cargo -V
echo 'fn main() { println!("sysVoid"); }' >"$work/probe.rs"
rustc -O "$work/probe.rs" -o "$work/probe"
"$work/probe"
SOURCE_DATE_EPOCH=1792108800 dpkg-deb -Zzstd --root-owner-group --build . "$out/sysvoid-rust.deb"
