# Pre-registration: Cava Agent self-maintenance gate v236

Frozen 2026-12-21, before the v236 hidden test package is committed and
before any run. v1-v235 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `3e9b2a45` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/instruction_repair.py:_truncate_sentences:lines:101:103`
  (seen/chunk_start init and `_SENTENCE_END_RE.finditer` loop).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_repair_sentence_boundaries_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_repair._truncate_sentences splits decimals and URLs

`_truncate_sentences` uses `_SENTENCE_END_RE` (`[.!?]+`) that splits on
decimal points and URL dots, producing broken truncations and candidates that
fail instruction_check.

`_truncate_sentences` must treat sentence boundaries consistently with
`atomzero.instruction_check.sentences` so decimals and URLs do not split
sentences, while preserving standard sentence truncation, closing quotes,
exact-count no-op and invalid-limit no-op behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
