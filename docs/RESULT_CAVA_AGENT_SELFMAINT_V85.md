# RESULT: Cava Agent self-maintenance gate v85 - 1/1

Status 2026-12-16: **v85 PASSED 1/1** in the VPS-relayed bounded unattended
session (v83-v86; `threshold 0`, `max-failures 2`).

- Base commit: `d2cb4c4e`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/freshness.py:_resolve_now:find:return now.date()`.
- Hidden test: human-authored from the prepared timestamp candidate in
  `data/cava_selfmaint_v85/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 65.6 s, gate 71.1 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 17`.
- Model fix: in `_resolve_now`'s `isinstance(now, datetime)` branch, aware
  datetimes (`now.tzinfo is not None`) now return `now.astimezone().date()`;
  naive datetimes still return `now.date()`. Both hidden tests passed on the
  first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: same reference fix applied to
  `src/atomzero/freshness.py` and regression test
  `test_resolve_now_datetime_aware_uses_local_calendar_date` added to
  `tests/test_real_issue_regressions.py`; targeted tests 157 passed.
- Real-issue tally after v85: **41/63** (v84 1/1 -> 40/62, v85 1/1 -> 41/63).

Artifacts: `data/cava_selfmaint_v85/results/`.
