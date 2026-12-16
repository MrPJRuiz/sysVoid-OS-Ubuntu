#!/bin/bash
# Run in a new installed desktop session, never as root.
set -euo pipefail
test "$(id -u)" != 0
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
rustc --version | grep '^rustc 1.100.1 '
cargo --version
cargo new --quiet --vcs none check_rust
cd check_rust
RUSTFLAGS="-C target-cpu=native" cargo run --offline --quiet --release
echo 'PASS Rust release build for the guest CPU'
magick -size 128x96 gradient:purple-lime source.png
heif-enc source.png -o sample.heic >heif.log 2>&1 || { tail heif.log; exit 1; }
heif-dec sample.heic heic.png
cwebp -quiet source.png -o sample.webp
dwebp -quiet sample.webp -o webp.png
cjxl source.png sample.jxl >jxl.log 2>&1
djxl sample.jxl jxl.png >>jxl.log 2>&1
for ext in avif jp2 tiff jpg; do
    magick source.png "sample.$ext"
    magick "sample.$ext" "$ext.png"
done
for name in heic webp avif jxl jp2 tiff jpg; do
    test "$(magick identify -format '%wx%h' "$name.png")" = 128x96
    echo "PASS $name encode and decode"
done
sysctl vm.page-cluster vm.watermark_scale_factor
test "$(sysctl -n vm.page-cluster)" = 1
test "$(sysctl -n vm.watermark_scale_factor)" = 20
udevadm verify /etc/udev/rules.d/65-sysvoid-ssd.rules
systemctl is-enabled fstrim.timer
