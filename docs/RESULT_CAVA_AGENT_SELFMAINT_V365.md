# RESULT: Cava Agent self-maintenance gate v365 - 1/1 PASS

Status 2026-12-23: v365 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit computed the ratio with exact integer arithmetic and all 8 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `a38a1326` (package commit `b6991613`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/reliability.py:_support_ratio:lines:242:242`. Contract: `reliability_support_ratio_huge_int_overflow`.
- Hidden tests: 8 collected tests in `data/cava_selfmaint_v365/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 65.1 s; wall 99.7 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 6 failed / 2 passed; first edit (diff_lines 19) used exact integer numerator/denominator and passed 8/8 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/reliability.py`; hidden tests placed in
  NEW separate file `tests/test_reliability_support_ratio_huge_int_overflow.py`.
- Targeted tests: `tests/test_reliability*.py` **64 passed** (existing + 8 hidden).
- Real-issue tally after v365: **169/343**.

Artifacts: `data/cava_selfmaint_v365/results/`.
