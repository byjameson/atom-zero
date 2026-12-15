# RESULT: Cava Agent self-maintenance gate v20 - 0/1

Status 2026-12-15: the pre-registered v20 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V20.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product briefing
tests passed 31/31. The first 14B edit was truncated before the final return
and rejected by the shape guard; both repair calls hit HTTP 500 from the
temporary Kaggle endpoint. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `b5f6b696`; one detached worktree under `tmp/cava_gate_v20/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=1280`,
  `--replace`, shape/preserve guards, the task-specific `--contract` block,
  the new `--helper` sources for `_task_recent` and `_source_recent`, and the
  no-op/current-body guard.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_briefing.py`
  **31 passed**.
- Wall time: **480.7 s**; model calls: 2; one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V20-T1 weekly review now anchor | fail | 2 | 470.6 s | truncated edit (return paths 1 -> 0); repairs got HTTP 500 |

The first reply began with the module imports and the start of
`build_weekly_review`; the shape guard saw the final return missing
(`return paths decreased (1 -> 0)`). Two repair requests then failed with
`500 Internal Server Error` from the temporary endpoint, so no second edit
candidate was available. The worktree diff is empty.

## Interpretation

- The helper-source prompt and contract were delivered, but the target
  function is ~190 lines; a single `MAX_NEW=1280` completion is not enough to
  return it safely, so the first reply was truncated.
- The no-op guard did not fire because no complete body was returned.
- This is an output-budget/endpoint blocker for a long function, not a
  verdict on the model's `now` reasoning.

## Human-reviewed product fix

The reference behavior was applied to `src/atomzero/briefing.py`: `now` now
anchors both the completed-task cutoff and the recent-source timestamp;
`now=None` keeps the wall-clock behavior. The existing weekly-review fixture
was made deterministic against the review date. Targeted tests passed
**51/51** (`test_briefing.py`, `test_guards.py`,
`test_real_issue_regressions.py`).

## Decision

- Record 0/1 as the v20 result; real-issue tally is now **6/15**.
- Do not reuse this task after changing the agent/model.
- Next (v21, new prereg): use region edit for the long function or raise the
  edit budget (for example `MAX_NEW=2048`) and add a retry path that survives
  a temporary 500; use a fresh long-method issue with a purity assertion.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v20/results/summary.json`
- `data/cava_selfmaint_v20/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v20/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v20/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v20/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v20/run_gate.py`
