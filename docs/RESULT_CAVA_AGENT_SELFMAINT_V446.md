# RESULT: Cava Agent self-maintenance gate v446 - 1/1 PASS

Status 2026-12-24: v446 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates37`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit added `RecursionError` to the `load_jsonl()` except tuple, wrapping deep-JSON crashes as `ValueError('... invalid JSON ...')`, and all 12 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `adfd662a` (package commit `3d28f898`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/reliability.py:load_jsonl:lines:357:360`.
  Contract: deeply nested JSON lines must raise ValueError mentioning invalid JSON and the line number (CLI exits 2); malformed JSON, duplicate keys, BOM/valid lines, missing files and non-object entries stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v446/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates37` / `eager-orbit-da` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 64.3 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Model diff: `except (json.JSONDecodeError, ValueError) as exc:` -> adds `RecursionError` to the tuple (same ValueError wrapper).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/reliability.py`
  (separate `except RecursionError` raising `ValueError("... invalid JSON: nesting too deep")`); hidden tests placed in
  new separate file `tests/test_reliability_load_jsonl_deep_json_recursion.py`.
- Targeted tests: reliability pattern group (4 files including 12 hidden) **76 passed**.
- Real-issue tally after v446: **202/421**.

Artifacts: `data/cava_selfmaint_v446/results/`; session summary `tmp/unattended_v444_447.json`.
