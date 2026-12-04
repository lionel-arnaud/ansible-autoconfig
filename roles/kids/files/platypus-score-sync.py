#!/usr/bin/env python3
"""Merge Platypus high scores between local accounts, never entire saves."""

import fcntl
import json
import os
import pwd
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

USERS = ("daddy", "oscar", "romy")
SHARED = Path("/opt/kidsbook-games/scoreboards")
PATTERN = ("*/pfx/drive_c/users/steamuser/AppData/LocalLow/Claymatic Games/"
           "Platypus Reclayed/Store/*/Cloud/profile_*.json")
MAX_BYTES = 5 * 1024 * 1024


def read_json(path):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"Too large: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def records(value):
    if not value:
        return []
    data = json.loads(value) if isinstance(value, str) else value
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError("HighScores is not a list of records")
    for item in data:
        if not isinstance(item.get("score"), (int, float)) or not isinstance(item.get("name"), str):
            raise ValueError("Invalid high score record")
    return data


def merge(groups):
    result = {}
    for group in groups:
        for item in records(group):
            key = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            result[key] = item
    return [result[key] for key in sorted(result, key=lambda k: (result[k].get("timestamp", 0), k))]


def atomic(path, content, mode):
    fd, temp = tempfile.mkstemp(prefix=".score-sync-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def game_running():
    uid = os.getuid()
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            if proc.stat().st_uid == uid and b"platypus.exe" in (proc / "cmdline").read_bytes().lower():
                return True
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return False


def sync(home, username, shared):
    state_dir = home / ".local/state/kidsbook-platypus-sync"
    state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    state_path = state_dir / "state.json"
    if state_path.exists():
        read_json(state_path)
    with (state_dir / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another sync is running")
            return
        if game_running():
            print("Platypus is running; retry later")
            return
        base = home / ".steam/debian-installation/steamapps/compatdata"
        profiles = []
        groups = []
        for path in sorted(base.glob(PATTERN)):
            doc = read_json(path)
            score = doc.get("stringValues", {}).get("HighScores", "")
            parsed = records(score)
            if parsed or path.name == "profile_0.json":
                profiles.append((path, doc, path.read_bytes()))
                groups.append(parsed)
        if not profiles:
            print("No Platypus profiles found")
            return
        for user in USERS:
            snapshot = shared / user / "scores.json"
            if snapshot.is_file():
                groups.append(records(read_json(snapshot)))
        merged = merge(groups)
        serialized = json.dumps(merged, ensure_ascii=False, separators=(",", ":"))
        if len(serialized.encode("utf-8")) > MAX_BYTES:
            raise ValueError("Merged scoreboard is too large")
        if game_running():
            print("Platypus started during sync; retry later")
            return
        changed = 0
        for path, doc, original in profiles:
            if records(doc.get("stringValues", {}).get("HighScores", "")) == merged:
                continue
            if path.read_bytes() != original or game_running():
                raise RuntimeError(f"Game or profile changed during sync: {path}")
            backup = state_dir / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                                  + "-" + path.relative_to(base).parts[0] + "-"
                                  + path.parent.parent.name + "-" + path.name)
            shutil.copy2(path, backup)
            doc.setdefault("stringValues", {})["HighScores"] = serialized
            atomic(path, json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                   path.stat().st_mode & 0o777)
            changed += 1
        snapshot = shared / username / "scores.json"
        if not snapshot.exists() or records(read_json(snapshot)) != merged:
            atomic(snapshot, serialized, 0o640)
            changed += 1
        if changed:
            atomic(state_path, json.dumps({"updated": datetime.now(timezone.utc).isoformat(),
                                         "scores": len(merged), "profiles": len(profiles)}), 0o600)
        print(f"{len(merged)} scores, {len(profiles)} profiles, {changed} updates")


def main():
    username = pwd.getpwuid(os.getuid()).pw_name
    if username not in USERS:
        raise SystemExit("This account is not configured for the family scoreboard")
    sync(Path.home(), username, SHARED)


if __name__ == "__main__":
    main()
