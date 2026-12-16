#!/bin/sh
# Only run in the installed target after Ubuntu's desktop packages are configured.
set -eu
cd /curtin/browser
dpkg -i chrome.deb
test -x /usr/bin/google-chrome-stable
install -Dm644 initial_preferences /opt/google/chrome/initial_preferences
install -Dm644 start.html /usr/share/sysvoid/start.html
install -Dm644 sysvoid-chatgpt.desktop /usr/share/applications/sysvoid-chatgpt.desktop
install -Dm644 chat.svg /usr/share/pixmaps/sysvoid-chat.svg
install -Dm644 mimeapps.list /etc/skel/.config/mimeapps.list
update-alternatives --set x-www-browser /usr/bin/google-chrome-stable
dpkg --remove firefox
install -Dm644 sysvoid-browser.service /etc/systemd/system/sysvoid-browser.service
systemctl enable sysvoid-browser.service
