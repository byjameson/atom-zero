# Pre-registration: Cava Agent self-maintenance gate v35

Frozen 2026-12-15, before the v35 hidden tests are authored and before any v35
run. v1-v34 tasks are not reused. This is a **two-region** real-issue gate on
`skills.ChainRecipeRegistry.list` (the `steps` list is shared by reference) and
`skills.ChainRecipeRegistry.get` (returns the internal recipe), using the 14B
teacher, `MAX_NEW=2048`, language-tagged nested-fence parsing, the hardened
last-two-fences block parser, incremental checkpoints, 600 s budget, preserve
pre-checks, `--guard-attr copy`, a full-field contract and list/dict purity
tests. Both regions must be repaired for the suite to pass.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, `find:` selectors, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `"path"` and
  `self.recipes`/`name` in `list`; `recipe not found` in `get` (verified).
- Hidden tests copied into `tests/test_cava_v35_t1.py` before the run and
  read-only. The suite mutates the returned `steps` entries and top-level
  fields from both `list()` and `get()` and checks `registry.recipes`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per
  region, at most one targeted repair round per region. No human repair after
  a task starts.

## Task

### V35-T1 ChainRecipeRegistry leaks recipes and step lists

Two regions in `src/atomzero/skills.py`:

1. `ChainRecipeRegistry.list` — `find:"steps": recipe["steps"],`
   The returned dict passes the stored `steps` list (a list of dicts) by
   reference; mutating a returned step changes the registry.
2. `ChainRecipeRegistry.get` — `find:return recipe`
   The internal recipe dict is returned directly; mutating it changes the
   registry.

Required behavior:

- `list()` returns fresh recipes whose `steps` list and step dicts are
  independent copies; every field (`name`, `description`, `steps`,
  `carry_context`, `path`) keeps its value.
- `get(name)` returns an independent copy of the recipe; the
  `recipe not found` error is unchanged.
- Reads never mutate the registry; `self.recipes` keeps its original step
  values and `carry_context` after callers mutate returned values.
- Replace only the `steps` value in `list` and the `return` statement in
  `get`; keep method signatures. Do not change other methods.

The V35-T1 change is two statement-region fixes, so the branch-coverage guard
is not applied; `--preserve` is applied for `path`/`self.recipes`/`name`
(list) and `recipe not found` (get). `--guard-attr copy` rejects unguarded
`.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: `entry = registry.list()[0]`; then
  `entry["steps"][0]["name"] = "mutated"` must not change
  `registry.recipes[0]["steps"]`; `item = registry.get("flow")`; then
  `item["carry_context"] = False` and `item["steps"].append(...)` must not
  change `registry.recipes[0]`.
- Deep-copy the returned recipe (for example via JSON round-trip in this
  module). Do not narrow fields, do not drop the not-found error, do not
  change `_normalize_chain_steps` or `from_skills_dir`.
- Replace only the `steps` value in `list` and the `return` statement in
  `get`. Do not mutate `self.recipes` while reading. Returning the current
  values unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
