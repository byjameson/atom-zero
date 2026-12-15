# Pre-registration: Cava Agent harness gate v36

Frozen 2026-12-15, before the v36 hidden tests are authored and before any v36
run. This is a **harness self-maintenance** gate, not a product real-issue
gate: the 14B agent must repair its own `apply_edit` region path so a full
class/method block is rejected explicitly instead of silently falling back to a
whole-method replacement. v1-v35 tasks are not reused. The real-issue tally is
not changed by this gate; it is tracked separately.

## Background (found by v35)

v35's model returned a full `class ChainRecipeRegistry:` block for a
`--replace-region` target. `apply_edit` caught the "full function" error and
fell back to `add_method`, replacing the whole method. The preserve guard then
rejected the edit for a missing token, which hid the real cause. Required
behavior: region targets must surface a clear region/statement error and leave
the file untouched.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, hardened last-two-fences
  parser, incremental checkpoints, 600 s budget, preserve/guard checks and the
  contract.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `replace_region`, `old_text`,
  `selector`, `block` in the old `apply_edit` source (verified).
- Hidden tests copied into `tests/test_cava_v36_t1.py` before the run and
  read-only. The suite covers a full class block, a full method block and a
  legitimate statement block.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, at
  most one targeted repair round. No human repair after a task starts.

## Task

### V36-T1 --replace-region silently falls back to whole-method replacement

Repair the `elif action == "replace_region":` branch inside `apply_edit` in
`research/cava_function_agent.py` using one region edit
(`find:except ValueError as exc:` selects the `try` statement).

Current defect: when `replace_region` raises a "full function" error, the
branch calls `add_method` or `replace_function`, so a region target can replace
a whole method (and the resulting error message points at shape/preserve
checks instead of the real cause).

Required behavior:

- A full class or full method block on a `--replace-region` target raises a
  `ValueError` whose message mentions the region/statement shape.
- The target file is not modified when the block is a full class/method.
- A legitimate statement block still replaces only the selected region.
- No other `apply_edit` behavior changes: `replace`, `add`, `add_method`
  paths keep their current fallbacks and guards.
- Replace only the `try/except` fallback in the region branch with a direct
  `replace_region(...)` call.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `apply_edit(workspace, "replace_region", "m.py",
  "get", "C", full_class_block, selector="find:return item")` currently
  returns silently and rewrites the method; it must raise `ValueError` with a
  region/statement message and leave `m.py` unchanged.
- Do not keep the `add_method`/`replace_function` fallback for region targets.
  Do not change other branches, the shape guard, preserve guard or the no-op
  guard.
- Returning the current branch unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the harness fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
