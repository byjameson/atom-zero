# RESULT: Cava Agent self-maintenance gate v30 - 1/1

Status 2026-12-15: the pre-registered v30 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V30.md`). The
hidden tests failed 1/4 on the base and passed 4/4 with the reference fix;
product weekly report tests passed 13/13. The 14B model produced the exact
reference statement on the first edit, with no repair rounds. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `a959bb2b`; one detached worktree under `tmp/cava_gate_v30/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `find:` region selector, language-tagged nested-fence parsing, incremental
  checkpoints, test timeout 120 s, model timeout 240 s, two attempts, task
  budget 600 s, preserve/guard checks and contract.
- Preserve pre-check before freeze: `status=True`, `sha256=True`,
  `repaired=True` in the old `repair` method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; find-region smoke test passed
  **4/4**; `tests/test_weekly_reports.py` **13 passed**.
- Wall time: **65.0 s**; model calls: 2 (plan + one edit); final trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V30-T1 repair nested entry aliasing | pass | 2 | 55.6 s | none |

The applied edit:

```python
item = json.loads(json.dumps(entry))
```

It passed the hidden nested dict/list isolation tests, the region, shape,
preserve and `--guard-attr copy` checks. The worktree diff is a single replaced
line (13 diff lines including context).

## Interpretation

- The language-tagged nested-fence normalization worked end to end: the model
  reply was parsed and applied on the first edit.
- The incremental checkpoint trace path and shorter 600 s budget completed
  without a timeout.
- The `find:item = dict(entry)` selector targeted the intended nested
  assignment inside a 71-line method without changing surrounding behavior.

## Human-reviewed product fix

The reference behavior was applied to `src/atomzero/weekly_reports.py` with
the regression test `test_weekly_report_repair_copies_nested_task_counts` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **49/49**.

## Decision

- Record 1/1 as the v30 result; real-issue tally is now **10/25**.
- Do not reuse this task after changing the agent/model.
- Next: continue fresh single-region find-target issues; keep the
  language-tagged fence parser, checkpoints, shorter budget, preserve
  pre-check, guard attrs and purity tests. Consider a different module next to
  avoid archive-class repetition.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v30/results/summary.json`
- `data/cava_selfmaint_v30/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v30/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v30/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v30/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v30/run_gate.py`
