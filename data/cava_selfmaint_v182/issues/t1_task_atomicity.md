# run_packet rejects an empty runner only after creating a worktree

`run_packet` in `src/atomzero/agent_runner.py` calls `prepare(...)` before
validating `runner_command`. An empty runner list/string therefore raises
`RunnerError("runner command is empty")` only after creating the worktree and
branch, leaving both behind and making a valid retry fail with
`worktree already exists`.

Validate and normalize `runner_command` before calling `prepare`; reject an
empty command without creating a worktree or branch. Valid runner commands,
timeout handling, packet verification and retries on the same paths must keep
working.
