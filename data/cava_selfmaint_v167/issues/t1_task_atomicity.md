# A group(1) read over a zero-group pattern is not reported

`regex_group_overreads` in `src/atomzero/defect_scan.py` skips a loop when
its highest group read is below 2 (`if highest < 2: continue`), so a loop
whose tuple contains a zero-group pattern while the body reads
`match.group(1)` is never flagged, although the zero-group entry raises
`IndexError: no such group` when it matches. Group 0 is the only index every
pattern has.

Lower the guard so a loop is skipped only when no positive group index is
read: a loop with a group(1) or higher read must inspect every tuple entry,
and a loop that reads only group(0) must stay clean.
