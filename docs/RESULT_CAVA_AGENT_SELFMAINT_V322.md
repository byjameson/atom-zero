# RESULT: Cava Agent self-maintenance gate v322 - 0/1 FAIL

Status 2026-12-22: v322 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts returned
empty fenced blocks with no edit applied; hidden tests stayed at baseline. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `6b024bb4` (package commit `e04e1453`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 10 failed, 5 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/safety.py:_negated_benign:lines:218:228`.
  Contract: task `safety_negated_benign_contractions`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v322/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates5` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 94.0 s; wall 124.7 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: empty region block',
  'ValueError: empty region block']`.
- Trace: baseline 5 passed / 10 failed; both model and repair returned empty
  fence markers with no block; final hidden remained 5 passed / 10 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/safety.py` (negation
  contractions/cannot recognized by `_negated_benign`); hidden tests placed in
  NEW separate file `tests/test_safety_negated_benign_contractions.py`.
- Targeted tests: `tests/test_safety.py tests/test_safety_checks.py
  tests/test_safety_benign_kill_bypass.py tests/test_safety_probes.py
  tests/test_safety_negated_benign_contractions.py` **122 passed** (107 prior +
  15 hidden).
- Real-issue tally after v322: **149/300** (v321 149/299, v322 0/1 fail).

Artifacts: `data/cava_selfmaint_v322/results/`.
