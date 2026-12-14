#!/usr/bin/env bash
# Run only in a disposable desktop guest, with our own build-probes.sh output.
set -euo pipefail
cd "$1"
export WINEDEBUG=-all
id=smoke-$$
base="$HOME/.local/share/sysvoid/windows"
sysvoid-windows init "$id"
for arch in x86_64 i686; do
    rc=0
    sysvoid-windows run "$id" "$arch.exe" || rc=$?
    echo "$arch exit $rc"
    test "$rc" = 37
done
sysvoid-windows run "$id" probe.msi /qn
echo "MSI returned success"
reg() {
    WINEPREFIX="$base/$1/prefix" /opt/wine-stable/bin/wine reg query 'HKCU\Software\sysVoidProbe' /v Installed
}
reg "$id" | grep -i yes
find "$base/$id/prefix/drive_c" -name marker.txt -exec cat {} \; | grep 'sysVoid MSI test'
sysvoid-windows init "$id-clean"
if reg "$id-clean" >/dev/null 2>&1; then exit 1; fi
test -z "$(find "$base/$id-clean/prefix/drive_c" -name marker.txt -print -quit)"
sysvoid-windows list | grep -Fx "$id"
echo "PASS: EXE x64, EXE x86, MSI, registry and separate C drives"
