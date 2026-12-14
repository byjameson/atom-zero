# REJECT: Terminal-Bench 4.1.0 diagnostic C (inspection scaffold)

Status: **0/3**. This is the third and final diagnostic in this branch; per the
pre-registration, Terminal-Bench diagnostics stop here.

## Result

| item | value |
|---|---|
| candidate | 3B v41 + inspection scaffold + conditional heredoc hint, 768 tokens |
| tasks | html-js-filter, music-harmony, wal-recovery-ordering |
| rewards | 0, 0, 0 |
| runtime | 14m 58s |
| job | `jobs/tb41-atomzero-v43diagc` |
| local copy | `data/terminal_bench/v43_diagc/` |

## What the scaffold changed

The agent did run the two scripted commands before the model:

- `ls -la` → the task workspace is empty at scaffold time (only `.`/`..`);
- `find . -maxdepth 2 -type f` → empty.

The model then behaved differently per task:

- `html-js-filter`: tried `cat /app/filter.py` (missing), then wrote a complete
  heredoc `/app/filter.py` using `bs4` and guessed CLI behavior;
- `music-harmony`: read the PDF path poorly, wrote an MXL file without the
  expected structure;
- `wal-recovery-ordering`: wrote five new relative `*.py` files based on the
  constraint list instead of repairing the existing `/app` modules, and never
  imported/ran the verifier.

No task ran its tests. The completion marker was emitted in every trial.

## Root cause

The 3B policy can repair a small self-contained file when the task text names
the exact bug and file (6/7 synthetic), but it cannot yet:

1. discover and read a multi-module repository before editing;
2. derive the test command and iterate against verifier feedback;
3. respect existing interfaces/imports instead of writing new files.

A two-line scaffold is not enough; this needs a planner + test-driven loop and
substantially more multi-step trajectory training.

## Decision

- Stop Terminal-Bench diagnostics in this branch, as pre-registered.
- Return to policy/data work: collect successful multi-step trajectories from
  the 3B+hint policy on the fresh v42 tasks, then train a 1.5B student on them
  (distillation) and evaluate on a new frozen holdout.
- No leaderboard, release, safety or ASI/RSI claim. Terminal-Bench 4.1.0 stays
  held out (0/3 remains the recorded result).
