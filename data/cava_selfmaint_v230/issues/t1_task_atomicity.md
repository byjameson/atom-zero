# identity_router._turns iterates a single message dict over its keys

In `src/atomzero/identity_router.py`, `_turns` iterates a single message dict
(`{"role": "user", "content": ...}`) over its keys (`"role"`, `"content"`)
instead of wrapping it as one message, so `route_identity`/`identity_answer`
return `handled=False`/`None` for single-dict inputs (unlike `route_numeric`,
which accepts a single dict).

`_turns` and `route_identity` must accept a single message mapping as a
one-item message list (extracting user content), while preserving string/list
inputs, assistant-turn filtering, follow-up context, and identity answers.
