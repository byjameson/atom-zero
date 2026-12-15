# Pre-registration: Cava Agent self-maintenance gate v71

Frozen 2026-12-16, before the v71 hidden test package is committed and before any
run. v1-v70 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/adapter_candidates.py` `promote_candidate`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:stamp = (now.strftime`.
- Hidden tests copied into `tests/test_cava_v71_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### promote_candidate formats a timezone-aware datetime with a literal trailing Z without converting to UTC

Repair `promote_candidate` in `src/atomzero/adapter_candidates.py`.

Current defect: promote_candidate formats a timezone-aware datetime with a literal trailing Z without converting to UTC, so a non-UTC offset now is persisted as the wrong instant.

Required behavior:

- When now is a timezone-aware datetime, convert it with astimezone(timezone.utc) before formatting promoted_at as %Y-%m-%dT%H:%M:%SZ.
- Naive datetimes keep their existing UTC interpretation; canonical strings and None keep existing behavior.
- Replace only the stamp assignment statement in promote_candidate.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
