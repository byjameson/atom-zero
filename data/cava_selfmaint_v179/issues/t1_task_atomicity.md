# compare_sources all-sources max_claims slice starves later sources

`compare_sources` in `src/atomzero/contradictions.py` concatenates claims from
all candidate sources in sorted order, then applies one global
`right_claims[:max_claims]` slice. Later sources get no claims at all, so a
genuine conflict with a source sorted after the cutoff is silently missed
while `summary.sources_compared` still counts every source.

Apply `max_claims` per candidate source in all-sources mode (consistent with
the per-source cap used for the explicit `against` source and left claims), so
late candidates are compared and genuine conflicts are reported; explicit
`against` comparisons and source counts must keep working.
