# Pre-registration: Cava Agent self-maintenance gate v44

Frozen 2026-12-15, before the v44 hidden tests are authored and before any v44
run. v1-v43 tasks are not reused. This is a **three-region** real-issue gate on
the registry constructors: `SkillRegistry.__init__`,
`ChainRecipeRegistry.__init__` and `ToolRegistry.__init__` store the caller's
list by reference, so later mutations of the input list change the registry.
The 14B teacher works with `MAX_NEW=2048`, the hardened parser, strict region
semantics, bounded extra repair round, checkpoints, 600 s budget, preserve
checks and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  three `--replace-region` targets, `find:` selectors, shape/preserve guards,
  `--preserve`, `--contract`, incremental checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `skills`/`recipes`/`tools`
  (constructor parameters and attributes) in the old `__init__` sources.
- Hidden tests copied into `tests/test_cava_v44_t1.py` before the run and
  read-only. The suite builds a registry from a caller-held list, mutates that
  list, and checks the registry (plus a behaviour check that the clone still
  works).
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per region,
  up to two repair rounds. No human repair after a task starts.
- The run is launched through `research/gate_loop.py --validate` then
  `--run` after the package is frozen.

## Task

### V44-T1 registry constructors alias the caller's list

Three regions:

1. `src/atomzero/skills.py:SkillRegistry.__init__:find:self.skills = skills or []`
2. `src/atomzero/skills.py:ChainRecipeRegistry.__init__:find:self.recipes = recipes or []`
3. `src/atomzero/tool_registry.py:ToolRegistry.__init__:find:self.tools = tools or []`

Current defect: each constructor keeps the caller's list object (and the entry
dicts) by reference. A caller who mutates the list after construction changes
the registry.

Required behavior:

- Each constructor stores an independent list of independent entry dicts
  (deep copy). Passing `None`/empty still yields an empty list.
- Clone behaviour is preserved: `list()`, `get()`/`match()` and `save()` on the
  cloned registry still work on copies.
- Replace only the three assignments; keep signatures and the `directory`
  handling. Do not change other methods.

The V44-T1 change is three statement-region fixes, so the branch-coverage guard
is not applied; `--preserve` is applied for the parameter/attribute names.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `source = list(registry.skills)`;
  `clone = SkillRegistry(source)`; `source.append(...)` must not change
  `len(clone.skills)`. The same for `ChainRecipeRegistry` and `ToolRegistry`.
  Entries must be deep-copied so mutating a source entry dict does not change
  the clone.
- Deep-copy the input (`copy.deepcopy(skills) if skills else []` in this
  module; `import copy` already exists in both files). Do not narrow fields.
- Replace only the three assignments. Returning the current statements
  unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
