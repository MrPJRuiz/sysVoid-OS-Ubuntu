#!/usr/bin/env bash
# Explicit local operation on a persistent build host, not a CI cache.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -ne 2 ]]; then
  echo "Usage: bash scripts/materialize-mirror.sh /existing/persistent/mirror-directory MAX_BYTES" >&2
  exit 2
fi
dest="$(realpath -e -- "$1")"
[[ -d "$dest" && "$dest" != / ]] || exit 2
[[ "$2" =~ ^[1-9][0-9]*$ ]] || exit 2
# Avoid writing archive objects into Git or a transient runner filesystem.
case "$dest/" in "$root/"*) echo "Choose persistent storage outside the repository" >&2; exit 2;; esac
work="$dest/.sysvoid-baseline"
mkdir -p "$work"
python3 "$root/scripts/fetch-upstream.py" --output "$work"
python3 "$root/scripts/index-sources.py" --iso "$work/ubuntu-26.10-desktop-amd64.iso" \
  --inventory-output "$work/iso-inventory.json" --output "$work/source-lock.json"
python3 "$root/scripts/mirror-sources.py" --lock "$work/source-lock.json" --output "$dest" --max-bytes "$2"
python3 "$root/scripts/mirror-sources.py" --lock "$work/source-lock.json" --output "$dest" --max-bytes "$2" --apply
