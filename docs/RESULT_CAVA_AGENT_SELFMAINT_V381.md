# RESULT: Cava Agent self-maintenance gate v381 - 1/1 FAIL

Status 2026-12-23: v381 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts returned `SyntaxError: expected 'except' or 'finally' block`, leaving hidden tests at 6 failed / 4 passed (diff_lines 0). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `6efe6f2a` (package commit `1beaf13d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/curiosity.py:propose_from_gaps:lines:29:32`. Contract: `curiosity_propose_from_gaps_nonfinite_integer_args_overflow`.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v381/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates21` / `eager-shark-bf` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 67.7 s; wall 98.4 s; model calls 3,
  edit steps 2, errors `["SyntaxError: expected 'except' or 'finally' block (<unknown>, line 36)", "SyntaxError: expected 'except' or 'finally' block (<unknown>, line 36)"]`.
- Trace: baseline 6 failed / 4 passed; both edit and repair were rejected with `SyntaxError: expected 'except' or 'finally' block`; final hidden tests stayed 6 failed / 4 passed; diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/curiosity.py`; hidden tests placed in
  NEW separate file `tests/test_curiosity_propose_from_gaps_nonfinite_integer_args_overflow.py`.
- Targeted tests: `tests/test_curiosity*.py` **28 passed** (existing + 10 hidden).
- Real-issue tally after v381: **177/359**.

Artifacts: `data/cava_selfmaint_v381/results/`.
