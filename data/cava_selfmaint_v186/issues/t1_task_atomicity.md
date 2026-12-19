# build_candidate check-in loses reason when shown with a transient config

The v171 pending-reason fix in `src/atomzero/proactive.py` only covers the
`next_tick` rendering path. The public `build_candidate` path (used by
`should_initiate`/callers) renders a check-in candidate from a transient
`config` without recording `state["pending"]`, so a later `ack` records
`last_reason = ""` and duplicate suppression no longer works.

Record the candidate's reason in `state["pending"]` for the check-in branch
of `build_candidate` before saving, mirroring the next_tick behavior, so an
ack after a transient-config check-in keeps `last_reason = "check_in"` and
`next_tick` reports `blocked_by = "duplicate"`.
