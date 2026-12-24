# agent_runner._load_packet deep JSON recursion

In `src/atomzero/agent_runner.py`, `_load_packet()` calls `json.loads(raw)` unguarded; deeply nested packet JSON raises RecursionError instead of the module's RunnerError contract.

Deeply nested packet JSON (file/stdin) must raise RunnerError and never RecursionError; valid/BOM/moderate JSON, non-object JSON (RunnerError), malformed JSON and missing files stay unchanged.
