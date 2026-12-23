# RESULT: Cava Agent self-maintenance gate v385 - 1/1 PASS

Status 2026-12-23: v385 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `5ac01406` (package commit `94ed0d65`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/calibrate.py:threshold_report:lines:190:193`.
  Contract: `calibrate_threshold_report_bool_threshold_coercion` — `threshold_report` validates `threshold` as a finite real number in `0..1` and rejects invalid values with `ValueError`; `bool` (`True`/`False`) must be rejected instead of coerced to `1.0`/`0.0`.
- Hidden tests: 15 collected tests in `data/cava_selfmaint_v385/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates22` / `golden-raven-ba` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 90.5 s; wall 151.5 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/calibrate.py`; hidden tests placed in
  NEW separate file `tests/test_calibrate_threshold_report_bool_threshold_rejected.py`.
- Targeted tests: `tests/test_calibrate*.py` **111 passed** (existing + 15 hidden).
- Real-issue tally after v385: **179/363**.

Artifacts: `data/cava_selfmaint_v385/results/`.
