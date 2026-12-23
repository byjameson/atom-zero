# timeline.extract_timeline non-finite limit overflow

In `src/atomzero/timeline.py`, int(limit) raises OverflowError outside except (TypeError, ValueError), so the documented fallback limit=100 is never reached.

Add `OverflowError` to the limit conversion `except` tuple.
