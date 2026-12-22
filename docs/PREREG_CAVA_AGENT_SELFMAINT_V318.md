# Pre-registration: Cava Agent self-maintenance gate v318

Frozen 2026-12-22, before the v318 hidden test package is committed and before
any run. v1-v315 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-36 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9c6a4233`.
- Selector: `--replace-region src/atomzero/briefing.py:set_task_priority:lines:733:740`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_set_task_priority_id_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing.set_task_priority leaks OverflowError on infinite task IDs

`set_task_priority(data, float("inf"), "high")` and `float("-inf")` raise `OverflowError: cannot convert float infinity to integer` instead of `ValueError("task ID must be an integer")`, including before priority validation.

`set_task_priority` must catch `OverflowError` alongside `(TypeError, ValueError)` around task ID conversion and raise `ValueError("task ID must be an integer")`, preserving all valid/invalid priority and task behaviors.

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
