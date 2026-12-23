# RESULT: Cava Agent self-maintenance gate v367 - 1/1 FAIL

Status 2026-12-23: v367 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit reduced hidden failures to 5 failed / 6 passed, and the repair returned `ValueError: edit produced no change`; final 5 failed / 6 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a38a1326` (package commit `b6991613`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/teacher_notes.py:add_teacher_note:lines:62:64`. Contract: `teacher_notes_source_url_malformed_authority`.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v367/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 80.1 s; wall 114.6 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change']`.
- Trace: baseline 7 failed / 4 passed; first edit (diff_lines 20) improved hidden tests to 5 failed / 6 passed; repair edit returned `ValueError: edit produced no change`; final 5 failed / 6 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/teacher_notes.py`; hidden tests placed in
  NEW separate file `tests/test_teacher_notes_source_url_malformed_authority.py`.
- Targeted tests: `tests/test_teacher_notes*.py` **29 passed** (existing + 11 hidden).
- Real-issue tally after v367: **170/345**.

Artifacts: `data/cava_selfmaint_v367/results/`.
