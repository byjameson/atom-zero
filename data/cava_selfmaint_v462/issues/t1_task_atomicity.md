# agent_runtime._list_weekly_reports non-finite limit

In `src/atomzero/agent_runtime.py`, `AgentSession._list_weekly_reports()` converts `int(limit)` under `except (TypeError, ValueError)` only; inf/-inf raise OverflowError, escaping instead of returning the friendly `Report limit must be a positive integer.` block.

Non-finite limit must return the friendly error block (`Report limit must be a positive integer.`, empty tool_calls/sources/evidence) and never OverflowError; bad strings/None/nan, zero/negative limits, integral floats, clamping to 100 and default limit 10 stay unchanged.
