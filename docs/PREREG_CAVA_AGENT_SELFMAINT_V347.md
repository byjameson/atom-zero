# Pre-registration: Cava Agent self-maintenance gate v347

Frozen 2026-12-23, before the v347 hidden test package is committed and before
any run. v1-v345 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-46 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `2c888caf`.
- Selector: `--replace-region src/atomzero/briefing.py:_task_overdue:lines:257:259`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_task_overdue_null_status_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing._task_overdue misclassifies null/empty status tasks

briefing._task_overdue treats status None or empty as not open while the rest of briefing.py normalizes missing/null/empty status to 'open', so overdue tasks with null status are missed in CSV/Markdown views.

_task_overdue must treat missing/null/empty status as 'open', keeping explicit 'open' overdue, 'done' not overdue, and today/future/undated tasks not overdue, in direct checks and CSV/Markdown rendering.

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
