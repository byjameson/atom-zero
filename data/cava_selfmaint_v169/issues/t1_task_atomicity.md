# A year-only mention is dropped when the sentence also has a full date

`extract_timeline` in `src/atomzero/timeline.py` records full-date matches
and then `continue`s, so the `YEAR_RE` pass never runs for that sentence: a
sentence such as "The launch was on 5 January 2020 and a follow-up happened
in 2021." loses the 2021 event. Scanning the years unconditionally would
report the year inside the full date again, so year matches covered by a
full-date span must be skipped.

Record the full-date events and still scan the sentence for year-only
mentions, skipping any year match inside a full-date span.
