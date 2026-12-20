# curiosity.propose_from_gaps proposes one item for limit <= 0

In `src/atomzero/curiosity.py`, `propose_from_gaps` computes
`limit = max(1, min(int(limit), 10))`. Every `limit <= 0` is clamped to 1, so
the function creates a research queue item and marks one knowledge gap as
`proposed` instead of returning an empty result.

`propose_from_gaps` must return `proposed: []` with no `queue.add`/
`gaps.mark_proposed` calls for `limit <= 0`, while preserving positive-limit
ordering/capping, `min_count`, and `pages` validation.
