#!/bin/sh
# Called in the freshly installed target. Use only the staged local packages.
set -eu
cd "$(dirname "$0")"
test -f updates/sysvoid-python.deb
test "$(id -u)" = 0
state=$(mktemp -d)
trap 'rm -f "$state/automatic" "$state/offline.list" "$state/restore"; rmdir "$state/empty" "$state"' EXIT
mkdir "$state/empty"
touch "$state/offline.list" "$state/restore"
apt-mark showauto > "$state/automatic"
if ! grep -Eq '^[[:space:]]*precedence[[:space:]]' /etc/gai.conf; then
    cat address-policy >> /etc/gai.conf
fi
gpu=no
if python3 nvidia-match.py; then gpu=yes; fi
echo "sysVoid NVIDIA open driver selection: $gpu"
set --
for file in "$PWD"/updates/*.deb; do
    name=${file##*/}
    name=${name%.deb}
    if [ "$gpu" = no ] && grep -Fxq "$name" nvidia; then continue; fi
    if grep -Fxq "$name" manual; then
        set -- "$@" "$file"
        continue
    fi
    if [ "$(dpkg-query -W -f='${db:Status-Status}' "$name" 2>/dev/null || true)" = installed ]; then
        if grep -Fxq "$name" "$state/automatic"; then
            echo "$name" >> "$state/restore"
        fi
    elif [ "$name" != sysvoid-python ]; then
        grep -Fxq "$name" additions || continue
        case "$name" in gcc-16|g++-16|make|deja-dup|timeshift) set -- "$@" "$file"; continue ;; esac
        echo "$name" >> "$state/restore"
    fi
    set -- "$@" "$file"
done
export DEBIAN_FRONTEND=noninteractive
apt-get -y --no-install-recommends --no-remove \
    -o Dir::Etc::sourcelist="$state/offline.list" -o Dir::Etc::sourceparts="$state/empty" \
    -o Dpkg::Options::=--force-confold install "$@"
# Explicit local packages otherwise become manually installed.
xargs -r apt-mark auto < "$state/restore" >/dev/null
