#!/bin/bash
# Run inside an isolated dbus-run-session and xvfb-run with xdotool installed.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(mktemp -d)
export HOME=$root GTK_A11Y=none GSK_RENDERER=cairo GDK_BACKEND=x11
mkdir "$HOME/Folder with spaces"
printf 'preview only\n' > "$HOME/Notes.txt"
touch "$HOME/Test.exe"
nautilus --gapplication-service &
service=$!
python3 packages/sysvoid-control/usr/bin/sysvoid-explorer "$HOME" &
app=$!
trap 'kill "$app" "$service" 2>/dev/null || true; rm -rf -- "$root"' EXIT
wait_for() {
    for _ in {1..50}; do
        if "$@"; then return; fi
        sleep .1
    done
    echo "Timed out waiting for $*" >&2
    return 1
}
wait_for xdotool search --onlyvisible --name '^sysVoid Explorer$'
sleep .5
xdotool key Home Down space
wait_for xdotool search --onlyvisible --name '^Notes.txt$'
xdotool key Escape
sleep .3
# Raw X11 F2 keycode avoids xdotool injecting Alt with the Xvfb keymap.
xdotool key 68
wait_for xdotool search --onlyvisible --name '^Rename$'
sleep .2
xdotool key ctrl+a
xdotool type Renamed.txt
xdotool key Return
wait_for test -f "$HOME/Renamed.txt"
sleep .5
xdotool mousemove 355 189 click 1 key ctrl+c Home Return
sleep .5
xdotool key ctrl+v
copy="$HOME/Folder with spaces/Renamed.txt"
wait_for test -f "$copy"
cmp "$HOME/Renamed.txt" "$copy"
sleep .4
xdotool key Home Delete
sleep .5
xdotool key Right Return
wait_for test -f "$HOME/.local/share/Trash/files/Renamed.txt"
test ! -e "$copy"
test -f "$HOME/Renamed.txt"
xdotool mousemove 242 34 click 1
sleep .5
xdotool key End space
wait_for xdotool search --onlyvisible --name '^Test.exe$'
xdotool key Escape
sleep .3
xdotool key End ctrl+x Home Return
sleep .5
xdotool key ctrl+v
wait_for test -f "$HOME/Folder with spaces/Test.exe"
test ! -e "$HOME/Test.exe"
echo 'Explorer preview, rename, copy, Trash and move passed.'
