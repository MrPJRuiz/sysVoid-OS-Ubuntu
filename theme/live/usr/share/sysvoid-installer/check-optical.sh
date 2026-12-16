#!/bin/sh
# Casper ejects before its last reads. Keep the backing DVD attached on
# QEMU's nonpersistent live boots. All other media use the stock handler.
# The optional root lets the tests use a synthetic procfs and sysfs.
root=$1
[ -r "$root/proc/cmdline" ] && [ -r "$root/proc/mounts" ] || exit 0
read -r cmdline < "$root/proc/cmdline" || exit 0
case " $cmdline " in
    *" persistent"*|*" snapshot"*|*" netboot"*|*" find_iso="*) exit 0 ;;
esac
# If a local config could request snapshot synchronization, defer to Casper.
if [ -f "$root/etc/casper.conf" ]; then
    grep -Eq 'ROOTSNAP|HOMESNAP' "$root/etc/casper.conf"
    [ "$?" = 1 ] || exit 0
fi
while read -r device target rest; do
    [ "$target" = /cdrom ] || continue
    case "$device" in
        /dev/sr[0-9]*) ;;
        *) exit 0 ;;
    esac
    model="$root/sys/class/block/${device##*/}/device/model"
    [ -r "$model" ] && read -r name < "$model" || exit 0
    case "$name" in
        "QEMU DVD-ROM"|"QEMU CD-ROM") exit 1 ;;
    esac
    exit 0
done < "$root/proc/mounts"
exit 0
