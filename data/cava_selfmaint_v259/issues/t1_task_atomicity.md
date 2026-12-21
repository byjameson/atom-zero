# sandbox.run_tests leaves temporary HOME directories behind

In `src/atomzero/sandbox.py`, `run_tests` calls `sanitized_env(workdir)`
directly in the `run_command` call; the created `atomzero-sandbox-home-*`
directory is never cleaned up on success, failure, timeout or missing worktree.

`sandbox.run_tests` must remove the temporary `atomzero-sandbox-home-*`
directory it creates for default-env runs on success, failed commands,
timeouts and invalid worktrees, while preserving explicit `env` passthrough,
pytest summary parsing, result fields and `sanitized_env` caller ownership.
