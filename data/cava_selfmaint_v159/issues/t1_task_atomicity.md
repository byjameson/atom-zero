# The plan-run limit counts malformed entries

`load_session_plan_runs` in `src/atomzero/plan_audit.py` slices the raw list
with `runs[-limit:]` and only then filters out entries that are not objects.
A corrupt trailing entry therefore consumes one slot of the limit: with
`limit=1` and `[{"status": "ok"}, "corrupt"]` the function returns `[]` and a
valid run silently disappears from the audit trail.

Replace the selected return statement so the limit is applied after the
filtering: only valid object entries count, and the newest valid runs are
still returned in the same order.
