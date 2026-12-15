#!/usr/bin/env bash
# Private amd64 images. Build from the reviewed binary archives.
set -euo pipefail
cd "$(dirname "$0")/.."
cache=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
python3 - "$cache" <<'PY'
import hashlib,json,sys,urllib.request,shutil
from pathlib import Path
for name,(url,sha) in json.load(open("upstream/tools.json")).items():
    file = Path(sys.argv[1]) / name
    if not file.exists():
        with urllib.request.urlopen(url, timeout=240) as src, file.open("xb") as dest:
            shutil.copyfileobj(src, dest)
    with file.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != sha:
            raise ValueError(name)
PY
root=$(mktemp -d "$out/work.XXXXXXXX")
trap 'rm -rf -- "$root"' EXIT
chmod 755 "$root"
mkdir -p "$root"/{DEBIAN,opt/sysvoid/{bin,llvm},usr/share/steam/compatibilitytools.d}
tar xzf "$cache/GE.tar.gz" -C "$root/usr/share/steam/compatibilitytools.d"
cd "$root/opt/sysvoid"
tar xzf "$cache/go.tar.gz"
zstd -dc --long=30 "$cache/llvm.tar.zst" | tar xf - --strip-components=1 -C llvm
for command in clang clang++ clangd clang-format clang-tidy llvm-config llvm-ar llvm-nm llvm-objdump lld ld.lld opt llc; do
    test -x "llvm/bin/$command"
    ln -s "../llvm/bin/$command" "bin/$command"
done
for command in go gofmt; do ln -s "../go/bin/$command" "bin/$command"; done
for command in gcc g++ cpp; do ln -s "/usr/bin/$command-16" "bin/$command"; done
ln -s gcc bin/cc
ln -s g++ bin/c++
ln -s /usr/bin/sysvoid-python bin/python
mkdir -p "$root/etc/profile.d"
cat > "$root/etc/profile.d/sysvoid-dev.sh" <<'PROFILE'
# Developer defaults for login sessions. System scripts keep /usr/bin/python3.
case ":$PATH:" in
    *:/opt/sysvoid/bin:*) ;;
    *) export PATH="/opt/sysvoid/bin:$PATH" ;;
esac
PROFILE
test -x "$root/usr/share/steam/compatibilitytools.d/GE-Proton11-19-x86_64/proton"
llvm/bin/clang --version
go/bin/go version
cat > "$root/DEBIAN/control" <<'CONTROL'
Package: sysvoid-extras
Version: 2026.12.15-1
Architecture: amd64
Section: devel
Priority: optional
Maintainer: sysVoid OS <packages@sysvoid.invalid>
Depends: gcc-16, g++-16, make, sysvoid-python, libc6-dev, binutils
Description: sysVoid developer tools and Steam compatibility tool
 Includes Go 1.27.5, LLVM 23.1.8 and GE-Proton 11-19.
CONTROL
export SOURCE_DATE_EPOCH=1792108800
dpkg-deb -Zzstd -z5 --root-owner-group --build "$root" "$out"
