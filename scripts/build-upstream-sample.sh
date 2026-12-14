#!/usr/bin/env bash
# Runs INSIDE a disposable Ubuntu 26.10 container; no host package changes.
set -euo pipefail
. /etc/os-release
test "$VERSION_ID" = "26.10"
test "$(dpkg --print-architecture)" = amd64
export DEBIAN_FRONTEND=noninteractive
export LC_ALL=C.UTF-8
umask 022
# Historical snapshot: check signature and hashes normally. Only the
# time-limited freshness check is disabled for the explicit pinned date.
rm -f /etc/apt/sources.list /etc/apt/sources.list.d/*.sources /etc/apt/sources.list.d/*.list
cat >/etc/apt/sources.list.d/sysvoid-snapshot.sources <<'EOF'
Types: deb deb-src
URIs: https://snapshot.ubuntu.com/ubuntu/20261013T120000Z/
Suites: stonking stonking-updates stonking-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
Check-Valid-Until: no
EOF
# Minimal images may lack a CA store before ca-certificates is installed.
bootstrap=()
if [[ ! -s /etc/ssl/certs/ca-certificates.crt ]]; then
  test -s /run/runner-ca.crt
  bootstrap=(-o Acquire::https::CAInfo=/run/runner-ca.crt)
fi
apt-get "${bootstrap[@]}" update --error-on=any
# The rolling container tag can have newer essential libraries than the
# snapshot. Align installed packages inside this disposable container.
cat >/etc/apt/preferences.d/sysvoid-snapshot <<'EOF'
Package: *
Pin: origin snapshot.ubuntu.com
Pin-Priority: 1001
EOF
apt-get "${bootstrap[@]}" -y --allow-downgrades --no-remove dist-upgrade
apt-get "${bootstrap[@]}" install -y --no-install-recommends build-essential dpkg-dev fakeroot ca-certificates
useradd -m -s /bin/bash builder
install -d -o builder -g builder /work
mapfile -d '' dsclist < <(find /mirror/pool -name '*.dsc' -type f -print0)
test "${#dsclist[@]}" -eq 1
dsc="${dsclist[0]}"
apt-get build-dep -y "$dsc"
runuser -u builder -- dpkg-source -x "$dsc" /work/source
(
  cd /work/source
  runuser -u builder -- dpkg-buildpackage -b -uc -us
)
shopt -s nullglob
debs=(/work/*.deb)
test "${#debs[@]}" -gt 0
for deb in "${debs[@]}"; do
  dpkg-deb -f "$deb" Package Version Architecture
  cp "$deb" /results/
done
cp /work/*.buildinfo /work/*.changes /results/
dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\n' > /results/build-dependencies.tsv
(cd /results && sha256sum -- *.deb *.buildinfo *.changes build-dependencies.tsv > SHA256SUMS)
