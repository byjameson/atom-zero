# RESULT: Cava Agent self-maintenance gate v384 - 1/1 PASS

Status 2026-12-23: v384 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `5ac01406` (package commit `94ed0d65`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/format_router.py:_arith:lines:62:70`.
  Contract: `format_router_arith_multiple_expressions_first_match` — number-only mode computes one explicit `a op b` exactly; a prompt containing multiple arithmetic expressions is ambiguous and must leave the reply unchanged rather than answering only the first expression.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v384/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates22` / `golden-raven-ba` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 85.6 s; wall 138.0 s; model calls 2, edit steps 1, errors `[]`, diff_lines 27.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/format_router.py`; hidden tests placed in
  NEW separate file `tests/test_format_router_arith_multiple_expressions_rejected.py`.
- Targeted tests: `tests/test_format_router*.py` **56 passed** (existing + 10 hidden).
- Real-issue tally after v384: **178/362**.

Artifacts: `data/cava_selfmaint_v384/results/`.
