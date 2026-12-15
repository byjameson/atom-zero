# Pre-registration: Cava Agent self-maintenance gate v57

Frozen 2026-12-15, before the v57 hidden tests are authored and before any
run. v1-v55 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/knowledge_gaps.py` `KnowledgeGapStore.mark_proposed`: when `_save()` raises, the status change
stays in memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` produced a `base-fail` test on
**round 0**; the draft was accepted unchanged (scale batch: 2/3 accepted,
1 model timeout).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, fixed fence parser,
  strict region semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the commit that adds this file.
- Preserve pre-check: `self.items`, `item`, `_save` in the old method.
- Hidden tests copied into `tests/test_cava_selfmaint_v57_t1.py` before the run; they
  inject a `_save` failure, compare the item list and reload state.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS relay tunnel, preflight
  `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### KnowledgeGapStore.mark_proposed keeps the status change when saving fails

Repair the `self._save()` call inside `KnowledgeGapStore.mark_proposed`.

Current defect: the status change is written to `self.items` before
`_save()`; if saving raises, memory and disk diverge.

Required behavior:

- On save failure, reload from disk (`self._reload()`) and re-raise; the item
  list equals its pre-call value.
- Success path unchanged.
- Replace only the `self._save()` call; do not change other methods.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
