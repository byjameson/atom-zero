# RESULT: Cava Agent self-maintenance gate v376 - 1/1 FAIL

Status 2026-12-23: v376 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit was rejected as a full function/class region and the repair returned no change; final hidden tests 7 failed / 1 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `27543f01` (package commit `1e4d9f32`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive.compare:lines:509:513`. Contract: `weekly_reports_compare_nonfinite_metric_overflow`.
- Hidden tests: 8 collected tests in `data/cava_selfmaint_v376/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates20` / `zesty-lion-eb` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 90.7 s; wall 131.2 s; model calls 4,
  edit steps 2, errors `['ValueError: region block must contain statements, not a full function/class', 'ValueError: edit produced no change']`.
- Trace: baseline 5 failed / 3 passed; first edit was rejected with `ValueError: region block must contain statements, not a full function/class`; repair returned `ValueError: edit produced no change`; final 7 failed / 1 passed (diff_lines 20).
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/weekly_reports.py`; hidden tests placed in
  NEW separate file `tests/test_weekly_reports_compare_nonfinite_metric_overflow.py`.
- Targeted tests: `tests/test_weekly_reports*.py` **45 passed** (existing + 8 hidden).
- Real-issue tally after v376: **175/354**.

Artifacts: `data/cava_selfmaint_v376/results/`.
