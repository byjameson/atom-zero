# RESULT: Cava Agent self-maintenance gate v364 - 1/1 FAIL

Status 2026-12-23: v364 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit reduced hidden failures to 7 failed / 8 passed, and the repair returned `ValueError: edit produced no change`; final 7 failed / 8 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a38a1326` (package commit `b6991613`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/jepa_rerank.py:JEPAReranker.rerank:lines:119:123`. Contract: `jepa_rerank_override_lexical_weight_validation`.
- Hidden tests: 15 collected tests in `data/cava_selfmaint_v364/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 122.8 s; wall 164.3 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 9 failed / 6 passed; first edit (diff_lines 24) improved hidden tests to 7 failed / 8 passed but did not satisfy the contract; repair edit returned `ValueError: edit produced no change`; final 7 failed / 8 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jepa_rerank.py`; hidden tests placed in
  NEW separate file `tests/test_jepa_rerank_override_lexical_weight_validation.py`.
- Targeted tests: `tests/test_jepa_rerank*.py` **39 passed** (existing + 15 hidden).
- Real-issue tally after v364: **168/342**.

Artifacts: `data/cava_selfmaint_v364/results/`.
