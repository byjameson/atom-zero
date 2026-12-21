# hf_chat REPL sends 13-message history before trimming

In `src/atomzero/hf_chat.py`, `main` appends the user turn and calls
`reply(backend, messages, ...)` before trimming `messages` only after the
assistant reply is appended. On turn 7 the 13-message list (including the
oldest question) is sent to the backend, repeating on later turns.

`hf_chat.main` must trim interactive history so every `backend.chat` call
receives at most 12 messages, preserving the latest user turn and alternating
roles, while keeping prompt mode, short conversations, exit and EOF behavior
unchanged.
