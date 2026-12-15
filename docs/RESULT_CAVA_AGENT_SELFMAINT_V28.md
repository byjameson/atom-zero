# RESULT: Cava Agent self-maintenance gate v28 - 0/1

Status 2026-12-15: the pre-registered v28 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V28.md`). The hidden tests
failed 1/4 on the base and passed 4/4 with the reference fix; product weekly
report tests passed 13/13. The two-region agent run timed out at 900 s without
writing a trace; the worktree diff shows applied deep-copy edits. No
capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `40cb1574`; one detached worktree under `tmp/cava_gate_v28/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, shape/preserve guards, task contract,
  `--guard-attr copy`, fixed explicit-target selection and region imports.
- Preserve pre-check before freeze: `task_counts=True`, `delta=True`,
  `sha256=True` in the old `compare` method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; two-region smoke test passed
  **4/4**; `tests/test_weekly_reports.py` **13 passed**.
- Wall time: **909.7 s**; runner exit **124** (timeout); no trace file.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V28-T1 compare nested task_counts aliasing | fail | 0 (trace absent) | 900.0 s | runner timeout; no trace |

The gate worktree retained a diff with deep-copy edits for `left`/`right`, but
the agent process did not finish and never wrote `trace.json`; no model-call or
test counts are available. The duplicate deep-copy lines in the retained diff
(`left` twice, `right` twice) indicate the two-region edits overlapped. The
hidden tests were not observed on a completed run.

## Interpretation

- The base/reference proof and direct two-region smoke test are valid.
- The blocker is runner/agent completion, not a test verdict: the process
  stalled after applying region edits and the timeout killed it before trace
  output. The exact stall point is unknown without the missing trace.
- The two-region path needs incremental trace/checkpoint writing and a
  smaller per-test timeout so a stalled run cannot consume the whole gate
  budget silently.

## Human-reviewed product fix

The clean reference behavior (`left/right = json.loads(json.dumps(
self.get(...)))`) was applied to `src/atomzero/weekly_reports.py` with the
regression test `test_weekly_report_compare_copies_nested_task_counts` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **46/46**.

## Decision

- Record 0/1 as the v28 result; real-issue tally is now **9/23**.
- Do not reuse this task after changing the agent/model.
- Next (v29, new prereg): write trace steps incrementally, cap the whole task
  below the 15-minute gate budget, and test a fresh single-region long-method
  issue before returning to multi-region tasks.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v28/results/summary.json`
- `data/cava_selfmaint_v28/results/t1/result.json`, `diff.patch`, `status.txt`
  (no `trace.json` because the runner timed out)
- Hidden test: `data/cava_selfmaint_v28/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v28/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v28/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v28/run_gate.py`
