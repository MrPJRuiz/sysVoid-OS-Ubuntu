#!/bin/sh
# This runs on the live system. Only dpkg runs inside the freshly installed OS.
set -eu
target=${TARGET_MOUNT_POINT:?Missing curtin target}
test "$target" = /target
test -f "$target/curtin/sysvoid-branding.deb"

# A target hook replaces curtin's default stage. Delegate once with the
# original rendered config and explicitly disable target hook discovery.
curtin --config "${CONFIG:?Missing curtin config}" --set curthooks/mode=builtin curthooks
curtin in-target --target="$target" -- dpkg --install /curtin/sysvoid-branding.deb
rm -- "$target/curtin/sysvoid-branding.deb" "$target/curtin/curtin-hooks"
rmdir --ignore-fail-on-non-empty "$target/curtin"
