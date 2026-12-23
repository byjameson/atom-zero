# identity_router.route_identity misses 'What can you help me with?'

In `src/atomzero/identity_router.py`, route_identity(['What can you help me with?']) returns handled False while the similar 'What can you help with?' is handled as capability.

Extend the capability branch inside route_identity to also match 'what can you help me with' case-insensitively, preserving other identity routes and unhandled questions.
