# An abbreviated month date is split and drops to year precision

`_sentences` in `src/atomzero/timeline.py` splits on every period followed by
whitespace, so "The launch was on Jan. 5, 2020." becomes "Jan." and
"5, 2020." before date extraction. `date_matches` recognises the full date
with day precision, but only the bare year is left after the split.

Do not split after a period when the next character is a digit (the day of
an abbreviated month); ordinary sentence boundaries must still split.
