# knowledge_graph.extract_entities duplicates Turkish dotted-I vs ASCII-I entities

In `src/atomzero/knowledge_graph.py`, extract_entities uses entity.lower() for dedup; Python lower() turns Turkish dotted capital I into i+combining dot while ASCII I becomes i, so equivalent spellings of the same entity are both returned instead of collapsing to the first occurrence.

extract_entities must normalize dedup keys with repository turkish_lower, preserving English entities, years, codes, first-occurrence order, single dotted-I entities, empty/non-string inputs and deterministic output.
