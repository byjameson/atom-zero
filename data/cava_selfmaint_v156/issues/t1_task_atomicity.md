# The AISC summary parser accepts counts that do not add up

`parse_aisc_summary` in `src/atomzero/scoreboard.py` only rejects a count that
*exceeds* the spec total. `atomzero.audit` always prints
`total = passed + failed` (errors are a subset of failed), so a summary such
as `"summary: 16 specs, 10 pass, 2 fail"` can only come from a corrupted or
hand-edited line, yet it is recorded as `aisc_passed: 10, aisc_total: 16`.

Replace the selected `if counted > total:` statement so the counts must add
up to the spec total exactly, with a clear `ValueError`. Consistent summaries
(with or without the error group) must keep parsing to the same result.
