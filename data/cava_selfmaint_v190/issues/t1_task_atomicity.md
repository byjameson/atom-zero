# agent_runner._packet accepts empty or tilde allowed_files entries

In `src/atomzero/agent_runner.py`, `_packet` validates `allowed_files` by
constructing `path = Path(str(value))` and then checking
`not str(path).strip()`. For an empty string `Path("")` is `Path(".")`, so
`str(path)` is `"."` and the blank check can never fire; empty entries are
accepted. The loop also never applies the repository-relative `~` guard used
for check targets, so `"~/escape"` passes `_packet` and `prepare` moves past
packet validation before failing on repo checks or creating a worktree.

Reject empty/blank or `~`-prefixed `allowed_files` entries as `RunnerError`
using the existing `_repository_relative` helper (or equivalent guard) before
repository/worktree work, while preserving valid relative paths with spaces
and existing `Path` serialization failure behavior for other cases.
