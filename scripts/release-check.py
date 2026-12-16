#!/usr/bin/env python3
"""Check an installed test system and record the remaining manual release tests."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

MANUAL = ("restore-spare-disk", "previous-kernel", "personal-files-restore", "driver-recovery",
          "nvidia", "amd", "intel", "controller", "audio", "network", "suspend-resume",
          "battle-net-install", "wow-gameplay", "steam-proton-gameplay", "upgrade-reboot")


def missing(result):
    checks = ["Packages", "Services", "Browser", "Secure Boot", "Vulkan hardware",
              "Components", "ChatGPT launcher"]
    pending = [k for k in checks if result["desktop"]["checks"][k]["pass"] is not True]
    if result["dx12_exit"] != 0:
        pending.append("DX12 and Windows runtimes")
    for name in MANUAL:
        item = result["manual"].get(name, {})
        if item.get("pass") is not True or not item.get("evidence", "").strip():
            pending.append(name)
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--collect", metavar="GAME_PROFILE")
    opts = parser.parse_args()
    if opts.collect:
        report = subprocess.run(["/usr/bin/sysvoid-report", "--json"], capture_output=True, text=True)
        data = json.loads(report.stdout)
        dx = subprocess.run(["/usr/bin/sysvoid-games", "--profile", opts.collect, "--check"],
                            capture_output=True, text=True, timeout=600)
        result = {"desktop": data, "dx12_exit": dx.returncode, "dx12_output": dx.stdout,
                  "manual": {name: {"pass": False, "evidence": ""} for name in MANUAL}}
        with opts.record.open("x") as out:
            print(json.dumps(result, indent=2), file=out)
    else:
        result = json.loads(opts.record.read_text())
    pending = missing(result)
    print("Outstanding tests", *pending, sep="\n")
    return int(bool(pending))


if __name__ == "__main__":
    sys.exit(main())
