# RESULT: Cava Agent self-maintenance gate v425 - 1/1 FAIL

Status 2026-12-24: v425 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model shadowed `NUMBER_RE` locally inside `_numbers` with a stricter thousands-group regex (`\d{1,3}(?:,\d{3})*...`), but hidden controls (e.g. single-separator `1,25` and other cases) failed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `471eec0e` (package commit `9b70bdae`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/answerability.py:_numbers:lines:86:86`.
  Contract: multi-separator numbers must remain one token (`novel_number`/`answer_candidate_count` correct); simple decimals, single commas, percents, hyphen codes, years, empty inputs and plain integers stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v425/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates32` / `noble-raven-b6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 85.0 s; wall 108.4 s; model calls 4, edit steps 1, errors `[]`, diff_lines 12.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/answerability.py` (`_numbers` uses `\b\d+(?:[.,]\d+)*\b`); hidden tests placed in
  new separate file `tests/test_answerability_numbers_multi_separator.py`.
- Targeted tests: `tests/test_answerability*.py`, `test_real_issue_regressions.py` **234 passed** (existing + 12 hidden).
- Real-issue tally after v425: **193/403**.

Artifacts: `data/cava_selfmaint_v425/results/`; session summary `tmp/unattended_v424_427.json` (stopped_reason `too-many-failures`, wall 496.6 s).
