# RESULT: Cava Agent self-maintenance gate v358 - 1/1 FAIL

Status 2026-12-23: v358 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit reduced hidden failures to 1 failed / 10 passed, and the repair returned `ValueError: edit produced no change`; final 1 failed / 10 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `b9dc6cb2` (package commit `5a83b258`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/accepted_tools.py:_compile:lines:102:104`. Contract: `accepted_tools_provenance_type_validation`.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v358/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates16` / `lunar-comet-35` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 103.5 s; wall 135.5 s; model calls 4,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 7 failed / 4 passed; first edit (diff_lines 20) improved hidden tests to 1 failed / 10 passed but did not satisfy the contract; repair edit returned `ValueError: edit produced no change`; final 1 failed / 10 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/accepted_tools.py`; hidden tests placed in
  NEW separate file `tests/test_accepted_tools_provenance_type_validation.py`.
- Targeted tests: `tests/test_accepted_tools*.py` **59 passed** (existing + 11 hidden).
- Real-issue tally after v358: **166/336**.

Artifacts: `data/cava_selfmaint_v358/results/`.
