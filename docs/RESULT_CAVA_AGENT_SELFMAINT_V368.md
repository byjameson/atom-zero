# RESULT: Cava Agent self-maintenance gate v368 - 1/1 FAIL

Status 2026-12-23: v368 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit was rejected as unparseable (`ValueError: region block does not parse`) and the repair was rejected as an empty region block; final hidden tests 9 failed / 3 passed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `dde03c39` (package commit `0cf8d7dd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/jobs.py:JobReceipt.validate:lines:189:189`. Contract: `jobs_receipt_output_hash_trailing_newline`.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v368/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates18` / `calm-hawk-f6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 107.5 s; wall 134.8 s; model calls 4,
  edit steps 2, errors `['ValueError: region block does not parse: invalid syntax (<unknown>, line 1)', 'ValueError: empty region block']`.
- Trace: baseline 7 failed / 5 passed; first edit was rejected with `ValueError: region block does not parse` (diff_lines 14) and repair was rejected with `ValueError: empty region block`; final hidden tests stayed at 9 failed / 3 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jobs.py`; hidden tests placed in
  NEW separate file `tests/test_jobs_receipt_output_hash_trailing_newline.py`.
- Targeted tests: `tests/test_jobs*.py` **77 passed** (existing + 12 hidden).
- Real-issue tally after v368: **170/346**.

Artifacts: `data/cava_selfmaint_v368/results/`.
