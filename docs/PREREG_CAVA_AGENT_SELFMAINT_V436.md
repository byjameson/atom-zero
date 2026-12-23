# Pre-registration: Cava Agent self-maintenance gate v436

Frozen 2026-12-24, before the v436 hidden test package is committed and before
any run. v1-v435 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-69 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `5850a22d`.
- Selector: `--replace-region src/atomzero/briefing.py:undo_delete_task_tag:lines:510:528`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_undo_delete_task_tag_nonfinite_id_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing.undo_delete_task_tag non-finite id overflow

In `src/atomzero/briefing.py`, `undo_delete_task_tag()` converts session and snapshot task ids with `int(...)` inside `except (TypeError, ValueError)`; non-finite JSON ids such as `1e400` load as `float('inf')` and raise `OverflowError`, escaping undo instead of being skipped like other malformed ids. `undo_delete_task_tag()` must treat non-finite session/snapshot ids as invalid (skip without raising) while restoring valid ids; already/skipped counts, audit events and existing error messages stay unchanged.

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
