#!/bin/bash
# Run with sudo in a disposable installed VM. No external connectivity needed.
set -euo pipefail
exec unshare --net --mount --propagation private /bin/bash -eu <<'NET'
mount -t tmpfs tmpfs /tmp
printf '192.0.2.1 dual.test\n2001:db8::1 dual.test\n' >/tmp/hosts
mount --bind /tmp/hosts /etc/hosts
ip link set lo up
ip addr add 192.0.2.1/32 dev lo
ip -6 addr add 2001:db8::1/128 dev lo nodad
python3 - <<'PY'
import socket as s
hosts = [row[4][0] for row in s.getaddrinfo('dual.test', 12345, type=s.SOCK_STREAM)]
print('Destination order', hosts)
if hosts != ['2001:db8::1', '192.0.2.1']:
    raise SystemExit('Unexpected address selection')
with s.create_server((hosts[1], 0)) as v4:
    port = v4.getsockname()[1]
    with s.create_server((hosts[0], port), family=s.AF_INET6):
        with s.create_connection(('dual.test', port), timeout=2) as conn:
            if conn.family != s.AF_INET6:
                raise SystemExit('IPv6 failed')
    with s.create_connection(('dual.test', port), timeout=2) as conn:
        if conn.family != s.AF_INET:
            raise SystemExit('IPv4 fallback failed')
print('PASS IPv6 preferred and IPv4 fallback after IPv6 refusal')
PY
NET
