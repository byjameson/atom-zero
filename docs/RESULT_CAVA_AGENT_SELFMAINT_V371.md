# RESULT: Cava Agent self-maintenance gate v371 - 1/1 FAIL

Status 2026-12-23: v371 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit reduced hidden failures to 2 failed / 11 passed, and the repair was rejected as unparseable; final 2 failed / 11 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `dde03c39` (package commit `0cf8d7dd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/feedback.py:FeedbackStore._next_id:lines:78:79`. Contract: `feedback_next_id_malformed_stored_id_value_error`.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v371/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates18` / `calm-hawk-f6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 78.2 s; wall 110.7 s; model calls 3,
  edit steps 2, errors `['ValueError: region block does not parse: invalid syntax (<unknown>, line 1)']`.
- Trace: baseline 8 failed / 5 passed; first edit (diff_lines 16) improved hidden tests to 2 failed / 11 passed; repair edit was rejected with `ValueError: region block does not parse`; final 2 failed / 11 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/feedback.py`; hidden tests placed in
  NEW separate file `tests/test_feedback_next_id_malformed_stored_id_value_error.py`.
- Targeted tests: `tests/test_feedback*.py` **44 passed** (existing + 13 hidden).
- Real-issue tally after v371: **172/349**.

Artifacts: `data/cava_selfmaint_v371/results/`.
