# RESULT: Cava Agent self-maintenance gate v19 - 0/1

Status 2026-12-15: the pre-registered v19 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V19.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product briefing
tests passed 31/31. The 14B model returned the original `due_soon_view` body
unchanged on all three attempts, so no edit was applied. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `cd189355`; one detached worktree under `tmp/cava_gate_v19/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=1280`,
  `--replace`, shape/preserve guards and the new `--contract` prompt block.
- Contract passed to the model: exact failing assertions
  (`due_soon_count == 2`, ids `[1, 3]`, `open_task_count == 4`), only missing
  status defaults to open, explicit done excluded, do not widen, do not mutate.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_briefing.py`
  **31 passed**.
- Wall time: **422.4 s**; model calls: 4 (plan + first edit + two repairs);
  one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V19-T1 due-soon default status | fail | 4 | 411.8 s | no-op replies: original body returned on all 3 attempts |

Every model reply began by copying the module's import block and then the
original `due_soon_view`; `apply_edit` rejected each with
`function body unchanged`, so the worktree diff is empty. The contract and
failing assertions did not move the model away from the original helper call
`tasks = _open_tasks(session_data)`. Likely cause: only the target function is
shown in the file block, `_open_tasks` is not visible, and the model concluded
the helper was the place to change even though the harness only replaces the
target.

## Interpretation

- The base/reference proof is valid: the bug is real and the hidden tests
  isolate it.
- The new `--contract` block was delivered, but a no-op edit is worse than a
  wrong edit because the repair loop repeats the same body.
- This is a prompt/visibility blocker for a helper-mediated bug, not evidence
  about the model's filter reasoning.

## Human-reviewed product fix

The root cause was fixed in `_open_tasks` instead of duplicating the pool in
one view: a missing/empty status now defaults to `"open"`, consistent with the
rest of the product. This also repairs `overdue_view`, `build_briefing` and
`build_weekly_review` paths that share the helper. A regression test
(`test_due_soon_includes_missing_status_without_mutation`) was added to
`tests/test_real_issue_regressions.py`, with input non-mutation checked.
Targeted tests passed **48/48**.

## Decision

- Record 0/1 as the v19 result; real-issue tally is now **6/14**.
- Do not reuse this task after changing the agent/model.
- Next (v20, new prereg): add a `--helper` prompt option that includes the
  called helper's source for helper-mediated targets, plus a contract rule
  that forbids returning the current body; use a fresh long-method issue with
  a purity assertion. A no-op reply must trigger a different repair prompt.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v19/results/summary.json`
- `data/cava_selfmaint_v19/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v19/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v19/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v19/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v19/run_gate.py`
