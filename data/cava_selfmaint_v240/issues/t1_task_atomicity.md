# reliability.summarize status disagrees with rounded support_ratio

In `src/atomzero/reliability.py`, `summarize` rounds `support_ratio` to 4
decimals but computes `status` from the unrounded ratio, producing
contradictory output at rounded thresholds (e.g. exact .74995 displays 0.75
with status `mixed`, exact .399999 displays 0.4 with status `weak`).

`reliability.summarize` must compute the `status` of each source and the
totals from the same rounded `support_ratio` it reports, so a displayed ratio
at or above 0.75 is `reliable` and at or above 0.4 is `mixed` (and below
thresholds lower), while preserving exact threshold, weighted-weak and
filtering behavior.
