# Pre-registration: Cava Agent self-maintenance gate v281

Frozen 2026-12-22, before the v281 hidden test package is committed and before
any run. v1-v279 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-24 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `46d3d91c`.
- Selector: `--replace-region src/atomzero/agent_runtime.py:AgentSession._preview_delete_task:lines:1214:1215`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_agent_runtime_preview_delete_task_malformed_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_runtime.AgentSession._preview_delete_task crashes on malformed task data

The inline generator calls `int(item.get("id", 0))` and `int(tid)` without guards, so malformed task entries (non-dict, non-numeric or non-finite ids), invalid/non-finite target ids, or a non-list `tasks` field leak `ValueError`, `AttributeError`, `TypeError` or `OverflowError` instead of returning the existing not-found reply.

`AgentSession._preview_delete_task` must convert the target id defensively, iterate task entries with dict checks and exception-guarded id conversion, skip malformed entries, and return the existing "I could not find that task." reply (clearing any old pending action) when no valid target matches, while preserving valid preview replies, task payloads, tool calls, pending-delete state, numeric string id matching, and malformed entries after the target.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
