# evaluation._command allows pytest/aisc targets outside project_root

In `src/atomzero/evaluation.py`, `evaluation._command({"kind": "pytest", "target": "../escape.py"}, ...)` and absolute paths outside `project_root` return a pytest/aisc command that runs outside the project tree instead of raising ValueError.

`evaluation._command` must resolve pytest and aisc target paths and reject any path not `is_relative_to(root)` with ValueError before returning the command, preserving in-root relative/absolute/manual/CLI behavior.
