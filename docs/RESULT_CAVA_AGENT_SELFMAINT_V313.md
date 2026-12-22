# RESULT: Cava Agent self-maintenance gate v313 - 1/1 PASS

Status 2026-12-22: v313 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 14 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `01a19830` (package commit `cbf79e34`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 6 passed; reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/calibrate.py:_as_score:lines:38:44`. Contract: task `calibrate_as_score_numeric_overflow`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v313/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates2` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 61.3 s; wall 99.0 s; model calls
  2, edit steps 1, `diff_lines: 13`,
  errors `[]`.
- Trace: Model edit added `OverflowError` to the `_as_score` conversion catch tuple (diff_lines 13); all 14 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: `src/atomzero/calibrate.py` `_as_score` catches `(TypeError, ValueError, OverflowError)` around `float(value)` and raises `ValueError`; hidden tests placed in NEW separate file `tests/test_calibrate_as_score_numeric_overflow.py`.
- Targeted tests: tests/test_calibrate.py tests/test_calibrate_as_score_numeric_overflow.py **92 passed** (78 prior + 14 hidden).
- Real-issue tally after v313: **144/291** (v312 143/290, v313 1/1 pass).

Artifacts: `data/cava_selfmaint_v313/results/`.
