# Pre-registration: Cava Agent self-maintenance gate v186

Frozen 2026-12-19, before the v186 hidden test package is committed and
before any run. v1-v185 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/proactive.py:build_candidate`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### build_candidate check-in loses reason when shown with a transient config

The v171 pending-reason fix in `src/atomzero/proactive.py` only covers the
`next_tick` rendering path. The public `build_candidate` path (used by
`should_initiate`/callers) renders a check-in candidate from a transient
`config` without recording `state["pending"]`, so a later `ack` records
`last_reason = ""` and duplicate suppression no longer works.

Record the candidate's reason in `state["pending"]` for the check-in branch
of `build_candidate` before saving, mirroring the next_tick behavior, so an
ack after a transient-config check-in keeps `last_reason = "check_in"` and
`next_tick` reports `blocked_by = "duplicate"`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
