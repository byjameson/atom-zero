# add_record accepts a terminal initial state and leaves a zombie record

`ConversationMemory.add_record` in `src/atomzero/conversation_memory.py`
validates that the requested state is a known state of the type, but not that
it can be an *initial* state. Creating a record with `state="revoked"` (or a
task with `state="done"`) writes a record whose `valid_to` stays NULL even
though the state is terminal. The record is invisible to active views, cannot
be transitioned out (terminal states have no transitions), permanently blocks
new records with the same key through `_active_by_key`, and a later
`add_turn` raises `ValueError: invalid transition ...` after the event has
already been committed.

Replace the selected `if state not in ALLOWED[type]:` statement so a terminal
state is rejected at creation with a clear `ValueError` (the design rule is
that terminal states keep `valid_to` and a transition history). Initial states
such as `active` and the task `open` state must keep working.
