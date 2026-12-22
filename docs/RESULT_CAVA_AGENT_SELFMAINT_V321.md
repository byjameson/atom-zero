# RESULT: Cava Agent self-maintenance gate v321 - 0/1 FAIL

Status 2026-12-22: v321 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts returned
empty fenced blocks with no edit applied; hidden tests stayed at baseline. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `b2a4d34e` (package commit `ea381203`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 11 failed, 4 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/ml_safety.py:ModerationHead.score:lines:84:89`.
  Contract: task `ml_safety_moderation_threshold_validation`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v321/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates3` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 87.5 s; wall 112.6 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: empty region block',
  'ValueError: empty region block']`.
- Trace: baseline 4 passed / 11 failed; both model and repair returned empty
  fence markers with no block; final hidden remained 4 passed / 11 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/ml_safety.py` (threshold
  validation finite float in [0, 1], rejecting bools/non-numeric/oversized and
  falling back in HybridSafetyFilter); hidden tests placed in NEW separate file
  `tests/test_ml_safety_moderation_threshold_validation.py`.
- Targeted tests: `tests/test_ml_safety.py
  tests/test_ml_safety_moderation_threshold_validation.py` **20 passed** (5
  prior + 15 hidden).
- Real-issue tally after v321: **149/299** (v320 149/298, v321 0/1 fail).

Artifacts: `data/cava_selfmaint_v321/results/`.
