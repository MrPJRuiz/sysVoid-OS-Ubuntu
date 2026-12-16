#!/usr/bin/python3 -I
"""Launch all sections in an isolated test desktop. Do not activate actions."""
import runpy
import subprocess
from pathlib import Path

control = Path("/usr/bin/sysvoid-control")
for section in runpy.run_path(str(control))["SECTIONS"]:
    try:
        run = subprocess.run([control, section], capture_output=True, timeout=3)
    except subprocess.TimeoutExpired as stopped:
        errors = stopped.stderr or b""
        if b"Traceback" in errors or b"CRITICAL" in errors:
            raise RuntimeError(f"{section}: {errors.decode(errors='replace')}")
        print("PASS page startup", section, flush=True)
    else:
        raise RuntimeError(f"{section} exited early: {run.stderr!r}")
