# RESULT: Cava Agent self-maintenance gate v417 - 1/1 FAIL

Status 2026-12-23: v417 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `abdbfd72` (package commit `ec9482b1`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/answerability.py:_years:lines:106:107`.
  Contract: `_years()` must keep all 1000-2099 years extracted by `_dates()` so historical dates count as novel/type answers; existing 19xx/20xx years, out-of-range years (2100/999), non-year text and existing feature behavior stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v417/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates30` / `brave-orbit-c0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 96.8 s; wall 121.1 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/answerability.py` (`_years` uses `\b(?:1[0-9]{3}|20[0-9]{2})\b`); hidden tests placed in
  new separate file `tests/test_answerability_years_drops_pre1900.py`.
- Targeted tests: `tests/test_answerability*.py`, `test_real_issue_regressions.py` **222 passed** (existing + 11 hidden).
- Real-issue tally after v417: **191/395**.

Artifacts: `data/cava_selfmaint_v417/results/`; session summary `tmp/unattended_v416_419.json` (stopped_reason `completed`, wall 500.1 s).
