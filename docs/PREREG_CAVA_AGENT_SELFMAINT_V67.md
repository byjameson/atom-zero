# Pre-registration: Cava Agent self-maintenance gate v67

Frozen 2026-12-16, before the v67 hidden test package is committed and before any
run. v1-v66 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/briefing.py` `_task_recent`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the open candidate flagged by the new timestamp finder
(`research/timestamp_finder.py`, benchmark 5/5 recall on known fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:parsed = parsed.replace(tzinfo=None)`.
- Hidden tests copied into `tests/test_cava_v67_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### _task_recent drops a timezone offset with replace(tzinfo=None) instead of converting the instant to local time via astimezone()

Repair `_task_recent` in `src/atomzero/briefing.py`.

Current defect: _task_recent drops a timezone offset with replace(tzinfo=None) instead of converting the instant to local time via astimezone().

Required behavior:

- For an aware ISO timestamp, convert with astimezone() before removing tzinfo; equivalent instants must compare consistently with the naive local cutoff.
- Naive and invalid/missing values keep their existing behavior.
- Replace only the parsed.replace(tzinfo=None) assignment in _task_recent.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
