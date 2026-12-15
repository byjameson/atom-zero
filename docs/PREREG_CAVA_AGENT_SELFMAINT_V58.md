# Pre-registration: Cava Agent self-maintenance gate v58

Frozen 2026-12-15, before the v58 hidden test package is committed and before any
run. v1-v57 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/knowledge_gaps.py` `KnowledgeGapStore.add`: when `_save()` raises, the state change would stay in
memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` reached `base-fail` on **round 0** (model draft accepted without repair). The draft only checked a shallow new-item rollback; the hidden test was human-expanded to also cover the duplicate-update save path and the success/dedupe/persistence path.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Preserve pre-check: `self.items, item, _save` in the old method.
- Hidden tests copied into `tests/test_cava_v58_t1.py` before the run; they
  inject a `_save` failure, compare item state before/after, reload from disk
  and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### KnowledgeGapStore.add rolls back both save paths on save failure

Repair `KnowledgeGapStore.add` in `src/atomzero/knowledge_gaps.py`.

Current defect: `add` mutates an existing duplicate item or appends a new item, then calls `self._save()` in two places; if saving raises, the mutation stays in memory while the file on disk is unchanged.

Required behavior:

- On save failure, reload from disk (`self._reload()`) and re-raise; `gaps.items` equals its pre-call value.
- Both `self._save()` call sites in `add` are wrapped.
- Success path keeps deep-copied returns, dedupe count, and persistence.
- Replace only the `self._save()` calls in `add`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
