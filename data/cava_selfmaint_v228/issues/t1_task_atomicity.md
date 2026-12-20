# escalation._event_fields accepts float version 1.0

In `src/atomzero/escalation.py`, `_event_fields` checks
`isinstance(version, bool) or version != VERSION`, which lets float `1.0`
pass because `1.0 == 1`. `summarize_growth`, `record_escalation`, and the CLI
then accept float-versioned growth ledger events.

`_event_fields` must require `version` to be a non-bool integer equal to
`VERSION`, raising `ValueError` for float `1.0` as well as booleans/other
versions, while preserving valid integer events, summaries, recording, and
CLI behavior.
