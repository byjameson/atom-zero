# Pre-registration: Cava Agent self-maintenance gate v37

Frozen 2026-12-15, before the v37 hidden tests are authored and before any v37
run. v1-v36 tasks are not reused. This is a **three-region** real-issue gate on
`chat_human.ChatHuman.set_task_priority`, `set_task_tags` and
`reschedule_task`: all three mutate the stored task and then return the
**internal task dict** by reference. The 14B teacher works with
`MAX_NEW=2048`, the hardened last-two-fences parser, the strict region
semantics from v36 (full blocks are rejected), incremental checkpoints, 600 s
budget, preserve pre-checks, `--guard-attr copy` and a preservation contract.
Every region must be repaired for the suite to pass.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  three `--replace-region` targets, `find:` selectors, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `self.save` and `task` in all
  three methods (verified).
- Hidden tests copied into `tests/test_cava_v37_t1.py` before the run and
  read-only. The suite mutates each returned dict and checks
  `chat.data["tasks"]`, plus a persistence test that calls `add_task` after
  the mutation and reloads the memory file.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per
  region, at most one targeted repair round per region. No human repair after
  a task starts.

## Task

### V37-T1 ChatHuman task updates return internal dicts

Three regions in `src/atomzero/chat_human.py`:

1. `ChatHuman.set_task_priority` — `find:return task`
2. `ChatHuman.set_task_tags` — `find:return task`
3. `ChatHuman.reschedule_task` — `find:return task`

Current defect: each method updates the live task in `self.data["tasks"]`,
saves, and returns that same dict. A caller mutating the result changes the
stored task; the next save persists the mutation.

Required behavior:

- Each method returns an independent copy of the updated task; every field
  (`id`, `text`, `status`, `created`, `completed`, `due`, `priority`, `tags`
  and the per-method stamp) keeps its value.
- `self.data["tasks"]` keeps the values the methods just wrote after callers
  mutate the returned dict.
- Missing ids still return `None`; invalid priority/due still raise. The
  `<field> must be ...` errors are unchanged.
- Replace only the three `return task` statements; keep the update and
  `self.save()` logic. Do not change other methods.

The V37-T1 change is three statement-region fixes, so the branch-coverage
guard is not applied; `--preserve` is applied for `self.save` and `task`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: `result = chat.set_task_priority(tid, "high")`;
  then `result["priority"] = "LOW"` must not change
  `chat.data["tasks"][0]["priority"]`. The same for
  `set_task_tags`/`result["tags"].append(...)` and
  `reschedule_task`/`result["due"] = "1999-01-01"`. A later `add_task` save
  must not persist the caller's mutation.
- Deep-copy the returned task (for example via `copy.deepcopy(task)` in this
  module). Do not narrow fields, do not drop `None`/validation behavior.
- Replace only the three `return task` statements; do not alter the updates
  or `self.save()` calls. Returning the current statements unchanged does not
  fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
