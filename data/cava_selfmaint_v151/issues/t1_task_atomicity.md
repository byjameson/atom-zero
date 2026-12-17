# entity_sources builds connections from a different chunk window

`entity_sources` in `src/atomzero/knowledge_graph.py` scans up to 5000 chunks
for matching sources but builds its co-occurrence graph from only the first
1000 (`build_graph(docs, limit_chunks=1000, max_entities=200)`). An entity
whose only chunk appears after chunk 1000 is reported with sources and a
non-zero `matched_chunks` but zero `connections`, even though the same graph
over 5000 chunks contains its edges.

Replace the selected graph statement so the connections use the same chunk
window as the source scan. The graph parameters (`min_edge`, `max_entities`)
and the rest of the result must stay unchanged.
