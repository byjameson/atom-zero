# ToolRegistry.from_dir leaks UnicodeDecodeError on non-UTF-8 entries

In `src/atomzero/tool_registry.py`, `ToolRegistry.from_dir` reads JSON with utf-8-sig but catches only `(OSError, json.JSONDecodeError)`, so a tool JSON file containing invalid UTF-8 bytes leaks raw `UnicodeDecodeError` instead of `ToolRegistryError` naming the file.

`ToolRegistry.from_dir` must add `UnicodeDecodeError` to the read/parse `except` tuple and wrap it in `ToolRegistryError(f"{path.name}: {exc}")`, preserving valid/malformed/duplicate/hash behavior.
