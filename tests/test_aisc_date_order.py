import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from atomzero import aisc_spec  # noqa: E402
from test_aisc_spec import EVIDENCE  # noqa: E402


def test_a_due_date_before_the_calibration_date_is_rejected():
    evidence = {**EVIDENCE, "calibration_date": "2026-11-23",
                "recalibration_due": "2020-01-01"}
    with pytest.raises(ValueError):
        aisc_spec.build_spec(evidence, generated_on="2026-11-23")
