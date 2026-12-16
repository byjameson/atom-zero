# Pre-registration: Cava Agent self-maintenance gate v116

Frozen 2026-12-16, before the v116 hidden test package is committed and
before any run. v1-v115 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/skill_tools.py:date_offset:find:result = base + timedelta(days=days + 7 * weeks)`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### date_offset raises OverflowError for huge day/week offsets

`date_offset` in `src/atomzero/skill_tools.py` accepts integer `days`/`weeks`
values without any magnitude bound and computes
`result = base + timedelta(days=days + 7 * weeks)`. For huge values such as
`days=10**18` or `weeks=10**18` (positive or negative), constructing
`timedelta` or adding it to the date raises `OverflowError` before the existing
`MIN_DATE..MAX_DATE` range check can run and raise `SkillToolError("date out of
range")`. `parse_exact_skill` catches only `(SkillToolError, ValueError)`, so a
frozen date prompt containing an enormous digit count, such as
`Starting from 2024-01-01, advance 999999999999999999 days...`, also raises
`OverflowError` instead of returning `None` as the module contract requires for
out-of-range prompts.

Replace the selected arithmetic assignment (base line 81, selector needle
`result = base + timedelta(days=days + 7 * weeks)`) so the computed day delta is
clamped to a magnitude larger than the full supported 1900-2100 date span
before `timedelta` is constructed (for example `max(-100000, min(100000, days
+ 7 * weeks))`). Because 100000 days exceeds the entire supported span
(approximately 73,414 days), any clamped huge offset still lands outside
`MIN_DATE..MAX_DATE` and is rejected by the existing `SkillToolError("date out
of range")` statement; valid in-range offsets return the same dates as before.
Preserve the integer type checks, ISO-date parsing error handling, range check
and ISO output format. The selected region is only the arithmetic assignment.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
