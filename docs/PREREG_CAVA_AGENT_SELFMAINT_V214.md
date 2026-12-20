# Pre-registration: Cava Agent self-maintenance gate v214

Frozen 2026-12-20, before the v214 hidden test package is committed and
before any run. v1-v213 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `6aa52237` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/curiosity.py:propose_from_gaps:lines:27:27` (the
  `limit = max(1, min(int(limit), 10))` statement inside the try block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_curiosity_propose_nonpositive_limit_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### curiosity.propose_from_gaps proposes one item for limit <= 0

`propose_from_gaps` clamps `limit` with `max(1, min(int(limit), 10))`, so
`limit <= 0` creates one research item and marks one gap proposed.

`propose_from_gaps` must return `proposed: []` with no `queue.add`/
`gaps.mark_proposed` calls for `limit <= 0`, while preserving positive-limit
ordering/capping, `min_count`, and `pages` validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
