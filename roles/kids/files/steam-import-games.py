#!/usr/bin/env python3
"""Add shared games to the children's offline Steam libraries on the HP."""

import argparse
import os
import pwd
import re
import shutil
import struct
import subprocess
import tempfile
import urllib.request
import zlib
from pathlib import Path

import vdf

GAMES = (
    ("LEGO Party!", "lego-party/LEGO Party.exe", "1969370",
     "bdd135d96ca368b1e1cb4f221052adcd0cfbff61/header.jpg",
     "c63c47363a0624867ba5ffcea865b449911b5cad/library_600x900.jpg",
     "library_hero.jpg", "7aebc91aeb62a72f12b7f77a5909a6269e36ecd1/logo.png"),
    ("Nickelodeon All-Star Brawl 2", "all-star-brawl-2/Nickelodeon All-Star Brawl 2.exe",
     "2017080", "header.jpg", "library_600x900.jpg", "library_hero.jpg", "logo.png"),
    ("Rivals of Aether II", "rivals-2/Rivals2.exe",
     "2217000", "header.jpg", "library_600x900.jpg", "library_hero.jpg", "logo.png"),
)
USERS = (("oscar", "1915080166"), ("romy", "1914919299"))
ROOT = Path("/opt/kidsbook-games/imported")
PARENT_GAME = (
    "Platypus Reclayed", "../platypus/Platypus.Reclayed.Build.21240085/Platypus.exe",
    "2912430", "header.jpg", "library_600x900.jpg", "library_hero.jpg", "logo.png",
)


def save(path, content, uid, gid):
    if path.exists() and path.read_bytes() == content:
        return False
    if path.exists():
        backup = path.with_name(path.name + ".before-imported-games")
        if not backup.exists():
            shutil.copy2(path, backup)
    fd, temporary = tempfile.mkstemp(prefix=".steam-import-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        os.chown(temporary, uid, gid)
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", action="store_true", help="Configure only daddy's test session")
    args = parser.parse_args()
    users = (("daddy", "72638278"),) if args.parent else USERS
    games = GAMES + (PARENT_GAME,) if args.parent else GAMES
    for user, _ in users:
        uid = pwd.getpwnam(user).pw_uid
        if subprocess.run(["pgrep", "-u", str(uid), "-x", "steam"],
                          stdout=subprocess.DEVNULL, check=False).returncode == 0:
            raise SystemExit(f"Close Steam for {user} before importing games")
    for _, exe, *_ in games:
        if not (ROOT / exe).is_file():
            raise SystemExit(f"Missing game: {ROOT / exe}")

    changed = False
    for user, account in users:
        person = pwd.getpwnam(user)
        root = Path(person.pw_dir) / ".steam/debian-installation"
        shortcuts_path = root / "userdata" / account / "config/shortcuts.vdf"
        config_path = root / "config/config.vdf"
        with shortcuts_path.open("rb") as stream:
            shortcuts = vdf.binary_load(stream)
        entries = shortcuts["shortcuts"]
        config = config_path.read_text()
        # Validate Steam's text format without rewriting unrelated settings.
        parsed = vdf.loads(config)
        mapping = parsed["InstallConfigStore"]["Software"]["Valve"]["Steam"]["CompatToolMapping"]
        marker = re.search(r'("CompatToolMapping"\s*\{)', config)
        if not marker:
            raise SystemExit(f"Missing compatibility mapping in {config_path}")
        additions = []
        artwork = []
        desktop_entries = []
        for name, relative, store_id, *images in games:
            executable = (ROOT / relative).resolve()
            quoted = f'"{executable}"'
            appid = zlib.crc32((quoted + name).encode()) | 0x80000000
            signed = struct.unpack("<i", struct.pack("<I", appid))[0]
            matching = [entry for entry in entries.values() if entry.get("AppName") == name]
            if matching:
                entry = matching[0]
                if len(matching) != 1 or entry.get("Exe") != quoted:
                    raise SystemExit(f"Conflicting existing shortcut for {user}: {name}")
                appid = entry["appid"] & 0xFFFFFFFF
            else:
                if any((e.get("appid", 0) & 0xFFFFFFFF) == appid for e in entries.values()):
                    raise SystemExit(f"Shortcut ID collision for {user}: {name}")
                index = str(max((int(k) for k in entries), default=-1) + 1)
                entries[index] = {
                    "appid": signed, "AppName": name, "Exe": quoted,
                    "StartDir": str(executable.parent) + "/", "icon": "",
                    "ShortcutPath": "", "LaunchOptions": "", "IsHidden": 0,
                    "AllowDesktopConfig": 1, "AllowOverlay": 1, "OpenVR": 0,
                    "Devkit": 0, "DevkitGameID": "", "DevkitOverrideAppID": 0,
                    "LastPlayTime": 0, "FlatpakAppID": "", "sortas": "", "tags": {},
                }
            if str(appid) not in mapping:
                additions.append(f'\n\t\t\t\t\t"{appid}"\n\t\t\t\t\t{{\n'
                                 '\t\t\t\t\t\t"name"\t\t"proton_experimental"\n'
                                 '\t\t\t\t\t\t"config"\t\t""\n'
                                 '\t\t\t\t\t\t"priority"\t\t"250"\n\t\t\t\t\t}')
            for suffix, image in zip((".jpg", "p.jpg", "_hero.jpg", "_logo.png"), images):
                artwork.append((appid, suffix, store_id, image))
            if args.parent:
                desktop_entries.append((name, appid))
            print(f"{user}: {name}: shortcut {appid}")
        if additions:
            config = config[:marker.end()] + "".join(additions) + config[marker.end():]
            vdf.loads(config)
        changed |= save(shortcuts_path, vdf.binary_dumps(shortcuts), person.pw_uid, person.pw_gid)
        changed |= save(config_path, config.encode(), person.pw_uid, person.pw_gid)
        grid = shortcuts_path.parent / "grid"
        grid.mkdir(exist_ok=True)
        for appid, suffix, store_id, image in artwork:
            target = grid / f"{appid}{suffix}"
            if target.exists():
                continue
            url = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{store_id}/{image}"
            with urllib.request.urlopen(url, timeout=30) as response:
                content = response.read()
                if not response.headers.get_content_type().startswith("image/"):
                    raise SystemExit(f"Invalid artwork response: {url}")
            changed |= save(target, content, person.pw_uid, person.pw_gid)
        if args.parent:
            desktop = Path(person.pw_dir) / "Desktop"
            if not desktop.is_dir():
                raise SystemExit(f"Desktop directory missing: {desktop}")
            for name, appid in desktop_entries:
                path = desktop / f"{name}.desktop"
                gameid = (appid << 32) | 0x02000000
                content = (f"[Desktop Entry]\nType=Application\nName={name}\n"
                           f"Exec=steam steam://rungameid/{gameid}\n"
                           f"Icon={grid / (str(appid) + 'p.jpg')}\n"
                           "Terminal=false\nCategories=Game;\n").encode()
                if path.exists() and path.read_bytes() != content:
                    raise SystemExit(f"Refusing to overwrite desktop shortcut: {path}")
                changed |= save(path, content, person.pw_uid, person.pw_gid)
                if path.stat().st_mode & 0o777 != 0o755:
                    path.chmod(0o755)
                    changed = True
    print("changed" if changed else "unchanged")


if __name__ == "__main__":
    main()
