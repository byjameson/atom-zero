# RESULT: Cava Agent self-maintenance gate v469 - 1/1 PASS

Status 2026-12-24: v469 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates43`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit stripped a leading BOM with `.lstrip("\ufeff")` and wrapped JSON parsing in `except json.JSONDecodeError` and `except RecursionError` raising ValueError, and all 11 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e15a4119` (package commit `4e5a8bfe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/aisc_spec.py:collect_evidence:lines:167:167`.
  Contract: BOM-prefixed profiles must load; deeply nested JSON must raise ValueError (CLI returns 2 with an `error:` message) and never RecursionError; valid/malformed/non-object JSON, missing files/keys and value/date validation stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v469/hidden/test_t1.py` (base 6 failed/5 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates43` / `noble-eagle-ec` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 78.4 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 18.
- Model diff: `json.loads(path.read_text(encoding="utf-8").lstrip("\ufeff"))`
  with `except json.JSONDecodeError` -> `ValueError("Invalid JSON: ...")` and
  `except RecursionError` -> `ValueError("Deeply nested JSON")`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/aisc_spec.py`
  (read with `utf-8-sig` and wrap RecursionError as ValueError); hidden tests
  placed in new separate file
  `tests/test_aisc_spec_collect_evidence_bom_deep_json_recursion.py`.
- Targeted tests: aisc pattern group (9 existing + 11 hidden) **100 passed**.
- Real-issue tally after v469: **214/444**.

Artifacts: `data/cava_selfmaint_v469/results/`; session summary `tmp/unattended_v468_471.json` (3/4 PASS, wall 433.5 s, stopped_reason `completed`).
