# Pre-registration: Cava Agent self-maintenance gate v159

Frozen 2026-12-18, before the v159 hidden test package is committed and
before any run. v1-v158 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/plan_audit.py:load_session_plan_runs:find:return [dict(run) for run in runs[-limit:] if isinstance(run, dict)]`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### The plan-run limit counts malformed entries

`load_session_plan_runs` in `src/atomzero/plan_audit.py` slices the raw list
with `runs[-limit:]` and only then filters out entries that are not objects.
A corrupt trailing entry therefore consumes one slot of the limit: with
`limit=1` and `[{"status": "ok"}, "corrupt"]` the function returns `[]` and a
valid run silently disappears from the audit trail.

Replace the selected return statement so the limit is applied after the
filtering: only valid object entries count, and the newest valid runs are
still returned in the same order.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
