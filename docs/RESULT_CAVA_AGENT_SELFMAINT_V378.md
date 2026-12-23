# RESULT: Cava Agent self-maintenance gate v378 - 1/1 FAIL

Status 2026-12-23: v378 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit left hidden tests at 6 failed / 2 passed, and the repair returned `ValueError: edit produced no change`; final 6 failed / 2 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `27543f01` (package commit `1e4d9f32`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/aisc_coverage.py:coverage_report:lines:128:131`. Contract: `aisc_coverage_report_nonfinite_calibration_overflow`.
- Hidden tests: 8 collected tests in `data/cava_selfmaint_v378/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates20` / `zesty-lion-eb` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 72.9 s; wall 110.7 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 4 failed / 4 passed; first edit (diff_lines 20) worsened hidden tests to 6 failed / 2 passed; repair edit returned `ValueError: edit produced no change`; final 6 failed / 2 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/aisc_coverage.py`; hidden tests placed in
  NEW separate file `tests/test_aisc_coverage_report_nonfinite_calibration_overflow.py`.
- Targeted tests: `tests/test_aisc_coverage*.py` **17 passed** (existing + 8 hidden).
- Real-issue tally after v378: **176/356**.

Artifacts: `data/cava_selfmaint_v378/results/`.
