# RESULT: Cava Agent self-maintenance gate v471 - 0/1 FAIL

Status 2026-12-24: v471 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates43`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit was rejected with `ValueError: region block must contain statements, not a full function/class` (it included the full function definition in the region block; diff_lines 20 recorded in the trace), so the hidden tests did not pass. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e15a4119` (package commit `4e5a8bfe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/claims.py:_normalized:lines:48:48`.
  Contract: dotted-I text (and combining dot U+0307) must fold to ASCII 'i' so dotted/ASCII claim IDs match; whitespace, None/empty, other diacritics, punctuation, digits and ASCII IDs stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v471/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates43` / `noble-eagle-ec` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 90.9 s; model calls 4, edit steps 1, errors
  `["ValueError: region block must contain statements, not a full function/class"]`,
  diff_lines 20.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/claims.py`
  (`str(text or "").lower().replace("\u0307", "").split()`); hidden tests
  placed in new separate file
  `tests/test_claims_normalized_turkish_dotted_i_fold.py`.
- Targeted tests: claims pattern group (5 existing + 10 hidden) **69 passed**.
- Real-issue tally after v471: **215/446**.

Artifacts: `data/cava_selfmaint_v471/results/`; session summary `tmp/unattended_v468_471.json` (3/4 PASS, wall 433.5 s, stopped_reason `completed`).
