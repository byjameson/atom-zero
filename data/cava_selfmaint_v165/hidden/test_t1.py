import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.drift import compare_profiles


def test_a_fractional_count_is_unknown():
    report = compare_profiles({"brier": 0.2, "ece": 0.1, "n": 200.5},
                              {"brier": 0.2, "ece": 0.1, "n": 100})
    assert report["baseline"]["n"] is None
    assert report["current"]["n"] == 100


def test_an_integer_count_still_reports_a_drop():
    report = compare_profiles({"brier": 0.2, "ece": 0.1, "n": 200},
                              {"brier": 0.2, "ece": 0.1, "n": 100})
    assert report["baseline"]["n"] == 200
    assert any("sample_size" in str(alert) for alert in report["alerts"])
