# RESULT: Cava Agent self-maintenance gate v399 - 1/1 FAIL

Status 2026-12-23: v399 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts produced invalid syntax (`SyntaxError: expected 'except' or 'finally' block (<unknown>, line 407)`); the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `69fd98de` (package commit `7295380a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive.repair:lines:402:403`.
  Contract: `repair()` must treat a stored `size_bytes` of `1e400`/`-1e400` (loaded as `inf`/`-inf`, `int()` raises `OverflowError`) as absent old metadata and repair the entry.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v399/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates25` / `eager-eagle-78` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 53.4 s; wall 82.9 s; model calls 3, edit steps 2, errors `["SyntaxError: expected 'except' or 'finally' block (<unknown>, line 407)", ...]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/weekly_reports.py` (`except (TypeError, ValueError, OverflowError):`); hidden tests placed in
  new separate file `tests/test_weekly_reports_repair_nonfinite_size_overflow.py`.
- Targeted tests: `tests/test_weekly_reports*.py` **65 passed** (existing + 10 hidden).
- Real-issue tally after v399: **184/377**.

Artifacts: `data/cava_selfmaint_v399/results/`; session summary `tmp/unattended_v396_399.json` (stopped_reason `completed`, wall 430.7 s).
