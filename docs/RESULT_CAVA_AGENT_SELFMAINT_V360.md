# RESULT: Cava Agent self-maintenance gate v360 - 1/1 FAIL

Status 2026-12-23: v360 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The model's edit and repair both returned `ValueError: region block must contain statements, not a full function/class`, leaving hidden tests at 3 failed / 3 passed (diff_lines 0). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a7b987b9` (package commit `4dd7a16a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/self_improve.py:run_loop:lines:410:460`. Contract: `self_improve_invalid_ledger_rewrite`.
- Hidden tests: 6 collected tests in `data/cava_selfmaint_v360/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 167.4 s; wall 196.6 s; model calls 3,
  edit steps 2, errors `['ValueError: region block must contain statements, not a full function/class', 'ValueError: region block must contain statements, not a full function/class']`.
- Trace: baseline 3 failed / 3 passed; both edit and repair were rejected with `ValueError: region block must contain statements, not a full function/class`; final hidden tests stayed 3 failed / 3 passed; diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/self_improve.py`; hidden tests placed in
  NEW separate file `tests/test_self_improve_run_loop_invalid_ledger_rewrite.py`.
- Targeted tests: `tests/test_self_improve*.py` **57 passed** (existing + 6 hidden).
- Real-issue tally after v360: **167/338**.

Artifacts: `data/cava_selfmaint_v360/results/`.
