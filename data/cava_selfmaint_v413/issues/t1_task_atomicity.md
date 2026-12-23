# conversation_memory._apply_classifier malformed return

In `src/atomzero/conversation_memory.py`, `ConversationMemory._apply_classifier()` iterates the raw classifier return value. A bare string is split into single-character tags, a mapping contributes its keys, and a non-iterable value raises `TypeError` out of `add_turn` after the records were committed.

Malformed classifier results (str/bytes/mapping/non-iterable) must fail closed with no proposed tags; a list/tuple/set/generator of tag strings still adds tags and blank tags are ignored as before.
