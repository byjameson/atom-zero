# RESULT: Cava Agent self-maintenance gate v405 - 1/1 FAIL

Status 2026-12-23: v405 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `SyntaxError: expected 'except' or 'finally' block (<unknown>, line 48)`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `f0edd412` (package commit `65905179`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/priority.py:_tags:lines:48:48`.
  Contract: malformed JSON tag text whose parse raises a plain `ValueError` (e.g. integer over the digit limit) must fall back to an empty tag set like `JSONDecodeError`; valid JSON tag strings and collection tags stay unchanged.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v405/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates27` / `golden-orbit-b0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 66.6 s; wall 90.5 s; model calls 3, edit steps 2, errors `["SyntaxError: expected 'except' or 'finally' block (<unknown>, line 48)", "SyntaxError: expected 'except' or 'finally' block (<unknown>, line 48)"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/priority.py` (`_tags` catches `(json.JSONDecodeError, ValueError)`); hidden tests placed in
  new separate file `tests/test_priority_tags_json_value_error_fallback.py`.
- Targeted tests: `tests/test_priority*.py`, `test_real_issue_regressions.py` **163 passed** (existing + 13 hidden).
- Real-issue tally after v405: **185/383**.

Artifacts: `data/cava_selfmaint_v405/results/`; session summary `tmp/unattended_v404_407.json` (stopped_reason `completed`, wall 419.0 s).
