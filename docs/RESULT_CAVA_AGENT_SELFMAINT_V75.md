# RESULT: Cava Agent self-maintenance gate v75 - 1/1 PASS

Status 2026-12-16: v75 passed **1/1** in the VPS-relayed bounded unattended
session (v75, v76, v77; `threshold 0`, `max-failures 2`, `stopped_reason:
completed`). First gate pass in this session and first pass after the helper
context, memory and selector-re-anchor hardening.

- Base commit: `8546c57e`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `find:return str(entry.get("exported_at"` resolved to the
  `sort_key` return statement in `WeeklyReportArchive.list`
  (`src/atomzero/weekly_reports.py`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4, fresh server with
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`), relayed through the
  VPS, `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`. No endpoint error/OOM.
- Hidden test: human-authored from the timestamp finder candidate
  (`weekly_reports.py:186 WeeklyReportArchive.list [lexical-timestamp-sort]`).
- Wall time: task 100.8 s, gate 106.7 s; model calls 2 (plan + edit), edit
  steps 1, errors `[]`.
- Model fix: replaced the sort-key return with
  `datetime.fromisoformat(entry.get("exported_at", ""))`, naive treated as
  UTC, `ValueError`/`TypeError` mapped to `float('-inf')`; `largest` branch
  unchanged. Both hidden tests passed (`test_list_newest_and_oldest_order_by_instant`
  and `test_canonical_naive_timestamps_and_largest_still_work`).
- Decision: **1/1 PASS**; task consumed and not reusable.
- Human-reviewed product fix: the reference fix (explicit `Z`/`z` -> `+00:00`
  normalization, offset/fractional parsing, naive UTC, invalid/missing
  `float('-inf')`, `largest` unchanged) was applied to
  `src/atomzero/weekly_reports.py`; regression test
  `test_weekly_report_list_orders_exported_at_by_instant` added to
  `tests/test_real_issue_regressions.py`.
- Real-issue tally after v75: **36/53**.

Artifacts: `data/cava_selfmaint_v75/results/`.
