# AgentSession tag-audit accepts Unicode isdigit-only tokens then crashes

In `src/atomzero/agent_runtime.py`, `AgentSession._chat` validates tag-audit limit tokens with `.isdigit()` then calls `int(token)`; superscript/circled digits make `isdigit()` true and `int()` raise ValueError out of chat.

The tag-audit parser in `AgentSession.chat` must only accept tokens `int()` can parse (decimal digits), returning its existing error replies for isdigit()-only characters such as U+00B2/U+00B3/U+2460, while preserving valid tag audit commands and other chat routes.
