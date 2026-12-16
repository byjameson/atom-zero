# contradictions accepts impossible calendar dates

`date_matches` in `src/atomzero/contradictions.py` validates a full date with
`1 <= month <= 12 and 1 <= day <= 31` and accepts any day number in that
range. It therefore reports impossible dates such as `2024-02-31`,
`2023-02-29`, `February 31, 2024` and `31 April 2024` with a fabricated ISO
value. Those values feed `_dates` and can create false `date_mismatch`
conflicts between sources.

Replace the `if not (1 <= month <= 12 and 1 <= day <= 31 ...): continue`
statement in `date_matches` with real calendar validation: keep the month and
year bounds, then construct `datetime.date(year, month, day)` (a local
`from datetime import date` inside the replacement block is fine) and
`continue` when it raises `ValueError`. Valid leap days such as `2024-02-29`
and ordinary dates must still be reported.
