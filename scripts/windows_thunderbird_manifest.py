#!/usr/bin/env python3
"""Validate a Thunderbird backup and emit a private SHA-256 manifest."""
import configparser
import hashlib
import json
import os
import sys
from pathlib import Path

root = Path(sys.argv[1])
if not root.is_absolute() or root.is_symlink() or not root.is_dir():
    sys.exit("Thunderbird source must be an absolute, non-symlink directory")
root = root.resolve()
parser = configparser.ConfigParser(interpolation=None)
if not parser.read(root / "profiles.ini", encoding="utf-8-sig"):
    sys.exit("Missing profiles.ini")
profiles = [s for s in parser.sections() if s.lower().startswith("profile")]
if not profiles:
    sys.exit("No Thunderbird profiles found")
for section in profiles:
    if parser.get(section, "IsRelative", fallback="0") != "1":
        sys.exit("External Thunderbird profiles require separate handling")
    relative = parser.get(section, "Path", fallback="").replace("\\", "/")
    path = (root / relative).resolve()
    if not relative or not path.is_relative_to(root) or not path.is_dir():
        sys.exit("Profile path missing or outside backup")


def fail_walk(error):
    raise error


files = []
for directory, dirs, names in os.walk(root, followlinks=False, onerror=fail_walk):
    for name in dirs + names:
        if (Path(directory) / name).is_symlink():
            sys.exit("Thunderbird backup contains symbolic links")
    for name in names:
        path = Path(directory) / name
        if not path.is_file():
            sys.exit("Thunderbird backup contains a non-regular file")
        relative = path.relative_to(root).as_posix()
        if relative == ".ansible-thunderbird-stage":
            sys.exit("Source contains reserved staging marker")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        files.append({"path": relative, "sha256": digest})
print(json.dumps(files, ensure_ascii=True, separators=(",", ":")))
