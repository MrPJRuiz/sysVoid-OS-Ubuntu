#!/bin/bash
# Run inside a disposable installed GNOME session.
set -euo pipefail
for pkg in python3-nautilus gnome-sushi clamav nautilus; do
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
done
test ! -e /usr/bin/sysvoid-explorer
test -f /usr/share/nautilus-python/extensions/sysvoid.py
gsettings get org.gnome.settings-daemon.plugins.media-keys home | grep -F '<Super>e'
gsettings get org.gnome.shell favorite-apps | grep -F org.gnome.Nautilus.desktop
folder=$(mktemp -d)
echo 'Preview in Files' > "$folder/Preview.txt"
touch "$folder/Example.exe"
nautilus --select "$folder/Preview.txt"
echo "Press Space for the preview. Right-click Example.exe to inspect the Windows actions."
echo "Test items are in $folder"
