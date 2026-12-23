# aisc_coverage.coverage_report non-finite calibration overflow

In `src/atomzero/aisc_coverage.py`, coverage_report per-spec handler catches (OSError, ValueError, TypeError, KeyError) but omits OverflowError, so a non-finite calibration_n aborts the whole report.

Add `OverflowError` to the per-spec `except` tuple in `coverage_report`.
