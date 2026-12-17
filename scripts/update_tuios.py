#!/usr/bin/env python3
"""Prepare a verified TUIOS update PR for GitHub Actions to merge."""

import json
import os
from pathlib import Path
import re
import tempfile

from update_screenguard import replace_once, run
import verify_release_pins as verifier

REPO = os.environ.get("SCREENGUARD_UPDATE_REPOSITORY", "lionel-arnaud/ansible-autoconfig")
UPSTREAM = "Gaurav-Gosain/tuios"


def update_files(root, version, digest):
    path = root / "roles/server/defaults/main.yml"
    text = replace_once(path.read_text(), r"^server_tuios_version: \d+\.\d+\.\d+$",
                        f"server_tuios_version: {version}")
    text = replace_once(text, rf"^server_tuios_checksum: sha256:{verifier.DIGEST}$",
                        f"server_tuios_checksum: sha256:{digest}")
    path.write_text(text)


def main():
    token = os.environ.get("RENOVATE_TOKEN")
    if not token:
        raise ValueError("RENOVATE_TOKEN is missing")
    os.environ["GH_TOKEN"] = token
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    os.environ.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "credential.helper",
                       "GIT_CONFIG_VALUE_0": "!gh auth git-credential"})
    release = json.loads(run("gh", "api", f"repos/{UPSTREAM}/releases/latest"))
    tag = release["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag) or release["draft"] or release["prerelease"]:
        raise ValueError("Latest release is not a stable vX.Y.Z tag")
    version = tag[1:]
    asset = f"tuios_{version}_Linux_x86_64.tar.gz"
    matches = [item for item in release["assets"] if item["name"] == asset]
    if len(matches) != 1 or not re.fullmatch(r"sha256:[a-f0-9]{64}", matches[0].get("digest") or ""):
        raise ValueError(f"Missing, duplicate, or invalid digest for {asset}")
    digest = matches[0]["digest"][7:]
    branch = f"automation/tuios-{tag}"
    with tempfile.TemporaryDirectory(prefix="tuios-update-") as directory:
        root = Path(directory)
        run("git", "clone", "--quiet", "--depth=1", "--branch", "main",
            f"https://github.com/{REPO}.git", str(root))
        current = verifier.read_pins(root)[3][1]
        if current == tag:
            print(f"TUIOS already at {tag}")
            return
        if tuple(map(int, version.split("."))) <= tuple(map(int, current.lstrip("v").split("."))):
            raise ValueError(f"Refusing downgrade from {current} to {tag}")
        prs = json.loads(run("gh", "pr", "list", "--repo", REPO, "--state", "open",
                             "--head", branch, "--json", "url"))
        if prs:
            print(f"Update already proposed: {prs[0]['url']}")
            return
        if run("git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}", cwd=root):
            raise ValueError(f"Branch {branch} already exists without an open PR; inspect it manually")
        update_files(root, version, digest)
        verifier.verify([verifier.read_pins(root)[3]])
        run("git", "switch", "-c", branch, cwd=root)
        run("git", "config", "user.name", "TUIOS updater", cwd=root)
        run("git", "config", "user.email", "tuios-updater@users.noreply.github.com", cwd=root)
        run("git", "add", "roles/server/defaults/main.yml", cwd=root)
        run("git", "commit", "-m", f"Update TUIOS to {tag}", cwd=root)
        run("git", "push", "origin", f"HEAD:refs/heads/{branch}", cwd=root)
        url = run("gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", branch,
                  "--title", f"Update TUIOS to {tag}",
                  "--body", "The version and archive checksum were updated together and independently verified against GitHub release metadata and downloaded bytes. GitHub Actions can merge this PR once release-pins passes on this exact commit.", cwd=root)
        print(f"Created {url}", flush=True)
        run("/usr/local/sbin/autoconfig-notify", "TUIOS update ready", "default",
            f"{tag}: {url} — eligible for automerge after release-pins passes.")


if __name__ == "__main__":
    main()
