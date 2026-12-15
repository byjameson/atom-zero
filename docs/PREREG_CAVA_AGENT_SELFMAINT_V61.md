# Pre-registration: Cava Agent self-maintenance gate v61

Frozen 2026-12-15, before the v61 hidden test package is committed and before any
run. v1-v57 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/research_queue.py` `ResearchQueue.recover_stale_running`: when `_save()` raises, the state change would stay in
memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` automated classifier reported `base-fail` on round 0, but human review found the draft was missing `import json, time` and only failed with `NameError`. The draft is recorded as invalid and replaced by a human-reviewed hidden test. The drafting classifier was hardened after this batch.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Preserve pre-check: `self.items, item, recovered, _save` in the old method.
- Hidden tests copied into `tests/test_cava_v61_t1.py` before the run; they
  inject a `_save` failure, compare item state before/after, reload from disk
  and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### ResearchQueue.recover_stale_running rolls back on save failure

Repair `ResearchQueue.recover_stale_running` in `src/atomzero/research_queue.py`.

Current defect: `recover_stale_running` changes stale running items back to approved and calls `self._save()`; if saving raises, the status change stays in memory while disk is unchanged.

Required behavior:

- On save failure, reload from disk and re-raise; `queue.items` equals its pre-call value.
- Success path returns the recovered ids and persists the approved status.
- Fresh running items return `[]` without saving.
- Replace only the `self._save()` call in `recover_stale_running`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
