# RESULT: Cava Agent self-maintenance gate v494 - 1/1 PASS

Status 2026-12-24: v494 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates49`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model wrapped `json.loads(raw)` in `try/except RecursionError` and raised `RunnerError("Failed to load signals due to deep nesting")`; all 12 hidden tests passed on the first edit. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `1fdb5deb` (package commit `cdc791ab`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/self_improve.py:_load_signals:lines:721:724`.
  Contract: deeply nested JSON from file (incl. UTF-8 BOM, depth 3000) or
  stdin path `-` raises RunnerError mentioning signals, never RecursionError;
  valid dict file/stdin load unchanged, non-dict JSON still raises
  RunnerError, malformed JSON still raises JSONDecodeError.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v494/hidden/test_t1.py` (base 6 passed/6 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates49` / `noble-fox-9c` (node zesty-raven-1c,
  91.224.44.223:40500, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 78.8 s (gate 103.4 s); model calls 2, edit steps 1, errors
  `[]`, diff_lines 16.
- Model diff: `try: data = json.loads(raw) except RecursionError: raise
  RunnerError("Failed to load signals due to deep nesting") from None` —
  hidden 12/12 passed on first edit.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: clean reference fix applied to `src/atomzero/self_improve.py`;
  hidden tests placed in new separate file
  `tests/test_self_improve_load_signals_deep_json_recursion.py`.
- Targeted tests (main, fix sonrası): self_improve pattern group **80 passed**;
  combined audit83 targeted group **375 passed in 99.23s**.
- Real-issue tally after v494: **227/469**.

Artifacts: `data/cava_selfmaint_v494/results/`; session summary `tmp/unattended_v492_495.json` (3/4 PASS, wall 428.8 s, stopped_reason `completed`).
