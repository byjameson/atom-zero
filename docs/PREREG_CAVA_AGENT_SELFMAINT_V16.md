# Pre-registration: Cava Agent self-maintenance gate v16

Frozen 2026-12-15, before the v16 hidden tests are authored and before any v16
run. v1-v15 tasks are not reused. This is a focused **real-issue** gate on a
different long top-level function (`extractive_summary`, not the v15
`extractive_summary_units`) with the 14B teacher and the 1280-token edit
budget.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=1280`, function/region prompts, `--replace`/`--replace-region`
  (fixed docstring-skipping selector and full-def fallback) and the AST/shape
  guards.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v16_<task>.py` before the run and
  read-only.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V16-T1 extractive summary char-budget consistency

Repair `extractive_summary(...)` in `src/atomzero/doc_memory.py`.

Current defect: `text` is cut at `max_chars`, but the returned `sentences`
list still contains every selected sentence, including sentences absent from
`text` (for example `text='Alpha beta gamma. De'` with all three sentences).

Required behavior:

- `text` equals `" ".join(sentences)` and never exceeds `max_chars`.
- Only sentences represented in `text` remain in `sentences`.
- If the first selected sentence alone is longer than `max_chars`, include a
  truncated copy of that sentence as the only item.
- Keep `max_sentences`, `candidates`, sentence scoring/selection order and the
  non-truncated behavior unchanged.
- Keep the function signature and return shape.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
