# RESULT: Cava Agent self-maintenance gate v472 - 0/1 FAIL

Status 2026-12-24: v472 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates44`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The first model edit called `json.loads(raw, recursion_limit=1000)` — `json.loads` does not accept a `recursion_limit` keyword, so hidden tests failed with TypeError; the repair attempt was rejected with `ValueError: edit produced no change` (diff_lines 16 from the faulty first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `dc82e97b` (package commit `19448952`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/agent_bridge.py:_load_plan:lines:176:179`.
  Contract: deeply nested plan JSON (file/stdin) must raise ValueError and CLI exit 2 with `input error:`; valid/BOM/moderate JSON, non-object JSON, malformed JSON and missing files stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v472/hidden/test_t1.py` (base 5 failed/6 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates44` / `zesty-hawk-13` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 112.2 s; model calls 3, edit steps 2, errors
  `["ValueError: edit produced no change"]`, diff_lines 16.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/agent_bridge.py`
  (`try: data = json.loads(raw) except RecursionError as exc: raise
  ValueError("plan JSON is nested too deeply") from exc`); hidden tests placed
  in new separate file
  `tests/test_agent_bridge_load_plan_deep_json_recursion.py`.
- Targeted tests: agent_bridge pattern group (2 existing + 11 hidden)
  **47 passed**.
- Real-issue tally after v472: **215/447**.

Artifacts: `data/cava_selfmaint_v472/results/`; session summary `tmp/unattended_v472_475.json` (2/4 PASS, wall 468.9 s, stopped_reason `completed`).
