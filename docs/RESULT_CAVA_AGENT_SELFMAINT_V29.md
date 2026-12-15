# RESULT: Cava Agent self-maintenance gate v29 - 0/1

Status 2026-12-15: the pre-registered v29 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V29.md`). The hidden tests
failed 1/4 on the base and passed 4/4 with the reference fix; product weekly
report tests passed 13/13. The model produced the correct `copy.deepcopy(entry)`
statement but wrapped it in a nested fence with a language tag on the outer
fence; the extractor saw an empty region. No capability, benchmark or ASI/RSI
claim follows.

## Protocol

- Base commit: `a00543d4`; one detached worktree under `tmp/cava_gate_v29/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `find:` region selector, incremental trace checkpoints, test timeout 120 s,
  model timeout 240 s, two attempts, task budget 600 s, preserve/guard checks
  and the task contract.
- Preserve pre-check before freeze: `status=True`, `problems=True`,
  `sha256=True` in the old `verify` method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; find-region smoke test passed
  **4/4**; `tests/test_weekly_reports.py` **13 passed**.
- Wall time: **83.7 s**; model calls: 3; incremental checkpoint trace exists.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V29-T1 verify nested entry aliasing | fail | 3 | 73.5 s | nested fence with language-tagged outer fence; empty region |

The checkpoint trace recorded the attempts:

```
```python
```python
item = copy.deepcopy(entry)
```
```

Both the first edit and the repair were rejected with
`ValueError: empty region block`; the worktree diff is empty. The candidate
logic (`copy.deepcopy(entry)`) was directionally correct. The incremental
checkpoint trace worked (the earlier v28 run had no trace).

## Harness fix after the gate

`_normalize_nested_fence` now accepts a language tag on both the outer and
inner fences (` ```python` + ` ```python`). A regression test with a
language-tagged outer fence was added; guard/region tests passed **22/22**.

## Human-reviewed product fix

The reference behavior (`item = json.loads(json.dumps(entry))`) was applied to
`src/atomzero/weekly_reports.py`; the regression test
`test_weekly_report_verify_copies_nested_task_counts` covers nested
`task_counts` isolation in `tests/test_real_issue_regressions.py`. Targeted
tests passed **48/48**.

## Decision

- Record 0/1 as the v29 result; real-issue tally is now **9/24**.
- Do not reuse this task after changing the agent/model.
- Next (v30, new prereg): keep the incremental checkpoint and 600 s budget,
  use a fresh single-region long-method issue, and retest the language-tagged
  nested-fence path end to end. Do not reuse the v29 task.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v29/results/summary.json`
- `data/cava_selfmaint_v29/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v29/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v29/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v29/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v29/run_gate.py`
