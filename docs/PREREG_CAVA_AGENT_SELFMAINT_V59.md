# Pre-registration: Cava Agent self-maintenance gate v59

Frozen 2026-12-15, before the v59 hidden test package is committed and before any
run. v1-v57 tasks are not reused. This is a **single-region error-path** gate on
`src/atomzero/knowledge_gaps.py` `KnowledgeGapStore._resolve`: when `_save()` raises, the state change would stay in
memory while the file on disk is unchanged.

Drafting column note: `gate_author --refine` reached `base-fail` on **round 0** (model draft accepted without repair). The hidden test was human-expanded to cover both public callers and persistence.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Preserve pre-check: `self.items, item, _save` in the old method.
- Hidden tests copied into `tests/test_cava_v59_t1.py` before the run; they
  inject a `_save` failure, compare item state before/after, reload from disk
  and check the success path.
- Model: Qwen2.5-Coder-14B-Instruct over the VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- The run is launched through `research/unattended_loop.py` in a bounded
  multi-gate session.

## Task

### KnowledgeGapStore._resolve rolls back on save failure

Repair `KnowledgeGapStore._resolve` in `src/atomzero/knowledge_gaps.py`.

Current defect: `_resolve` (used by `mark_known` and `mark_learned`) mutates status and fields, then calls `self._save()`; if saving raises, the change stays in memory while disk is unchanged.

Required behavior:

- On save failure, reload from disk and re-raise; `gaps.items` equals its pre-call value.
- Works for both `mark_known` and `mark_learned` callers.
- Success path persists status/fields and returns a deep copy.
- Replace only the `self._save()` call in `_resolve`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
