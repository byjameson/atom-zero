# RESULT: Cava Agent self-maintenance gate v49 - 1/1

Status 2026-12-15: the pre-registered v49 error-path gate observed **1/1**, the
"real fix passes" band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V49.md`). This is the
first gate whose **hidden test came from an accepted draft** (`gate_author
--refine`, base-fail on round 0) after a human strengthening pass. No
capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `b39e0e03`; one detached worktree under `tmp/cava_gate_v49/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}`.
- Drafting column: the tightened prompt (tmp_path isolation, constructor line,
  exact signature, test sketch) produced a base-failing test on **round 0**.
  Human edits: full-list rollback comparison, success removal and not-found
  tests.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, existing
  Pinggy tunnel (health/generate preflight passed).
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after the reference.
- Wall time: **83.5 s** (task 66.4 s); model calls: 2 (plan + 1 edit).

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V49-T1 WeeklyReportArchive.delete save-failure rollback | pass | 2 | 66.4 s | none |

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

| attempt | candidate | draft status | accepted |
|---|---|---|---|
| 1 | v47 feedback | invalid | no |
| 2 | v48 research queue | base-fail round 0 | with edits |
| 3-5 | v49/v50/v51 batch | 0/3 (parse/timeout/invalid) | no |
| 6 | v49 retry | base-fail round 0 | with edits |

Cumulative after prompt hardening: **2/6 reach base-fail, 2/6 accepted with
edits, 0/6 accepted unchanged.** The batch's failures drove two robustness
fixes (malformed repair blocks no longer abort; model timeouts are recorded)
and the stricter prompt.

## Human-reviewed product fix

- `src/atomzero/weekly_reports.py`: the `_save()` call in `delete` is wrapped;
  on failure the archive reloads from disk and re-raises.
- Regression test `test_weekly_report_delete_rolls_back_on_save_failure` added
  to `tests/test_real_issue_regressions.py`.
- Targeted tests: **64 passed** (weekly reports + regressions + gate author).

## Decision

- Record 1/1 as the v49 result; real-issue tally is now **22/33**.
- Do not reuse this task after changing the agent/model.
- Next: measure draft acceptance at scale (more candidates), then the
  unattended loop with a success threshold and automatic cleanup.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v49/results/summary.json`
- `data/cava_selfmaint_v49/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v49/hidden/test_t1.py` (draft + human edits)
- Reference: `data/cava_selfmaint_v49/reference_patch.py`
- Runner: `data/cava_selfmaint_v49/run_gate.py`
