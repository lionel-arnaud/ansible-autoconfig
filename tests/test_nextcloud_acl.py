"""Exercise the actual non-recursive Ansible ACL tasks on a disposable tree."""
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest
import yaml


ROOT = Path(__file__).parents[1]


@pytest.mark.skipif(
    not all(shutil.which(x) for x in ("ansible-playbook", "getfacl", "setfacl")),
    reason="Ansible and POSIX ACL utilities required",
)
def test_mount_root_acl_inherits_without_touching_existing_tree(tmp_path):
    root = tmp_path / "mount"
    protected = root / "protected"
    existing = root / "existing"
    protected.mkdir(parents=True)
    existing.mkdir()
    secret = protected / "secret"
    secret.write_text("protected")
    old = existing / "old"
    old.write_text("existing")

    def acl(path):
        return subprocess.check_output(["getfacl", "-cp", str(path)], text=True)

    before_secret = acl(secret)
    before_existing = acl(old)
    subprocess.run(["setfacl", "-m", f"u:{os.getuid()}:rwx,d:u:{os.getuid()}:rwx",
                    str(protected)], check=True)
    tasks = yaml.safe_load((ROOT / "roles/server/tasks/nextcloud.yml").read_text())
    names = {
        "Allow Nextcloud to access external mount root",
        "Allow new external mount root contents to inherit Nextcloud access",
        "Let Nextcloud write at the top level of each external mount",
        "Check which protected external paths currently exist",
        "Keep only existing protected external paths for ACL cleanup",
        "Remove Nextcloud ACL access from protected external path roots",
        "Remove inherited Nextcloud ACL access from protected external path roots",
    }
    selected = [task for task in tasks if task.get("name") in names]
    assert len(selected) == 7
    assert not any(task.get("ansible.posix.acl", {}).get("recursive", False)
                   for task in selected)
    playbook = tmp_path / "play.json"
    playbook.write_text(json.dumps([{
        "hosts": "localhost", "connection": "local", "gather_facts": False,
        "vars": {"nextcloud_external_mounts": [{"path": str(root)}],
                 "nextcloud_external_mount_acl_user": str(os.getuid()),
                 "nextcloud_external_mount_acl_excludes": [str(protected)]},
        "tasks": selected,
    }]))
    config = tmp_path / "ansible.cfg"
    config.write_text("[defaults]\n")
    env = dict(os.environ, ANSIBLE_LOCAL_TEMP=str(tmp_path / "ansible-tmp"),
               ANSIBLE_NOCOLOR="1", ANSIBLE_CONFIG=str(config))
    command = ["ansible-playbook", "-i", "localhost,", str(playbook)]
    subprocess.run(command, env=env, check=True, capture_output=True, text=True)
    assert acl(secret) == before_secret
    assert acl(old) == before_existing
    assert f"user:{os.getuid()}:" not in subprocess.check_output(
        ["getfacl", "-ncp", str(protected)], text=True)
    assert f"default:user:{os.getuid()}:" not in subprocess.check_output(
        ["getfacl", "-ncp", str(protected)], text=True)
    created = root / "created"
    created.write_text("new")
    assert f"user:{os.getuid()}:" in acl(created) or f"user:{os.environ['USER']}:" in acl(created)
    child = existing / "new"
    child.write_text("new in old directory")
    assert f"user:{os.getuid()}:" not in subprocess.check_output(
        ["getfacl", "-ncp", str(child)], text=True)
    copied = root / "copied"
    shutil.copy2(old, copied)
    copied_acl = subprocess.check_output(["getfacl", "-ncp", str(copied)], text=True)
    assert f"user:{os.getuid()}:rwx\t#effective:r--" in copied_acl
    second = subprocess.run(command, env=env, check=True, capture_output=True, text=True)
    assert "changed=0" in second.stdout
