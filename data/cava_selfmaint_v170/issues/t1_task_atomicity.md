# A whole relation type can be dropped by the global relation cap

`relation_path` in `src/atomzero/relations.py` builds its graph from one
unfiltered `extract_relations(docs, limit=5000)` call. The result is sorted by
relation name and then sliced to `limit`, so when more than 5000 relations of
alphabetically earlier types exist (for example `born_in`), every
`capital_of` edge is cut off and `relation_path` reports the source entity as
not found even though the explicit relation exists.

Extract each relation type separately (or otherwise keep every type) so one
crowded type cannot remove the others, while the graph search itself is
unchanged.
