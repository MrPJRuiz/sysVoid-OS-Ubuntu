#!/bin/sh
# Only this pinned Flutter runtime matches the rebuilt presentation layer.
set -eu
target=/snap/ubuntu-desktop-bootstrap/705/bin/lib/libapp.so
test "$(readlink /snap/ubuntu-desktop-bootstrap/current)" = 705
echo "43f34d185fa7fa71342eec44b6b62b6cec28477a4dcfcf3a032596cd454e8855  $target" | sha256sum -c -
mount -o bind,ro,nodev,nosuid /usr/share/sysvoid-installer/libapp.so "$target"
install -d -m 1777 /run/sysvoid-setup
