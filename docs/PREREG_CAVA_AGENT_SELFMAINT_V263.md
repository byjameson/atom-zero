# Pre-registration: Cava Agent self-maintenance gate v263

Frozen 2026-12-21, before the v263 hidden test package is committed and
before any run. v1-v261 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b58c7ce2` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_load_examples:lines:596:598`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_adapter_load_examples_unicode_split_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### adapter_candidates._load_examples splits on Unicode separators

`_load_examples` uses `splitlines()`, splitting valid JSON containing Unicode
line separators for files and stdin.

`_load_examples` must split JSONL records only on actual LF newlines so
U+2028/U+2029/U+0085 inside JSON strings and keys are preserved for files and
stdin, while keeping BOM handling, blank-line skipping, CRLF/no-trailing-newline
support, malformed/non-object ValueError and empty-file behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
