# RESULT: Cava Agent self-maintenance gate v474 - 1/1 PASS

Status 2026-12-24: v474 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates44`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `json.loads(raw)` in `try/except RecursionError` raising `ValueError("JSON is too deeply nested")`, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `dc82e97b` (package commit `19448952`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_load_json:lines:594:597`.
  Contract: deeply nested JSON (file/stdin) must raise ValueError and never RecursionError; valid/BOM/moderate JSON, non-object JSON, malformed JSON and missing files stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v474/hidden/test_t1.py` (base 4 failed/6 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates44` / `zesty-hawk-13` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 62.5 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 16.
- Model diff: `try: data = json.loads(raw) except RecursionError: raise
  ValueError("JSON is too deeply nested") from None`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/adapter_candidates.py`
  (`except RecursionError as exc: raise ValueError(f"{path}: JSON is nested
  too deeply") from exc`); hidden tests placed in new separate file
  `tests/test_adapter_candidates_load_json_deep_json_recursion.py`.
- Targeted tests: adapter_candidates pattern group (5 existing + 10 hidden)
  **105 passed**.
- Real-issue tally after v474: **217/449**.

Artifacts: `data/cava_selfmaint_v474/results/`; session summary `tmp/unattended_v472_475.json` (2/4 PASS, wall 468.9 s, stopped_reason `completed`).
