# Upstream baseline

Ubuntu 26.10 Desktop (amd64), released 2026-10-15, is selected as requested.
This interim release has standard support until July 2027, so the project
must plan an upstream release upgrade before end of life.

This is an independent downstream distribution engineering repository,
not a GitHub fork of a monolithic Ubuntu repository. Ubuntu is assembled
from many independently licensed source packages. The locked official
installation image is the unmodified binary baseline; no Ubuntu packages,
kernel, bootloader, installer, services or desktop are changed at this stage.

## Obtain the baseline

On a Linux development machine with Python 3.11+, curl and GnuPG:

    python3 scripts/fetch-upstream.py --metadata-only
    python3 scripts/fetch-upstream.py

The first command checks Canonical's signed checksum manifest against the
locked digest; the second additionally verifies the actual ISO bytes.
The ISO is stored locally under downloads/, not in Git. Successful metadata
verification alone does not establish that the ISO has been downloaded.

## References

- https://releases.ubuntu.com/26.10/
- https://releases.ubuntu.com/26.10/SHA256SUMS
- https://documentation.ubuntu.com/security/software-integrity/image-verification/
- https://documentation.ubuntu.com/release-notes/26.10/
- https://archive.ubuntu.com/ubuntu/
- https://launchpad.net/ubuntu
- https://ubuntu.com/about/release-cycle
- https://ubuntu.com/legal/intellectual-property-policy

Before redistributing a derivative, review each package license and source
availability obligations, Canonical's trademark policy, and any separate
firmware/driver terms. The Ubuntu name here describes upstream provenance;
the project is independent and is not endorsed by Canonical. No Ubuntu
branding or binary redistribution is authorized by this repository.
Original sysVoid native development remains in its separate repository.
