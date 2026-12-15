# Pre-registration: Cava Agent self-maintenance gate v70

Frozen 2026-12-16, before the v70 hidden test package is committed and before any
run. v1-v66 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/priority.py` `_age_days`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the open candidate flagged by the new timestamp finder
(`research/timestamp_finder.py`, benchmark 5/5 recall on known fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:then = datetime.strptime`.
- Hidden tests copied into `tests/test_cava_v70_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### _age_days requires strict strptime('%Y-%m-%dT%H:%M:%S'), so valid trailing-Z, offset and fractional-second valid_from values silently get zero age instead of the age bonus

Repair `_age_days` in `src/atomzero/priority.py`.

Current defect: _age_days requires strict strptime('%Y-%m-%dT%H:%M:%S'), so valid trailing-Z, offset and fractional-second valid_from values silently get zero age instead of the age bonus.

Required behavior:

- Parse valid_from with ISO semantics: normalize trailing Z/z, accept offsets and fractional seconds, treat naive values as UTC.
- Trailing-Z/offset/fractional values get the same age score as the equivalent naive UTC value; invalid values still return 0.0.
- Replace only the then = datetime.strptime(...) statement in _age_days.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
