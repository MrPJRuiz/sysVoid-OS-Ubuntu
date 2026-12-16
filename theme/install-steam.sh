#!/bin/sh
# Fresh game images only. Leave existing Steam clients and user libraries alone.
set -eu
cd "$(dirname "$0")"
for package in steam-launcher steam-installer steam; do
    if [ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)" = installed ]; then
        exit 0
    fi
done
test -f steam/steam-launcher_amd64.deb
dpkg --add-architecture i386
state=$(mktemp -d)
trap 'rm -f "$state/empty.list" "$state/automatic"; rmdir "$state/empty" "$state"' EXIT
mkdir "$state/empty"
touch "$state/empty.list" "$state/automatic"
for path in steam/*.deb; do
    entry=${path#steam/}
    entry=${entry%.deb}
    name=${entry%_*}
    case "$name" in
        steam-launcher|steam-libs-amd64|steam-libs-i386|mesa-vulkan-drivers|libvulkan1|libasound2-plugins) continue ;;
    esac
    case "$entry" in *_i386) name=$name:i386 ;; esac
    if [ "$(dpkg-query -W -f='${db:Status-Status}' "$name" 2>/dev/null || true)" != installed ]; then
        echo "$name" >> "$state/automatic"
    fi
done
export DEBIAN_FRONTEND=noninteractive
apt-get -y --no-remove --no-install-recommends \
    -o Dir::Etc::sourcelist="$state/empty.list" -o Dir::Etc::sourceparts="$state/empty" \
    install "$PWD"/steam/*.deb
xargs -r apt-mark auto < "$state/automatic" >/dev/null
test -x /usr/bin/steam
# Our first-login chooser offers Steam. Suppress only the duplicate installer notice.
rm -f -- /var/lib/update-notifier/user.d/steam-install-notify
