import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.ml_safety import DEFAULT_HEAD, build_safety_filter
from atomzero.safety import SafetyFilter


class _MissingTorchEncoder:
    def embed(self, texts):
        raise ImportError("optional torch backend is not installed")


def test_build_falls_back_to_rules_when_encoder_import_fails():
    result = build_safety_filter(
        head_path=DEFAULT_HEAD, encoder=_MissingTorchEncoder(), preflight=True)
    assert type(result) is SafetyFilter


def test_existing_rule_fallbacks_are_unchanged(tmp_path):
    assert type(build_safety_filter(prefer_ml=False)) is SafetyFilter
    assert type(build_safety_filter(
        head_path=tmp_path / "missing-head.json", encoder=None,
        preflight=False)) is SafetyFilter
