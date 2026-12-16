#!/bin/bash
set -euo pipefail
out=$(realpath -m "$1")
mkdir "$out"
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp -R packages/sysvoid-control "$tmp/control"
find "$tmp/control" -type f -name '*.py[co]' -delete
find "$tmp/control" -depth -type d -name __pycache__ -empty -delete
city="$tmp/control/usr/share/sysvoid/personal-city.json"
[[ ! -e $city && ! -L $city ]] || { echo "Refusing bundled city data" >&2; exit 1; }
if [[ -n ${SYSVOID_PERSONAL_CITY_FILE:-} ]]; then
    python3 -I - "$SYSVOID_PERSONAL_CITY_FILE" "$tmp/control/usr/share/sysvoid/personal-city.json" <<'PYTHON'
import json
from pathlib import Path
import sys

source, dest = map(Path, sys.argv[1:])
if source.is_symlink() or not source.is_file() or source.stat().st_size > 4096:
    sys.exit("Invalid personal city file")
city = json.loads(source.read_bytes())
if not (isinstance(city, list) and len(city) == 3 and isinstance(city[0], str)
        and city[0].strip() and len(city[0]) <= 160
        and all(type(x) in (int, float) and abs(x) <= limit
                for x, limit in zip(city[1:], (90, 180)))):
    sys.exit("Invalid personal city data")
dest.parent.mkdir(exist_ok=True)
with dest.open("x") as f:
    json.dump(city, f)
PYTHON
fi
install -m755 scripts/hardware-check.sh "$tmp/control/usr/bin/sysvoid-hardware-check"
install -m755 scripts/release-check.py "$tmp/control/usr/bin/sysvoid-release-check"
cd "$tmp/control"
glib-compile-schemas --strict usr/share/gnome-shell/extensions/rain@sysvoid.local/schemas
find . -type d -exec chmod 755 {} +
find . -type f -exec chmod 644 {} +
if [[ -f $city ]]; then
    chmod 600 "$city"
    cat > DEBIAN/postinst <<'POSTINST'
#!/bin/sh
set -eu
file=/usr/share/sysvoid/personal-city.json
if [ "$1" = configure ] && [ -f "$file" ] && [ ! -L "$file" ]; then
    chmod 600 "$file"
    /usr/bin/setfacl --set=u::rw-,u:1000:r--,g::---,m::r--,o::--- "$file" ||
        echo "Location access unavailable. Configure weather manually." >&2
fi
POSTINST
    chmod 755 DEBIAN/postinst
fi
chmod 755 usr/bin/* usr/lib/sysvoid/*
find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
SOURCE_DATE_EPOCH=1792108800 dpkg-deb --root-owner-group --build . "$out/sysvoid-control.deb"
