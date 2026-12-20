# Pre-registration: Cava Agent self-maintenance gate v196

Frozen 2026-12-20, before the v196 hidden test package is committed and
before any run. v1-v195 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `89a35c20` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/timeline.py:extract_timeline:lines:58:60` (complete
  statements: events init, matched_source, chunks-loop header; top-level
  function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_timeline_long_source_scan_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### extract_timeline(source=...) only scans the first 5000 global chunks

`extract_timeline` builds events from `docs.chunks(5000)` and applies the
`source` filter after that capped scan. Any source indexed after the first
5000 chunks is never seen (`SourceNotFound` for a real source; unfiltered
timelines silently miss later dated chunks).

When `source` is supplied, scan source-specific evidence (supplement
`docs.source_evidence(source, limit=50)` with matching rows from
`docs.chunks(5000)`, deduped by source/page/section/chunk) so a source indexed
after the generic page still yields its dated events, while genuinely missing
sources still raise `SourceNotFound` and short-source behavior is unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
