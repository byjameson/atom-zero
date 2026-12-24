# RESULT: Cava Agent self-maintenance gate v463 - 0/1 FAIL

Status 2026-12-24: v463 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates41`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The first model edit wrapped `json.loads` in `try/except RecursionError` but removed the `target = Path(path)` line while still calling `target.read_text(...)`, so hidden tests failed with `NameError`; the repair attempt was rejected with `ValueError: edit produced no change` (diff_lines 17 from the faulty first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `7b89a93e` (package commit `d734089a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/drift.py:load_profile:lines:37:41`.
  Contract: deeply nested profile JSON must raise ValueError (so CLI `main()` returns 2 with an `input error:` message) and never RecursionError; valid/BOM/moderate-depth profiles, non-object or malformed JSON and missing files stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v463/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates41` / `lunar-comet-3d` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 70.3 s; model calls 3, edit steps 2, errors
  `["ValueError: edit produced no change"]`, diff_lines 17.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/drift.py`
  (`target = Path(path)` retained; `try: data = json.loads(target.read_text(
  encoding="utf-8-sig")) except RecursionError as exc: raise ValueError(
  "drift profile is nested too deeply") from exc`); hidden tests placed in new
  separate file `tests/test_drift_load_profile_deep_json_recursion.py`.
- Targeted tests: drift pattern group (2 existing + 10 hidden) **66 passed**.
- Real-issue tally after v463: **212/438**.

Artifacts: `data/cava_selfmaint_v463/results/`; session summary `tmp/unattended_v460_463.json` (3/4 PASS, wall 392.5 s, stopped_reason `completed`).
