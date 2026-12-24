# Pre-registration: Cava Agent self-maintenance gate v462

Frozen 2026-12-24, before the v462 hidden test package is committed and before
any run. v1-v459 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-75 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7b89a93e`.
- Selector: `--replace-region src/atomzero/agent_runtime.py:AgentSession._list_weekly_reports:lines:719:723`.
- Hidden tests (9 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_agent_runtime_list_weekly_reports_nonfinite_limit_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_runtime._list_weekly_reports non-finite limit

In `src/atomzero/agent_runtime.py`, `AgentSession._list_weekly_reports()` converts `int(limit)` under `except (TypeError, ValueError)` only; inf/-inf raise OverflowError, escaping instead of returning the friendly `Report limit must be a positive integer.` block. Non-finite limit must return the friendly error block (`Report limit must be a positive integer.`, empty tool_calls/sources/evidence) and never OverflowError; bad strings/None/nan, zero/negative limits, integral floats, clamping to 100 and default limit 10 stay unchanged.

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
