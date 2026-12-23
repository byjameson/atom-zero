# RESULT: Cava Agent self-maintenance gate v395 - 1/1 FAIL

Status 2026-12-23: v395 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: region block does not parse: invalid syntax (<unknown>, line 1)` and the final diff was empty, leaving base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `80600378` (package commit `a7dcdebe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/audit.py:run_audit:lines:105:105`.
  Contract: `run_audit()` records expected bad-spec failures per spec so one malformed spec does not abort the audit; unexpected programming errors still propagate. The sibling `aisc_coverage.coverage_report()` treats `OverflowError` (e.g. non-finite numeric values) as an expected per-spec failure.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v395/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates24` / `gentle-hawk-d4` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 87.6 s; wall 135.5 s; model calls 3, edit steps 2, errors `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)", ...]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/audit.py` (add `OverflowError` to the per-spec except tuple); hidden tests placed in
  NEW separate file `tests/test_audit_run_audit_overflow_error.py`.
- Targeted tests: `tests/test_audit*.py` **32 passed** (existing + 11 hidden).
- Real-issue tally after v395: **183/373**.

Artifacts: `data/cava_selfmaint_v395/results/`; session summary `tmp/unattended_v392_395.json` (stopped_reason `too-many-failures`, wall 636.8 s).
