# ConversationMemory._hybrid_rerank tie-breaks equal scores by UTC valid_from instant

`ConversationMemory._hybrid_rerank` in `src/atomzero/conversation_memory.py`
sorts equal-score rows by the raw `valid_from` string, so offset, trailing-Z
and fractional ISO timestamps are ordered by bytes instead of by UTC instant.

Replace only the `scored.sort(...)` statement in `_hybrid_rerank`. Sort
equal-score rows ascending by the UTC instant parsed from `valid_from`:
normalize trailing Z/z, accept offsets and fractional seconds, treat naive
values as UTC, and map missing or invalid values before valid ones. Keep the
existing score-descending order and stable order on equal instants.
