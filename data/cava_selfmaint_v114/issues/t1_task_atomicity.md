# cluster_claims checks numeric compatibility only against the first claim

`cluster_claims` in `src/atomzero/consensus.py` groups lexical-overlap claims
into clusters and uses `_compatible` to prevent claims with different numeric
values from being merged under one "consensus" cluster. During the cluster
search, each existing cluster exposes `representative = cluster["claims"][0]["text"]`
and the membership test checks `_compatible(row["text"], representative)` only
against that first claim. When the first claim of a cluster contains no numbers,
it is compatible with every numeric claim, so a later claim with a different
number is allowed to join the same cluster as a claim whose number conflicts
with it. For example, rows for `The battery lasts many hours.`,
`The battery lasts 8 hours.`, and `The battery lasts 10 hours.` currently produce
one cluster containing both the 8-hour and 10-hour claims instead of two
clusters.

Replace the selected `if` membership statement (base lines 122-125, selector
needle `if score >= min_overlap and score > best and _compatible(`) so a
candidate joins a cluster only when it is compatible with every claim already
in `cluster["claims"]` (for example with `all(_compatible(row["text"],
claim["text"]) for claim in cluster["claims"])`). Preserve the existing
`min_overlap` threshold, `score > best`, `match = cluster` and `best = score`
logic, as well as sorting, cluster IDs, representative selection, source and
status aggregation, and the conflict audit. Claims that are identical or have
non-conflicting numbers must still cluster exactly as before. The selected
region is only this membership `if` statement.
