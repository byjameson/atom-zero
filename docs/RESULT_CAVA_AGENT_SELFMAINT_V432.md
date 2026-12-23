# RESULT: Cava Agent self-maintenance gate v432 - 0/1 FAIL

Status 2026-12-24: v432 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates34`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden RecursionError failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `7993d5ee` (package commit `c6cb9dc4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:load_session:lines:1497:1501`.
  Contract: `load_session()` must wrap deeply nested JSON recursion errors as `ValueError` mentioning `cannot read session`; valid/BOM sessions, moderately nested dicts, missing paths, non-dict JSON and ordinary malformed JSON stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v432/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates34` / `cosmic-wolf-c7` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 174.7 s; gate wall 200.8 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0; failed hidden test count 4/10 (base pattern).
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py` (`load_session` catches `RecursionError` alongside `OSError, json.JSONDecodeError` and raises `ValueError("cannot read session: ...")`); hidden tests placed in
  new separate file `tests/test_briefing_load_session_deep_json_recursion.py`.
- Targeted tests: briefing/goal-flow suites **123 passed** (existing + 10 hidden).
- Real-issue tally after v432: **193/410**.

Artifacts: `data/cava_selfmaint_v432/results/`; session summary `tmp/unattended_v432_435.json`.
