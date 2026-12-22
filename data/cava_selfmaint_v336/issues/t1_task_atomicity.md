# scoreboard.record_run stores non-canonical timestamps that verify_runs rejects

In `src/atomzero/scoreboard.py`, `record_run` stores `_stamp(now)` verbatim; surrounding whitespace or lowercase `z` suffix makes `verify_runs` reject the record that `record_run` just appended.

`record_run` must normalize valid ISO strings (strip surrounding whitespace, lowercase z suffix -> uppercase Z) before storing, preserving datetime/date/offset/fractional/negative validation behavior.
