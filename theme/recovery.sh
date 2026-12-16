#!/bin/sh
set -eu
test -d /cdrom/casper
test -d /curtin/updates
zenity --question --default-cancel --text="Open Timeshift in this live session? Review the restore target carefully. Back up personal files before restoring."
cd /curtin/updates
if ! command -v timeshift-launcher >/dev/null; then
    if ! sudo -n dpkg -i xapp-symbolic-icons.deb xapps-common.deb libxapp1.deb timeshift.deb; then
        zenity --error --text="Could not load Timeshift. Check the live media and system log."
        exit 1
    fi
fi
exec timeshift-launcher
