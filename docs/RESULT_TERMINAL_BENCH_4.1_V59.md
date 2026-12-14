# RESULT: Terminal-Bench 4.1.0 six-task evaluation v59 (0/6)

Status: **0/6**, the pre-registered "blocker" band
(`docs/PREREG_TERMINAL_BENCH_4.1_V59.md`). The dry-run prerequisite was green
(v51-storekit, reward 1.0), but the real tasks did not transfer.

## Result

| metric | value |
|---|---|
| tasks | 6 frozen (legacy-utility-triage, payments-pipeline-fix, batched-eval-parity, bun-sourcemap-leak, embedding-drift-monitor, distributed-dedup) |
| completed trials | 5 |
| errored trials | 1 (`batched-eval-parity`, RuntimeError) |
| rewards | 0 for all 5 completed tasks |
| runtime | 18m 1s |
| job | `jobs/v59-tb6` on the Ubuntu VM |
| local artifact | `data/terminal_bench/v59_tb6/result.json` |

## What was tested

The v59 Harbor repo agent: discovery, call-graph/method localizer, constrained
function formatter with plan-before-repair, per-candidate retries, isolated
verifier. The dry-run on a v51 storekit repo passed 1.0; the six TB tasks are
broader terminal/repo tasks.

## Interpretation

- The repo-repair loop is not a general Terminal-Bench agent. TB tasks need
  task-specific exploration, test discovery and non-function edits (configs,
  data, scripts, multi-file changes), which the one-function formatter cannot
  express.
- The 7B model is the same one that passed the small repo holdouts; the gap is
  breadth and action space, not only model size.
- One harness exception remains (`batched-eval-parity` compose/egress sidecar
  RuntimeError); it is recorded, not retried.

## Decision

- Terminal-Bench remains **0/3** on the original subset and **0/6** on this
  fresh diagnostic. No benchmark claim.
- Per the prereg: record the blocker, do not rerun this subset. The next TB
  attempt needs a general planner/executor with multi-file patching, not the
  repo-only formatter.
- This does **not** block the Atom Zero package release path; releases are
  gated by model/package gates, and TB is explicitly a research evaluation.
