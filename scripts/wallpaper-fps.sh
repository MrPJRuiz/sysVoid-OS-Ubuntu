#!/bin/bash
# Opt in to ten-second redraw counts for one temporary desktop test.
set -eu
marker=${XDG_RUNTIME_DIR:?Run this from your desktop session}/sysvoid-measure-wallpaper
( set -C; : > "$marker" ) || { echo 'A measurement is already enabled.' >&2; exit 1; }
trap 'rm -f -- "$marker"' EXIT
since=$(date '+%Y-%m-%d %H:%M:%S')
echo 'Show and close Activities once. Keep the rooftop wallpaper visible for 45 seconds.'
echo 'Use AC power, a built-in wallpaper and a nonzero motion density.'
sleep 45
journalctl --user --since "$since" --no-pager -o cat --grep='sysVoid wallpaper redraws/s:' || true
echo 'Show and close Activities again to finish. Results count rendered steam frames, not monitor refresh.'
