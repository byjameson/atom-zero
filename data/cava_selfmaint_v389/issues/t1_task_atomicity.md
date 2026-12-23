# escalation.summarize_growth lowercase z timestamp

In `src/atomzero/escalation.py`, `summarize_growth` parses `event["at"]` with `str(...).replace("Z", "+00:00")`, which rejects lowercase `z`. Valid events with lowercase `z` fall into the `ValueError` fallback key `(1, 0.0, raw)`, which outranks every normal `(0, timestamp, "")` key, so `last_at` is returned raw/unnormalized and can be the wrong (earlier) event.

Format the timestamp with `_format_timestamp(event["at"])` first, then parse the normalized `Z` string for the ordering key.
