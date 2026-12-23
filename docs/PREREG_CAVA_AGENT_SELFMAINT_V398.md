# Pre-registration: Cava Agent self-maintenance gate v398

Frozen 2026-12-23, before the v398 hidden test package is committed and before
any run. v1-v395 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-59 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69fd98de`.
- Selector: `--replace-region src/atomzero/briefing.py:_task_list_label:lines:141:141`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_task_list_label_null_status_overdue_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing._task_list_label null/empty status overdue

In `src/atomzero/briefing.py`, `_task_list_label()` computes open status with `task.get("status", "open") == "open"`. A task whose status key is present but null or empty is treated as open everywhere else in briefing.py (`str(task.get("status", "open") or "open")`), but the rendered task-list label omits `, overdue` for those tasks.

Use `str(task.get("status", "open") or "open") == "open"` for `is_open`.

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
