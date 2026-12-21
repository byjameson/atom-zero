# Pre-registration: Cava Agent self-maintenance gate v241

Frozen 2026-12-21, before the v241 hidden test package is committed and
before any run. v1-v240 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `25d3a517` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/doctor.py:check_docs_index:lines:146:160` (DocMemory open/
  integrity try/except block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doctor_docs_index_mutation_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doctor.check_docs_index mutates existing document index files

`check_docs_index` opens existing paths via `DocMemory(path)` which creates
tables/migrations, converting empty/unrelated/partial files into valid or
modified indexes.

`doctor.check_docs_index` must validate an existing document index without
creating tables or modifying file bytes, returning `fail` for empty,
unrelated-SQLite or partial-schema files while preserving `ok`/`fail` behavior
for valid indexes.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
