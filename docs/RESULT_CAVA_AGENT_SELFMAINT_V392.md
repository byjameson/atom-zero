# RESULT: Cava Agent self-maintenance gate v392 - 1/1 FAIL

Status 2026-12-23: v392 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model diff duplicated the `problems.append("hash_mismatch")` line and a repair edit raised `ValueError: edit produced no change`; hidden tests failed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `80600378` (package commit `a7dcdebe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive.verify:lines:347:347`.
  Contract: `verify()` compares stored size/SHA-256 metadata with report files; `repair()` treats a missing stored `sha256` as metadata needing repair (`or not old_sha`). An entry whose stored hash is absent cannot verify as `ok`.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v392/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates24` / `gentle-hawk-d4` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 117.3 s; wall 166.2 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 14.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/weekly_reports.py` (`if not stored_sha or actual_sha != stored_sha:`); hidden tests placed in
  NEW separate file `tests/test_weekly_reports_verify_missing_sha256.py`.
- Targeted tests: `tests/test_weekly_reports*.py` **55 passed** (existing + 10 hidden).
- Real-issue tally after v392: **183/370**.

Artifacts: `data/cava_selfmaint_v392/results/`; session summary `tmp/unattended_v392_395.json` (stopped_reason `too-many-failures`, wall 636.8 s).
