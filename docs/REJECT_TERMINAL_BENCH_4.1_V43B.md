# REJECT: Terminal-Bench 4.1.0 diagnostic B (3B+hint, 768 tokens)

Status: **0/3**. The budget fix removed the truncation errors but rewards stayed
zero, so the remaining gap is policy/scaffold, not token budget.

## Result

| item | value |
|---|---|
| candidate | 3B v41 + heredoc hint, `max_tokens=768` |
| tasks | html-js-filter, music-harmony, wal-recovery-ordering |
| rewards | 0, 0, 0 |
| runtime | 12m 20s |
| tokens | 9,325 in / 2,013 out |
| job | `jobs/tb41-atomzero-v43diagb` |
| local copy | `data/terminal_bench/v43_diagb/` |

## What changed vs diagnostic A

Heredoc truncation disappeared: commands now include the closing delimiter and
execute with exit 0. Token budget is no longer the blocker.

## Failure taxonomy

1. **Blind rewrite, no inspection:** the policy wrote
   `/app/filter.py`, `/app/harmony.mxl`, `/app/wal_backend.py`,
   `/app/app.py`, `/app/recovery.py` from a guess without first reading the
   repo, the task tests or the existing files.
2. **No test execution:** no pytest or task-specific test was run before the
   completion marker; the model cannot see that its output is wrong.
3. **Guessed interfaces:** `html-js-filter` used `bs4` and a CLI shape the
   verifier does not exercise; `music-harmony` wrote an MXL file without the
   expected structure; `wal-recovery-ordering` created a new backend instead of
   fixing the existing one.

This is the same failure family as the earlier baseline, now with better
formatting.

## Decision

Do **not** rerun the same policy. The next pre-registration adds a
mixed-expertise scaffold: two deterministic inspection commands
(`ls -la`, `find . -maxdepth 2 -type f | head -40`) executed before the learned
policy, so the model sees the repo before editing. The heredoc hint becomes
conditional on inspection. Same tasks, one run.

No leaderboard, release, safety or ASI/RSI claim.
