#!/bin/bash
set -eu
cd "$(dirname "$0")"
root=${1:-/usr}
out=$2
mkdir -p "$out"
for arch in x86_64 i686; do
    entry=start
    if [[ $arch == i686 ]]; then entry=_start; fi
    cc=(clang --target="$arch-w64-windows-gnu" --sysroot="$root/$arch-w64-mingw32" -O2 -ffreestanding -fuse-ld=lld -nostdlib -Wl,--no-insert-timestamp,--entry,"$entry" -mwindows)
    "${cc[@]}" runtime.c -o "$out/runtime-$arch.exe" -lkernel32
    "${cc[@]}" orbit.c -o "$out/orbit-$arch.exe" -ld3d9 -lxinput1_4 -luser32 -lkernel32
    "${cc[@]}" device.c -o "$out/check11-$arch.exe" -ld3d11 -lkernel32
    "${cc[@]}" -DTEST12 device.c -o "$out/check12-$arch.exe" -ld3d12 -lkernel32
    "${cc[@]}" render12.c -o "$out/render12-$arch.exe" -ld3d12 -ldxgi -ld3dcompiler_47 -luser32 -lkernel32
done
