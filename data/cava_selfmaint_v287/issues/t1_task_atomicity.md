# chat_human.ChatHuman.add_task reuses duplicate task IDs with missing/stale next_task

In `src/atomzero/chat_human.py`, `add_task` trusts the persisted `next_task` counter verbatim; after `import_memory` with tasks but omitted next_task or a stale/hand-edited memory file, it returns an ID already present in tasks (e.g. [1, 1]) or below max existing ID+1 and then increments `next_task`, corrupting task identity.

`ChatHuman.add_task` must parse `next_task` defensively (`try/except (TypeError, ValueError, OverflowError)` defaulting to 1), scan existing task rows with dict/id exception guards and raise `tid` to at least `max(existing integer task id)+1` before setting `next_task = tid + 1`, preserving high valid `next_task`, malformed-row skipping, and sequential IDs.
