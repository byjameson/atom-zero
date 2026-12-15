# Pre-registration: Cava Agent self-maintenance gate v64

Frozen 2026-12-15, before the v64 hidden test package is committed and before any
run. v1-v63 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/research_queue.py` `ResearchQueue.run_approved`: when the first
`_save()` (after the selection loop) raises, approved items would stay marked
`running` in memory while the file on disk still has them `approved`.

Drafting column note: `gate_author --refine` round 0 produced a test that
passed on base because it reloaded before asserting, masking the in-memory
divergence. Round 1 changed the assertion to `queue.items != before_items`,
which made the test base-fail but asserts the **buggy** behavior and would
reject a correct rollback fix. Human review rejected the draft as invalid; the
hidden test was human-authored and base-fail/reference-pass checked before this
pre-registration commit.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Preserve pre-check: `self.items`, `item`, `selected`, `_save` in the old
  method.
- Hidden tests copied into `tests/test_cava_v64_t1.py` before the run; they
  inject a `_save` failure during selection, compare item state before/after,
  reload from disk and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  single-gate session with `--cleanup-cmd`.

## Task

### ResearchQueue.run_approved selection save rolls back on save failure

Repair `ResearchQueue.run_approved` in `src/atomzero/research_queue.py`.

Current defect: `run_approved` marks approved items as running, appends their
ids to `selected`, then calls `self._save()`; if saving raises, the running
status stays in memory while the file on disk still has the approved status.

Required behavior:

- On save failure, reload from disk (`self._reload()`) and re-raise; `queue.items`
  equals its pre-call value and the fetcher is not called.
- Success path still marks the item done and persists it.
- Replace only the first `self._save()` call (after the selection loop) in
  `run_approved`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
