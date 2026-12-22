# recall_router._turns iterates single message mapping keys

In `src/atomzero/recall_router.py`, `_turns` treats a single chat message mapping as an iterable of turns, so `route_recall({'role': 'user', 'content': 'My name is Ada. What is my name?'})` iterates `role`/`content` keys and returns `{'handled': False}`; `chat_server.recall_answer(...)` returns None.

`_turns` must detect a single mapping message and wrap it as one turn (validating/extracting role+content consistently with sibling routers), while preserving assistant-role rejection, plain-chat handling, empty mappings and existing string/list multi-turn behavior.
