# web_research.wikipedia_research accepts non-positive/invalid limit

In `src/atomzero/web_research.py`, `wikipedia_research` performs no limit
validation before API calls; `srlimit=max(3, ...)` and slicing
`[:max(1, min(limit, 5))]` cause `limit=0`, negative limits, and bools to make
two HTTP calls, store a page, and return one result.

`wikipedia_research` must return `[]` without HTTP requests for non-positive or
non-integer/bool `limit` while preserving valid positive limits, title ranking,
cap of 5, and extraction behavior.
