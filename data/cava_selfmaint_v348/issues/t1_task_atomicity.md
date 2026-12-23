# knowledge_graph._entity_in_chunk lowercases chunk but not needle

In `src/atomzero/knowledge_graph.py`, knowledge_graph._entity_in_chunk lowercases the chunk but not the needle, so uppercase or mixed-case entity needles fail to match whole words in the chunk.

_entity_in_chunk must match case-insensitively for both needle and chunk, keeping whole-word boundaries (AI does not match said/main idea) and empty-needle False behavior, and preserving entity_sources.
