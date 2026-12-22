# RESULT: Cava Agent self-maintenance gate v334 - 0/1 FAIL

Status 2026-12-23: v334 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit improved hidden tests to
11 passed / 4 failed but repair produced no change. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `beacd24d` (package commit `367b06d0`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 6 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/contradictions.py:_number_value:lines:169:182`.
  Contract: task `contradictions_leading_zero_decimal_grouping`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v334/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates9` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 84.3 s; wall 104.4 s; model calls 3, edit steps 2,
  `diff_lines: 16`, errors `['ValueError: edit produced no change']`.
- Trace: model edit reached 11 passed / 4 failed (baseline 6 passed / 9 failed);
  repair produced no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/contradictions.py`;
  hidden tests placed in NEW separate file
  `tests/test_contradictions_leading_zero_decimal_grouping.py`.
- Targeted tests: `tests/test_contradictions.py tests/test_claims.py
  tests/test_contradictions_leading_zero_decimal_grouping.py` **56 passed** (41
  prior + 15 hidden).
- Real-issue tally after v334: **154/312** (v333 154/311, v334 0/1 fail).

Artifacts: `data/cava_selfmaint_v334/results/`.
