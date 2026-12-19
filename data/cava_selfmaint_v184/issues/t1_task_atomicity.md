# numeric measure conflicts dropped with date/code conflicts and hyphenated units

`_conflict_reasons` in `src/atomzero/contradictions.py` suppresses
`numeric_mismatch` whenever a date or identifier mismatch is also present
and `_numbers_without_dates_and_codes` finds no remaining number difference;
measure differences (e.g. 24 months vs 36 months) are therefore dropped when
a date or code also differs. `_numbers_without_dates_and_codes` also treats
hyphenated quantities such as `24-month` as code tokens and strips them,
dropping numeric conflicts such as 24-month vs 36-month behind an identifier
mismatch.

Track measure conflicts in `_conflict_reasons` and never suppress
`numeric_mismatch` when measures conflict, and preserve hyphenated
number-unit tokens (units/scales) when stripping codes so 24-month vs
36-month conflicts are reported; dates, ranges and identifiers like W-7781
or 3-5 stay unchanged.
