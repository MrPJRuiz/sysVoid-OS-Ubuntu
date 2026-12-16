"""Transfer a bounded list from the live session, then use AccountsService before GDM."""
import grp
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys

QUEUE = Path("/var/lib/sysvoid/first-users")
LIVE = Path("/run/sysvoid-setup/users")
SERVICE = "org.freedesktop.Accounts"


def validate(text):
    names = text.splitlines()
    if len(names) > 12 or len(set(names)) != len(names) or any(
            not re.fullmatch("[a-z][a-z0-9_-]{0,31}", name) for name in names):
        raise ValueError("Invalid additional usernames")
    return names


def stage(source, dest):
    try:
        fd = os.open(source, os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK)
    except FileNotFoundError:
        return
    with os.fdopen(fd, "rb") as stream:
        meta = os.fstat(fd)
        if (not stat.S_ISREG(meta.st_mode) or meta.st_size > 400 or
                meta.st_uid not in (0, 999, 1000) or meta.st_nlink != 1):
            raise ValueError("Invalid setup file")
        names = validate(stream.read(401).decode("ascii"))
    if names:
        dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with dest.open("x") as out:
            out.write("\n".join(names))


def exists(name):
    for lookup in (pwd.getpwnam, grp.getgrnam):
        try:
            lookup(name)
            return True
        except KeyError:
            pass
    return False


def call(path, interface, *args):
    return subprocess.check_output(["/usr/bin/busctl", "--system", "--json=short",
                                    "call", SERVICE, path, interface, *args], text=True)


def create(name):
    if exists(name):
        raise ValueError("Account or group already exists")
    result = call("/org/freedesktop/Accounts", SERVICE, "CreateUser", "ssi", name, name, "0")
    path = json.loads(result)["data"][0]
    if path != "/org/freedesktop/Accounts/User" + str(pwd.getpwnam(name).pw_uid):
        raise ValueError("Unexpected account response")
    # PASSWORD_MODE_SET_AT_LOGIN, never PASSWORD_MODE_NONE.
    call(path, SERVICE + ".User", "SetPasswordMode", "i", "1")


def provision(queue):
    failed = []
    for name in validate(queue.read_text()):
        try:
            create(name)
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
            failed.append(name)
    if failed:
        queue.rename(queue.with_suffix(".failed"))
        sys.exit("Could not complete every account. Review Settings > Users.")
    queue.unlink()


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["stage"]:
        stage(LIVE, Path("/target") / QUEUE.relative_to("/"))
    elif sys.argv[1:] == ["provision"]:
        provision(QUEUE)
