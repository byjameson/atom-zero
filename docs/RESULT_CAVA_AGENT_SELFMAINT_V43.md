# RESULT: Cava Agent self-maintenance gate v43 - 1/1

Status 2026-12-15: the pre-registered v43 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V43.md`). The 14B
agent repaired `SkillRegistry.match` in one edit on the first model call, and
the run was launched through `research/gate_loop.py --run` for the first time.
The hidden tests failed 1/3 on the base and passed 3/3 with the reference fix;
the skills suite passed 13/13. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `a115518e`; one detached worktree under `tmp/cava_gate_v43/`.
- Orchestrator: `research/gate_loop.py --gate cava_selfmaint_v43 --validate`
  returned `{"problems": []}` before the run; `--run` invoked the runner and
  read `results/summary.json`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target (`src/atomzero/skills.py:SkillRegistry.match:
  find:return best`), strict region semantics, bounded extra repair round,
  checkpoints, 600 s budget, preserve checks and the contract.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel (Cloudflare quick tunnels returned 429); preflight
  returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after `reference_patch.py`; `tests/test_skills.py` **13
  passed**.
- Wall time: **110.4 s** (task 99.3 s); model calls: 2 (plan + 1 edit); no
  repair needed.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V43-T1 SkillRegistry.match returns internal dict | pass | 2 | 99.3 s | none |

The model's edit was:

```python
import copy

return copy.deepcopy(best)
```

It kept `_compiled` and every key. The human-reviewed fix moved the import to
module level and kept the same return.

## Human-reviewed product fix

- `src/atomzero/skills.py`: module-level `import copy`; `match` returns
  `copy.deepcopy(best)`.
- Regression test `test_skill_registry_match_copies_matched_skill` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **48 passed** (skills + regressions).

## Decision

- Record 1/1 as the v43 result; real-issue tally is now **17/32**.
- Do not reuse this task after changing the agent/model.
- The orchestrator ran a real gate end to end for the first time; the remaining
  manual steps are task selection, prereg authoring and base/reference
  validation.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v43/results/summary.json`
- `data/cava_selfmaint_v43/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v43/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v43/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v43/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v43/run_gate.py`
- Orchestrator: `research/gate_loop.py`
