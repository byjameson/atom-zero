# Pre-registration: Cava Agent self-maintenance gate v103

Frozen 2026-12-16, before the v103 hidden test package is committed and before
any run. v1-v102 tasks are not reused. This is a **single-region source-label**
gate on `src/atomzero/verifier_pipeline.py` `verify_prompt`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/verifier_pipeline.py:verify_prompt:find:if chosen < 3`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### verifier_pipeline.py `verify_prompt` labels sampled entries by source

`verify_prompt` in `src/atomzero/verifier_pipeline.py` decides whether the
chosen candidate is an unchanged adapter answer with a hard-coded `chosen < 3`
index check. With `samples > 0`, `_flatten` returns `3 * (1 + samples)`
entries, so a passing sampled answer at index 3 or later is mislabeled
`"repair"` instead of its adapter name (`"base"`, `"format"` or `"hard"`).

Required behavior:

- Replace the source-label block with a check that treats any chosen entry
  within the original flattened list that still equals `flat[chosen]` as the
  original adapter `names[chosen]`:
  `if chosen < len(flat) and candidates[chosen] == flat[chosen]`.
- Leave the `"repair"` and retry labels unchanged.
- Replace only the `if chosen < 3` / `elif` / `else` source-label block in
  `verify_prompt`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
