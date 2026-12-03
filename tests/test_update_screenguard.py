"""ScreenGuard update generation must coordinate all pins and fail closed."""
import importlib.util
from pathlib import Path
import shutil
import sys

import pytest

SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("update_screenguard", SCRIPTS / "update_screenguard.py")
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


def test_update_coordinates_pins(tmp_path):
    shutil.copytree(SCRIPTS.parent / "roles", tmp_path / "roles")
    digests = {name: str(i) * 64 for i, name in enumerate(updater.ASSETS, 1)}
    updater.update_files(tmp_path, "v9.8.7", digests)
    pins = updater.verifier.read_pins(tmp_path)
    assert [pin[1] for pin in pins[:3]] == ["v9.8.7"] * 3
    assert [pin[3] for pin in pins[:3]] == list(digests.values())


def test_ambiguous_pin_fails_closed():
    with pytest.raises(ValueError):
        updater.replace_once("x: old\nx: old\n", r"^x: old$", "x: new")
