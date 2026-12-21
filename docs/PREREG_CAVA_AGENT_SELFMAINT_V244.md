# Pre-registration: Cava Agent self-maintenance gate v244

Frozen 2026-12-21, before the v244 hidden test package is committed and
before any run. v1-v243 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `8e9669a0` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/chat_safety_filter.py:respond:lines:136:137` (normalization of
  low string).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_chat_safety_filter_unicode_evasion_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_safety_filter.respond bypassed by Unicode format/fullwidth evasion

`respond` strips only U+200B-U+200D/U+FEFF, so U+2060/U+00AD/U+200E and
fullwidth text split keywords and bypass refusal intent matching.

`chat_safety_filter.respond` must normalize visually equivalent Unicode
(NFKC) and strip all Unicode format (`Cf`) characters before intent matching
so invisible/fullwidth evasions cannot bypass safety intent patterns, while
preserving normal refusals, benign lookalikes and support intents.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
