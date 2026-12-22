# agent_bridge._repository_relative accepts Windows ADS and trailing dot/space path aliases

In `src/atomzero/agent_bridge.py`, `_repository_relative` only rejects empty/./.. and leading `~` segments; Windows alternate-data-stream colon syntax (`a.py:stream`, `a.py::$DATA`) and components with trailing dots/spaces (`.. /escape.py`, `src/foo /a.py`, `src/a.py.`) are accepted in `allowed_files` and check targets.

`_repository_relative` must reject any path component that differs from `part.rstrip(" .")` or contains `":"`, raising `ValueError(f"{label} must name a repository-relative path: {value}")`, while preserving valid paths and existing absolute/drive/UNC/dotdot/tilde rejection.
