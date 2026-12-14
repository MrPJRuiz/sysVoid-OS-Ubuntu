#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "$(dirname "$0")")
mkdir "$1"
cd "$1"
for arch in i686 x86_64; do
    clang -target "$arch-pc-windows-msvc" -c "$src/probe.c" -o "$arch.obj"
    lld-link /entry:mainCRTStartup /subsystem:console /nodefaultlib "/out:$arch.exe" "$arch.obj"
done
echo 'sysVoid MSI test' >marker.txt
cp "$src/probe.wxs" .
wixl -o probe.msi probe.wxs
