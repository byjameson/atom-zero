# RESULT: Cava Agent self-maintenance gate v473 - 1/1 PASS

Status 2026-12-24: v473 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates44`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `json.loads(raw)` in `try/except RecursionError` raising `RunnerError`, and all 11 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `dc82e97b` (package commit `19448952`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/agent_runner.py:_load_packet:lines:350:353`.
  Contract: deeply nested packet JSON (file/stdin) must raise RunnerError and never RecursionError; valid/BOM/moderate JSON, non-object JSON (RunnerError), malformed JSON and missing files stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v473/hidden/test_t1.py` (base 5 failed/6 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates44` / `zesty-hawk-13` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 68.4 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 16.
- Model diff: `try: data = json.loads(raw) except RecursionError: raise
  RunnerError("packet must be a JSON object")`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/agent_runner.py`
  (`try/except RecursionError` raising `RunnerError("packet JSON is nested
  too deeply")`); hidden tests placed in new separate file
  `tests/test_agent_runner_load_packet_deep_json_recursion.py`.
- Targeted tests: agent_runner pattern group (2 existing + 11 hidden)
  **78 passed**.
- Real-issue tally after v473: **216/448**.

Artifacts: `data/cava_selfmaint_v473/results/`; session summary `tmp/unattended_v472_475.json` (2/4 PASS, wall 468.9 s, stopped_reason `completed`).
