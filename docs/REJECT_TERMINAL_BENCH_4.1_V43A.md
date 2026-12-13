# REJECT: Terminal-Bench 4.1.0 diagnostic A (3B+hint, 192 tokens)

Status: **0/3**, matching the pre-registered condition in
`docs/PREREG_TERMINAL_BENCH_4.1_DIAGNOSTIC_V43.md`. Research-only; no
leaderboard or capability claim.

## Result

| item | value |
|---|---|
| candidate | 3B v41 + heredoc hint |
| tasks | html-js-filter, music-harmony, wal-recovery-ordering |
| trials | 3, no retries, 0 exceptions |
| rewards | 0, 0, 0 |
| runtime | 11m 45s |
| tokens | 13,365 in / 1,786 out |
| job | `jobs/tb41-atomzero-v43diag` on the Ubuntu VM |
| local copy | `data/terminal_bench/v43_diag/` |

## Failure taxonomy (command level)

1. **Heredoc truncation (dominant):** generation stops before the closing
   `PY` delimiter because `max_new_tokens=192`:
   - `bash: warning: here-document at line 1 delimited by end-of-file
     (wanted 'PY')`
   - `bash: -c: line 1: unexpected EOF while looking for matching`
   The agent then sees exit 0/2, retries, and finally emits the completion
   marker with the file unchanged or half-written.
2. **No verification loop:** the agent rarely runs task tests; it writes a
   file, sees the truncation, retries, then marks complete.
3. `html-js-filter` produced one complete heredoc but the edited script still
   failed the task verifier (no test run before the marker).

## Root cause

Output budget, not the verifier or Docker. The server hard cap was 256 and the
agent requested 192. The measured output budget is far below the token length
of a full-file heredoc for these tasks.

## Decision

Budget-fix diagnostic B is pre-registered in
`docs/PREREG_TERMINAL_BENCH_4.1_DIAGNOSTIC_V43B.md`:
`max_tokens=768` on the agent and server (cap 1024), everything else frozen.
No task, agent or harness bug is being fixed by retrying; the parameter change
is declared before the run.
