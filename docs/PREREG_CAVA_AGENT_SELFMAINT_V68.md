# Pre-registration: Cava Agent self-maintenance gate v68

Frozen 2026-12-16, before the v68 hidden test package is committed and before any
run. v1-v66 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/briefing.py` `_source_recent`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the open candidate flagged by the new timestamp finder
(`research/timestamp_finder.py`, benchmark 5/5 recall on known fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:parsed = datetime.fromisoformat(str(value))`.
- Hidden tests copied into `tests/test_cava_v68_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### _source_recent compares an aware ISO parsed timestamp against naive datetime

Repair `_source_recent` in `src/atomzero/briefing.py`.

Current defect: _source_recent compares an aware ISO parsed timestamp against naive datetime.fromtimestamp(cutoff_ts); the TypeError is swallowed and every valid offset-aware old source is reported recent.

Required behavior:

- Normalize trailing Z/z, parse with fromisoformat, and convert aware values with astimezone() before dropping tzinfo for comparison with the naive local cutoff.
- Old aware sources return False, fresh/naive/missing sources keep their behavior, parse errors still return True.
- Replace only the parsed assignment statement in _source_recent.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
