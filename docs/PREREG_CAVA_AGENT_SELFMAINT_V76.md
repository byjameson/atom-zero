# Pre-registration: Cava Agent self-maintenance gate v76

Frozen 2026-12-16, before the v76 hidden test package is committed and before any
run. v1-v74 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/research_queue.py` `ResearchQueue.recover_stale_running`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:started = time.mktime(time.strptime(`.
- Hidden tests copied into `tests/test_cava_v76_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### research_queue.py `ResearchQueue.recover_stale_running` parses started_at with strict time.strptime('%Y-%m-%dT%H:%M:%S')

Repair `ResearchQueue.recover_stale_running` in `src/atomzero/research_queue.py`.

Current defect: research_queue.py `ResearchQueue.recover_stale_running` parses started_at with strict time.strptime('%Y-%m-%dT%H:%M:%S'), so valid ISO timestamps with trailing Z, offset or fractional seconds fail and become started=0.0, causing fresh running items to be recovered as stale.

Required behavior:

- Parse started_at with ISO semantics: normalize trailing Z/z to +00:00, accept offsets and fractional seconds, convert to a POSIX timestamp (naive values keep local-time semantics, aware values use their UTC instant).
- Recent Z/offset/fractional running items must not be recovered; old Z and naive local items must still be recovered; invalid values keep the existing started=0.0 fallback.
- Replace only the started = time.mktime(time.strptime(...)) assignment in recover_stale_running.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
