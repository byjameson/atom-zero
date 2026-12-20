# AgentSession.plan_runs returns one run for non-positive limit

In `src/atomzero/agent_runtime.py`, `AgentSession.plan_runs` uses
`limit = max(1, min(int(limit), 20))`, so `limit <= 0` returns the newest
plan-run record instead of `[]`.

`AgentSession.plan_runs` must return `[]` for `limit <= 0`, while preserving
positive limits (newest-first, capped at 20), default behavior, non-list store
handling, dict-only filtering, and deep-copied results.
