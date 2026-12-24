# RESULT: Cava Agent self-maintenance gate v442 - 0/1 FAIL

Status 2026-12-24: v442 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates36`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model added `RecursionError` to the except tuple but kept the handler body using `exc.msg`; `RecursionError` has no `.msg` attribute, so deep JSON leaked `AttributeError` instead of `ValueError('invalid JSON ...')`, hidden tests failed, and the repair attempt was rejected with `ValueError: edit produced no change`. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `617d09df` (package commit `5b9cd092`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/escalation.py:_read_json:lines:536:539`.
  Contract: deeply nested JSON from files or stdin must raise `ValueError('invalid JSON ...')` so CLI returns 2; ordinary malformed JSON, empty input, BOM, valid JSON, stdin-once rule and valid CLI decisions stay unchanged.
- Hidden tests: 14 collected tests in `data/cava_selfmaint_v442/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates36` / `zesty-lion-a8` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 74.7 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 13.
- Model diff: `except json.JSONDecodeError as exc:` -> `except (json.JSONDecodeError, RecursionError) as exc:` with same `exc.msg` body (fails on RecursionError).
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/escalation.py`
  (separate `except RecursionError` raising `ValueError(f"invalid JSON in {label}: nesting too deep")`); hidden tests placed in
  new separate file `tests/test_escalation_read_json_deep_json_recursion.py`.
- Targeted tests: escalation pattern group (5 files including 14 hidden) **120 passed**.
- Real-issue tally after v442: **198/417**.

Artifacts: `data/cava_selfmaint_v442/results/`; session summary `tmp/unattended_v440_443.json`.
