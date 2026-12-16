# RESULT: Cava Agent self-maintenance gate v90 - 1/1

Status 2026-12-16: **v90 PASSED 1/1** in the VPS-relayed bounded unattended
session (v90-v92; `threshold 0`, `max-failures 2`).

- Base commit: `6dc876ec`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/temporal.py:parse_date:find:return value.date()`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v90/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 58.0 s, gate 63.2 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 13`.
- Model fix: in `parse_date`'s `isinstance(value, datetime)` branch, aware
  values (`value.tzinfo is not None`) are converted with `value =
  value.astimezone()` before returning `value.date()`. Both hidden tests passed
  on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/temporal.py` and regression test
  `test_temporal_parse_date_aware_datetime_uses_local_date` added to
  `tests/test_real_issue_regressions.py`; targeted tests 132 passed.
- Real-issue tally after v90: **46/68** (v89 1/1 -> 45/67, v90 1/1 -> 46/68).

Artifacts: `data/cava_selfmaint_v90/results/`.
