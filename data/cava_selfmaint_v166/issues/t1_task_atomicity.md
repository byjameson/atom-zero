# A support word hides an explicit identity question

`route_target` in `src/atomzero/routed.py` checks the support list before the
factual and identity lists, so any feeling word wins: `"I am anxious. Who are
you?"` is routed to the base path although it explicitly asks who the
assistant is, and a four-path bundle never reaches its identity model for
such turns.

Replace the selected support branch so a turn that also matches an identity
marker is not captured by support. A support turn without an identity
question must keep routing to the base path.
