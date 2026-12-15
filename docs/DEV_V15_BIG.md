# Dev diagnostic: v15 with a 1280-token edit budget

Status 2026-12-15. This is **not** a gate result and does not change the v15
score (0/1). The consumed v15 task was reused only to test the `MAX_NEW` and
SYSTEM prompt changes.

## Changes tested

- `research/cava_function_agent.py`: `MAX_NEW = 1280` (was 512).
- `SYSTEM`: explicitly says not to return import lines.

## Run

- Base worktree: `6a87f5ea` (v15 pre-registration).
- Task: V15-T1 `extractive_summary_units` char budget.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit, fresh tunnel, temperature 0.

## Result

`passed=False`.

- The first edit now **applied and passed the shape guard** (the old 512-token
  limit had truncated the reply and lost the final return).
- The generated function still failed the hidden tests (a trailing space in
  the joined text and incorrect first-sentence truncation behavior).
- The repair returned the same body (`function body unchanged`).
- Trace: `data/cava_selfmaint_v15/dev/big_budget_dev.json`.

## Interpretation

The output-budget fix removes the truncation blocker, but 14B still fails this
long-function logic task. The next gate needs a new issue; no capability claim
follows from this diagnostic.
