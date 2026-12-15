# RESULT: Cava Agent self-maintenance gate v38 - 0/1

Status 2026-12-15: the pre-registered v38 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V38.md`). The hidden tests
failed 2/3 on the base and passed 3/3 with the reference fix; product skills
tests passed 13/13. The model oscillated between two wrong edits: first it
deep-copied the whole skill (dropping the `_` filter, rejected by preserve),
then in repair it restored the filter without any copy (applied, tests still
red). No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `1d52e176`; one detached worktree under `tmp/cava_gate_v38/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, strict region semantics,
  hardened block parser, checkpoints, 600 s budget, preserve/guard checks and
  the contract.
- Preserve pre-check: `self.skills`, `startswith`, `value` in the old `list`
  method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 1 passed** on the base;
  **3 passed** after `reference_patch.py`; find-region smoke test passed
  **3/3**; `tests/test_skills.py` **13 passed**.
- Wall time: **81.5 s**; model calls: 3 (plan + model + repair); final trace
  written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V38-T1 SkillRegistry.list nested triggers | fail | 3 | 71.3 s | filter dropped on first try, copy dropped on repair |

## Failure mode detail

- First edit: `return [json.loads(json.dumps(skill)) for skill in self.skills]`
  — deep-copies but exposes `_compiled` and every internal key; rejected by
  the preserve guard (`startswith`, `value` missing).
- Repair edit: `return [{key: value for key, value in skill.items()
  if not key.startswith("_")} for skill in self.skills]` — restores the filter
  but is still shallow (only reformatted to one line); it was applied and the
  hidden tests stayed red. With `max_repairs=1` the run ended.

Harness observation: the single repair call was consumed by the rejected first
edit, leaving no repair after the applied-but-failing repair edit. A bounded
loop that repairs after a failing test (rather than only after a rejected
edit) would have given the model another chance; that is a candidate harness
gate, not changed here.

## Human-reviewed product fix

`src/atomzero/skills.py`: `SkillRegistry.list` now returns
`json.loads(json.dumps({... filter ...}))` per skill, keeping the `_`-prefix
filter and every public field. Regression test
`test_skill_registry_list_copies_nested_triggers` added to
`tests/test_real_issue_regressions.py`. Targeted tests: **44 passed**
(skills + regressions).

## Decision

- Record 0/1 as the v38 result; real-issue tally is now **14/31**.
- Do not reuse this task after changing the agent/model.
- Next (v39, new prereg): consider the harness repair-loop change (retry after
  applied-but-failing repair edit) or another real issue from the finder
  (`tag_classifier.scores`, `feedback._find`).
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v38/results/summary.json`
- `data/cava_selfmaint_v38/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v38/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v38/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v38/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v38/run_gate.py`
