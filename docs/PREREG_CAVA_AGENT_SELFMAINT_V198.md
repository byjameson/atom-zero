# Pre-registration: Cava Agent self-maintenance gate v198

Frozen 2026-12-20, before the v198 hidden test package is committed and
before any run. v1-v197 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4a7e355d` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/contradictions.py:extract_claims:lines:333:336` (complete
  statements: chunks scan and missing-source guard; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_contradictions_extract_claims_late_source_t1.py`
  before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### extract_claims only scans the capped first 5000 chunks

`extract_claims` builds chunks from `docs.chunks(5000)` and filters by
`source` afterwards; a source indexed after 5000 other chunks raises
`ValueError("source not found: <source>")` despite existing, and
`compare_sources(..., against=late_source)` fails through this call.

Fetch source-specific evidence via
`docs.source_evidence(source, limit=50)["data"]` first and supplement with
matching rows from `docs.chunks(5000)`, deduped by (source, page, section,
chunk), preserving old scan path for fake stores without `source_evidence`,
missing-source error, and short-source behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
