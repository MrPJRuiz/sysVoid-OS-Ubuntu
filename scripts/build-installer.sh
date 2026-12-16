#!/usr/bin/env bash
# Rebuild only the Dart UI for bootstrap 26.10.0.1 (amd64 snap 705).
set -euo pipefail
[[ $# = 1 ]] || { echo "Usage: bash scripts/build-installer.sh NEW_DIRECTORY" >&2; exit 2; }
root=$(realpath "$(dirname "$0")/..")
out=$(realpath -m "$1")
mkdir -- "$out"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export CI=true FLUTTER_SUPPRESS_ANALYTICS=true
flutter --version --machine | python3 -c '
import json,sys
if json.load(sys.stdin)["frameworkRevision"] != "924134a44c189315be2148659913dda1671cbe99":
    sys.exit("Bootstrap 705 requires Flutter 3.44.1")'
src=5fe86355259fcc87defa350076812b16e31c4fe2
git init -q "$work"
git -C "$work" fetch -q --depth=1 https://github.com/canonical/ubuntu-desktop-provision.git "$src"
git -C "$work" archive --format=tar.gz -o "$out/provision.tar.gz" "$src"
tar -xzf "$out/provision.tar.gz" -C "$work"
cd "$work/apps/ubuntu_bootstrap"
cp "$root/theme/extra_users.dart" lib/app/
sed -i "/^import 'package:collection/i import 'extra_users.dart';" lib/app/installation_step.dart
sed -i '/^  identity(IdentityPage.new),$/a\  extraUsers(ExtraUsersPage.new, required: true),' lib/app/installation_step.dart
grep -q 'extraUsers(ExtraUsersPage.new, required: true)' lib/app/installation_step.dart
flutter pub get --enforce-lockfile
# Keep the shared pub cache and enum identifiers intact.
python3 - <<'PY'
import json,shutil
from pathlib import Path
from urllib.parse import urlparse, unquote
cfg=Path('.dart_tool/package_config.json')
data=json.loads(cfg.read_text())
pkg=next(p for p in data['packages'] if p['name']=='ubuntu_flavor')
dest=Path('.dart_tool/sysvoid_flavor').resolve()
shutil.copytree(unquote(urlparse(pkg['rootUri']).path),dest)
file=dest/'lib/src/ubuntu_flavor.dart'
source=file.read_text()
assert source.count("ubuntu('Ubuntu'),")==1
file.write_text(source.replace("ubuntu('Ubuntu'),","ubuntu('sysVoid OS'),"))
pkg['rootUri']=dest.as_uri()
cfg.write_text(json.dumps(data))
# Brand only new target labels. Preserve existing OS names and media diagnostics.
for page, count in (("confirm/confirm_page", 1), ("install/install_page", 1),
                    ("done/done_page", 2), ("storage/guided_resize/storage_slider_view", 2),
                    ("storage/guided_resize/storage_split_view", 2),
                    ("storage/guided_resize/guided_resize_page", 4)):
    path = Path("lib/pages", page + ".dart")
    text = path.read_text()
    for prefix in ("model.", "widget.", ""):
        text = text.replace(prefix + "productInfo.toString()", "'sysVoid OS'")
    if text.count("'sysVoid OS'") != count:
        raise ValueError("Unexpected installer labels in " + page)
    path.write_text(text)
PY
flutter assemble --output=build/sysvoid -dTargetPlatform=linux-x64 -dBuildMode=release -dTargetFile=lib/main.dart release_bundle_linux-x64_assets
cp build/sysvoid/lib/libapp.so build/sysvoid/flutter_assets/NOTICES.Z "$out/"
cp ../../LICENSE "$out/"
tar czf "$out/sysvoid-flavor.tar.gz" -C .dart_tool sysvoid_flavor
cd "$out"
sha256sum libapp.so NOTICES.Z LICENSE *.tar.gz > SHA256SUMS
