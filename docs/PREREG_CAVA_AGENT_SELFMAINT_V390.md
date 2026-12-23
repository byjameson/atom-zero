# Pre-registration: Cava Agent self-maintenance gate v390

Frozen 2026-12-23, before the v390 hidden test package is committed and before
any run. v1-v387 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-57 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `726700d2`.
- Selector: `--replace-region src/atomzero/briefing.py:_task_due_label:lines:93:94`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_task_due_label_null_status_overdue_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing._task_due_label null/empty status overdue marker

In `src/atomzero/briefing.py`, `_task_due_label` checks `task.get("status", "open") == "open"`. A task with `"status": None` or `"status": ""` is open elsewhere but its overdue label omits ` [overdue]` (and the rendered task search view omits it too).

Normalize with `str(task.get("status", "open") or "open") == "open"`.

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
