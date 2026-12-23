# RESULT: Cava Agent self-maintenance gate v361 - 1/1 FAIL

Status 2026-12-23: v361 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit left hidden tests at 6 failed / 5 passed, and the repair returned `ValueError: edit produced no change`; final 6 failed / 5 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a7b987b9` (package commit `4dd7a16a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/quickstart.py:ensure_hf_model:lines:78:120`. Contract: `quickstart_malformed_hf_spec`.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v361/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 109.2 s; wall 137.4 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 6 failed / 5 passed; first edit (diff_lines 16) left hidden tests at 6 failed / 5 passed; repair edit returned `ValueError: edit produced no change`; final 6 failed / 5 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/quickstart.py`; hidden tests placed in
  NEW separate file `tests/test_quickstart_ensure_hf_model_malformed_spec.py`.
- Targeted tests: `tests/test_quickstart*.py` **31 passed** (existing + 11 hidden).
- Real-issue tally after v361: **167/339**.

Artifacts: `data/cava_selfmaint_v361/results/`.
