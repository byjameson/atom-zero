"""Hidden audit67 tests: audit_tree max_per_kind type validation.

Target: atomzero/self_code.py::audit_tree(). max_per_kind is only checked
with `if max_per_kind < 1`: non-numeric types leak TypeError, and bool/float/
non-finite values are accepted. Invalid values must raise ValueError
("max_per_kind must be positive") like zero/negative; valid ints and root
validation stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.self_code import audit_tree


# ---------------------------------------------------------------- defects

def test_defect_string_max_per_kind_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="max_per_kind must be positive"):
        audit_tree(tmp_path, max_per_kind="2")


def test_defect_none_max_per_kind_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="max_per_kind must be positive"):
        audit_tree(tmp_path, max_per_kind=None)


def test_defect_bool_max_per_kind_rejected(tmp_path):
    with pytest.raises(ValueError, match="max_per_kind must be positive"):
        audit_tree(tmp_path, max_per_kind=True)
    with pytest.raises(ValueError, match="max_per_kind must be positive"):
        audit_tree(tmp_path, max_per_kind=False)


def test_defect_float_max_per_kind_rejected(tmp_path):
    with pytest.raises(ValueError, match="max_per_kind must be positive"):
        audit_tree(tmp_path, max_per_kind=1.5)


def test_defect_nonfinite_max_per_kind_rejected(tmp_path):
    for bad in (float("inf"), float("-inf"), float("nan")):
        with pytest.raises(ValueError, match="max_per_kind must be positive"):
            audit_tree(tmp_path, max_per_kind=bad)


# ---------------------------------------------------------------- controls

def test_control_valid_int_caps_accepted(tmp_path):
    assert audit_tree(tmp_path, max_per_kind=1) == []
    assert audit_tree(tmp_path, max_per_kind=2) == []
    assert audit_tree(tmp_path, max_per_kind=20) == []


def test_control_zero_and_negative_rejected(tmp_path):
    for bad in (0, -1, -50):
        with pytest.raises(ValueError, match="max_per_kind must be positive"):
            audit_tree(tmp_path, max_per_kind=bad)


def test_control_missing_root_still_rejected(tmp_path):
    with pytest.raises(ValueError, match="root is not a directory"):
        audit_tree(tmp_path / "missing", max_per_kind=1)


def test_control_file_root_still_rejected(tmp_path):
    target = tmp_path / "plain.txt"
    target.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="root is not a directory"):
        audit_tree(target, max_per_kind=1)


def test_control_valid_audit_finds_known_finding(tmp_path):
    (tmp_path / "mod.py").write_text(
        "import subprocess\n"
        "def f(x):\n"
        "    subprocess.run(['echo', x], shell=True)\n",
        encoding="utf-8")
    findings = audit_tree(tmp_path, max_per_kind=5)
    assert any(item["kind"] == "shell_true" for item in findings)
