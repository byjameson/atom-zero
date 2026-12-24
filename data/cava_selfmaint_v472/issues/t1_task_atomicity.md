# agent_bridge._load_plan deep JSON recursion

In `src/atomzero/agent_bridge.py`, `_load_plan()` calls `json.loads(raw)` unguarded; deeply nested plan JSON raises RecursionError out of _load_plan and main() instead of ValueError and CLI exit code 2.

Deeply nested plan JSON (file/stdin) must raise ValueError and CLI exit 2 with `input error:`; valid/BOM/moderate JSON, non-object JSON, malformed JSON and missing files stay unchanged.
