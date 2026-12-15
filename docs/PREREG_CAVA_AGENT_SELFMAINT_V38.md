# Pre-registration: Cava Agent self-maintenance gate v38

Frozen 2026-12-15, before the v38 hidden tests are authored and before any v38
run. v1-v37 tasks are not reused. This is a **single-region** real-issue gate on
`skills.SkillRegistry.list`: the returned entry excludes `_` keys but shares
the nested `triggers` list with the registry. The 14B teacher works with
`MAX_NEW=2048`, the hardened last-two-fences parser, strict region semantics
(full blocks rejected), checkpoints, 600 s budget, preserve checks,
`--guard-attr copy` and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `self.skills`, `startswith`
  and `value` in the old `list` method source (verified).
- Hidden tests copied into `tests/test_cava_v38_t1.py` before the run and
  read-only. The suite mutates the returned `triggers` list and checks
  `registry.skills`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, at
  most one targeted repair round. No human repair after a task starts.

## Task

### V38-T1 SkillRegistry.list shares nested trigger lists

Repair the `return` statement inside `SkillRegistry.list` in
`src/atomzero/skills.py` (`find:return [{key: value for key, value in`
`skill.items()`).

Current defect: the list comprehension filters `_` keys but copies values by
reference, so the returned `triggers` list is the registry's list. A caller
mutation changes `self.skills`.

Required behavior:

- `list()` returns independent entries; the nested `triggers` list is a copy.
- The `_`-prefixed keys stay excluded; every public field (`name`,
  `description`, `triggers`, `prompt`, `system`, `use_context`, `max_chunks`,
  `provider`, `enabled`, `path`) keeps its value.
- The outer list is fresh on every call.
- Replace only the `return` statement; keep the method signature. Do not change
  `_validate_skill`, `from_dir` or other methods.

The V38-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `self.skills`, `startswith` and
`value`. `--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `entry = registry.list()[0]`; then
  `entry["triggers"].append("leak")` must not change
  `registry.skills[0]["triggers"]`.
- Deep-copy the returned entries (for example via JSON round-trip in this
  module) while keeping the `_`-prefix filter and every public field.
- Replace only the `return` statement; do not change validation or loading.
  Returning the current statement unchanged does not fix the failing
  assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
