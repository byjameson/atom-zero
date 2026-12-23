# RESULT: Cava Agent self-maintenance gate v356 - 1/1 FAIL

Status 2026-12-23: v356 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The model's edit and repair both returned `ValueError: edit produced no change`, leaving hidden tests at 5 failed / 5 passed (diff_lines 0). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `b9dc6cb2` (package commit `5a83b258`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/answerability.py:_normalize_profile:lines:329:345`. Contract: `answerability_prevalence_huge_int_overflow`.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v356/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates16` / `lunar-comet-35` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 91.9 s; wall 125.3 s; model calls 3,
  edit steps 2, errors `['ValueError: edit produced no change', 'ValueError: edit produced no change']`.
- Trace: baseline 5 failed / 5 passed; first edit produced no change (`ValueError: edit produced no change`); repair edit produced no change too; final hidden tests stayed 5 failed / 5 passed; diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/answerability.py`; hidden tests placed in
  NEW separate file `tests/test_answerability_prevalence_huge_int_overflow.py`.
- Targeted tests: `tests/test_answerability*.py` **81 passed** (existing + 10 hidden).
- Real-issue tally after v356: **165/334**.

Artifacts: `data/cava_selfmaint_v356/results/`.
