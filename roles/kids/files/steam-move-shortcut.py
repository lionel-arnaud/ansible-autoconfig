#!/usr/bin/env python3
"""Move one offline Steam shortcut without changing its ID or Proton prefix."""

import argparse
import os
import pwd
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import vdf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("user")
    parser.add_argument("account")
    parser.add_argument("appid", type=int)
    parser.add_argument("old_exe")
    parser.add_argument("new_exe")
    args = parser.parse_args()
    person = pwd.getpwnam(args.user)
    if subprocess.run(["pgrep", "-u", str(person.pw_uid), "-x", "steam"],
                      stdout=subprocess.DEVNULL, check=False).returncode == 0:
        raise SystemExit(f"Close Steam for {args.user} first")
    target = Path(args.new_exe)
    if not target.is_file():
        raise SystemExit(f"Missing target: {target}")
    path = (Path(person.pw_dir) / ".steam/debian-installation/userdata" /
            args.account / "config/shortcuts.vdf")
    original = path.read_bytes()
    data = vdf.binary_loads(original)
    matches = [e for e in data["shortcuts"].values()
               if e.get("appid", 0) & 0xFFFFFFFF == args.appid]
    if len(matches) != 1:
        raise SystemExit("Expected exactly one matching shortcut ID")
    entry = matches[0]
    new = f'"{target}"'
    if entry.get("Exe") == new and entry.get("StartDir") == str(target.parent) + "/":
        print("unchanged")
        return
    if entry.get("Exe") != f'"{args.old_exe}"':
        raise SystemExit("Unexpected existing executable; refusing to overwrite")
    entry["Exe"] = new
    entry["StartDir"] = str(target.parent) + "/"
    content = vdf.binary_dumps(data)
    vdf.binary_loads(content)
    backup = path.with_name(path.name + ".before-move-" +
                            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    shutil.copy2(path, backup)
    os.chown(backup, person.pw_uid, person.pw_gid)
    fd, temporary = tempfile.mkstemp(prefix=".steam-move-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        os.chown(temporary, person.pw_uid, person.pw_gid)
        os.chmod(temporary, path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print(f"backup: {backup}")
    print("changed")


if __name__ == "__main__":
    main()
