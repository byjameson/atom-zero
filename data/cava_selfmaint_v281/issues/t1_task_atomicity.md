# agent_runtime.AgentSession._preview_delete_task crashes on malformed task data

In `src/atomzero/agent_runtime.py`, The inline generator calls `int(item.get("id", 0))` and `int(tid)` without guards, so malformed task entries (non-dict, non-numeric or non-finite ids), invalid/non-finite target ids, or a non-list `tasks` field leak `ValueError`, `AttributeError`, `TypeError` or `OverflowError` instead of returning the existing not-found reply.

`AgentSession._preview_delete_task` must convert the target id defensively, iterate task entries with dict checks and exception-guarded id conversion, skip malformed entries, and return the existing "I could not find that task." reply (clearing any old pending action) when no valid target matches, while preserving valid preview replies, task payloads, tool calls, pending-delete state, numeric string id matching, and malformed entries after the target.
