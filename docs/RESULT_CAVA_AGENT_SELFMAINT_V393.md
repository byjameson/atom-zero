# RESULT: Cava Agent self-maintenance gate v393 - 1/1 FAIL

Status 2026-12-23: v393 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model edit was rejected with `ValueError: region block must contain statements, not a full function/class`; hidden tests failed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `80600378` (package commit `a7dcdebe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/consensus.py:_compatible:lines:64:66`.
  Contract: `_compatible()` must prevent clustering claims with differing numeric values; numerically equal values written differently (`10`/`10.0`, `1,000`/`1000`, `1,5`/`1.5`) are the same value. The module reuses the claim conflict audit's numeric normalization.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v393/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates24` / `gentle-hawk-d4` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 95.2 s; wall 142.9 s; model calls 4, edit steps 1, errors `["ValueError: region block must contain statements, not a full function/class"]`, diff_lines 22.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/consensus.py` (`_number_value` normalization from `atomzero.contradictions`); hidden tests placed in
  NEW separate file `tests/test_consensus_compatible_numeric_strings.py`.
- Targeted tests: `tests/test_consensus*.py` **38 passed** (existing + 11 hidden).
- Real-issue tally after v393: **183/371**.

Artifacts: `data/cava_selfmaint_v393/results/`; session summary `tmp/unattended_v392_395.json`.
