# Pre-registration: Cava Agent self-maintenance gate v458

Frozen 2026-12-24, before the v458 hidden test package is committed and before
any run. v1-v455 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-74 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7d5147e4`.
- Selector: `--replace-region src/atomzero/tool_planner.py:propose_plan:lines:182:187`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_tool_planner_propose_plan_deep_provider_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### tool_planner.propose_plan deep provider JSON recursion

In `src/atomzero/tool_planner.py`, `propose_plan()` calls `_extract_json(raw)` without a RecursionError guard; deeply nested provider JSON makes `json.JSONDecoder().raw_decode` raise RecursionError across the untrusted-provider boundary instead of ToolPlanError. Deep provider JSON text (arrays/objects, in prose or steps) must raise ToolPlanError and never RecursionError; valid fenced/prose/direct plans, unknown tools/extra fields, invalid provider inputs and direct nested-object validation stay unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
