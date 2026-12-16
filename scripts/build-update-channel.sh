#!/bin/bash
# Build a flat, signed APT repository in a new directory. Never modify client trust.
set -euo pipefail
export LC_ALL=C
[[ $# == 3 && $1 =~ ^[0-9A-F]{40}$ ]] || {
    echo "Usage: $0 SIGNER_FINGERPRINT DEB_DIRECTORY NEW_OUTPUT" >&2
    exit 2
}
key=$1
src=$(realpath -e -- "$2")
mkdir -- "$3"
cd -- "$3"
for component in branding control games windows; do
    name=sysvoid-$component
    file=$src/$name.deb
    test "$(dpkg-deb -f "$file" Package)" = "$name"
    case "$(dpkg-deb -f "$file" Architecture)" in amd64|all) ;; *) exit 1 ;; esac
    version=$(dpkg-deb -f "$file" Version)
    dpkg --validate-version "$version"
    cp -- "$file" "${name}_${version}.deb"
done
dpkg-scanpackages . /dev/null >Packages
gzip -n -c Packages >Packages.gz
{
    echo "Origin: sysVoid"
    echo "Label: sysVoid test"
    echo "Date: $(date -Ru)"
    echo "Valid-Until: $(date -Ru -d '+14 days')"
    echo "Architectures: amd64 all"
    echo "SHA256:"
    for f in Packages Packages.gz; do
        printf ' %s %16s %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c%s "$f")" "$f"
    done
} >Release
gpg --export "$key" >sysvoid-test.gpg
gpg --local-user "$key" --digest-algo SHA256 --clearsign -o InRelease Release
gpgv --keyring "$PWD/sysvoid-test.gpg" InRelease
