# briefing._pending_gaps malformed gap store

In `src/atomzero/briefing.py`, `_pending_gaps()` assumes `gaps.list()` returns an iterable of dicts: `None` raises TypeError, strings/dicts iterate non-dict entries and crash on `.get`, and non-dict/null entries crash `.get`, breaking `build_briefing()`.

Non-list/tuple `gaps.list()` results (None/str/dict/generator), exceptions from `gaps.list()`, objects without `list()`, and non-dict entries must safely yield `[]`/filtered pending dicts with no exception; valid lists/tuples of pending dicts are preserved in order and non-pending/missing statuses excluded; `build_briefing` with a malformed store returns `pending_gaps: []`, `pending_gap_count: 0`.
