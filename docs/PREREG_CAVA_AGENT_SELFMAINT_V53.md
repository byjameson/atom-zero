# Pre-registration: Cava Agent self-maintenance gate v53

Frozen 2026-12-15, before the 53 hidden tests are authored and
before any run. v1-v51 tasks are not reused. This is a **single-region
error-path** gate on `src/atomzero/research_queue.py` `ResearchQueue.approve`: when `_save()`
raises, the status change stays in memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` produced a `base-fail` test on
**round 0**; the draft was accepted **unchanged** after review (scale batch:
4/5 base-fail).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, fixed fence parser,
  strict region semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the commit that adds this file.
- Preserve pre-check: `self.items`, `item`, `_save` in the old method.
- Hidden tests copied into `tests/test_<gate>_t1.py` before the run; they inject
  a `_save` failure, compare the item list and reload state.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, T4 x2, temperature 0,
  fresh tunnel; preflight `/health` + `/generate` before the first task.
- One plan call, one region edit, up to two repair rounds; no human repair
  after the task starts.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### ResearchQueue.approve keeps the status change when saving fails

Repair the `self._save()` call inside `ResearchQueue.approve` in
`src/atomzero/research_queue.py` (`find:self._save()` scoped to `approve`).

Current defect: ResearchQueue.approve changes the item status and saves. If saving raises, the status change stays in memory while the file on disk is unchanged.

Required behavior:

- When `_save()` raises, `self.items` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: the status change is persisted and returned.
- Replace only the `self._save()` call; do not change other methods.

## Task-specific repair contract

- Exact failing assertion: with `_save` replaced by a function that raises
  `OSError`, `queue.approve(item_id)` raises and the items list equals its pre-call value.
- Reload from disk and re-raise the original exception; do not swallow it.
- Returning the current statement unchanged does not fix the assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
