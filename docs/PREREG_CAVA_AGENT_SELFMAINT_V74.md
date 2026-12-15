# Pre-registration: Cava Agent self-maintenance gate v74

Frozen 2026-12-16, before the v74 hidden test package is committed and before any
run. v1-v70 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/priority.py` `rank_tasks`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:scored.sort(key=lambda row:`.
- Hidden tests copied into `tests/test_cava_v74_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### rank_tasks tie-breaks equal-score tasks by the raw valid_from string

Repair `rank_tasks` in `src/atomzero/priority.py`.

Current defect: rank_tasks tie-breaks equal-score tasks by the raw valid_from string, so offset timestamps sort by bytes instead of by instant and the oldest-first order is wrong.

Required behavior:

- Sort equal-score tasks by the UTC instant of valid_from: normalize trailing Z/z, parse ISO offsets and fractional seconds, treat naive values as UTC, and tie-break equivalent instants by id.
- Missing or invalid valid_from values must be tolerated without raising.
- Replace only the scored.sort key statement in rank_tasks.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
