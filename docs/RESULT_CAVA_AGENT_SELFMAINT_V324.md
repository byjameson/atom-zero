# RESULT: Cava Agent self-maintenance gate v324 - 0/1 FAIL

Status 2026-12-22: v324 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit added partial path guards
but hidden tests still failed; repair produced no change. The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `6b024bb4` (package commit `e04e1453`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 6 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/evaluation.py:_command:lines:47:58`.
  Contract: task `evaluation_check_target_escape`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v324/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates5` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 78.0 s; wall 106.5 s; model calls 3, edit steps 2,
  `diff_lines: 21`, errors `['ValueError: edit produced no change']`.
- Trace: model edit added `is_relative_to(root)` guards (diff_lines 21) but
  final hidden was 8 passed / 7 failed (baseline 6 passed / 9 failed); repair
  produced no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/evaluation.py`; hidden
  tests placed in NEW separate file `tests/test_evaluation_check_target_escape.py`.
- Targeted tests: `tests/test_evaluation.py
  tests/test_evaluation_load_archive_unicode.py
  tests/test_evaluation_check_target_escape.py` **60 passed** (45 prior + 15
  hidden).
- Real-issue tally after v324: **150/302** (v323 150/301, v324 0/1 fail).

Artifacts: `data/cava_selfmaint_v324/results/`.
