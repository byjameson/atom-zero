# knowledge_gaps.KnowledgeGapStore.add infinite count overflow

In `src/atomzero/knowledge_gaps.py`, int(item.get('count', 1)) raises OverflowError for persisted count 1e400/-1e400 because the except tuple omits OverflowError, so duplicate add() fails before saving.

Add `OverflowError` to the count conversion `except` tuple.
