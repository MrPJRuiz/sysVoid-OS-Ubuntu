#!/bin/sh
# This runs on the live system. Package operations run inside the freshly installed OS.
set -eu
target=${TARGET_MOUNT_POINT:?Missing curtin target}
test "$target" = /target
test -f "$target/curtin/sysvoid-branding.deb"

# A target hook replaces curtin's default stage. Delegate once with the
# original rendered config and explicitly disable target hook discovery.
curtin --config "${CONFIG:?Missing curtin config}" --set curthooks/mode=builtin curthooks
curtin in-target --target="$target" -- dpkg --install /curtin/sysvoid-branding.deb
if [ -f /run/sysvoid-setup/users ]; then
    /usr/bin/python3 -I "$target/usr/share/sysvoid/accounts.py" stage
fi
if [ -d "$target/curtin/windows" ]; then
    curtin in-target --target="$target" -- dpkg --install --recursive /curtin/windows
    rm -- "$target/curtin/windows/"*.deb
    rmdir "$target/curtin/windows"
fi
if [ -f "$target/curtin/apply-updates.sh" ]; then
    curtin in-target --target="$target" -- /bin/sh /curtin/apply-updates.sh
    curtin in-target --target="$target" -- dpkg --install /curtin/sysvoid-control.deb
    rm -- "$target/curtin/sysvoid-control.deb"
    if [ -f "$target/curtin/shared-steam" ]; then
        while IFS= read -r package; do
            case "$package" in ""|*[!a-z0-9.+-]*) exit 1 ;; esac
            ln "$target/curtin/updates/$package.deb" "$target/curtin/steam/${package}_amd64.deb"
        done < "$target/curtin/shared-steam"
        rm -- "$target/curtin/shared-steam"
    fi
    rm -- "$target/curtin/updates/"*.deb
    rmdir "$target/curtin/updates"
    rm -- "$target/curtin/additions" "$target/curtin/apply-updates.sh"
    rm -- "$target/curtin/manual" "$target/curtin/nvidia" "$target/curtin/nvidia-match.py" "$target/curtin/address-policy"
fi
if [ -f "$target/curtin/sysvoid-extras.deb" ]; then
    curtin in-target --target="$target" -- dpkg --install /curtin/sysvoid-extras.deb
    rm -- "$target/curtin/sysvoid-extras.deb"
fi
if [ -f "$target/curtin/sysvoid-rust.deb" ]; then
    curtin in-target --target="$target" -- dpkg --install /curtin/sysvoid-rust.deb
    rm -- "$target/curtin/sysvoid-rust.deb"
fi
if [ -f "$target/curtin/install-steam.sh" ]; then
    curtin in-target --target="$target" -- /bin/sh /curtin/install-steam.sh
    rm -- "$target/curtin/steam/"*.deb "$target/curtin/install-steam.sh"
    rmdir "$target/curtin/steam"
fi
if [ -f "$target/curtin/browser/install.sh" ]; then
    curtin in-target --target="$target" -- /bin/sh /curtin/browser/install.sh
    rm -- "$target/curtin/browser/"*
    rmdir "$target/curtin/browser"
fi
if [ -f "$target/curtin/trim-target.py" ]; then
    curtin in-target --target="$target" -- /usr/bin/python3 -I /curtin/trim-target.py
    rm -- "$target/curtin/trim-target.py"
fi
rm -- "$target/curtin/sysvoid-branding.deb" "$target/curtin/curtin-hooks"
rmdir --ignore-fail-on-non-empty "$target/curtin"
