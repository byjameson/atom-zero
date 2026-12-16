# Pre-registration: Cava Agent self-maintenance gate v101

Frozen 2026-12-16, before the v101 hidden test package is committed and
before any run. v1-v100 tasks are not reused. This is a **single-region
citation provenance** gate on `src/atomzero/doc_memory.py`
`add_citation_source`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/doc_memory.py:add_citation_source:find:if source is None`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### doc_memory.py `add_citation_source` refreshes provenance on later hits

`add_citation_source` in `src/atomzero/doc_memory.py` merges hits into a
source-keyed citation map. It copies verification provenance fields only
inside `if source is None:`, so later hits for the same source can add pages
and sections but can never refresh verification metadata. A first unverified
hit followed by a verified hit leaves the source row unverified.

Required behavior:

- In `add_citation_source`, run the provenance field loop for every hit while
  creating the source row only once and keeping page/section deduplication.
- Do not overwrite the first title.
- Replace only the `if source is None:` statement and its guarded provenance
  initialization; keep the rest of the merge logic unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
