# tool_planner._text DEL control character

In `src/atomzero/tool_planner.py`, `_text()` rejects `ord(ch) < 32` except tab/newline but accepts DEL (0x7f), even though the error contract rejects control characters. DEL in plan text arguments and `planner_prompt` requests is accepted.

DEL (0x7f) in any text argument or planner request must raise `ToolPlanError('... contains control characters')`; existing C0 rejection, allowed tab/newline, ordinary Unicode and valid plans stay unchanged.
