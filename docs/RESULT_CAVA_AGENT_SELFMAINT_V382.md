# RESULT: Cava Agent self-maintenance gate v382 - 1/1 FAIL

Status 2026-12-23: v382 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts returned `ValueError: empty region block`, leaving hidden tests at 4 failed / 5 passed (diff_lines 0). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `6efe6f2a` (package commit `1beaf13d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/hf_backend.py:normalize_messages:lines:62:65`. Contract: `hf_backend_normalize_messages_pair_none_content_literal`.
- Hidden tests: 9 collected tests in `data/cava_selfmaint_v382/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates21` / `eager-shark-bf` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 94.0 s; wall 126.3 s; model calls 3,
  edit steps 2, errors `['ValueError: empty region block', 'ValueError: empty region block']`.
- Trace: baseline 4 failed / 5 passed; both edit and repair were rejected with `ValueError: empty region block`; final hidden tests stayed 4 failed / 5 passed; diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/hf_backend.py`; hidden tests placed in
  NEW separate file `tests/test_hf_backend_normalize_messages_pair_none_content_literal.py`.
- Targeted tests: `tests/test_hf_backend*.py` **23 passed** (existing + 9 hidden).
- Real-issue tally after v382: **177/360**.

Artifacts: `data/cava_selfmaint_v382/results/`.
