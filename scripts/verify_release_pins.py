#!/usr/bin/env python3
"""Verify pinned release assets against GitHub metadata and downloaded bytes."""

import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = r"v?\d+\.\d+\.\d+(?:[-.][A-Za-z0-9.-]+)?"
DIGEST = r"[a-f0-9]{64}"


def one(pattern, text, description):
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {description}, found {len(matches)}")
    return matches[0]


def read_pins(root):
    server = (root / "roles/server/defaults/main.yml").read_text()
    kids = (root / "roles/kids/defaults/main.yml").read_text()
    server_tasks = (root / "roles/server/tasks/screenguard.yml").read_text()
    kids_tasks = (root / "roles/kids/tasks/screenguard.yml").read_text()
    tuios_tasks = (root / "roles/server/tasks/tuios.yml").read_text()

    def require_literal(text, literal, description):
        if text.count(literal) != 1:
            raise ValueError(f"Unexpected {description}; update the validator first")

    for text, literal, description in (
        (server, 'screenguard_release_base_url: "https://github.com/adambie/screenguard/releases/download/{{ screenguard_version }}"', "server release URL"),
        (kids, 'kids_screenguard_release_base_url: "https://github.com/adambie/screenguard/releases/download/{{ kids_screenguard_version }}"', "agent release URL"),
        (server_tasks, 'url: "{{ screenguard_release_base_url }}/screenguard-server-{{ screenguard_arch }}"', "server asset URL"),
        (server_tasks, 'url: "{{ screenguard_release_base_url }}/screenguard-webui.tar.gz"', "web UI asset URL"),
        (kids_tasks, 'url: "{{ kids_screenguard_release_base_url }}/screenguard-agent-{{ kids_screenguard_arch }}"', "agent asset URL"),
        (server, 'server_tuios_archive: "tuios_{{ server_tuios_version }}_Linux_{{ server_tuios_arch }}.tar.gz"', "TUIOS archive"),
        (server, 'https://github.com/Gaurav-Gosain/tuios/releases/download/v{{ server_tuios_version }}/{{ server_tuios_archive }}', "TUIOS release URL"),
        (tuios_tasks, 'url: "{{ server_tuios_url }}"', "TUIOS asset URL"),
        (tuios_tasks, 'checksum: "{{ server_tuios_checksum }}"', "TUIOS checksum reference"),
    ):
        require_literal(text, literal, description)

    def value(text, name, pattern):
        return one(rf"^{name}:\s*({pattern})\s*$", text, name)

    version = value(server, "screenguard_version", VERSION)
    kids_version = value(kids, "kids_screenguard_version", VERSION)
    if version != kids_version:
        raise ValueError("ScreenGuard agent and server versions differ")
    for text, key in ((server, "screenguard_arch"), (kids, "kids_screenguard_arch"),
                      (server, "server_tuios_arch")):
        if value(text, key, r"[A-Za-z0-9_]+") != "x86_64":
            raise ValueError(f"Unsupported {key}: add its asset mapping before changing it")

    def task_digest(text, task):
        block = one(rf"(?ms)^- name: {re.escape(task)}\n(.*?)(?=^- name: |\Z)",
                    text, task)
        return one(rf"^\s+checksum: sha256:({DIGEST})\s*$", block, task + " checksum")

    tuios_version = value(server, "server_tuios_version", r"\d+\.\d+\.\d+")
    return [
        ("adambie/screenguard", version, "screenguard-server-x86_64",
         task_digest(server_tasks, "Install pinned ScreenGuard server binary")),
        ("adambie/screenguard", version, "screenguard-webui.tar.gz",
         task_digest(server_tasks, "Download pinned ScreenGuard web UI archive")),
        ("adambie/screenguard", version, "screenguard-agent-x86_64",
         task_digest(kids_tasks, "Install pinned ScreenGuard agent binary")),
        ("Gaurav-Gosain/tuios", "v" + tuios_version,
         f"tuios_{tuios_version}_Linux_x86_64.tar.gz",
         value(server, "server_tuios_checksum", rf"sha256:{DIGEST}").removeprefix("sha256:")),
    ]


def open_url(url, *, api=False):
    headers = {"User-Agent": "ansible-autoconfig-release-pin-validator"}
    if api:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
    return urlopen(Request(url, headers=headers), timeout=60)


def verify(pins):
    releases = {}
    for repo, version, asset_name, expected in pins:
        key = (repo, version)
        if key not in releases:
            url = f"https://api.github.com/repos/{repo}/releases/tags/{quote(version, safe='')}"
            with open_url(url, api=True) as response:
                release = json.load(response)
            if release.get("tag_name") != version:
                raise ValueError(f"{repo}: release tag did not match {version}")
            releases[key] = release
        assets = [asset for asset in releases[key].get("assets", [])
                  if asset.get("name") == asset_name]
        if len(assets) != 1:
            raise ValueError(f"{repo} {version}: expected exactly one {asset_name}")
        asset = assets[0]
        if asset.get("digest") != "sha256:" + expected:
            raise ValueError(f"{repo} {version}: metadata digest mismatch for {asset_name}")
        # Construct the URL ourselves: do not trust an arbitrary URL in metadata.
        url = (f"https://github.com/{repo}/releases/download/"
               f"{quote(version, safe='')}/{quote(asset_name, safe='')}")
        digest = hashlib.sha256()
        with open_url(url) as response:
            for chunk in iter(lambda: response.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"{repo} {version}: downloaded digest mismatch for {asset_name}")
        print(f"Verified {repo} {version} {asset_name}")


def main():
    try:
        verify(read_pins(ROOT))
    except Exception as exc:
        print(f"Release pin validation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
