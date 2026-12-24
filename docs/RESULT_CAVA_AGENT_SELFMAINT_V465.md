# RESULT: Cava Agent self-maintenance gate v465 - 0/1 FAIL

Status 2026-12-24: v465 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates42`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit added a `math.isfinite(limit)` branch inside `DocMemory.chunks()`; numeric-string limits ("2") raise TypeError from `math.isfinite` and fell back to 500 instead of `int("2") == 2`, so a hidden control failed; a later repair attempt was rejected with `ValueError: region block does not parse: invalid syntax (<unknown>, line 1)` (diff 18 from the first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `ea18cf00` (package commit `9f167301`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.chunks:lines:1769:1772`.
  Contract: non-finite limit must return the chunks list (same as the limit=500 fallback) and never OverflowError; bad strings/None/nan, clamping to 1..5000, provenance, entry shape and empty memory behavior stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v465/hidden/test_t1.py` (base 4 failed/6 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates42` / `golden-eagle-1c` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 83.9 s; model calls 4, edit steps 1, errors
  `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)"]`,
  diff_lines 18.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py`
  (`OverflowError` added to the chunks limit except tuple); hidden tests
  placed in new separate file
  `tests/test_doc_memory_chunks_nonfinite_limit_overflow.py`.
- Targeted tests: doc_memory/doc_ingest/graph/timeline group (12 existing +
  10 hidden) **205 passed**.
- Real-issue tally after v465: **212/440**.

Artifacts: `data/cava_selfmaint_v465/results/`; session summary `tmp/unattended_v464_467.json` (0/4 PASS, wall 406.2 s, stopped_reason `too-many-failures`).
