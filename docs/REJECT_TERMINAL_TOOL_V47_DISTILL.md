# REJECT: v47 harder-distillation continuation (1/12)

Status: **1/12 on the fresh v46 holdout**, equal to the v44 baseline. Per the
pre-registered decision bands, the supervised trajectory-cloning loop for the
1.5B is exhausted.

## Result

| policy | v46 holdout |
|---|---:|
| v44 baseline | **1/12** (`rain_water`) |
| v47 (v44 + 28 harder teacher rows) | **1/12** (`rain_water`) |

- v47 statuses: `passed: 1`, `turn_limit: 8`, `tests_failed: 2`,
  `parse_error: 1`
- Transcript SHA-256:
  `8b520ed5582d4ca39099a935a78217466da033ca6f2b8fb1dccdfb9cc6a8765c`
- Adapter: 300 steps, final loss 0.0043, 1,968 s, 195.7 tok/s, SHA
  `5ff1df95c5d473138cfa561f16d6bb12e3ce206e2faff7443c415f3c164b69a5`
- Local copy: `data/terminal_tool_v47/rollout_v46/`

The only solved task is again the same easy `rain_water`; the harder v45
teacher trajectories did not transfer.

## Why

- 1.5B behavior cloning copies commands but not the repair reasoning; on fresh
  tasks it rewrites once, sees pytest fail, and often repeats the same fix.
- The 3B teacher solves 6/12 of the same v45 tasks, so the gap is capacity and
  on-policy state coverage, not formatting.
- Adding 28 more successful trajectories changed nothing (1/12 -> 1/12).

## Decision (pre-registered)

- Stop supervised trajectory cloning for the 1.5B.
- Move to the two declared alternatives, in parallel:
  1. **3B research policy**: continue training the stronger 3B adapter on the
     frozen v47 mix and evaluate on v46; if it holds, the research agent uses
     3B while the 1.5B stays the chat/product model.
  2. **on-policy / sequence-level distillation** for the 1.5B (DAgger-style:
     query the teacher on student-generated states) as the next 1.5B attempt.
- No Terminal-Bench run, release or capability claim. TB 4.1.0 remains 0/3 and
  held out.
