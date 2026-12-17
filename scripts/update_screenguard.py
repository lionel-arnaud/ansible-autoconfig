#!/usr/bin/env python3
"""Prepare a verified ScreenGuard update PR for GitHub Actions to merge."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import verify_release_pins as verifier

REPO = os.environ.get("SCREENGUARD_UPDATE_REPOSITORY", "lionel-arnaud/ansible-autoconfig")
UPSTREAM = "adambie/screenguard"
ASSETS = ("screenguard-server-x86_64", "screenguard-webui.tar.gz",
          "screenguard-agent-x86_64")


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE).stdout.strip()


def replace_once(text, pattern, replacement):
    result, count = re.subn(pattern, replacement, text, count=0, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected exactly one match for {pattern}, found {count}")
    return result


def update_files(root, version, digests):
    files = [
        ("roles/server/defaults/main.yml", "screenguard_version"),
        ("roles/kids/defaults/main.yml", "kids_screenguard_version"),
    ]
    for filename, variable in files:
        path = root / filename
        path.write_text(replace_once(path.read_text(),
                                     rf"^{variable}: {verifier.VERSION}$",
                                     f"{variable}: {version}"))
    for filename, task, asset in (
        ("roles/server/tasks/screenguard.yml", "Install pinned ScreenGuard server binary", ASSETS[0]),
        ("roles/server/tasks/screenguard.yml", "Download pinned ScreenGuard web UI archive", ASSETS[1]),
        ("roles/kids/tasks/screenguard.yml", "Install pinned ScreenGuard agent binary", ASSETS[2]),
    ):
        path = root / filename
        text = path.read_text()
        pattern = rf"(?ms)(^- name: {re.escape(task)}\n.*?^\s+checksum: sha256:){verifier.DIGEST}(\s*$)"
        path.write_text(replace_once(text, pattern, rf"\g<1>{digests[asset]}\g<2>"))


def main():
    token = os.environ.get("RENOVATE_TOKEN")
    if not token:
        raise ValueError("RENOVATE_TOKEN is missing")
    os.environ["GH_TOKEN"] = token
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    # git asks gh for credentials; the token never appears in a command argument or URL.
    os.environ.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "credential.helper",
                       "GIT_CONFIG_VALUE_0": "!gh auth git-credential"})
    release = json.loads(run("gh", "api", f"repos/{UPSTREAM}/releases/latest"))
    version = release["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version) or release["draft"] or release["prerelease"]:
        raise ValueError("Latest release is not a stable vX.Y.Z tag")
    digests = {}
    for name in ASSETS:
        found = [a for a in release["assets"] if a["name"] == name]
        if len(found) != 1 or not re.fullmatch(r"sha256:[a-f0-9]{64}", found[0].get("digest") or ""):
            raise ValueError(f"Missing, duplicate, or invalid digest for {name}")
        digests[name] = found[0]["digest"][7:]
    branch = f"automation/screenguard-{version}"
    with tempfile.TemporaryDirectory(prefix="screenguard-update-") as directory:
        root = Path(directory)
        run("git", "clone", "--quiet", "--depth=1", "--branch", "main",
            f"https://github.com/{REPO}.git", str(root))
        current = verifier.read_pins(root)[0][1]
        if current == version:
            print(f"ScreenGuard already at {version}")
            return
        if tuple(map(int, version[1:].split("."))) <= tuple(map(int, current.lstrip("v").split("."))):
            raise ValueError(f"Refusing downgrade from {current} to {version}")
        prs = json.loads(run("gh", "pr", "list", "--repo", REPO, "--state", "open",
                             "--head", branch, "--json", "url"))
        if prs:
            print(f"Update already proposed: {prs[0]['url']}")
            return
        if run("git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}", cwd=root):
            raise ValueError(f"Branch {branch} already exists without an open PR; inspect it manually")
        update_files(root, version, digests)
        pins = verifier.read_pins(root)
        verifier.verify(pins[:3])
        run("git", "switch", "-c", branch, cwd=root)
        run("git", "config", "user.name", "ScreenGuard updater", cwd=root)
        run("git", "config", "user.email", "screenguard-updater@users.noreply.github.com", cwd=root)
        run("git", "add", "roles/server/defaults/main.yml", "roles/kids/defaults/main.yml",
            "roles/server/tasks/screenguard.yml", "roles/kids/tasks/screenguard.yml", cwd=root)
        run("git", "commit", "-m", f"Update ScreenGuard to {version}", cwd=root)
        # Never force push or replace an existing branch.
        run("git", "push", "origin", f"HEAD:refs/heads/{branch}", cwd=root)
        url = run("gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", branch,
                  "--title", f"Update ScreenGuard to {version}",
                  "--body", "Server, agent and web UI pins were updated together and independently verified against GitHub release metadata and downloaded bytes. GitHub Actions can merge this PR once release-pins passes on this exact commit.", cwd=root)
        print(f"Created {url}", flush=True)
        run("/usr/local/sbin/autoconfig-notify", "ScreenGuard update ready", "default",
            f"{version}: {url} — eligible for automerge after release-pins passes.")


if __name__ == "__main__":
    main()
