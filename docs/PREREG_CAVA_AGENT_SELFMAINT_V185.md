# Pre-registration: Cava Agent self-maintenance gate v185

Frozen 2026-12-19, before the v185 hidden test package is committed and
before any run. v1-v184 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/relations.py:extract_relations`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### extract_relations scans only the first 50 chunks of a long source

`extract_relations` in `src/atomzero/relations.py` fetches source evidence
with `docs.source_evidence(source, limit=50)["data"]` and never scans later
chunks. A real source with more than 50 chunks silently loses relations that
appear after the first 50 chunks.

Keep the source-evidence fetch for late/unknown source handling, but
supplement it with matching rows from `docs.chunks(5000)` (deduped by
source/page/section/chunk) so all chunks of a long source are scanned;
unknown-source behavior and short sources must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
