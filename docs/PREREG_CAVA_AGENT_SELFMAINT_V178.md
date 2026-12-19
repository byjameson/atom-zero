# Pre-registration: Cava Agent self-maintenance gate v178

Frozen 2026-12-19, before the v178 hidden test package is committed and
before any run. v1-v177 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/contradictions.py:_numbers_and_measures`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### negative sign dropped for numbers and measures in contradictions

`_numbers_and_measures` in `src/atomzero/contradictions.py` matches
`MEASURE_RE` from the first digit, so a leading minus sign is never captured.
`-5%` and `5%` both become `percent:5`, and `-1,500 dollars` and `1,500
dollars` both become `1500`; `compare_sources` therefore reports no
`numeric_mismatch` for them.

Preserve a leading minus sign (`-` or Unicode minus, optionally after a
currency symbol) when extracting numbers and measures so opposite-sign values
conflict, while dates, ranges, and identifiers such as `W-7781` or `3-5` stay
unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
