# chat_prompt single-pass marker removal can reconstruct nested markers

In `src/atomzero/chat_server.py`, `chat_prompt` removes each control marker
(`<|user|>`, `<|assistant|>`, `<|end|>`) with a single `.replace` pass.
Nested markers reconstruct after removal (`<|us<|user|>er|>` -> `<|user|>`),
and deeper nesting needs multiple passes, bypassing control-marker
sanitization and potentially injecting role/end markers into prompts.

`chat_prompt` must strip all control markers from message content until none
can be reconstructed, while preserving normal prompt formatting, role tags,
last-8-turn slicing and empty fallback.
