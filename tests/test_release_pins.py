"""Tests for the fail-closed release pin validator; no network access."""

import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil

import pytest


spec = importlib.util.spec_from_file_location(
    "verify_release_pins", Path(__file__).parents[1] / "scripts/verify_release_pins.py"
)
pins = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pins)


def test_current_pins_parse_and_are_coordinated():
    result = pins.read_pins(pins.ROOT)
    assert len(result) == 4
    assert len({entry[1] for entry in result[:3]}) == 1


@pytest.mark.parametrize("case", ["metadata", "bytes", "missing", "duplicate", "tag"])
def test_verification_fails_closed(monkeypatch, case):
    content = b"real binary"
    digest = hashlib.sha256(content).hexdigest()
    asset = {"name": "binary", "digest": "sha256:" + digest}
    release = {"tag_name": "v1.0.0", "assets": [asset]}
    if case == "metadata":
        asset["digest"] = "sha256:" + "0" * 64
    elif case == "missing":
        release["assets"] = []
    elif case == "duplicate":
        release["assets"].append(asset)
    elif case == "tag":
        release["tag_name"] = "v2.0.0"

    def fake_open(url, *, api=False):
        if api:
            return io.BytesIO(json.dumps(release).encode())
        return io.BytesIO(b"wrong" if case == "bytes" else content)

    monkeypatch.setattr(pins, "open_url", fake_open)
    with pytest.raises(ValueError):
        pins.verify([("example/project", "v1.0.0", "binary", digest)])


def test_verification_accepts_exact_asset(monkeypatch):
    content = b"real binary"
    digest = hashlib.sha256(content).hexdigest()
    release = {"tag_name": "v1.0.0", "assets": [
        {"name": "binary", "digest": "sha256:" + digest}
    ]}
    monkeypatch.setattr(
        pins, "open_url",
        lambda url, *, api=False: io.BytesIO(json.dumps(release).encode() if api else content),
    )
    pins.verify([("example/project", "v1.0.0", "binary", digest)])


def test_ambiguous_or_missing_pin_is_rejected():
    with pytest.raises(ValueError):
        pins.one(r"^version: (.+)$", "version: one\nversion: two\n", "version")
    with pytest.raises(ValueError):
        pins.one(r"^version: (.+)$", "", "version")


@pytest.mark.parametrize("change", ["different_version", "changed_url"])
def test_source_drift_fails_closed(tmp_path, change):
    shutil.copytree(pins.ROOT / "roles", tmp_path / "roles")
    path = tmp_path / "roles/kids/defaults/main.yml"
    text = path.read_text()
    if change == "different_version":
        text = re.sub(r"(?m)^kids_screenguard_version: .+$",
                      "kids_screenguard_version: v999.0.0", text)
    else:
        text = text.replace("https://github.com/adambie/screenguard/releases/download/",
                            "https://example.invalid/releases/")
    path.write_text(text)
    with pytest.raises(ValueError):
        pins.read_pins(tmp_path)
