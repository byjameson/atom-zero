# weekly_reports._matches Turkish dotted I

In `src/atomzero/weekly_reports.py`, `_matches()` uses plain `.lower()`, turning Turkish capital dotted I (U+0130) into 'i' plus a combining dot; ASCII query 'istanbul'/'Istanbul' misses dotted-I titles and dotted-I query misses ASCII titles in list/count.

`_matches()` must fold haystack and needle with Turkish-aware lowercasing so dotted/ASCII I queries and fields (title/name/path) match consistently; ASCII queries, empty queries, tags and absent or None fields stay unchanged.
