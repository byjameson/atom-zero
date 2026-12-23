# RESULT: Cava Agent self-maintenance gate v422 - 1/1 FAIL

Status 2026-12-24: v422 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `b4d70ce5` (package commit `44f77b33`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/defect_scan.py:_group_reads:lines:90:95`.
  Contract: all constant integer positional args of `group()` calls must contribute to the highest read index so multi-arg overreads are reported; clean patterns, zero/negative reads, non-constant args, unrelated calls and compile-error behavior stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v422/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates31` / `swift-matrix-03` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 136.4 s; wall 159.9 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/defect_scan.py` (`_group_reads` loops all constant args); hidden tests placed in
  new separate file `tests/test_defect_scan_group_reads_multiarg.py`.
- Targeted tests: `tests/test_defect_scan*.py` **36 passed** (existing + 11 hidden).
- Real-issue tally after v422: **192/400**.

Artifacts: `data/cava_selfmaint_v422/results/`; session summary `tmp/unattended_v420_423.json` (stopped_reason `completed`, wall 488.3 s).
