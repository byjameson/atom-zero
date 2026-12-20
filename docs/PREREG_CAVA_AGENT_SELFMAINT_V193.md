# Pre-registration: Cava Agent self-maintenance gate v193

Frozen 2026-12-20, before the v193 hidden test package is committed and
before any run. v1-v192 tasks are not reused. This is a single-function gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict function semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4246fc19` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/doc_ingest.py:_markdown_blocks`
  (top-level function, lines 48-79 on current HEAD).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_ingest_markdown_heading_only_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one function edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### Markdown heading-only documents lose their section and leak raw heading markup

`_markdown_blocks` parses heading lines into `section` and omits them from
`current`, so a Markdown document containing only heading(s) yields no normal
blocks. The fallback calls `_block(text)` on the raw original input with no
section, returning `{'text': '# Only heading', 'section': ''}` instead of a
clean block carrying the heading text and section, unlike HTML/DOCX
heading-only documents which already return `text='Only heading',
section='Only heading'`.

When Markdown extraction produced no blocks but a heading section was seen,
emit a block from the final heading text with that heading as section
(without raw `#` markup) before the raw fallback, preserving heading-plus-body
and plain Markdown extraction.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
