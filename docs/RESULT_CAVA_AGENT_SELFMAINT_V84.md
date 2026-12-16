# RESULT: Cava Agent self-maintenance gate v84 - 1/1

Status 2026-12-16: **v84 PASSED 1/1** in the VPS-relayed bounded unattended
session (v83-v86; `threshold 0`, `max-failures 2`).

- Base commit: `d2cb4c4e`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/weekly_reports.py:WeeklyReportArchive.list:find:return (size, str(entry.get("exported_at", "")))`.
- Hidden test: human-authored from the timestamp/prepared candidate in
  `data/cava_selfmaint_v84/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 72.6 s, gate 78.2 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 24`.
- Model fix: in the `order == "largest"` branch, the sort key now normalizes
  `exported_at` (strip, trailing `Z`/`z` -> `+00:00`), parses with
  `datetime.fromisoformat`, returns `(size, float("-inf"))` on `ValueError`,
  treats naive timestamps as UTC, and returns `(size, moment.timestamp())`.
  Both hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: same reference fix applied to
  `src/atomzero/weekly_reports.py` and regression test
  `test_weekly_largest_order_tie_breaks_by_exported_at_instant` added to
  `tests/test_real_issue_regressions.py`; targeted tests 157 passed.
- Real-issue tally after v84: **40/62** (v83 0/1 -> 39/61, v84 1/1 -> 40/62).

Artifacts: `data/cava_selfmaint_v84/results/`.
