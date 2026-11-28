"""Exercise interrupted systemctl waits without starting real services."""

import os
from pathlib import Path
import subprocess

import pytest
from jinja2 import Template


@pytest.mark.parametrize(
    ("before", "before_state", "snapshot", "expected"),
    [
        ("old", "inactive", "InvocationID=new\nActiveState=inactive\nResult=success", 0),
        ("old", "inactive", "InvocationID=new\nActiveState=failed\nResult=exit-code", 1),
        ("running", "activating", "InvocationID=running\nActiveState=inactive\nResult=success", 0),
        ("old", "inactive", "InvocationID=old\nActiveState=inactive\nResult=success", 75),
    ],
)
def test_interrupted_wait(tmp_path, before, before_state, snapshot, expected):
    source = Path("roles/base/templates/autoconfig-fleet-trigger.sh.j2").read_text()
    script = Template(source).render(autoconfig_timer_name="autoconfig-pull")
    script = script.replace("/usr/bin/systemctl", str(tmp_path / "systemctl"))
    script = script.replace("/usr/bin/sudo", str(tmp_path / "sudo"))
    script = script.replace("attempt < 720", "attempt < 1")
    script = script.replace("sleep 5", "true")
    trigger = tmp_path / "trigger"
    trigger.write_text(script)
    systemctl = tmp_path / "systemctl"
    systemctl.write_text(
        '#!/bin/bash\n'
        'if [[ "$1" == start ]]; then\n'
        '  echo "D-Bus connection terminated while waiting for jobs." >&2; exit 1\n'
        'fi\n'
        'case "$*" in\n'
        '  *"-p InvocationID --value"*) printf "%s\\n" "$BEFORE";;\n'
        '  *"-p ActiveState --value"*) printf "%s\\n" "$BEFORE_STATE";;\n'
        '  *) printf "%s\\n" "$SNAPSHOT";;\n'
        'esac\n'
    )
    systemctl.chmod(0o755)
    sudo = tmp_path / "sudo"
    sudo.write_text('#!/bin/bash\nshift\nexec "$@"\n')
    sudo.chmod(0o755)
    env = os.environ | {
        "SSH_ORIGINAL_COMMAND": "start",
        "BEFORE": before,
        "BEFORE_STATE": before_state,
        "SNAPSHOT": snapshot,
    }
    result = subprocess.run(["bash", str(trigger)], env=env, capture_output=True)
    assert result.returncode == expected, result.stderr.decode()
