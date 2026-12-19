# Pre-registration: Cava Agent self-maintenance gate v184

Frozen 2026-12-19, before the v184 hidden test package is committed and
before any run. v1-v183 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/contradictions.py:_numbers_without_dates_and_codes + src/atomzero/contradictions.py:_conflict_reasons`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### numeric measure conflicts dropped with date/code conflicts and hyphenated units

`_conflict_reasons` in `src/atomzero/contradictions.py` suppresses
`numeric_mismatch` whenever a date or identifier mismatch is also present
and `_numbers_without_dates_and_codes` finds no remaining number difference;
measure differences (e.g. 24 months vs 36 months) are therefore dropped when
a date or code also differs. `_numbers_without_dates_and_codes` also treats
hyphenated quantities such as `24-month` as code tokens and strips them,
dropping numeric conflicts such as 24-month vs 36-month behind an identifier
mismatch.

Track measure conflicts in `_conflict_reasons` and never suppress
`numeric_mismatch` when measures conflict, and preserve hyphenated
number-unit tokens (units/scales) when stripping codes so 24-month vs
36-month conflicts are reported; dates, ranges and identifiers like W-7781
or 3-5 stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
