import sys
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.aisc_coverage import component_coverage, evidence_files


def _component(evidence):
    contract = SimpleNamespace(
        evidence=evidence, verified=True, calibration_n=10)
    return SimpleNamespace(
        name="Reader", kind="model", contract=contract, reversible=True)


def test_dot_prefixed_and_parent_relative_paths_are_preserved():
    assert evidence_files(
        ".hidden/config.py and .tools/check.py and ../shared/tool.py"
    ) == [".hidden/config.py", ".tools/check.py", "../shared/tool.py"]


def test_component_coverage_checks_dot_directory_evidence(tmp_path):
    hidden = tmp_path / ".tools"
    hidden.mkdir()
    (hidden / "check.py").write_text("x", encoding="utf-8")
    entry = component_coverage(_component(".tools/check.py"), tmp_path)
    assert entry["evidence_files"] == [".tools/check.py"]
    assert entry["missing_evidence_files"] == []


def test_normal_and_windows_paths_are_still_normalized():
    evidence = (
        "tests/test_a.py numeric case; tests\\test_b.py; "
        "tests/test_a.py again; ./src/atomzero/claims.py; docs/README.md")
    assert evidence_files(evidence) == [
        "tests/test_a.py", "tests/test_b.py", "src/atomzero/claims.py"]
