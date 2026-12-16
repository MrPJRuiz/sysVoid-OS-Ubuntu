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
# Sample before launching the benchmark or querying the GPU.
capture baseline python3 -c '
from pathlib import Path
import time
def counters():
    values = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    return sum(values), values[3], values[4]
start = counters()
time.sleep(10)
total, idle, wait = [v - u for v, u in zip(counters(), start)]
memory = {line.split(":")[0]: int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()}
print("10-second CPU busy percent", round(100*(total-idle-wait)/total, 2))
print("CPU IO wait percent", round(100*wait/total, 2))
print("Used GiB (total minus available)", round((memory["MemTotal"]-memory["MemAvailable"])/1048576, 2))
'
capture boot systemd-analyze time
capture trim systemctl show fstrim.timer -p UnitFileState -p ActiveState -p LastTriggerUSec
capture schedulers bash -c 'for f in /sys/block/*/queue/scheduler /sys/devices/system/cpu/cpufreq/policy*/{scaling_driver,scaling_governor,energy_performance_preference}; do
    [[ -r "$f" && "$f" != /sys/block/loop* ]] || continue
    printf "%s %s\n" "$f" "$(<"$f")"
done'
capture topology lscpu -e=CPU,CORE,SOCKET,MAXMHZ,ONLINE
capture display bash -c 'for f in /sys/class/drm/card*-*/modes; do
    [[ -r "$f" ]] || continue
    echo "$f"
    sort -u "$f"
done'
capture drivers-loaded lsmod
capture nvidia nvidia-smi --query-gpu=name,driver_version,temperature.gpu,power.draw --format=csv
capture vulkan vulkaninfo --summary
capture libraries dpkg-query -W 'libvulkan1*' 'mesa-vulkan-drivers*' 'libnvidia-gl-*' 'sysvoid-*' 'gamemode*' 'mangohud*'
capture gamemode gamemoded -s
capture defaults xdg-settings get default-web-browser
capture desktop-units systemctl --user --failed --no-legend --no-pager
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
