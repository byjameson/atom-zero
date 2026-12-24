# Pre-registration: Cava Agent self-maintenance gate v472

Frozen 2026-12-24, before the v472 hidden test package is committed and before
any run. v1-v471 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-78 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dc82e97b`.
- Selector: `--replace-region src/atomzero/agent_bridge.py:_load_plan:lines:176:179`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_agent_bridge_load_plan_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_bridge._load_plan deep JSON recursion

In `src/atomzero/agent_bridge.py`, `_load_plan()` calls `json.loads(raw)` unguarded; deeply nested plan JSON raises RecursionError out of _load_plan and main() instead of ValueError and CLI exit code 2. Deeply nested plan JSON (file/stdin) must raise ValueError and CLI exit 2 with `input error:`; valid/BOM/moderate JSON, non-object JSON, malformed JSON and missing files stay unchanged.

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
