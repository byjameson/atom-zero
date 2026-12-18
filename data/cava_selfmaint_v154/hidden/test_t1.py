import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.citation_gate import CitationGate


def test_non_monotone_y_thresholds_are_rejected():
    from atomzero.citation_gate import _normalize_calibration

    with pytest.raises(ValueError):
        _normalize_calibration({"x_thresholds": [0.0, 0.5, 1.0],
                                "y_thresholds": [1.0, 0.0, 1.0]})


def test_monotone_calibration_still_loads():
    gate = CitationGate(calibration={"x_thresholds": [0.0, 0.5, 1.0],
                                     "y_thresholds": [0.0, 0.5, 1.0]})
    assert gate.probability(0.75) == pytest.approx(0.75)
