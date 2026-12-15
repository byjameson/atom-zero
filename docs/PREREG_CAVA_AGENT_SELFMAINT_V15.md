# Pre-registration: Cava Agent self-maintenance gate v15

Frozen 2026-12-15, before the v15 hidden tests are authored and before any v15
run. v1-v14 tasks are not reused. This is a focused **real-issue** gate on a
long top-level function with the 14B teacher.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  method/function-focused prompts, `--replace`/`--replace-region` (with the
  fixed docstring-skipping region selector and full-def fallback), and the
  AST/shape completeness guard.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v15_<task>.py` before the run and
  read-only.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V15-T1 extractive summary char budget consistency

Repair `extractive_summary_units(...)` in `src/atomzero/doc_memory.py`.

Current defect: `text` is cut at `max_chars`, but `sentences` and `citations`
still contain all selected sentences, including sentences absent from `text`
(for example `text='Alpha beta gamma. De'` with three sentences returned).

Required behavior:

- `text` equals `" ".join(sentence["text"] for sentence in sentences)` and
  never exceeds `max_chars`.
- Only sentences actually represented in `text` remain in `sentences`, and
  `citations` contains exactly the citations for those sentences (unique,
  first-seen order).
- If the first selected sentence alone is longer than `max_chars`, include a
  copy of it truncated to `max_chars` as the only sentence (and its citation).
- Keep `max_sentences`, `candidates`, sentence selection order, and the
  non-truncated behavior unchanged.
- Keep the function signature, return shape and scoring rules.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
