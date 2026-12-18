# Pre-registration: Cava Agent self-maintenance gate v156

Frozen 2026-12-18, before the v156 hidden test package is committed and
before any run. v1-v155 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/scoreboard.py:parse_aisc_summary:find:if counted > total:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### The AISC summary parser accepts counts that do not add up

`parse_aisc_summary` in `src/atomzero/scoreboard.py` only rejects a count that
*exceeds* the spec total. `atomzero.audit` always prints
`total = passed + failed` (errors are a subset of failed), so a summary such
as `"summary: 16 specs, 10 pass, 2 fail"` can only come from a corrupted or
hand-edited line, yet it is recorded as `aisc_passed: 10, aisc_total: 16`.

Replace the selected `if counted > total:` statement so the counts must add
up to the spec total exactly, with a clear `ValueError`. Consistent summaries
(with or without the error group) must keep parsing to the same result.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
