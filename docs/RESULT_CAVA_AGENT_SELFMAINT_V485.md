# RESULT: Cava Agent self-maintenance gate v485 - 1/1 PASS

Status 2026-12-24: v485 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates47`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `float(value)` in `try/except (ValueError, OverflowError)` returning None, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a3062f86` (package commit `e1daa2e7`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_key_copy_rate:lines:391:391`.
  Contract: huge int rates (nested/flat, +/-) must return None without
  OverflowError; evaluate_candidate treats them as missing rates and keeps
  pass/fail/min_key_copy behavior; normal/invalid/malformed controls stay
  unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v485/hidden/test_t1.py` (base 6 failed/4 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates47` / `gentle-hawk-ae` (node eager-hawk-2d,
  105.30.48.146:20010, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 53.4 s (session wall 76.5 s); model calls 2, edit steps 1,
  errors `[]`, diff_lines 16.
- Model diff: `try: number = float(value) except (ValueError, OverflowError):
  return None`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/adapter_candidates.py`
  (`try/except OverflowError: return None` around float conversion); hidden
  tests placed in new separate file
  `tests/test_adapter_candidates_key_copy_rate_huge_int_overflow.py`.
- Targeted tests (main, fix sonrası): adapter_candidates pattern group
  **115 passed** (combined audit81 targeted group 417 passed in 29.00s).
- Real-issue tally after v485: **223/460**.

Artifacts: `data/cava_selfmaint_v485/results/`; session summary `tmp/unattended_v484_487.json` (2/4 PASS, wall 425.6 s, stopped_reason `completed`).
