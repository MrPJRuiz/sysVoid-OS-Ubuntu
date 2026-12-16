"""Check the signed driver package's supported display devices in the target."""
from fnmatch import fnmatchcase
from pathlib import Path
import subprocess
import sys


def supported(aliases, devices):
    if not aliases.startswith("nvidia(") or not aliases.endswith(")"):
        return False
    patterns = [p.strip() for p in aliases[7:-1].split(",") if p.strip()]
    displays = [d for d in devices if d.startswith("pci:v000010DE") and "bc03" in d]
    # Avoid disabling nouveau on mixed generations unsupported by this branch.
    return bool(displays) and all(any(fnmatchcase(d, p) for p in patterns) for d in displays)


if __name__ == "__main__":
    package, = Path("updates").glob("nvidia-driver-*-open.deb")
    field = subprocess.check_output(["dpkg-deb", "-f", package, "Modaliases"], text=True)
    devices = [p.read_text().strip() for p in Path("/sys/bus/pci/devices").glob("*/modalias")]
    sys.exit(0 if supported(field.strip(), devices) else 1)
