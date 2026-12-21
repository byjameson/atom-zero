# Pre-registration: Cava Agent self-maintenance gate v251

Frozen 2026-12-21, before the v251 hidden test package is committed and
before any run. v1-v249 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e2a765dd` (product HEAD before this
  package).
- Selector: `--replace-region src/atomzero/version_diff.py:split_blocks:lines:38:38`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_version_diff_split_blocks_separators_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### version_diff.split_blocks rewrites Unicode line separators

`split_blocks` uses `raw.splitlines()` and `"\n".join(...)`, converting
U+2028/U+2029/U+0085 inside a paragraph to real newlines.

`split_blocks` must split paragraphs and normalize horizontal whitespace
without altering Unicode line-separator characters (U+2028/U+2029/U+0085)
inside a block or converting them to `\n`, while preserving CRLF/CR handling,
blank-paragraph splitting and empty/non-string behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
