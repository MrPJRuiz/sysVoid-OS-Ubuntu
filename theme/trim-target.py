"""One-time cleanup for the freshly installed, offline 26.10 target only."""
import os
from pathlib import Path
import re
import subprocess
import sys

# Keep PNM2PPA (ubuntu-desktop-minimal), HP scanning, CUPS and driverless IPP.
LEGACY = (
    "cups-browsed", "printer-driver-c2esp", "printer-driver-foo2zjs",
    "printer-driver-foo2zjs-common", "printer-driver-m2300w",
    "printer-driver-min12xxw", "printer-driver-pxljr", "printer-driver-sag-gdi",
    "printer-driver-splix",
)
OLD = ("linux-headers-7.3.0-9", "linux-headers-7.3.0-9-generic",
       "linux-tools-7.3.0-9", "linux-tools-7.3.0-9-generic")


def candidates(installed, dkms):
    names = list(LEGACY)
    # Keep the recovery kernel, modules and initramfs. Only drop superseded build files.
    if not dkms and any(
            int(abi) > 9 and all(f"linux-{kind}-7.3.0-{abi}-generic" in installed
                                for kind in ("image", "modules", "headers"))
            for name in installed
            for abi in re.findall(r"^linux-image-7\.3\.0-(\d+)-generic$", name)):
        names.extend(OLD)
    return [name for name in names if name in installed]


def safe_plan(text, packages):
    actions = re.findall(r"^(Purg|Remv|Inst|Conf) (\S+)", text, re.M)
    return sorted(actions) == sorted(("Purg", name) for name in packages)


def trim():
    rows = subprocess.check_output(
        ["dpkg-query", "-W", "-f=${Package} ${db:Status-Status} ${Installed-Size}\\n"], text=True)
    installed = {name: int(size) for name, size in
                 re.findall(r"^(\S+) installed (\d+)$", rows, re.M)}
    packages = candidates(installed, any(Path("/var/lib/dkms").glob("*/[0-9]*")))
    if not packages:
        return
    apt = ["apt-get", "-o", "APT::Get::AutomaticRemove=false", "--no-download"]
    plan = subprocess.run([*apt, "-s", "purge", *packages], capture_output=True, text=True)
    if plan.returncode or not safe_plan(plan.stdout, packages):
        print("Keeping optional packages because the removal plan changed.")
        return
    subprocess.run([*apt, "-y", "purge", *packages], check=True)
    print("Retired", len(packages), "packages totaling",
          sum(installed[p] for p in packages), "KiB of installed size.")


if __name__ == "__main__":
    if os.geteuid() or Path(__file__).resolve() != Path("/curtin/trim-target.py") or not Path("/curtin/curtin-hooks").is_file():
        sys.exit("Only run during installation.")
    os.environ.update(LC_ALL="C", DEBIAN_FRONTEND="noninteractive")
    trim()
