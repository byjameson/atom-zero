# Pre-registration: Cava Agent self-maintenance gate v69

Frozen 2026-12-16, before the v69 hidden test package is committed and before any
run. v1-v66 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/briefing.py` `build_weekly_review`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the open candidate flagged by the new timestamp finder
(`research/timestamp_finder.py`, benchmark 5/5 recall on known fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:anchor = now.replace(tzinfo=None)`.
- Hidden tests copied into `tests/test_cava_v69_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### build_weekly_review's datetime now branch strips tzinfo without astimezone(), so two equivalent aware datetimes with different offsets produce different cutoffs; the string branch converts correctly

Repair `build_weekly_review` in `src/atomzero/briefing.py`.

Current defect: build_weekly_review's datetime now branch strips tzinfo without astimezone(), so two equivalent aware datetimes with different offsets produce different cutoffs; the string branch converts correctly.

Required behavior:

- Convert an aware datetime now with astimezone() before removing tzinfo, matching the string branch.
- Equivalent aware datetimes with different offsets must yield identical task counts.
- Replace only the anchor assignment in the datetime branch; keep naive datetimes and the string branch.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
