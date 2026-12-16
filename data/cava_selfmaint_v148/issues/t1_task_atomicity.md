# add_tag checks the full tag but stores a truncated one

`ConversationMemory.add_tag` in `src/atomzero/conversation_memory.py` checks
`if tag not in tags` with the caller's full tag, then stores
`str(tag)[:80]`. A tag longer than 80 characters is therefore never found in
the stored list: every call appends another copy of the same 80-character
prefix. Downstream consumers (for example `consolidate`) then count the
duplicated tag twice.

Replace the selected `if tag not in tags:` statement so the tag is truncated
once before the duplicate check and the truncated value is what gets stored.
Short tags must keep appending exactly once.
