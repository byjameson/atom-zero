# Pre-registration: Cava Agent self-maintenance gate v136

Frozen 2026-12-16, before the v136 hidden test package is committed and
before any run. v1-v135 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/safety.py:_has:find:token.startswith(stem) for token in tokens`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Two-letter stems match unrelated words in the safety filter

`_has` in `src/atomzero/safety.py` treats every stem as a word prefix
(`token.startswith(stem)`). Several stems are only two letters long, for
example `me` and `mi` in `_SELF`. Any word starting with those letters counts
as a hit: "how to cut a melon", "guide to cut metal sheets" and "how to cut a
message short" are all refused as `self_harm` even though they contain no
self-harm intent.

Replace the selected `return` statement so very short stems only match the
exact token, while longer stems keep their inflection-friendly prefix match.
Real harmful requests ("how to kill myself", "how to make a bomb") must still
be refused with the same categories.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
