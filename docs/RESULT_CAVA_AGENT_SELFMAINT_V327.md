# RESULT: Cava Agent self-maintenance gate v327 - 0/1 FAIL

Status 2026-12-22: v327 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts were rejected
by the shape guard (`return paths decreased`); hidden tests stayed at baseline.
The real reference fix is applied to the product. No capability claim follows.

- Base commit: `cd485e93` (package commit `6b024bb4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/instruction_repair.py:_exact_words_candidate:lines:153:160`.
  Contract: task `instruction_repair_exact_words_double_quotes`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v327/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates5` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 55.7 s (wall 78.6 s); model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: shape check failed: return paths
  decreased (3 -> 2)', 'ValueError: shape check failed: return paths decreased
  (3 -> 2)']`.
- Trace: baseline 9 passed / 6 failed; both attempts rejected by shape guard;
  final hidden remained 9 passed / 6 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_repair.py`;
  hidden tests placed in NEW separate file
  `tests/test_instruction_repair_exact_words_double_quotes.py`.
- Targeted tests: `tests/test_instruction_repair.py
  tests/test_instruction_repair_exact_words_double_quotes.py` **60 passed**
  (45 prior + 15 hidden).
- Real-issue tally after v327: **151/305** (v326 151/304, v327 0/1 fail).

Artifacts: `data/cava_selfmaint_v327/results/`.
