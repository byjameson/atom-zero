# RESULT: Cava Agent self-maintenance gate v379 - 1/1 FAIL

Status 2026-12-23: v379 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit reduced hidden failures to 2 failed / 8 passed, and the repair returned `ValueError: edit produced no change`; final 2 failed / 8 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `27543f01` (package commit `1e4d9f32`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/neural_embedder.py:NeuralReranker.__init__:lines:29:30`. Contract: `neural_reranker_init_nonfinite_bound_overflow`.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v379/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates20` / `zesty-lion-eb` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 125.0 s; wall 158.9 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 7 failed / 3 passed; first edit (diff_lines 22) improved hidden tests to 2 failed / 8 passed; repair edit returned `ValueError: edit produced no change`; final 2 failed / 8 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/neural_embedder.py`; hidden tests placed in
  NEW separate file `tests/test_neural_reranker_init_nonfinite_bound_overflow.py`.
- Targeted tests: `tests/test_neural*.py` **15 passed** (existing + 10 hidden).
- Real-issue tally after v379: **176/357**.

Artifacts: `data/cava_selfmaint_v379/results/`.
