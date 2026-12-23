# RESULT: Cava Agent self-maintenance gate v397 - 1/1 FAIL

Status 2026-12-23: v397 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `69fd98de` (package commit `7295380a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_word_limits:lines:163:185`.
  Contract: `_word_limits()` must let the cue nearest to each `N words` match decide min or max, so a distant `at least` cannot override a nearby `at most 10 words` maximum and prompts with both limits keep both bounds.
- Hidden tests: 14 collected tests in `data/cava_selfmaint_v397/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates25` / `eager-eagle-78` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 90.0 s; wall 120.7 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_verifier.py` (nearest min/max cue distance per match, maximum-frame tail rule preserved); hidden tests placed in
  new separate file `tests/test_instruction_verifier_word_limits_nearest_cue.py`.
- Targeted tests: `tests/test_instruction_verifier*.py` **106 passed** (existing + 14 hidden).
- Real-issue tally after v397: **183/375**.

Artifacts: `data/cava_selfmaint_v397/results/`; session summary `tmp/unattended_v396_399.json` (stopped_reason `completed`, wall 430.7 s).
