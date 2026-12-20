# Pre-registration: Cava Agent self-maintenance gate v195

Frozen 2026-12-20, before the v195 hidden test package is committed and
before any run. v1-v194 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `54354964` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.search:lines:1647:1650` (complete
  `if` block; class method `DocMemory.search`).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_kind_document_filter_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### DocMemory.search(kind="document") starves documents behind teacher notes

`DocMemory.search` pushes the `kind` filter into SQL for every kind except
`"document"`. With `kind="document"`, FTS fills its candidate window with
teacher notes and the later `allowed()` post-filter removes them, starving
real indexed documents when enough teacher notes match.

Apply the document-kind filter before the FTS candidate limit (matching
sources with `doc_meta.kind = 'document'` OR legacy sources without a
`doc_meta` row) so documents are returned even behind many teacher notes,
preserving teacher filtering and legacy document behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
