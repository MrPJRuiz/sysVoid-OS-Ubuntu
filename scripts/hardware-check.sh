#!/usr/bin/env bash
# Collect a local snapshot from the graphical session without changing settings.
set -eu
umask 077
export LC_ALL=C
if (( EUID == 0 )); then echo 'Run as the desktop user without sudo.' >&2; exit 2; fi
dest=${1:-"$HOME"}
if [[ ! -d "$dest" ]]; then echo 'Choose an existing writable report directory.' >&2; exit 2; fi
report=$(mktemp -d -- "$dest/sysvoid-$(date -u +%Y%m%d-%H%M%S)-XXXXXX")
capture() {
    local title=$1 rc=0
    shift
    printf 'Checking %s\n' "$title"
    if command -v "$1" >/dev/null; then
        timeout 75s "$@" >"$report/$title.txt" 2>&1 || rc=$?
        printf '%s\t%s\n' "$title" "$rc" >>"$report/status.tsv"
    else
        printf '%s\tunavailable\n' "$title" >>"$report/status.tsv"
    fi
}
printf 'check\texit_code\n' >"$report/status.tsv"
{
    date -u
    uname -srmo
    if [[ -d /sys/firmware/efi ]]; then echo UEFI; else echo 'No UEFI detected'; fi
    if [[ -e /run/casper || -d /cdrom/casper ]]; then echo 'Live session'; else echo 'Check installed system'; fi
    if [[ -c /dev/ntsync && -r /dev/ntsync && -w /dev/ntsync ]]; then
        echo 'ntsync accessible'
    else
        echo 'ntsync unavailable'
    fi
    for path in /sys/class/drm/card*-*/status; do
        [[ -r "$path" ]] && printf '%s %s\n' "$path" "$(<"$path")"
    done
    true
} >"$report/session.txt"
capture secure-boot mokutil --sb-state
capture processor lscpu
capture memory free -h
capture disks lsblk -d -o NAME,TYPE,SIZE,MODEL,TRAN,ROTA
capture drivers lspci -nnk
capture interfaces nmcli -t -f TYPE,STATE device status
capture sound aplay -l
capture graphics sysvoid-games --list-gpus
capture packages dpkg --audit
capture failed-units systemctl --failed --no-legend --no-pager
capture system sysvoid-report --json
capture benchmark sysvoid-benchmark --seconds 5
cat "$report/session.txt" "$report/status.tsv"
printf 'Report saved in %s\nReview before sharing. Exit codes describe command execution only.\n' "$report"
