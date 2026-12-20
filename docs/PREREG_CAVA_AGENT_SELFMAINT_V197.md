# Pre-registration: Cava Agent self-maintenance gate v197

Frozen 2026-12-20, before the v197 hidden test package is committed and
before any run. v1-v196 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `d021c4ce` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.find_by_content_sha:lines:1240:1242`
  (complete statements: normalize/validate `sha`; class method).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_sha_hex_validation_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### find_by_content_sha accepts 64-character non-hex digests and misses uppercase hex

`DocMemory.find_by_content_sha` validates only `len(sha) != 64` despite
promising a 64-character hex digest, so non-hex 64-char strings silently
return `[]` instead of raising `ValueError`, and uppercase valid hex returns
`[]` because stored hashes are lowercase.

Normalize with `strip().lower()` and reject anything not matching 64
lowercase hex characters with `ValueError("sha must be a 64-character hex
digest")`, matching valid hex case-insensitively while preserving
valid/unknown/exclusion behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
