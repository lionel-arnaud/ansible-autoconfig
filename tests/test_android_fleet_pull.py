"""Verify optional fleet targets and the phone pull's checkout safety."""

import os
from pathlib import Path
import shlex
import subprocess

from jinja2 import Environment
import pytest


@pytest.mark.parametrize(
    ("message", "code", "expected_status", "expected_text"),
    [
        ("ssh: connect to host phone port 22: No route to host", 255, 0, "offline / skipped"),
        ("Permission denied (publickey).", 255, 1, "pull failed"),
        ("FLEET_PULL_STARTED\nConnection to phone closed", 255, 1, "outcome unknown"),
        ("FLEET_PULL_STARTED\nNo route to host", 1, 1, "pull failed"),
        ("", 0, 0, "success"),
    ],
)
def test_optional_fleet_target(tmp_path, message, code, expected_status, expected_text):
    source = Path("files/dotfiles/bash/.bashrc").read_text()
    start = source.index("  fleet-pull() {")
    end = source.index("\n  }\nfi", start) + len("\n  }")
    function = source[start:end]
    config = tmp_path / ".config/autoconfig/fleet-pull.conf"
    config.parent.mkdir(parents=True)
    config.write_text(
        "AUTOCONFIG_FLEET_PULL_LOCAL_NAME=laptop\n"
        "AUTOCONFIG_FLEET_PULL_HOSTS=(phone)\n"
        "AUTOCONFIG_FLEET_PULL_OPTIONAL_HOSTS=(phone)\n"
    )
    script = f"""
{function}
sudo() {{ return 0; }}
ssh() {{ printf '%s\\n' "$FAKE_MESSAGE" >&2; return "$FAKE_CODE"; }}
fleet-pull
"""
    env = os.environ | {"HOME": str(tmp_path), "FAKE_MESSAGE": message, "FAKE_CODE": str(code)}
    result = subprocess.run(["bash", "-c", script], env=env, text=True, capture_output=True)
    assert result.returncode == expected_status, result.stdout + result.stderr
    assert expected_text in result.stdout
    if code == 1:
        assert "     No route to host" in result.stdout
        assert "FLEET_PULL_STARTED" not in result.stdout


def test_phone_pull_refuses_dirty_checkout(tmp_path):
    repo = tmp_path / "checkout"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "untracked").write_text("do not remove")
    env = Environment()
    env.filters["quote"] = shlex.quote
    template = env.from_string(Path("files/android-terminal/fleet-pull.sh.j2").read_text())
    script = template.render(playbook_dir=str(repo), terminal_home=str(tmp_path))
    result = subprocess.run(["bash"], input=script, text=True, capture_output=True)
    assert result.returncode != 0
    assert "local changes" in result.stderr
    assert (repo / "untracked").read_text() == "do not remove"
