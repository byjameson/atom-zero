# RESULT: Cava Agent self-maintenance gate v18 - 0/1

Status 2026-12-15: the pre-registered v18 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V18.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product briefing
tests passed 31/31. The 14B model produced a partial filter change that
included completed tasks in the `status="all"` overdue view; the repair
returned the same body. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `11b932e7`; one detached worktree under `tmp/cava_gate_v18/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=1280`,
  `--replace`, contract/shape guards and `--preserve` for `weights_changed`
  and `generated`.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_briefing.py`
  **31 passed**.
- Wall time: **733.1 s**; model calls: 4 (plan + first edit + two repair
  rounds); one run only.
- Hidden suite included a purity/idempotence test; it passed for the model
  edit, so this task did not repeat the v17 input-mutation failure.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V18-T1 task-list overdue default status | fail | 4 | 723.0 s | over-broad filter; completed task included; repair unchanged |

The applied edit:

```python
if (task.get("status", "open") in ("open", None)
    or status in ("all", "open"))
```

With `status="all"`, the second disjunct admits every overdue task, including
the explicit `done` task. The hidden test expected exactly the two open /
default-status tasks and observed three. The two repair rounds re-sent the
same body and were rejected with `function body unchanged`; the worktree
retained only the first edit.

## Interpretation

- The task graph and hidden assertions exposed the missing default-status
  behavior, and the model found the right line.
- The failure is over-generalization: the model widened the condition to all
  statuses instead of normalizing only the missing status.
- No truncation, shape, preserve or purity failure occurred; the remaining
  gap is precise repair reasoning after a single failing assertion.

## Human-reviewed product fix

The clean reference behavior (`str(task.get("status", "open") or "open") ==
"open"` in the overdue branch) was applied to `src/atomzero/briefing.py` with
the regression test
`test_task_list_overdue_includes_missing_status_without_mutation` in
`tests/test_real_issue_regressions.py`, which also checks input non-mutation.
Targeted tests passed **42/42**.

## Decision

- Record 0/1 as the v18 result; real-issue tally is now **6/13**.
- Do not reuse this task after changing the agent/model.
- Next (v19, new prereg): add an explicit repair contract that names the exact
  failing assertion and forbids widening filters beyond the default-value
  normalization; use a fresh long-method issue with a purity assertion.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v18/results/summary.json`
- `data/cava_selfmaint_v18/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v18/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v18/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v18/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v18/run_gate.py`
