# REJECT: v48 3B continuation (6/12, regression)

Status: **6/12 on the fresh v46 holdout**, below the v41 baseline of 7/12.
Per `docs/PREREG_TERMINAL_TOOL_V48_3B.md`, v48 is discarded; the v41 3B policy
remains the research agent.

## Result

| policy | v46 holdout |
|---|---:|
| v41 3B + hint | **7/12** |
| v48 3B + hint (continued on v47 mix) | **6/12** |

- v48 statuses: `passed: 6`, `tests_failed: 4`, `parse_error: 2`
- v48 lost `rain_water` (parse error) and did not gain any task.
- Adapter SHA-256:
  `9d25b7d230404ffeecfbe7a2ae3f0ff64ba4e87bb9287a8fe88b07de4bd4cfa5`
- Transcript SHA-256:
  `ed10ef26e1bf94984c6854b5ceaa01fa3bd0b72010270eff1754b587106c1f77`
- Training: 300 steps, final loss 0.0105, 1,260 s, 308 tok/s, init v41, no KL.
- Local copy: `data/terminal_tool_v48/rollout_v46/`

## Interpretation

Continuing the 3B on the same 368-row mix overfits the known trajectories:
two parsed-command failures appeared and no new task was solved. More epochs on
the same rows are not the lever.

## Decision

- Keep **v41 3B + hint** as the research policy (`7/12` on v46, `6/12` on v45,
  `11/12` on v42).
- 1.5B supervised cloning is exhausted (v44 = v47 = 1/12 on v46).
- Next 1.5B attempt, if pursued, is on-policy (DAgger-style) distillation:
  query the 3B teacher on states produced by the 1.5B, so the student learns
  recovery, not only clean teacher paths.
- No Terminal-Bench run or release. TB 4.1.0 remains **0/3**, held out.
