# RESULT: Cava Agent self-maintenance gate v44 - 1/1

Status 2026-12-15: the pre-registered v44 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V44.md`). This is a
**construction/ownership** issue (a new defect class after the return-aliasing
series): the three registry constructors now deep-copy the caller's list. The
run was launched through `research/gate_loop.py --run`. The hidden tests failed
3/4 on the base and passed 4/4 with the reference fix; product skills/tool
tests passed 16/16. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `b910770d`; one detached worktree under `tmp/cava_gate_v44/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}` before
  the run; `--run` invoked the runner and read `results/summary.json`.
- Agent: three `--replace-region` targets across two files, strict region
  semantics, bounded extra repair round, 600 s budget, preserve checks.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel; preflight returned `OK`.
- Reference proof: hidden tests **3 failed, 1 passed** on the base;
  **4 passed** after the reference; product tests **16 passed**.
- Wall time: **108.4 s** (task 90.6 s); model calls: 4 (plan + 3 edits); no
  repair needed.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V44-T1 registry constructors alias caller lists | pass | 4 | 90.6 s | none |

The model's edits were:

```python
self.skills = copy.deepcopy(skills) if skills else []
self.recipes = copy.deepcopy(recipes) if recipes else []
self.tools = copy.deepcopy(tools) if tools is not None else []  # ToolRegistry
```

All three regions applied on the first pass; `ToolRegistry` uses an
`is not None` guard, which the human-reviewed fix replaced with the reference
form for consistency.

## Human-reviewed product fix

- `src/atomzero/skills.py`: `SkillRegistry.__init__` and
  `ChainRecipeRegistry.__init__` deep-copy their input.
- `src/atomzero/tool_registry.py`: `ToolRegistry.__init__` deep-copies its
  input.
- Regression test `test_registry_constructors_copy_input_lists` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **52 passed** (skills + tool registry + regressions).

## Decision

- Record 1/1 as the v44 result; real-issue tally is now **18/32**.
- Do not reuse this task after changing the agent/model.
- The orchestrator validated and ran a real gate end to end; remaining manual
  steps are task selection, prereg authoring and hidden-test design.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v44/results/summary.json`
- `data/cava_selfmaint_v44/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v44/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v44/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v44/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v44/run_gate.py`
