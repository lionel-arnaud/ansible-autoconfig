#!/usr/bin/env python3
"""Remove known old Intel GPU fallbacks from offline Steam configuration."""

import glob
import os
import pwd
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def update(path, transform):
    original = path.read_bytes()
    result = transform(original)
    if result == original:
        return False
    backup = path.with_name(path.name + ".before-hp-graphics")
    if not backup.exists():
        shutil.copy2(path, backup)
    metadata = path.stat()
    os.chown(backup, metadata.st_uid, metadata.st_gid)
    fd, temp = tempfile.mkstemp(prefix=".steam-hp-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(result)
            stream.flush()
            os.fsync(stream.fileno())
        os.chown(temp, metadata.st_uid, metadata.st_gid)
        os.chmod(temp, metadata.st_mode & 0o777)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    print(f"changed {path}; backup {backup}")
    return True


def shortcuts(data):
    for value in (b"PROTON_USE_WINED3D=1 %command% --rendering-driver opengl3",
                  b"PROTON_USE_WINED3D=1 %command%"):
        data = data.replace(b"\x01LaunchOptions\x00" + value + b"\x00",
                            b"\x01LaunchOptions\x00\x00")
    return data


def localconfig(data):
    data = re.sub(
        rb'(STEAM_COMPAT_LIBRARY_PATHS=/home/(?:oscar|romy)/\.steam/debian-installation/steamapps) PROTON_USE_WINED3D=1 %command%',
        rb'\1 %command%', data)
    return re.sub(
        rb'("LaunchOptions"\s*")PROTON_USE_WINED3D=1 %command%(")',
        rb'\1\2', data)


def compat(data):
    pattern = rb'("(?:534550|3332188988)"\s*\{[^{}]*?"config"\s*")wined3d(")'
    return re.sub(pattern, rb'\1\2', data)


def main():
    changed = False
    for name in ("oscar", "romy"):
        user = pwd.getpwnam(name)
        if subprocess.run(["pgrep", "-u", str(user.pw_uid), "-x", "steam"],
                          stdout=subprocess.DEVNULL, check=False).returncode == 0:
            raise SystemExit(f"Steam is running for {name}; close it first.")
    for name in ("oscar", "romy"):
        root = Path("/home") / name / ".steam/debian-installation"
        config = root / "config/config.vdf"
        if config.is_file():
            changed |= update(config, compat)
        for path in glob.glob(str(root / "userdata/*/config/shortcuts.vdf")):
            changed |= update(Path(path), shortcuts)
        for path in glob.glob(str(root / "userdata/*/config/localconfig.vdf")):
            changed |= update(Path(path), localconfig)
    print("changed" if changed else "unchanged")


if __name__ == "__main__":
    main()
