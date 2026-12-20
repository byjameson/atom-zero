# Pre-registration: Cava Agent self-maintenance gate v188

Frozen 2026-12-20, before the v188 hidden test package is committed and
before any run. v1-v187 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a3c77238` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.add_file_result:lines:984:985`
  (the `if duplicates: return {` region header).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_sync_stale_duplicate_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.add_file_result leaves a stale source when a synced file becomes duplicate

With `dedupe_across_sources=True`, a content-hash duplicate under another
source returns `skipped: True` without clearing any previous indexed copy
under `indexed_source`. A synced file edited to duplicate another file leaves
stale chunks searchable and visible via `source_evidence`, and
`directory_status` reports `changed=1` without being able to prune it.

Before returning the duplicate result, remove the stale indexed copy for
`indexed_source` (`self.forget(indexed_source)` tolerating `SourceNotFound`),
while fresh duplicate skipping and unchanged-file sync behavior stay
unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
