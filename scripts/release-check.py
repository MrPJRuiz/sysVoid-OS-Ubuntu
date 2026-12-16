#!/usr/bin/python3 -I
"""Check an installed test system and record the remaining manual release tests."""
import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys

MANUAL = ("restore-spare-disk", "previous-kernel", "personal-files-restore", "driver-recovery",
          "nvidia", "amd", "intel", "controller", "audio", "network", "suspend-resume",
          "battle-net-install", "wow-gameplay", "steam-proton-gameplay", "upgrade-reboot")


def adapters(desktop):
    listing = desktop["checks"]["Vulkan hardware"]["detail"]
    rows = []
    for line in listing.splitlines():
        match = re.fullmatch(r"(\d+)  (.+?) \| (DISCRETE_GPU|INTEGRATED_GPU) \| Vulkan (.+)", line)
        if match:
            rows.append((int(match[1]), match[2]))
    return rows


def collect_dx(desktop, profile):
    # When hardware is absent, preserve the software diagnostic without qualifying it.
    targets = adapters(desktop) or [(None, "Automatic")]
    results = []
    env = os.environ.copy()
    env.pop("SYSVOID_PROBE_DXGI_INDEX", None)
    for index, name in targets:
        args = ["/usr/bin/sysvoid-games", "--profile", profile, "--check"]
        if index is not None:
            args.extend(["--gpu", str(index)])
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=600, env=env)
            code, output = proc.returncode, proc.stdout
            if code and proc.stderr:
                output += "\n" + proc.stderr[-2000:]
        except subprocess.TimeoutExpired:
            code, output = 124, "GPU check timed out"
        results.append({"index": index, "name": name, "exit": code, "output": output})
    return results


def collect(profile):
    report = subprocess.run(["/usr/bin/sysvoid-report", "--json"], capture_output=True, text=True,
                            timeout=180)
    data = json.loads(report.stdout)
    runs = collect_dx(data, profile)
    return {"desktop": data, "profile": profile, "gpu_runs": runs,
            "dx12_exit": int(any(r["exit"] != 0 for r in runs)),
            "dx12_output": "\n".join(r["output"] for r in runs),
            "manual": {name: {"pass": False, "evidence": ""} for name in MANUAL}}


def missing(result, diagnostics=False):
    checks = ["Packages", "Services", "Browser", "Secure Boot", "Vulkan hardware",
              "Components", "ChatGPT launcher"]
    if diagnostics:
        checks = ["Vulkan hardware"]
    pending = [k for k in checks if result["desktop"]["checks"][k]["pass"] is not True]
    if result["dx12_exit"] != 0:
        pending.append("DX12 and Windows runtimes")
    expected = adapters(result["desktop"])
    runs = result.get("gpu_runs", [])
    if not expected or [(r["index"], r["name"]) for r in runs] != expected:
        pending.append("Incomplete GPU coverage")
    for run in runs:
        if run["exit"] != 0 or run["index"] is None:
            pending.append("Adapter check · " + run["name"])
    if diagnostics:
        return pending
    for name in MANUAL:
        item = result["manual"].get(name, {})
        if item.get("pass") is not True or not item.get("evidence", "").strip():
            pending.append(name)
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--collect", metavar="GAME_PROFILE")
    parser.add_argument("--diagnostics", action="store_true", help="only assess GPU and runtime checks")
    opts = parser.parse_args()
    if opts.collect:
        if opts.record.exists():
            parser.error("Choose a new record file")
        result = collect(opts.collect)
        with opts.record.open("x") as out:
            print(json.dumps(result, indent=2), file=out)
    else:
        result = json.loads(opts.record.read_text())
    for run in result.get("gpu_runs", []):
        print(run["name"], run["output"], sep="\n")
    if opts.diagnostics:
        print("GPU and runtime diagnostics only. Manual release tests remain separate.")
    pending = missing(result, opts.diagnostics)
    print("Outstanding tests", *pending, sep="\n")
    return int(bool(pending))


if __name__ == "__main__":
    sys.exit(main())
