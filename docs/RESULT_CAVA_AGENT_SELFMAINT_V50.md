# RESULT: Cava Agent self-maintenance gate v50 - 1/1

Status 2026-12-15: the pre-registered v50 error-path gate observed **1/1**, and
it was the **first real scheduled run** through
`research/unattended_loop.py` (session summary: `completed`, pass rate 1.0).
The hidden test came from an accepted draft (base-fail on round 0) with a human
success-path addition. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `e9df52a4`; one detached worktree under `tmp/cava_gate_v50/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}`.
- Unattended runner: `unattended_loop.py --gates cava_selfmaint_v50
  --threshold 0.8 --max-failures 2`:
  ```json
  {"ran": [{"gate": "cava_selfmaint_v50", "passed": true,
             "passed_tasks": 1, "total": 1}],
   "stopped_reason": "completed", "pass_rate": 1.0,
   "wall_seconds": 110.1}
  ```
- Drafting column: scale batch reached **4/5 base-fail** (one model timeout);
  v50 was accepted on round 0 with a human success test added.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, Pinggy
  tunnel with health/generate preflight.
- Reference proof: hidden tests **1 failed, 1 passed** on the base;
  **2 passed** after the reference.
- Wall time: **107.0 s** (task 84.5 s); model calls: 2 (plan + 1 edit).

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V50-T1 WeeklyReportArchive.keep save-failure rollback | pass | 2 | 84.5 s | none |

The model's edit:

```python
try:
    self._save()
except OSError:
    self._reload()
    raise
```

The human fix catches `Exception` so any save failure rolls back.

## Drafting-column measurement

| batch | candidates | base-fail | notes |
|---|---|---|---|
| v50-v54 | 5 | 4 (round 0) | one model read timeout |

Cumulative: **6/11 attempts reach base-fail; 0 accepted unchanged; human review
still required.**

## Unattended loop evidence

This is the first gate executed by the scheduler rather than a direct
`gate_loop --run` call: validation, run, summary and threshold check all ran in
one bounded session (`stopped_reason: completed`, `pass_rate: 1.0`). It is a
mechanism milestone, not an autonomy claim: the queue still contained a single
fresh gate, chosen by a human.

## Human-reviewed product fix

- `src/atomzero/weekly_reports.py`: the `_save()` call in `keep` is wrapped; on
  failure the archive reloads from disk and re-raises.
- Regression test `test_weekly_report_keep_rolls_back_on_save_failure` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **70 passed** (weekly reports + regressions + unattended loop
  + gate author).

## Decision

- Record 1/1 as the v50 result; real-issue tally is now **23/33**.
- Do not reuse this task after changing the agent/model.
- Next: prepare 2-3 fresh validated packages and run one bounded multi-gate
  unattended session; then measure draft acceptance at larger scale.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v50/results/summary.json`
- `data/cava_selfmaint_v50/results/unattended.json`
- `data/cava_selfmaint_v50/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v50/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v50/reference_patch.py`
- Runner: `data/cava_selfmaint_v50/run_gate.py`
