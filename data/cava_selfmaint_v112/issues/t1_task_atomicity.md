# extract_relations clamps limit below relation_path's 5000 request

`extract_relations` in `src/atomzero/relations.py` clamps its `limit`
argument to at most 500. However, `relation_path` calls
`extract_relations(docs, limit=5000)` before building its BFS adjacency, so
when the index contains more than 500 explicit relation triples only the first
500 sorted rows are returned and edges sorted after them are silently
unavailable. A valid shortest path can therefore be reported as missing, or
the source/target entity can appear absent even though the relation text is
indexed.

Replace the selected limit-clamp assignment (base line 94, selector needle
`limit = max(1, min(int(limit), 500))`) so the upper bound is 5000. Keep the
minimum of 1, the invalid-value fallback of 100, the default limit of 100,
relation/entity/source filtering, deduplication, sorting, the returned
`limit` and `count` fields, provenance fields, and `weights_changed=False`
unchanged. The selected region is only the limit assignment.
