"""TUIOS update generation must change only the coordinated pins."""
import importlib.util
from pathlib import Path
import shutil
import sys

import pytest

SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("update_tuios", SCRIPTS / "update_tuios.py")
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


def test_update_coordinates_pins(tmp_path):
    shutil.copytree(SCRIPTS.parent / "roles", tmp_path / "roles")
    updater.update_files(tmp_path, "9.8.7", "a" * 64)
    pin = updater.verifier.read_pins(tmp_path)[3]
    assert pin[1:] == ("v9.8.7", "tuios_9.8.7_Linux_x86_64.tar.gz", "a" * 64)


def test_duplicate_version_fails(tmp_path):
    shutil.copytree(SCRIPTS.parent / "roles", tmp_path / "roles")
    path = tmp_path / "roles/server/defaults/main.yml"
    path.write_text(path.read_text() + "\nserver_tuios_version: 0.1.0\n")
    with pytest.raises(ValueError):
        updater.update_files(tmp_path, "9.8.7", "a" * 64)
