# Pre-registration: Cava Agent self-maintenance gate v260

Frozen 2026-12-21, before the v260 hidden test package is committed and
before any run. v1-v258 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e5bd6176` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/evaluation.py:load_archive:lines:263:266`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_evaluation_load_archive_unicode_split_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### evaluation.load_archive splits on Unicode line separators

`load_archive` calls `splitlines()`, splitting valid JSON containing
U+2028/U+2029/U+0085.

`load_archive` must split gate-archive JSONL records only on actual LF
newlines so U+2028/U+2029/U+0085 inside JSON strings and keys are preserved,
while keeping missing-file empty list, blank-line skipping, CRLF handling, and
malformed-JSON/non-object ValueError behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
