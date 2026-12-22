# RESULT: Cava Agent self-maintenance gate v337 - 0/1 FAIL

Status 2026-12-23: v337 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair edits were rejected by
the shape guard; hidden tests stayed at baseline. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `fa48a818` (package commit `bc968fa2`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/memory_extractor.py:_first_json_array:lines:49:57`.
  Contract: task `memory_extractor_prose_bracket_json_array`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v337/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates10` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 62.8 s; wall 81.8 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: shape check failed: return paths
  decreased (3 -> 2); final return/raise removed', ...same]`.
- Trace: baseline 9 passed / 6 failed; both model and repair rejected by shape
  guard; final hidden remained 9 passed / 6 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/memory_extractor.py`;
  hidden tests placed in NEW separate file
  `tests/test_memory_extractor_prose_bracket_json_array.py`.
- Targeted tests: `tests/test_memory_extractor.py
  tests/test_memory_extractor_prose_bracket_json_array.py` **43 passed** (28
  prior + 15 hidden).
- Real-issue tally after v337: **155/315** (v336 155/314, v337 0/1 fail).

Artifacts: `data/cava_selfmaint_v337/results/`.
