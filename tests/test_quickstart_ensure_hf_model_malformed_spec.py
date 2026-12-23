"""Hidden tests for quickstart.ensure_hf_model malformed Hub spec validation.

Defect: malformed remote specs that contain exactly one slash (``owner/``,
``/name``, whitespace in either segment) pass the ``spec.count("/") != 1``
check and, with ``download=False``, raise FileNotFoundError instead of
ValueError.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from atomzero.quickstart import ensure_hf_model


@pytest.mark.parametrize("spec", [
    "owner/",
    "/name",
    "owner /name",
    "owner/na me",
    " owner/name",
    "owner/name ",
])
def test_malformed_hub_spec_raises_value_error(spec, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError):
        ensure_hf_model(spec, download=False)


@pytest.mark.parametrize("spec", ["bad", "a/b/c"])
def test_control_no_slash_or_extra_slash_still_value_error(
        spec, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError):
        ensure_hf_model(spec, download=False)


def test_control_valid_remote_spec_needs_download(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError):
        ensure_hf_model("owner/name", download=False)


def test_control_local_hf_directory_is_accepted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    model = tmp_path / "qwen"
    model.mkdir()
    (model / "config.json").write_text("{}", encoding="utf-8")
    assert ensure_hf_model(str(model), download=False) == model


def test_control_local_directory_missing_config_is_rejected(tmp_path,
                                                           monkeypatch):
    monkeypatch.chdir(tmp_path)
    model = tmp_path / "empty"
    model.mkdir()
    with pytest.raises(ValueError, match="config.json"):
        ensure_hf_model(str(model), download=False)
