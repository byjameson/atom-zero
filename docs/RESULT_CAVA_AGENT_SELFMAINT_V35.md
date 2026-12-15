# RESULT: Cava Agent self-maintenance gate v35 - 0/1

Status 2026-12-15: the pre-registered v35 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V35.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product skills
tests passed 13/13. The model repaired `list` but then returned a **full class
definition** for the `get` region twice; the preserve guard rejected both
rewrites because the model's `raise SkillError(f"recipe '{name}' not found")`
dropped the exact `recipe not found` token. No capability, benchmark or ASI/RSI
claim follows.

## Protocol

- Base commit: `c48d537d`; one detached worktree under `tmp/cava_gate_v35/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, `find:` selectors, hardened last-two-fences
  parser, incremental checkpoints, 600 s budget, preserve/guard checks and the
  two-region contract.
- Preserve pre-check before freeze: `path` and `self.recipes` in `list`;
  `recipe not found` in `get`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; two-region find-selector smoke test
  passed **4/4**; `tests/test_skills.py` **13 passed**.
- Wall time: **182.0 s**; model calls: 4 (plan + 2 edits + 1 repair); final
  trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V35-T1 ChainRecipeRegistry list/get leak (two regions) | fail | 4 | 170.2 s | full-class output for the `get` region; preserve token lost |

## Failure mode detail

- Region 1 (`list`) was applied successfully: the model added a local
  `import copy` and used `copy.deepcopy(recipe["steps"])`, keeping all five
  fields. The suite was still red because region 2 was pending (expected).
- Region 2 (`get`) output was a full `class ChainRecipeRegistry:` rewrite, not
  a replacement statement. `replace_region` rejected it as a full
  function/class block, and the existing fallback treated it as a whole-method
  replacement. The model's rewritten method ended with
  `raise SkillError(f"recipe '{name}' not found")`, so the preserve token
  `recipe not found` was missing and the edit was rejected. The repair round
  produced the same shape and was rejected again.

Harness observation: for region targets, a full class/method block currently
falls back to a whole-method replacement. That fallback is what let the block
through to the preserve check instead of failing with a clear "region block
must contain statements" error. The preserve guard still protected the
contract, but the failure message hides the real cause. A future harness gate
should reject full blocks for region targets and report that directly.

## Human-reviewed product fix

`src/atomzero/skills.py`:

- `list()` returns `json.loads(json.dumps(recipe["steps"]))`;
- `get()` returns `json.loads(json.dumps(recipe))`;
- the `recipe not found` error is unchanged.

Regression test `test_chain_recipe_registry_copies_steps_and_recipe` added to
`tests/test_real_issue_regressions.py`. Targeted tests: **64 passed**
(skills + regressions + issue finder + weekly reports + tool registry).

## Decision

- Record 0/1 as the v35 result; real-issue tally is now **13/30**.
- Do not reuse this task after changing the agent/model.
- Next (v36, new prereg): `chat_human.set_task_priority` / `set_task_tags` /
  `reschedule_task` return internal task dicts (three direct returns), or a
  harness gate that makes region targets reject full blocks explicitly.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v35/results/summary.json`
- `data/cava_selfmaint_v35/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v35/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v35/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v35/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v35/run_gate.py`
