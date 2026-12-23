# RESULT: Cava Agent self-maintenance gate v406 - 1/1 FAIL

Status 2026-12-23: v406 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit attempt was rejected with `ValueError: region block must contain statements, not a full function/class` and the repair with `ValueError: edit produced no change`. The model left a 17-line partial diff that inserted `return None` inside the validation loop instead of reporting unknown-key errors; hidden tests still failed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `f0edd412` (package commit `65905179`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/scoreboard.py:_validate:lines:227:229`.
  Contract: non-string entry keys must be reported as unknown-key validation errors (stringified) instead of raising `TypeError` from `sorted`/`join`; `verify_runs` returns `ok False` errors and `summarize_runs`/`write_jsonl` raise contextual `ValueError`; valid entries and existing validation stay unchanged.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v406/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates27` / `golden-orbit-b0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 98.4 s; wall 128.2 s; model calls 4, edit steps 2, errors `["ValueError: region block must contain statements, not a full function/class", "ValueError: edit produced no change"]`, diff_lines 17.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/scoreboard.py` (`_validate` sorts unknown keys with `key=str` and joins `str(key)` values, reporting unknown-key errors without raising); hidden tests placed in
  new separate file `tests/test_scoreboard_validate_nonstring_entry_keys.py`.
- Targeted tests: `tests/test_scoreboard*.py`, `tests/test_improvement.py` **240 passed** (existing + 13 hidden).
- Real-issue tally after v406: **185/384**.

Artifacts: `data/cava_selfmaint_v406/results/`; session summary `tmp/unattended_v404_407.json` (stopped_reason `completed`, wall 419.0 s).
