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
# Exercise App Manager on the disposable test product only. Bypass the two
# interactive dialogs and leave the installed service implementation intact.
python3 - "$base/$id" <<'PY'
from pathlib import Path
import runpy
import sys

base = Path(sys.argv[1])
app = runpy.run_path("/usr/bin/sysvoid-windows")
manager = runpy.run_path("/usr/bin/sysvoid-app-manager")
service = manager["service_msi"]
service.__globals__["dialog"] = lambda *args: None
products = manager["msi_products"]
product, = [key for key, title in products(base).items() if title == "sysVoid test"]
marker, = (base / "prefix/drive_c").rglob("marker.txt")
marker.unlink()
service(base, app, "repair", product)
if marker.read_text().strip() != "sysVoid MSI test":
    raise SystemExit("MSI repair did not restore the marker")
service(base, app, "msi", product)
if marker.exists():
    raise SystemExit("MSI uninstall left the marker")
PY
if reg "$id" >/dev/null 2>&1; then exit 1; fi
echo "PASS: MSI repair, removal and registry cleanup"
