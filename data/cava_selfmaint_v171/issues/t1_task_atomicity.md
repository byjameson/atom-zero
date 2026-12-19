# Acknowledging a message shown with a transient config loses its reason

`next_tick` in `src/atomzero/proactive.py` can be called with a transient
`config` that is not persisted in the session. When it returns a due message
(without `ack=True`) and the caller later acknowledges that message through
`ack(session, proactive_id)`, ack rebuilds the candidate from the persisted
state, gets an empty reason, records `last_reason = ""` and does not suppress
a duplicate tick of the same check-in.

Remember the shown reason by `proactive_id` when a due message is produced,
and let `_reason_for_ack` fall back to that remembered reason when the rebuilt
candidate has none, while an unknown message still yields an empty reason.
