# Build 51 performance changes

## Fresh installations

The image builder already removes 36 superseded NVIDIA 580 and 615 packages
from the installer repository. It preserves the supported 620 open driver
selection, Mesa, firmware, Wi-Fi support and the previous bootable kernel.
The previous kernel and its modules support the one-time recovery boot.

After the offline software transactions, the installer simulates a narrow
APT purge. It proceeds only if the complete removal list matches the
requested packages. No general autoremove runs. Existing installations
are unchanged by the new installer hook.

- Header and tool packages for the original 7.3.0-9 kernel are eligible
  only if a later matching 7.3.0 kernel, modules and headers are installed
  and no versioned DKMS tree is detected.
- The optional printer drivers c2esp, foo2zjs and its common data, m2300w,
  min12xxw, pxljr, sag-gdi and splix are omitted from the installed system.
  Install the relevant printer-driver package if an older device needs it.
- CUPS, driverless IPP, HP support and the desktop metapackage remain.
  Automatic queue creation through cups-browsed is removed. Add a printer
  in Settings or reinstall cups-browsed for networks that require it.

## Background work

Scheduled APT work and GNOME file indexing use lower CPU and disk priorities.
The services still run. Actual resource allocation depends on contention and
the active kernel scheduler. Windows shortcut refresh skips desktop discovery
when no profiles exist and no longer loads the Windows launcher at login.

Live wallpaper remains enabled. The steam renderer reuses the edges of
each plume and precomputes fixed wave samples. The animation still targets
60 redraws per second and suspends when completely covered. Weather,
time-based scenes and adaptive colors remain available.

## Measurements

On a disposable VM with the previous build installed, the cleanup removed
13 packages totaling 137,963 KiB of declared installed size. APT estimated
141 MB freed. The cups-browsed service accounted for 18,472,960 bytes in
the baseline session. This is a service measurement, not total RAM saved.
The VM rebooted with both kernels available. Package audit and dependency
checks passed, CUPS was active and desktop animation was visible.

A GJS/Cairo comparison of 12 sampled frames found identical PNGs. The
steam code called sine or cosine 8 times per redraw per mug, down from 444.
This measures arithmetic work only. Test frame timing, temperatures and
game performance on the target GPU before making performance claims.
