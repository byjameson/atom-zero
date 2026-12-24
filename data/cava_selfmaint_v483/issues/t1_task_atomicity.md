# numeric_router._turns non-iterable messages

In `src/atomzero/numeric_router.py`, `_turns()` handles str/dict then checks `if not messages`; a truthy non-iterable (int, float, object) reaches the for loop and raises TypeError out of route_numeric/chat_server.numeric_answer instead of falling back.

Non-iterable messages must yield no turns so route_numeric(5) etc returns {'handled': False} and numeric_answer(5) returns None; None/0/False/''/[], string/list/generator routing unchanged.
