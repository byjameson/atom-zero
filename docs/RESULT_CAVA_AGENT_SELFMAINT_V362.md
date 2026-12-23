# RESULT: Cava Agent self-maintenance gate v362 - 1/1 FAIL

Status 2026-12-23: v362 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit reduced hidden failures to 1 failed / 7 passed, and the repair returned `ValueError: edit produced no change`; final 1 failed / 7 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a7b987b9` (package commit `4dd7a16a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/jepa.py:fit_linear_map:lines:210:235`. Contract: `jepa_fit_linear_map_ridge_validation`.
- Hidden tests: 8 collected tests in `data/cava_selfmaint_v362/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 143.5 s; wall 172.4 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 5 failed / 3 passed; first edit (diff_lines 15) improved hidden tests to 1 failed / 7 passed but did not satisfy the contract; repair edit returned `ValueError: edit produced no change`; final 1 failed / 7 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jepa.py`; hidden tests placed in
  NEW separate file `tests/test_jepa_fit_linear_map_ridge_validation.py`.
- Targeted tests: `tests/test_jepa*.py` **87 passed** (existing + 8 hidden).
- Real-issue tally after v362: **167/340**.

Artifacts: `data/cava_selfmaint_v362/results/`.
